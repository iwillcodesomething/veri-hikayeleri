"""V22: yayın takvimi denetimi (salt okunur).

Önümüzdeki günlerin zamanlanmış videoları iki kaynaktan toplanır: kanalda `private` + `publishAt` ile bekleyenler
(Data API okuma, 3 birim) ve V12 kuyruğunda henüz yüklenmemiş onaylı öğeler. Konu ailesi özgünlük kaydından
başlıkla bulunur. Denetimler:

- **Çakışma:** iki video arasında 60 dakikadan az.
- **Short sayısı:** 12 Ocak 2027'ye kadar günde 2 Short (02:00 ve 14:00 TR), 13 Ocak'tan itibaren günde 3 (+ 20:00;
  kanal sahibinin kararı, 28.12.2026). 0 Short'lu gün "boş", eksik yuvalı gün "eksik".
- **Konu serisi:** aynı aileden art arda 3'ten fazla Short (21 Aralık kuralı).
- **Uzun video:** 7 günlük pencerede hiç uzun video yoksa uyarı (salı + cuma üretimi haftada 2 uzun video hedefler).

V23: `--oner N --aile X` yeni bir paketin N Short'u için boş yuvaları önerir (o günün yuvaları, en az 24 saat
sonra; çakışma yok, aynı aileden seri 3'ü geçmez). Öneri yalnız yazılır; yükleme ya da kuyruğa ekleme ayrı adımdır.

Hiçbir şey değiştirmez; çıktı `build/takvim.md`.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from pathlib import Path

from .yayin.paket import ISTANBUL

CAKISMA_DK = 60
# Yuvaların başladığı gün ve o günden itibaren geçerli saatler (TR). docs/URETIM-PLANI-2027-01.md
YUVALAR_TR = ((dt.date.min, (2, 14)), (dt.date(2027, 1, 13), (2, 14, 20)))
SERI_EN_COK = 3


def yuvalar(gun: dt.date) -> tuple[int, ...]:
    """O günün Short yayın saatleri (TR)."""
    return [saatler for bas, saatler in YUVALAR_TR if bas <= gun][-1]


@dataclass
class Slot:
    when: dt.datetime   # UTC
    title: str
    kind: str           # short | long
    family: str
    source: str         # kanal | kuyruk


def _utc(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(dt.timezone.utc)


def from_channel(videos: list[dict], fam_of: dict[str, str]) -> list[Slot]:
    from .yayin.paket import SHORT_MAX_SEC
    from .yayin.rapor import iso_duration
    out = []
    for v in videos:
        st = v.get("status", {})
        if st.get("privacyStatus") != "private" or not st.get("publishAt"):
            continue
        title = v["snippet"]["title"]
        dur = iso_duration(v.get("contentDetails", {}).get("duration", ""))
        kind = "short" if 0 < dur <= SHORT_MAX_SEC or "#shorts" in title.lower() else "long"
        out.append(Slot(_utc(st["publishAt"]), title, kind, fam_of.get(title, "bilinmeyen"), "kanal"))
    return out


def from_queue(q: dict, fam_of: dict[str, str]) -> list[Slot]:
    out = []
    for e in q.get("ogeler", []):
        if e.get("durum") == "bekliyor" and e.get("yayin_utc"):
            out.append(Slot(_utc(e["yayin_utc"]), e["baslik"], e["tur"], fam_of.get(e["baslik"], "bilinmeyen"),
                            "kuyruk"))
    return out


def check(slots: list[Slot], start: dt.datetime, days: int = 14) -> dict:
    end = start + dt.timedelta(days=days)
    slots = sorted((s for s in slots if start <= s.when < end), key=lambda s: s.when)
    problems = []
    for a, b in zip(slots, slots[1:]):
        if (b.when - a.when) < dt.timedelta(minutes=CAKISMA_DK):
            problems.append(f"Çakışma: \"{a.title}\" ve \"{b.title}\" arasında {int((b.when - a.when).seconds / 60)} dk "
                            f"({a.when.astimezone(ISTANBUL):%d.%m %H:%M} TR)")
    shorts = [s for s in slots if s.kind == "short"]
    run, worst = [], []
    for s in shorts:
        run = run + [s] if run and run[-1].family == s.family and s.family != "bilinmeyen" else [s]
        if len(run) > SERI_EN_COK and len(run) > len(worst):
            worst = list(run)
    if worst:
        problems.append(f"Konu serisi: {worst[0].family} ailesinden art arda {len(worst)} Short "
                        f"({worst[0].when.astimezone(ISTANBUL):%d.%m} – {worst[-1].when.astimezone(ISTANBUL):%d.%m}); "
                        f"en çok {SERI_EN_COK}")
    first_day = start.astimezone(ISTANBUL).date()
    rows = []
    for i in range(days):
        day = first_day + dt.timedelta(days=i)
        todays = [s for s in slots if s.when.astimezone(ISTANBUL).date() == day]
        n_short = sum(s.kind == "short" for s in todays)
        mark = "boş" if n_short == 0 else ("eksik" if n_short < len(yuvalar(day)) else "")
        rows.append({"gun": day.isoformat(), "short": n_short, "uzun": sum(s.kind == "long" for s in todays),
                     "isaret": mark, "videolar": [f"{s.when.astimezone(ISTANBUL):%H:%M} "
                                                  f"{'uzun' if s.kind == 'long' else 'Short'} ({s.family}, {s.source}): "
                                                  f"{s.title}" for s in todays]})
    empty = [r["gun"] for r in rows if r["isaret"] == "boş"]
    if empty:
        problems.append(f"Short'suz gün: {len(empty)} ({', '.join(d[5:] for d in empty[:7])}"
                        + (" …" if len(empty) > 7 else "") + ")")
    for i in range(0, days - 6):
        if not any(r["uzun"] for r in rows[i:i + 7]):
            problems.append(f"Uzun video yok: {rows[i]['gun'][5:]} ile {rows[i + 6]['gun'][5:]} arası 7 gün")
            break
    return {"baslangic": start.isoformat(), "gun": days, "video": len(slots), "sorunlar": problems, "gunler": rows}


ONCE_SAAT = 24


def _series_ok(slots: list[Slot], new: Slot) -> bool:
    shorts = sorted([s for s in slots if s.kind == "short"] + [new], key=lambda s: s.when)
    run, prev = 0, None
    for s in shorts:
        run = run + 1 if prev and prev.family == s.family and s.family != "bilinmeyen" else 1
        prev = s
        if run > SERI_EN_COK:
            return False
    return True


def suggest(slots: list[Slot], start: dt.datetime, n: int, family: str, horizon_days: int = 21) -> list[dt.datetime]:
    """Yeni Short'lar için boş yuvalar (UTC), en erkenden başlayarak."""
    taken = list(slots)
    out = []
    first = (start + dt.timedelta(hours=ONCE_SAAT)).astimezone(ISTANBUL)
    for i in range(horizon_days + 2):
        day = first.date() + dt.timedelta(days=i)
        for h in yuvalar(day):
            t = dt.datetime(day.year, day.month, day.day, h, 0, tzinfo=ISTANBUL)
            if t < first:
                continue
            tu = t.astimezone(dt.timezone.utc)
            if any(abs((s.when - tu).total_seconds()) < CAKISMA_DK * 60 for s in taken):
                continue
            cand = Slot(tu, f"yeni {len(out) + 1}", "short", family, "öneri")
            if not _series_ok(taken, cand):
                continue
            taken.append(cand)
            out.append(tu)
            if len(out) == n:
                return out
    return out


def render_markdown(res: dict) -> str:
    lines = [f"# Yayın takvimi ({res['gun']} gün, {res['video']} zamanlanmış video)", ""]
    lines += [f"- ⚠ {p}" for p in res["sorunlar"]] or ["- Sorun yok."]
    lines += ["", "| Gün | Short | Uzun | Not | Videolar (TR) |", "|---|---:|---:|---|---|"]
    for r in res["gunler"]:
        lines.append(f"| {r['gun']} | {r['short']} | {r['uzun']} | {r['isaret']} | {'<br>'.join(r['videolar'])} |")
    lines += ["", f"Kurallar: arada en az {CAKISMA_DK} dk, günde 2 Short (13.01.2027'den itibaren 3), aynı aileden art arda en çok "
              f"{SERI_EN_COK} Short, 7 günde en az 1 uzun video. Salt okunur."]
    return "\n".join(lines) + "\n"


def calistir(days: int = 14, queue: Path | None = None, offline: bool = False, out: Path | None = None,
             now: dt.datetime | None = None, client=None, suggest_n: int = 0, family: str = "bilinmeyen") -> int:
    import json
    from . import config
    from .ozgunluk import load_registry
    fam_of = {e["title"]: e.get("family", "bilinmeyen") for e in load_registry()}
    slots = []
    if queue and Path(queue).is_file():
        slots += from_queue(json.loads(Path(queue).read_text(encoding="utf-8")), fam_of)
    if not offline:
        from .yayin.google import ApiError, MissingCredentials
        from .yayin.rapor import channel_videos
        try:
            if client is None:
                from .yayin.cli import _client
                client = _client()
            _, vids = channel_videos(client)
            slots += from_channel(vids, fam_of)
        except (ApiError, MissingCredentials) as err:
            print("Kanal okunamadı, yalnız kuyrukla:", err)
    start = now or dt.datetime.now(dt.timezone.utc)
    res = check(slots, start, days)
    out = out or config.BUILD_DIR / "takvim.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    md = render_markdown(res)
    if suggest_n:
        found = suggest(slots, start, suggest_n, family)
        md += (f"\n## Önerilen yuvalar ({family} ailesinden {suggest_n} Short)\n\n"
               + "\n".join(f"- {t.astimezone(ISTANBUL):%Y-%m-%dT%H:%M} (TR)" for t in found)
               + ("" if len(found) == suggest_n else f"\n- {suggest_n - len(found)} Short için 3 hafta içinde uygun yuva yok")
               + "\n\nYükleme: her Short için `python -m hat yayinla <paket> --yalniz <öğe> --zaman <yuva>` "
                 "(Ekrem'in onayıyla).\n")
    out.write_text(md, encoding="utf-8")
    print(md)
    return 0
