"""V18: 4 haftalık karar raporu (≈ 19 Ocak 2027).

Tek sayfa: kanalın durumu, YPP ilerlemesi, büyüme, V14–V17 kararları ve her konu için yazılı kurala bağlı tek bir
karar. Girdi, haftalık rapor klasörüdür (`raporlar` dalı): en yeni `<tarih>.json`, varsa bir önceki rapor (eğilim
için), `tutma.json` (V1 eğrisi) ve `dil-verisi.json` (V16). Bir bölümün verisi yoksa o bölüm "veri yok" yazar ve
karar "VERİ YETERSİZ" olur; hiçbir değer tahminle doldurulmaz. Doğrusal YPP tahmini "tahmin" diye işaretlenir.

Kurallar (docs/OLCUM-V14-V18.md §V18):
- **Kanal:** 4 haftada net abone ≥ 100 → HIZLANDIR; 20–99 → SÜRDÜR; < 20 → DEĞİŞTİR (format/konu ailesi; V14 ve
  V17 kararları neyin değişeceğini söyler). Başlangıç abonesi: `BASLANGIC_ABONE` (20.12.2026'da 1).
- **YPP:** son iki raporun uzun video saat farkından haftalık hız; kalan saat / hız > 52 hafta → UZUN VİDEOYA
  AĞIRLIK VER; ≤ 52 → SÜRDÜR; tek rapor varsa VERİ YETERSİZ.
- **Short formatı / uzun video / diller / konu seçimi:** V14, V15, V16, V17 kararları aynen.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from . import dil_getirisi, short_deney, uzun_tutma, vay_kalibre
from .olcum import REPORT_NAME, VERI_YETERSIZ, write_pair
from .ypp import ABONE as YPP_ABONE, ABONE_YAZI, SAAT as YPP_SAAT, SAAT_YAZI

BASLANGIC_ABONE = 1          # 20.12.2026, kanal yayına girdiğinde
BASLANGIC = "2026-12-20"
HIZLANDIR_ABONE, SURDUR_ABONE = 100, 20
YPP_HAFTA = 52


def reports(folder: Path) -> list[dict]:
    files = sorted(p for p in Path(folder).glob("*.json") if REPORT_NAME.match(p.name))
    return [json.loads(p.read_text(encoding="utf-8")) for p in files]


def _sum_days(gunluk: list[dict], start: dt.date, end: dt.date, key: str) -> float | None:
    rows = [r for r in gunluk if start <= dt.date.fromisoformat(r["day"]) <= end]
    return sum(float(r.get(key, 0)) for r in rows) if rows else None


def growth(cur: dict) -> dict:
    g = cur.get("gunluk") or []
    end = dt.date.fromisoformat(cur["donem"][1])
    last7 = _sum_days(g, end - dt.timedelta(days=6), end, "views")
    prev7 = _sum_days(g, end - dt.timedelta(days=13), end - dt.timedelta(days=7), "views")
    gained = _sum_days(g, end - dt.timedelta(days=27), end, "subscribersGained")
    lost = _sum_days(g, end - dt.timedelta(days=27), end, "subscribersLost")
    return {"son7_izlenme": last7, "onceki7_izlenme": prev7,
            "degisim_yuzde": None if not prev7 or last7 is None else round(100 * (last7 - prev7) / prev7, 1),
            "abone_net_28g": None if gained is None else gained - (lost or 0)}


def ypp_pace(reps: list[dict]) -> dict:
    cur = reps[-1]["ypp"] if reps and reps[-1].get("ypp") else None
    if not cur:
        return {"durum": None}
    # Eski raporlar 4.000 saatlik eşiği yazmıştı; hedef her zaman güncel eşik (1 Şubat 2027 kuralı, hat/ypp.py).
    cur = dict(cur, saat_esik=YPP_SAAT, abone_esik=YPP_ABONE,
               saat_yuzde=round(100 * float(cur.get("uzun_saat", 0)) / YPP_SAAT, 1))
    out = {"durum": cur, "haftalik_saat": None, "kalan_hafta": None}
    if len(reps) >= 2 and reps[-2].get("ypp"):
        d0 = dt.date.fromisoformat(reps[-2]["donem"][1])
        d1 = dt.date.fromisoformat(reps[-1]["donem"][1])
        weeks = max((d1 - d0).days / 7, 1e-9)
        rate = (cur["uzun_saat"] - reps[-2]["ypp"]["uzun_saat"]) / weeks
        out["haftalik_saat"] = round(rate, 1)
        if rate > 0:
            out["kalan_hafta"] = round((cur["saat_esik"] - cur["uzun_saat"]) / rate, 1)
    return out


def decide_channel(cur: dict, gr: dict) -> tuple[str, str]:
    subs = cur.get("kanal", {}).get("abone")
    if subs is None:
        return VERI_YETERSIZ, "Raporda abone sayısı yok."
    net = subs - BASLANGIC_ABONE
    if net >= HIZLANDIR_ABONE:
        return "HIZLANDIR", f"{BASLANGIC}'dan bu yana +{net} abone (eşik {HIZLANDIR_ABONE}). Üretim sıklığını artırın."
    if net >= SURDUR_ABONE:
        return "SÜRDÜR", f"{BASLANGIC}'dan bu yana +{net} abone ({SURDUR_ABONE}–{HIZLANDIR_ABONE - 1} aralığı)."
    return "DEĞİŞTİR", (f"{BASLANGIC}'dan bu yana +{net} abone (eşik {SURDUR_ABONE}). Format ya da konu ailesi "
                        "değişmeli; Short ve konu kararları neyin değişeceğini gösterir.")


def decide_ypp(p: dict) -> tuple[str, str]:
    if not p.get("durum"):
        return VERI_YETERSIZ, "Raporda YPP ilerlemesi yok."
    if p.get("haftalik_saat") is None:
        return VERI_YETERSIZ, "Haftalık hız için en az iki rapor gerekli."
    if not p.get("kalan_hafta"):
        return "UZUN VİDEOYA AĞIRLIK VER", "Uzun video izlenme saati son iki rapor arasında artmadı."
    if p["kalan_hafta"] > YPP_HAFTA:
        return "UZUN VİDEOYA AĞIRLIK VER", (f"Bu hızla {SAAT_YAZI} saate ~{p['kalan_hafta']:.0f} hafta (tahmin, doğrusal); "
                                            "12 ay sınırının dışında.")
    return "SÜRDÜR", f"Bu hızla {SAAT_YAZI} saate ~{p['kalan_hafta']:.0f} hafta (tahmin, doğrusal)."


def build(folder: Path, scores: list[dict] | None = None, now: dt.date | None = None) -> dict:
    folder = Path(folder)
    reps = reports(folder) if folder.is_dir() else []
    if not reps:
        return {"rapor_yok": True, "klasor": str(folder)}
    cur = reps[-1]
    gr = growth(cur)
    pace = ypp_pace(reps)
    sd = short_deney.analyze(cur)
    ut = uzun_tutma.measure(cur, uzun_tutma.load_curves(folder))
    vk = vay_kalibre.analyze(cur, vay_kalibre.load_scores() if scores is None else scores)
    dpath = folder / "dil-verisi.json"
    dg = dil_getirisi.analyze(json.loads(dpath.read_text(encoding="utf-8"))) if dpath.is_file() else None
    kararlar = [("Kanal", *decide_channel(cur, gr)), ("YPP (para kazanma)", *decide_ypp(pace)),
                ("Short formatı (V14)", sd["karar"], sd["gerekce"]), ("Uzun video (V15)", ut["karar"], ut["gerekce"]),
                ("Konu seçimi / vay be (V17)", vk["gruplar"]["short"]["karar"], vk["gruplar"]["short"]["gerekce"])]
    if dg:
        keep = [k for k, d in dg["diller"].items() if d["karar"].startswith("TUT")]
        drop = [k for k, d in dg["diller"].items() if d["karar"] == "DUBLAJI BIRAK"]
        verdict = VERI_YETERSIZ if dg["not"] else ("DİLLERİ DARALT" if drop else "SÜRDÜR")
        kararlar.append(("Diller (V16)", verdict, dg["not"] or
                         f"Tut: {', '.join(keep) or '-'}; dublajı bırak: {', '.join(drop) or '-'}."))
    else:
        kararlar.append(("Diller (V16)", VERI_YETERSIZ, "dil-verisi.json yok (haftalık rapor iş akışı yazar)."))
    return {"tarih": (now or dt.date.today()).isoformat(), "donem": cur["donem"], "rapor_sayisi": len(reps),
            "kanal": cur.get("kanal", {}), "buyume": gr, "ypp": pace, "kararlar": kararlar,
            "ayrinti": {"short": sd, "uzun": ut, "vay": vk, "dil": dg}}


def _v(x, fmt="{}"):
    return "veri yok" if x is None else fmt.format(x)


def render_markdown(res: dict) -> str:
    if res.get("rapor_yok"):
        return (f"# 4 haftalık karar raporu (V18)\n\n**{VERI_YETERSIZ}:** {res['klasor']} içinde haftalık rapor yok. "
                "Önce \"Izlenme raporu\" iş akışını çalıştırın.\n")
    k, gr, p = res["kanal"], res["buyume"], res["ypp"]
    ypp = p.get("durum") or {}
    lines = [f"# 4 haftalık karar raporu (V18) — {res['tarih']}", "",
             f"Dönem: {' – '.join(res['donem'])}. Kaynak: {res['rapor_sayisi']} haftalık rapor. Bütün sayılar "
             "YouTube Analytics'ten; \"tahmin\" yazanlar doğrusal hesap.", "",
             "## Kararlar", "", "| Konu | Karar | Gerekçe |", "|---|---|---|"]
    lines += [f"| {a} | **{b}** | {c} |" for a, b, c in res["kararlar"]]
    lines += ["", "## Kanal", "",
              f"- Abone: {_v(k.get('abone'))} (başlangıç {BASLANGIC_ABONE}, {BASLANGIC}); son 28 günde net "
              f"{_v(gr['abone_net_28g'], '{:+.0f}')}",
              f"- Toplam izlenme: {_v(k.get('toplam_izlenme'))}; video sayısı: {_v(k.get('video_sayisi'))}",
              f"- Son 7 gün izlenme: {_v(gr['son7_izlenme'], '{:.0f}')} (önceki 7 gün "
              f"{_v(gr['onceki7_izlenme'], '{:.0f}')}, değişim {_v(gr['degisim_yuzde'], '{:+.1f}%')})", "",
              "## YPP (para kazanma eşiği)", "",
              f"- Uzun video izlenme saati: {_v(ypp.get('uzun_saat'))} / {SAAT_YAZI} ({_v(ypp.get('saat_yuzde'), '%{}')}; "
              "1 Şubat 2027'den itibaren yeni başvuru eşiği)",
              f"- Abone: {_v(ypp.get('abone'))} / {ABONE_YAZI} ({_v(ypp.get('abone_yuzde'), '%{}')})",
              f"- Haftalık hız: {_v(p.get('haftalik_saat'), '{} saat')}; eşiğe kalan: "
              f"{_v(p.get('kalan_hafta'), '~{} hafta (tahmin)')}", "",
              "Ayrıntılar: short-deney.md, uzun-tutma.md, dil-getirisi.md, vay-kalibre.md (aynı klasör). "
              "Karar kuralları: docs/OLCUM-V14-V18.md."]
    return "\n".join(lines) + "\n"


def write(res: dict, out_dir: Path) -> list[Path]:
    return write_pair(out_dir, "karar-raporu", render_markdown(res), res)
