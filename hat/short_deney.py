"""V14: Short tutma deneyi — eski ve yeni format karşılaştırması ve yazılı karar kuralı.

Ölçüt: Analytics'in `averageViewPercentage` değeri (Short'larda döngüyle %100'ü geçebilir). Kaynak: haftalık rapor
JSON'u. Yeni format, `yeni_baslangic` tarihinden itibaren yayımlanan Short'lardır (22 Aralık üretimi: ilk 2 sn'de
tek rakam, "vay be" filtresi, art arda en çok 3 aynı konu).

Karar kuralı (sırayla ilk tutan):
1. Yeni grupta `en_az_short` olgun Short yoksa → VERİ YETERSİZ (kaç tane eksik olduğu yazılır).
2. Yeni grubun ortalaması ≥ hedef → SÜRDÜR.
3. Eski grupta en az `en_az_short` Short var ve fark 2 standart hatadan büyük:
   yeni daha iyi → SÜRDÜR VE İYİLEŞTİR; yeni daha kötü → GERİ DÖN.
4. Yeni grupta `karar_icin_en_cok` Short var, hedefin altında ve fark belirsiz → DEĞİŞTİR (yeni bir kanca/süre denemesi).
5. Aksi hâlde → BEKLE (5 Short daha).
"""
from __future__ import annotations

import math
from pathlib import Path

import yaml

from . import config
from .olcum import VERI_YETERSIZ, Stat, mature, report_end, stat, write_pair
from .yayin.rapor import kalma

CONFIG = config.DATA_DIR / "deney" / "short-tutma.yaml"
IZLEME_TAVANI = 100.0   # açık kalan tek ekran döngüyle ortalamayı şişirir (Earth peak %887, 26 izleyici); üstü sayılmaz


def load_config(path: Path = CONFIG) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def group_of(row: dict, cfg: dict) -> str:
    manual = (cfg.get("gruplar") or {}).get(row["id"])
    if manual:
        return manual
    return "yeni" if row.get("yayin", "")[:10] >= str(cfg["yeni_baslangic"]) else "eski"


def split(data: dict, cfg: dict) -> tuple[dict[str, list[dict]], list[str]]:
    end = report_end(data)
    shorts = [r for r in data.get("videolar", []) if r.get("tur") == "short"]
    ripe = mature(shorts, end, int(cfg["olgunluk_gun"]))
    notes = []
    young = len(shorts) - len(ripe)
    if young:
        notes.append(f"{young} Short henüz {cfg['olgunluk_gun']} günlük değil ya da yayında değil; sayılmadı.")
    groups: dict[str, list[dict]] = {"eski": [], "yeni": []}
    low = 0
    for r in ripe:
        g = group_of(r, cfg)
        if g not in groups:
            continue
        if float(r.get("views", 0)) < cfg["en_az_izlenme"]:
            low += 1
            continue
        groups[g].append(r)
    if low:
        notes.append(f"{low} Short {cfg['en_az_izlenme']} izlenmenin altında; yüzdesi gürültülü olduğu için sayılmadı.")
    return groups, notes


def _stat(rows: list[dict]) -> Stat:
    return stat([min(float(r["averageViewPercentage"]), IZLEME_TAVANI) for r in rows],
                [float(r["views"]) for r in rows])


def decide(old: Stat, new: Stat, cfg: dict) -> tuple[str, str]:
    target, need = float(cfg["hedef_yuzde"]), int(cfg["en_az_short"])
    if new.n < need:
        return VERI_YETERSIZ, f"Yeni formatta {new.n} olgun Short var, karar için en az {need} gerekli."
    if new.mean >= target:
        return "SÜRDÜR", f"Yeni format ortalaması %{new.mean:.1f}, hedef %{target:.0f} tutuyor."
    if old.n >= need and old.se is not None and new.se is not None:
        diff = new.mean - old.mean
        se = math.sqrt(old.se ** 2 + new.se ** 2)
        if se and abs(diff) > 2 * se:
            if diff > 0:
                return "SÜRDÜR VE İYİLEŞTİR", (f"Yeni format eskiden {diff:.1f} puan iyi (2 standart hata: {2 * se:.1f}), "
                                               f"ama hedefin {target - new.mean:.1f} puan altında. İlk 3 sn düşüşüne bakın "
                                               "(tutma-kurallari.md).")
            return "GERİ DÖN", (f"Yeni format eskiden {-diff:.1f} puan kötü (2 standart hata: {2 * se:.1f}). "
                                "Eski kanca kalıbına dönün ya da yeni formatı değiştirin.")
    if new.n >= int(cfg["karar_icin_en_cok"]):
        return "DEĞİŞTİR", (f"{new.n} Short sonra yeni format hedefin altında (%{new.mean:.1f}) ve eskiden belirgin "
                            "farklı değil. Yeni bir deneme: daha kısa Short (≤ 25 sn) ya da soru kancası.")
    return "BEKLE", (f"Yeni format %{new.mean:.1f}, fark henüz belirsiz. {max(need, new.n + 5)} Short'a kadar "
                     "veri toplayın.")


def analyze(data: dict, cfg: dict | None = None) -> dict:
    cfg = cfg or load_config()
    groups, notes = split(data, cfg)
    old, new = _stat(groups["eski"]), _stat(groups["yeni"])
    verdict, why = decide(old, new, cfg)
    return {"donem": data.get("donem"), "hedef_yuzde": cfg["hedef_yuzde"], "yeni_baslangic": str(cfg["yeni_baslangic"]),
            "eski": old.__dict__, "yeni": new.__dict__, "karar": verdict, "gerekce": why, "notlar": notes,
            "videolar": {g: [{"id": r["id"], "baslik": r["baslik"], "yayin": r["yayin"], "izlenme": r["views"],
                              "ort_izlenme_yuzde": r["averageViewPercentage"],
                              "kalma": kalma(r)} for r in rows]
                         for g, rows in groups.items()}}


def render_markdown(res: dict) -> str:
    old, new = Stat(**res["eski"]), Stat(**res["yeni"])
    lines = ["# Short tutma deneyi (V14)", "", f"Dönem: {' – '.join(res['donem'] or ['?', '?'])}. "
             f"Yeni format: {res['yeni_baslangic']} ve sonrası. Hedef: ortalama izlenme ≥ %{res['hedef_yuzde']}.", "",
             f"**Karar: {res['karar']}** — {res['gerekce']}", "",
             "| Grup | Ortalama izlenme yüzdesi |", "|---|---|",
             f"| Eski | {old.fmt()} |", f"| Yeni | {new.fmt()} |", ""]
    lines += [f"- {n}" for n in res["notlar"]]
    for g in ("eski", "yeni"):
        rows = res["videolar"][g]
        if rows:
            lines += ["", f"## {g.capitalize()} format", ""]
            lines += [f"- {r['yayin']} \"{r['baslik']}\": %{float(r['ort_izlenme_yuzde']):.1f}, {r['izlenme']} izlenme"
                      for r in sorted(rows, key=lambda r: r["yayin"])]
    lines += ["", "Karar kuralı: docs/OLCUM-V14-V18.md §V14. Sayılar Analytics'in kendisidir; tahmin eklenmez."]
    return "\n".join(lines) + "\n"


def write(res: dict, out_dir: Path) -> list[Path]:
    return write_pair(out_dir, "short-deney", render_markdown(res), res)
