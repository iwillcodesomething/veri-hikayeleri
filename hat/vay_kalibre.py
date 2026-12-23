"""V17: "vay be" puanı kalibrasyonu — üretimde verilen puan gerçek izlenmeyi tahmin ediyor mu?

Puan kaydı `data/vay-puanlari.yaml` (üretim, izlenme verisi gelmeden önce yazar). Puan = beş ölçütten karşılanan
sayısı: `rakam` (tek rakam, ilk 2 sn'ye sığar), `ters` (çoğu izleyici yönünü yanlış tahmin eder), `buyukluk` (en az
2 kat fark ya da ilk/rekor), `yakinlik` (izleyicinin bildiği bir ülke, kişi ya da günlük şeyle karşılaştırma),
`kaynak` (tek resmi kaynak, çekince gerektirmiyor).

Ölçüt: günlük izlenme (izlenme / min(yaş, 28) gün) ve ortalama izlenme yüzdesi; Short ve uzun video ayrı.
Karar (Short'lar, en az 8 puanlı olgun video):
- < 8 → VERİ YETERSİZ.
- Spearman(puan, günlük izlenme) ≥ 0,3 → PUAN İŞE YARIYOR; eşik önerisi: puanı ≥ s olanların günlük izlenme
  ortancası, altındakilerin en az 1,5 katı olan en küçük s (yoksa mevcut eşik 4 kalır).
- ≤ 0,1 → PUAN TAHMİN ETMİYOR; ölçüt bazında fark tablosu hangi ölçütün işe yaradığını gösterir.
- arası → ZAYIF İLİŞKİ, veri toplamaya devam.
"""
from __future__ import annotations

import statistics
from pathlib import Path

import yaml

from . import config
from .olcum import VERI_YETERSIZ, age_days, report_end, spearman, write_pair

KAYIT = config.DATA_DIR / "vay-puanlari.yaml"
OLCUTLER = ("rakam", "ters", "buyukluk", "yakinlik", "kaynak")
EN_AZ = 8
OLGUNLUK_GUN = 3
MEVCUT_ESIK = 4


def load_scores(path: Path = KAYIT) -> list[dict]:
    rows = (yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}).get("puanlar") or []
    out = []
    for r in rows:
        crit = [c for c in (r.get("olcutler") or []) if c in OLCUTLER]
        bad = [c for c in (r.get("olcutler") or []) if c not in OLCUTLER]
        if bad:
            raise ValueError(f"{r.get('baslik')}: bilinmeyen ölçüt {bad} (geçerli: {', '.join(OLCUTLER)})")
        out.append({**r, "olcutler": crit, "puan": len(crit)})
    return out


def join(data: dict, scores: list[dict]) -> tuple[list[dict], list[str]]:
    end = report_end(data)
    by_title = {r["baslik"]: r for r in data.get("videolar", [])}
    rows, notes = [], []
    missing = [s["baslik"] for s in scores if s["baslik"] not in by_title]
    if missing:
        notes.append(f"{len(missing)} puanlı başlık raporda yok (henüz yayında değil ya da başlık değişti).")
    for s in scores:
        v = by_title.get(s["baslik"])
        if not v:
            continue
        age = age_days(v, end)
        if age is None or age < OLGUNLUK_GUN or v.get("gizlilik", "public") != "public":
            continue
        rows.append({"baslik": s["baslik"], "tur": v["tur"], "puan": s["puan"], "olcutler": s["olcutler"],
                     "gunluk_izlenme": float(v.get("views", 0)) / max(1, min(age, 28)),
                     "ort_izlenme_yuzde": float(v.get("averageViewPercentage", 0))})
    return rows, notes


def threshold(rows: list[dict]) -> int | None:
    for s in range(1, 6):
        hi = [r["gunluk_izlenme"] for r in rows if r["puan"] >= s]
        lo = [r["gunluk_izlenme"] for r in rows if r["puan"] < s]
        if len(hi) >= 3 and len(lo) >= 3 and statistics.median(hi) >= 1.5 * statistics.median(lo):
            return s
    return None


def by_criterion(rows: list[dict]) -> dict[str, dict]:
    out = {}
    for c in OLCUTLER:
        yes = [r["gunluk_izlenme"] for r in rows if c in r["olcutler"]]
        no = [r["gunluk_izlenme"] for r in rows if c not in r["olcutler"]]
        out[c] = {"var": len(yes), "yok": len(no),
                  "ortanca_var": statistics.median(yes) if yes else None,
                  "ortanca_yok": statistics.median(no) if no else None}
    return out


def analyze(data: dict, scores: list[dict]) -> dict:
    rows, notes = join(data, scores)
    res = {"donem": data.get("donem"), "puanli": len(scores), "notlar": notes, "gruplar": {}}
    for kind in ("short", "long"):
        rs = [r for r in rows if r["tur"] == kind]
        g = {"n": len(rs), "videolar": rs}
        if len(rs) < EN_AZ:
            g.update(karar=VERI_YETERSIZ, gerekce=f"{len(rs)} puanlı olgun {'Short' if kind == 'short' else 'uzun video'}"
                     f" var; kalibrasyon için en az {EN_AZ} gerekli.")
        else:
            rho_v = spearman([r["puan"] for r in rs], [r["gunluk_izlenme"] for r in rs])
            rho_p = spearman([r["puan"] for r in rs], [r["ort_izlenme_yuzde"] for r in rs])
            g.update(rho_izlenme=rho_v, rho_tutma=rho_p, olcutler=by_criterion(rs))
            if rho_v is not None and rho_v >= 0.3:
                s = threshold(rs)
                g.update(karar="PUAN İŞE YARIYOR", esik=s or MEVCUT_ESIK,
                         gerekce=f"Puan ile günlük izlenme arasında sıra korelasyonu {rho_v:.2f}. Önerilen eşik: "
                                 f"{s or MEVCUT_ESIK}" + ("" if s else " (veri belirgin bir eşik göstermedi, mevcut kalır)") + ".")
            elif rho_v is None or rho_v <= 0.1:
                g.update(karar="PUAN TAHMİN ETMİYOR",
                         gerekce=f"Sıra korelasyonu {rho_v if rho_v is None else round(rho_v, 2)}. Ölçüt tablosunda "
                                 "ortancayı yükseltmeyen ölçütler rubrikten çıkarılmalı.")
            else:
                g.update(karar="ZAYIF İLİŞKİ", gerekce=f"Sıra korelasyonu {rho_v:.2f}; veri toplamaya devam.")
        res["gruplar"][kind] = g
    return res


def render_markdown(res: dict) -> str:
    lines = ["# \"Vay be\" puanı kalibrasyonu (V17)", "",
             f"Dönem: {' – '.join(res['donem'] or ['?', '?'])}. Kayıtlı puan: {res['puanli']}.", ""]
    lines += [f"- {n}" for n in res["notlar"]]
    for kind, g in res["gruplar"].items():
        lines += ["", f"## {'Short' if kind == 'short' else 'Uzun video'}", "", f"**Karar: {g['karar']}** — {g['gerekce']}"]
        if g.get("olcutler"):
            lines += ["", "| Ölçüt | Var (n) | Günlük izlenme ortancası (var / yok) |", "|---|---|---|"]
            for c, d in g["olcutler"].items():
                f = lambda x: "-" if x is None else f"{x:.0f}"  # noqa: E731
                lines.append(f"| {c} | {d['var']} | {f(d['ortanca_var'])} / {f(d['ortanca_yok'])} |")
    lines += ["", "Puanlar üretimde, izlenme verisinden önce verilir (data/vay-puanlari.yaml); geriye dönük puan "
              "yazılmaz. Karar kuralı: docs/OLCUM-V14-V18.md §V17."]
    return "\n".join(lines) + "\n"


def write(res: dict, out_dir: Path) -> list[Path]:
    return write_pair(out_dir, "vay-kalibre", render_markdown(res), res)
