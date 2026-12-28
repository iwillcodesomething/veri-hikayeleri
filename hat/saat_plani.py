"""V20: YPP izlenme saati planı ve uzun videoların trafik kaynağı.

YouTube İş Ortağı Programı (reklam geliri) için yeni başvurularda 1 Şubat 2027'den itibaren son 12 ayda 8.000 saat
herkese açık uzun video izlenmesi gerekir (önceden 4.000; hat/ypp.py)
(Shorts akışındaki izlenme sayılmaz). Araç üç şeyi yan yana koyar:

1. **Şimdiki hız:** rapor dönemindeki uzun video izlenme dakikaları → haftalık saat. İki rapor varsa YPP toplamının
   farkı da gösterilir.
2. **Gereken hız:** kalan saat / 52 hafta (bugünden 12 ayda eşik).
3. **Kaldıraçlar:** haftalık saat ≈ haftalık uzun video × video başına izlenme × ortalama izleme süresi. Gereken çarpan
   üç kaldıraca dağıtılır; V15 hedefi (ortalama izlenme %25) tutarsa izleme süresinin getireceği pay ayrıca yazılır.

Trafik kaynağı (canlı modda): uzun videolara gelen izlenmenin Shorts'tan, aramadan, önerilerden ve dış
bağlantılardan payı. Shorts payı düşükse "Full story" bağlantıları çalışmıyor demektir.

Hiçbir değer uydurulmaz: dönemde izlenen uzun video yoksa çarpanlar "VERİ YETERSİZ" olur; gereken hız yine yazılır.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

from .olcum import VERI_YETERSIZ, write_pair
from .ypp import SAAT

ESIK_SAAT = float(SAAT)  # 1 Şubat 2027 kuralı (hat/ypp.py)
HAFTA = 52.0
HAFTALIK_UZUN = 2.0          # salı + cuma üretimi
HEDEF_TUTMA = 25.0           # V15
TRAFIK_AD = {"SHORTS": "Shorts akışı", "SHORTS_CONTENT_LINKS": "Short'taki İlgili video", "YT_SEARCH": "YouTube araması", "RELATED_VIDEO": "Önerilen videolar",
             "SUBSCRIBER": "Abone akışı", "BROWSE": "Ana sayfa / göz atma", "EXT_URL": "Dış bağlantı",
             "PLAYLIST": "Oynatma listesi", "YT_CHANNEL": "Kanal sayfası", "NO_LINK_OTHER": "Doğrudan / bilinmeyen",
             "END_SCREEN": "Bitiş ekranı", "NOTIFICATION": "Bildirim", "YT_OTHER_PAGE": "Diğer YouTube sayfaları",
             "ANNOTATION": "Kart", "HASHTAGS": "Hashtag sayfası", "SOUND_PAGE": "Ses sayfası",
             "CAMPAIGN_CARD": "Kampanya kartı", "VIDEO_REMIXES": "Remix", "LIVE_REDIRECT": "Canlı yönlendirme"}


def traffic(client, ids: list[str], start: dt.date, end: dt.date) -> dict[str, int]:
    """Uzun videolara gelen izlenmenin trafik kaynağı (Analytics; Data API kotası harcamaz)."""
    from .yayin.rapor import query
    if not ids:
        return {}
    rows = query(client, start, end, ("views",), dimensions="insightTrafficSourceType",
                 filters="video==" + ",".join(ids[:200]))
    return {r["insightTrafficSourceType"]: int(r.get("views", 0)) for r in rows}


def plan(data: dict, previous: dict | None = None, trafik: dict[str, int] | None = None,
         weekly_longs: float = HAFTALIK_UZUN) -> dict:
    d0, d1 = (dt.date.fromisoformat(x) for x in data["donem"])
    weeks = max(((d1 - d0).days + 1) / 7, 1e-9)
    longs = [v for v in data.get("videolar", []) if v.get("tur") == "long"]
    seen = [v for v in longs if float(v.get("views", 0)) > 0]
    minutes = sum(float(v.get("estimatedMinutesWatched", 0)) for v in longs)
    rate = minutes / 60 / weeks
    ypp = data.get("ypp") or {}
    have = float(ypp.get("uzun_saat", 0.0))
    need = max(ESIK_SAAT - have, 0.0) / HAFTA
    out = {"donem": data["donem"], "mevcut_saat": have, "haftalik_saat": round(rate, 2),
           "gereken_haftalik_saat": round(need, 1), "uzun_video": len(longs), "izlenen_uzun_video": len(seen)}
    if previous and previous.get("ypp"):
        p0 = dt.date.fromisoformat(previous["donem"][1])
        w = max((d1 - p0).days / 7, 1e-9)
        out["ypp_farki_haftalik"] = round((have - float(previous["ypp"]["uzun_saat"])) / w, 2)
    if not seen:
        out.update(karar=VERI_YETERSIZ, gerekce=f"Dönemde izlenen uzun video yok. Eşik için haftada ~{need:.0f} saat "
                                                 "gerekiyor.")
    else:
        views = sum(float(v["views"]) for v in seen)
        avd_min = minutes / views if views else 0.0
        avg_len = sum(float(v.get("sure_sn", 0)) for v in seen) / len(seen) / 60
        per_video_views = views / len(seen)
        mult = need / rate if rate > 0 else None
        tutma_now = 100 * avd_min / avg_len if avg_len else None
        f_tutma = (HEDEF_TUTMA / tutma_now) if tutma_now and tutma_now < HEDEF_TUTMA else 1.0
        out.update(izlenme_per_video=round(per_video_views, 1), ort_izleme_dk=round(avd_min, 2),
                   ort_uzunluk_dk=round(avg_len, 1), tutma_yuzde=None if tutma_now is None else round(tutma_now, 1),
                   carpan=None if mult is None else round(mult, 1), tutma_carpani=round(f_tutma, 2))
        if mult is None:
            out.update(karar="HIZ YOK", gerekce="Dönemde uzun video izlenme dakikası sıfır.")
        elif mult <= 1:
            out.update(karar="YOLDA", gerekce=f"Haftada {rate:.1f} saat; eşik için {need:.1f} yeterli.")
        else:
            rest = mult / f_tutma
            need_views = per_video_views * rest
            out.update(karar="HIZLANMALI", gerekce=(
                f"Haftada {rate:.1f} saat, gereken {need:.1f} (×{mult:.1f}). Tutma %{HEDEF_TUTMA:.0f}'e çıkarsa "
                f"×{f_tutma:.2f} gelir; kalan ×{rest:.1f} için ya video başına ~{need_views:.0f} izlenme (şimdi "
                f"{per_video_views:.0f}) ya da haftada ~{weekly_longs * rest:.0f} uzun video gerekir."))
    if trafik:
        tot = sum(trafik.values()) or 1
        out["trafik"] = {TRAFIK_AD.get(k, k): round(100 * v / tot, 1) for k, v in
                         sorted(trafik.items(), key=lambda kv: -kv[1])}
        out["shorts_payi"] = round(100 * trafik.get("SHORTS", 0) / tot, 1)
    return out


def _v(x, f="{}"):
    return "veri yok" if x is None else f.format(x)


def render_markdown(res: dict) -> str:
    lines = ["# YPP izlenme saati planı (V20)", "", f"Dönem: {' – '.join(res['donem'])}.", "",
             f"**Durum: {res['karar']}** — {res['gerekce']}", "",
             f"- Uzun video izlenme saati (12 ay): {res['mevcut_saat']:.1f} / {ESIK_SAAT:.0f}",
             f"- Şimdiki hız: {res['haftalik_saat']:.2f} saat/hafta (dönemdeki uzun video dakikalarından)"
             + (f"; iki rapor farkıyla {res['ypp_farki_haftalik']:.2f}" if "ypp_farki_haftalik" in res else ""),
             f"- 12 ayda eşik için gereken: {res['gereken_haftalik_saat']:.1f} saat/hafta",
             f"- İzlenen uzun video: {res['izlenen_uzun_video']} / {res['uzun_video']}; video başına izlenme "
             f"{_v(res.get('izlenme_per_video'))}; ortalama izleme {_v(res.get('ort_izleme_dk'), '{} dk')} "
             f"(ortalama uzunluk {_v(res.get('ort_uzunluk_dk'), '{} dk')}, tutma {_v(res.get('tutma_yuzde'), '%{}')})"]
    if res.get("trafik"):
        lines += ["", "## Uzun videolara trafik nereden geliyor", "", "| Kaynak | Pay |", "|---|---|"]
        lines += [f"| {k} | %{v} |" for k, v in res["trafik"].items()]
        if res.get("shorts_payi", 0) < 10:
            lines += ["", f"Shorts payı %{res['shorts_payi']}: Short açıklamalarındaki \"Full story\" bağlantısı ve "
                      "\"İlgili video\" alanı (Studio) uzun videoya yeterince izleyici taşımıyor."]
    else:
        lines += ["", "Trafik kaynağı: veri yok (yalnız `--canli` ile okunur)."]
    lines += ["", "Hesap: haftalık saat ≈ haftalık uzun video × video başına izlenme × ortalama izleme süresi. "
              "Çarpanlar doğrusal tahmindir; Shorts izlenmesi eşiğe sayılmaz."]
    return "\n".join(lines) + "\n"


def write(res: dict, out_dir: Path) -> list[Path]:
    return write_pair(out_dir, "saat-plani", render_markdown(res), res)
