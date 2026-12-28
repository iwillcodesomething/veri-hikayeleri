"""Salt okunur haftalık izlenme raporu (YouTube Data API + YouTube Analytics API).

Hiçbir şeyi değiştirmez: yalnız channels/playlistItems/videos.list ve reports.query çağırır.
Not: Gösterim sayısı ve tıklanma oranı (CTR) ile Shorts'taki "kaydırmak yerine izleyenler"
Analytics API'de yok; yalnız YouTube Studio'da görünür (bkz. docs/OLCUM-VE-KONU-SECIMI.md).
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

from .google import ANALYTICS, API, Client

METRICS = ("views", "estimatedMinutesWatched", "averageViewDuration", "averageViewPercentage",
           "subscribersGained", "likes", "shares", "comments")
SHORT_MAX_SEC = 180


def iso_duration(text: str) -> int:
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", text or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return ((d * 24 + h) * 60 + mi) * 60 + s


def _rows(resp: dict) -> list[dict]:
    names = [c["name"] for c in resp.get("columnHeaders", [])]
    return [dict(zip(names, r)) for r in resp.get("rows", []) or []]


def query(client: Client, start: dt.date, end: dt.date, metrics, dimensions=None, filters=None, sort=None,
          max_results=None) -> list[dict]:
    p = {"ids": "channel==MINE", "startDate": start.isoformat(), "endDate": end.isoformat(),
         "metrics": ",".join(metrics)}
    if dimensions:
        p["dimensions"] = dimensions
    if filters:
        p["filters"] = filters
    if sort:
        p["sort"] = sort
    if max_results:
        p["maxResults"] = max_results
    return _rows(client.get(ANALYTICS, p, where="reports.query"))


def channel_videos(client: Client, limit: int = 500) -> tuple[dict, list[dict]]:
    ch = client.get(f"{API}/channels", {"part": "snippet,statistics,contentDetails", "mine": "true"},
                    where="channels.list")["items"][0]
    pl = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    items, token = [], None
    while len(items) < limit:              # sayfa başına en çok 50; kanal 50 videoyu geçince eskiler düşmesin
        p = {"part": "contentDetails", "playlistId": pl, "maxResults": 50}
        if token:
            p["pageToken"] = token
        d = client.get(f"{API}/playlistItems", p, where="playlistItems.list")
        items += d.get("items", [])
        token = d.get("nextPageToken")
        if not token:
            break
    ids = [i["contentDetails"]["videoId"] for i in items]
    vids = []
    for k in range(0, len(ids), 50):
        d = client.get(f"{API}/videos", {"part": "snippet,contentDetails,statistics,status",
                                         "id": ",".join(ids[k:k + 50])}, where="videos.list")
        vids += d.get("items", [])
    return ch, vids


def retention_at(client: Client, video_id: str, start: dt.date, end: dt.date, seconds: float,
                 duration: int) -> float | None:
    """Videonun `seconds`. saniyesinde hâlâ izleyenlerin oranı (audienceWatchRatio)."""
    if duration <= 0:
        return None
    rows = query(client, start, end, ("audienceWatchRatio",), dimensions="elapsedVideoTimeRatio",
                 filters=f"video=={video_id}")
    if not rows:
        return None
    target = min(1.0, seconds / duration)
    best = min(rows, key=lambda r: abs(float(r["elapsedVideoTimeRatio"]) - target))
    return float(best["audienceWatchRatio"])


def engaged_views(client: Client, start: dt.date, end: dt.date) -> dict[str, int]:
    """Video başına engagedViews: açılış saniyelerini geçip izleyenler (döngüler sayılmaz). Okunamazsa boş döner."""
    from .google import ApiError
    try:
        rows = query(client, start, end, ("views", "engagedViews"), dimensions="video", sort="-views", max_results=200)
    except ApiError:
        return {}
    return {r["video"]: int(r["engagedViews"]) for r in rows if r.get("engagedViews") is not None}


def kalma(row: dict) -> float | None:
    """Kalma oranı = engagedViews / views. YouTube'un tutma eğrisi ve ortalama izleme yüzdesi Short'larda yalnız
    kalanları anlatır; hemen kaydıranlar yalnız bu oranda görünür. Studio'daki "kaydırmak yerine izleyenler"in vekili."""
    v, e = float(row.get("views") or 0), row.get("engagedViews")
    return None if not v or e is None else float(e) / v


def etkin_izleme(row: dict) -> float | None:
    """Bir Short gösteriminin ortalama ne kadarını izletiyor (%): kalma × ortalama izleme. İzleme yüzdesi %100'de
    kesilir: açık kalan tek bir ekran döngüyle ortalamayı şişirebilir (21.12.2026: 26 kalan izleyiciyle %887)."""
    k = kalma(row)
    return None if k is None else 100 * k * min(float(row.get("averageViewPercentage") or 0), 100.0) / 100


def collect(client: Client, days: int = 28, end: dt.date | None = None, retention_top: int = 6) -> dict:
    # Analytics verisi 2-3 gün gecikmeli gelir; bitişi 2 gün geriye al.
    end = end or (dt.date.today() - dt.timedelta(days=2))
    start = end - dt.timedelta(days=days - 1)
    ch, vids = channel_videos(client)
    per_video = {r["video"]: r for r in query(client, start, end, METRICS, dimensions="video",
                                              sort="-views", max_results=200)}
    daily = query(client, start, end, ("views", "subscribersGained", "subscribersLost"), dimensions="day",
                  sort="day")
    engaged = engaged_views(client, start, end)
    rows = []
    for v in vids:
        dur = iso_duration(v["contentDetails"].get("duration", ""))
        a = per_video.get(v["id"], {})
        rows.append({
            "id": v["id"],
            "baslik": v["snippet"]["title"],
            "yayin": v["snippet"].get("publishedAt", "")[:10],
            "gizlilik": v.get("status", {}).get("privacyStatus", ""),
            "yayin_zamani": v.get("status", {}).get("publishAt"),
            "tur": "short" if 0 < dur <= SHORT_MAX_SEC else "long",
            "sure_sn": dur,
            "toplam_izlenme": int(v.get("statistics", {}).get("viewCount", 0)),
            "toplam_begeni": int(v.get("statistics", {}).get("likeCount", 0)),
            "toplam_yorum": int(v.get("statistics", {}).get("commentCount", 0)),
            **{m: a.get(m, 0) for m in METRICS},
            "engagedViews": engaged.get(v["id"]),
        })
    ranked = sorted((r for r in rows if r["views"]), key=lambda r: -r["views"])[:retention_top]
    for r in ranked:
        mark = 3 if r["tur"] == "short" else 30
        r["tutma_ilk_sn"] = mark
        r["tutma"] = retention_at(client, r["id"], start, end, mark, r["sure_sn"])
    ypp = ypp_progress(client, end, {r["id"]: r["tur"] for r in rows},
                       int(ch.get("statistics", {}).get("subscriberCount", 0)))
    return {
        "ypp": ypp,
        "olusturma_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "donem": [start.isoformat(), end.isoformat()],
        "kanal": {"ad": ch["snippet"]["title"], "abone": int(ch.get("statistics", {}).get("subscriberCount", 0)),
                  "toplam_izlenme": int(ch.get("statistics", {}).get("viewCount", 0)),
                  "video_sayisi": int(ch.get("statistics", {}).get("videoCount", 0))},
        "gunluk": daily,
        "videolar": rows,
    }


from ..ypp import ABONE as YPP_SUBS, SAAT as YPP_HOURS  # 1 Şubat 2027 kuralı (hat/ypp.py)


def ypp_progress(client: Client, end: dt.date, kinds: dict[str, str], subs: int) -> dict:
    """Son 12 aydaki uzun video izlenme saati (tahmini) ve abone, Partner Programı eşiğine göre.

    YouTube'un "nitelikli" saat sayımı Studio'daki Kazanç sekmesindedir; Shorts akışındaki izlenme sayılmaz, bu yüzden
    burada yalnız uzun videoların izlenme dakikaları toplanır. Gizli/silinmiş videolar da düşüldüğü için Studio'daki
    sayı biraz farklı olabilir."""
    rows = query(client, end - dt.timedelta(days=364), end, ("estimatedMinutesWatched",), dimensions="video",
                 sort="-estimatedMinutesWatched", max_results=200)
    long_min = sum(float(r.get("estimatedMinutesWatched", 0)) for r in rows if kinds.get(r.get("video")) == "long")
    hours = long_min / 60
    return {"uzun_saat": round(hours, 1), "saat_esik": YPP_HOURS, "abone": subs, "abone_esik": YPP_SUBS,
            "saat_yuzde": round(100 * hours / YPP_HOURS, 1), "abone_yuzde": round(100 * subs / YPP_SUBS, 1)}


def _pct(x) -> str:
    return "-" if x in (None, "") else f"%{float(x):.0f}"


def _mmss(sec) -> str:
    sec = int(round(float(sec or 0)))
    return f"{sec // 60}:{sec % 60:02d}"


KALMA_ZAYIF = 0.60     # kalanların payı bunun altındaysa açılış kaydırılıyor (docs/OLCUM-VE-KONU-SECIMI.md)
KALMA_EN_AZ = 30       # daha az izlenmede oran gürültü


def short_signals(group: list[dict], shorts: list[dict], end: str) -> list[str]:
    ripe = [v for v in group if float(v["views"]) >= KALMA_EN_AZ and kalma(v) is not None]
    live = [v for v in shorts if v.get("gizlilik") == "public" and v.get("yayin", "") <= end]
    dead = [v for v in live if float(v.get("toplam_izlenme", 0)) <= 5]
    out = []
    if ripe:
        ripe.sort(key=lambda v: -etkin_izleme(v))
        for v, ad in ((ripe[0], "En iyi"), (ripe[-1], "En zayıf"))[: 1 if len(ripe) == 1 else 2]:
            out.append(f"{ad} Short: \"{v['baslik']}\" (kalma {_pct(100 * kalma(v))}, etkin izleme "
                       f"{_pct(etkin_izleme(v))}).")
        low = [v for v in ripe if kalma(v) < KALMA_ZAYIF]
        if low:
            out.append(f"{len(low)}/{len(ripe)} Short'ta izleyicinin %{100 - 100 * KALMA_ZAYIF:.0f}'ından fazlası ilk "
                       "saniyelerde kaydırıyor: önce açılış düzeltilmeli.")
    if dead:
        out.append(f"{len(dead)}/{len(live)} yayındaki Short 5 izlenmeyi geçmedi (akışa girmedi); bunlar biçim hakkında "
                   "bilgi vermez.")
    return out


def signals(data: dict) -> list[str]:
    """Konu ve başlık kararları için kısa, kurala dayalı gözlemler."""
    out = []
    vids = [v for v in data["videolar"] if v["views"]]
    for kind, label, good in (("short", "Short", 70), ("long", "uzun video", 40)):
        group = [v for v in vids if v["tur"] == kind]
        if kind == "short" and any(kalma(v) is not None for v in group):
            out += short_signals(group, [v for v in data["videolar"] if v["tur"] == "short"], data["donem"][1])
            continue
        group = sorted(group, key=lambda v: -float(v["averageViewPercentage"]))
        if not group:
            continue
        best, worst = group[0], group[-1]
        out.append(f"En iyi tutan {label}: \"{best['baslik']}\" (ortalama izleme {_pct(best['averageViewPercentage'])}).")
        if len(group) > 1:
            out.append(f"En zayıf {label}: \"{worst['baslik']}\" ({_pct(worst['averageViewPercentage'])}).")
        low = [v for v in group if float(v["averageViewPercentage"]) < good / 2]
        if low:
            out.append(f"{len(low)} {label} ortalama izlemede %{good // 2}'in altında: kanca ya da konu tutmuyor.")
    subs = sorted(vids, key=lambda v: -float(v["subscribersGained"]))
    if subs and subs[0]["subscribersGained"]:
        out.append(f"En çok abone getiren: \"{subs[0]['baslik']}\" (+{subs[0]['subscribersGained']}).")
    if not vids:
        out.append("Bu dönemde izlenme verisi yok (yeni kanal ya da veri henüz gelmedi; Analytics 2-3 gün gecikmeli).")
    return out


def render_markdown(data: dict) -> str:
    k = data["kanal"]
    s, e = data["donem"]
    tot_views = sum(int(d.get("views", 0)) for d in data["gunluk"])
    tot_subs = sum(int(d.get("subscribersGained", 0)) - int(d.get("subscribersLost", 0)) for d in data["gunluk"])
    lines = [f"# {k['ad']}: izlenme raporu ({s} – {e})", "",
             f"Abone: **{k['abone']}** (dönemde net {tot_subs:+d}) · Dönem izlenmesi: **{tot_views}** · "
             f"Toplam izlenme: {k['toplam_izlenme']} · Video: {k['video_sayisi']}", "",
             ]
    y = data.get("ypp")
    if y:
        lines += ["## Para kazanma eşiği (Partner Programı)", "",
                  f"- Uzun video izlenme saati, son 12 ay (tahmini): **{y['uzun_saat']:.1f} / {y['saat_esik']}** "
                  f"(%{y['saat_yuzde']:.1f}). Short izlenmesi bu saate sayılmaz.",
                  f"- Abone: **{y['abone']} / {y['abone_esik']}** (%{y['abone_yuzde']:.1f}).",
                  "- Eşik 1 Şubat 2027'den itibaren yeni başvurular için (8.000 saat ya da 90 günde 20 milyon Short izlenmesi). "
                  "500 abonelik fan desteği kademesi aynı: 3.000 saat ya da 3 milyon Short.",
                  "- Kesin sayı Studio → Kazanç sekmesinde.", ""]
    lines += ["## Gözlemler", ""]
    lines += [f"- {x}" for x in signals(data)]
    lines += ["", "## Videolar (dönem içi)", "",
              "| Tür | Başlık | Yayın | İzlenme | Kalma | Ort. izleme | Ort. süre | İlk sn tutma | Abone + | İzleme saati |",
              "|---|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for v in sorted(data["videolar"], key=lambda v: (-int(v["views"]), v["yayin"])):
        hold = f"{_pct(100 * v['tutma'])} ({v['tutma_ilk_sn']} sn)" if v.get("tutma") is not None else "-"
        title = v["baslik"].replace("|", "/")
        state = "" if v["gizlilik"] == "public" else f" ({v['gizlilik']})"
        lines.append(f"| {'Short' if v['tur'] == 'short' else 'Uzun'} | {title}{state} | {v['yayin']} | {v['views']} | "
                     f"{'-' if kalma(v) is None else _pct(100 * kalma(v))} | "
                     f"{_pct(v['averageViewPercentage'])} | {_mmss(v['averageViewDuration'])} | {hold} | "
                     f"{v['subscribersGained']} | {float(v['estimatedMinutesWatched']) / 60:.1f} |")
    lines += ["", "Kalma: açılış saniyelerini geçenlerin payı (engagedViews / izlenme). Short'ta ortalama izleme ve ilk sn "
              "tutma yalnız kalanları anlatır; kaydıranları göstermez.",
              "", "## API'de olmayanlar", "",
              "- Gösterim ve tıklanma oranı (CTR), Shorts'ta \"kaydırmak yerine izleyenler\": yalnız YouTube Studio'da.",
              "- Veriler 2-3 gün gecikmeli; son iki gün rapora girmez.", "",
              f"_Oluşturma: {data['olusturma_utc']}_", ""]
    return "\n".join(lines)


def write_report(data: dict, out_dir: Path) -> list[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    md = render_markdown(data)
    end = data["donem"][1]
    paths = [out_dir / f"{end}.md", out_dir / "son.md", out_dir / f"{end}.json"]
    paths[0].write_text(md, encoding="utf-8")
    paths[1].write_text(md, encoding="utf-8")
    paths[2].write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return paths
