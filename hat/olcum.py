"""V14–V18 ortak ölçüm yardımcıları: haftalık rapor JSON'unu okuma, olgunluk süzgeci, özet istatistik.

Ölçüm araçları yeni API isteği göndermez: haftalık "Izlenme raporu" iş akışının `raporlar` dalına yazdığı
`<tarih>.json` dosyasını okur (istenirse `--canli` ile aynı veri o an çekilir). Veri yetersizse araçlar bunu
açıkça yazar; hiçbir yerde sayı uydurulmaz ya da eksik veri tahminle doldurulmaz.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path

REPORT_NAME = re.compile(r"^\d{4}-\d{2}-\d{2}\.json$")
VERI_YETERSIZ = "VERİ YETERSİZ"


def load_report(path: Path) -> dict:
    """Bir rapor JSON'u ya da rapor klasörü (en yeni <tarih>.json)."""
    path = Path(path)
    if path.is_dir():
        files = sorted(p for p in path.glob("*.json") if REPORT_NAME.match(p.name))
        if not files:
            raise FileNotFoundError(f"{path} içinde <tarih>.json raporu yok (haftalık rapor henüz yazılmamış)")
        path = files[-1]
    data = json.loads(path.read_text(encoding="utf-8"))
    data.setdefault("_dosya", str(path))
    return data


def live_report(days: int = 28) -> dict:
    """Aynı raporu o an çeker (Analytics + Data API okuma; yazma yok)."""
    from .yayin.cli import _client
    from .yayin.rapor import collect
    return collect(_client(), days=days)


def report_end(data: dict) -> dt.date:
    return dt.date.fromisoformat(data["donem"][1])


def age_days(row: dict, end: dt.date) -> int | None:
    try:
        return (end - dt.date.fromisoformat(row.get("yayin", "")[:10])).days
    except ValueError:
        return None


def mature(rows: list[dict], end: dt.date, min_days: int) -> list[dict]:
    """Analytics'in oturması için en az `min_days` gün önce yayımlanmış ve herkese açık videolar."""
    out = []
    for r in rows:
        a = age_days(r, end)
        if a is not None and a >= min_days and r.get("gizlilik", "public") == "public":
            out.append(r)
    return out


@dataclass
class Stat:
    n: int
    mean: float | None
    sd: float | None
    se: float | None
    weighted: float | None   # izlenme ağırlıklı ortalama

    def fmt(self, unit: str = "%") -> str:
        if not self.n:
            return "veri yok"
        se = f" ± {self.se:.1f}" if self.se is not None else ""
        return f"{self.mean:.1f}{unit}{se} (n={self.n}, izlenme ağırlıklı {self.weighted:.1f}{unit})"


def stat(values: list[float], weights: list[float] | None = None) -> Stat:
    n = len(values)
    if not n:
        return Stat(0, None, None, None, None)
    m = sum(values) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in values) / (n - 1)) if n > 1 else None
    se = sd / math.sqrt(n) if sd is not None else None
    w = weights or [1.0] * n
    tw = sum(w)
    wm = sum(v * x for v, x in zip(values, w)) / tw if tw else m
    return Stat(n, m, sd, se, wm)


def spearman(x: list[float], y: list[float]) -> float | None:
    """Sıra korelasyonu (eşitliklerde ortalama sıra). n < 3 ise None."""
    n = len(x)
    if n < 3 or n != len(y):
        return None

    def ranks(v):
        order = sorted(range(n), key=lambda i: v[i])
        r = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2 + 1
            i = j + 1
        return r

    rx, ry = ranks(x), ranks(y)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else None


def write_pair(out_dir: Path, name: str, markdown: str, data: dict) -> list[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    md, js = out_dir / f"{name}.md", out_dir / f"{name}.json"
    md.write_text(markdown, encoding="utf-8")
    js.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    return [md, js]
