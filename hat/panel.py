"""V10: kanal paneli. Tek dosyalık statik HTML (dış kaynak yok: yazı tipi, CDN, betik yok).

Girdi: haftalık rapor klasörü (`<tarih>.json` = rapor.py, isteğe bağlı `tutma.json` = V1, `radar.json` = V3) ve depo
(projects/, özgünlük kaydı). Çıktı: abone ve izlenme, Partner Programı eşiğine ilerleme (saat + abone), günlük izlenme
eğrisi, zamanlanmış / yayındaki videolar ve tutmaları, bir sonraki senaryo için kurallar, radarın ilk 3 konusu ve üretim
durumu. Haftalık rapor iş akışı `raporlar` dalına `panel.html` yazar.
"""
from __future__ import annotations

import datetime as dt
import html
import json
from pathlib import Path

from . import config

TR = dt.timezone(dt.timedelta(hours=3))
from .ypp import ABONE as YPP_SUBS, SAAT as YPP_HOURS  # 1 Şubat 2027 kuralı (hat/ypp.py)

CSS = """
:root{--bg:#f6f7f9;--card:#fff;--text:#18202b;--muted:#5d6b7e;--line:#dfe4ea;--accent:#c98a00;--good:#1d7a46;
--warn:#a35b00;--bar:#e9edf2}
@media (prefers-color-scheme:dark){:root{--bg:#0f1724;--card:#16213a;--text:#eef2f8;--muted:#9aa7bd;--line:#2a3654;
--accent:#ffb627;--good:#80ed99;--warn:#ffb627;--bar:#22304d}}
*{box-sizing:border-box}body{margin:0;font:15px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
background:var(--bg);color:var(--text)}main{max-width:980px;margin:0 auto;padding:20px 16px 40px}
h1{font-size:22px;margin:0 0 2px}h2{font-size:16px;margin:28px 0 10px}.muted{color:var(--muted)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin-top:16px}
.tile{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px}
.tile .v{font-size:26px;font-weight:650;font-variant-numeric:tabular-nums}.tile .l{color:var(--muted);font-size:13px}
.bar{height:8px;border-radius:4px;background:var(--bar);margin-top:8px;overflow:hidden}
.bar>i{display:block;height:100%;background:var(--accent)}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:10px;
overflow:hidden}th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:12px;color:var(--muted);font-weight:600}td.n{text-align:right;font-variant-numeric:tabular-nums}
.pill{font-size:12px;border:1px solid var(--line);border-radius:99px;padding:1px 8px;white-space:nowrap}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 16px}
ol,ul{margin:6px 0;padding-left:20px}svg{display:block;width:100%;height:auto}
.wrap{overflow-x:auto}
"""


def latest_report(folder: Path) -> dict | None:
    files = sorted(p for p in Path(folder).glob("????-??-??.json"))
    return json.loads(files[-1].read_text(encoding="utf-8")) if files else None


def _opt_json(path: Path) -> dict | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def sparkline(values: list[float], labels: list[str], w: int = 900, h: int = 120) -> str:
    if not values:
        return "<p class='muted'>Günlük veri yok.</p>"
    top = max(values) or 1
    n = len(values)
    pts = [(10 + (w - 20) * i / max(1, n - 1), h - 22 - (h - 40) * v / top) for i, v in enumerate(values)]
    path = " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(pts))
    area = path + f" L{pts[-1][0]:.1f},{h - 22} L{pts[0][0]:.1f},{h - 22} Z"
    peak = max(range(n), key=lambda i: values[i])
    px, py = pts[peak]
    return (f"<svg viewBox='0 0 {w} {h}' role='img' aria-label='Günlük izlenme, en yüksek {int(values[peak])}'>"
            f"<path d='{area}' fill='var(--accent)' opacity='.15'/>"
            f"<path d='{path}' fill='none' stroke='var(--accent)' stroke-width='2.5' stroke-linejoin='round'/>"
            f"<circle cx='{px:.1f}' cy='{py:.1f}' r='4' fill='var(--accent)'/>"
            f"<text x='{min(px, w - 60):.1f}' y='{max(14, py - 8):.1f}' font-size='13' fill='var(--text)'>"
            f"{int(values[peak])}</text>"
            f"<text x='10' y='{h - 4}' font-size='12' fill='var(--muted)'>{html.escape(labels[0])}</text>"
            f"<text x='{w - 10}' y='{h - 4}' font-size='12' fill='var(--muted)' text-anchor='end'>"
            f"{html.escape(labels[-1])}</text></svg>")


def _pct(x) -> str:
    return "–" if x in (None, "") else f"%{float(x):.0f}"


def _tile(label: str, value: str, sub: str = "", frac: float | None = None) -> str:
    bar = "" if frac is None else f"<div class='bar'><i style='width:{max(0.5, min(100, 100 * frac)):.1f}%'></i></div>"
    return f"<div class='tile'><div class='l'>{label}</div><div class='v'>{value}</div>{bar}" \
           f"<div class='l'>{sub}</div></div>"


def status_of(v: dict, now: dt.datetime) -> str:
    if v.get("gizlilik") == "private" and v.get("yayin_zamani"):
        t = dt.datetime.fromisoformat(v["yayin_zamani"].replace("Z", "+00:00"))
        return f"zamanlanmış · {t.astimezone(TR):%d.%m %H:%M}" if t > now else "yayında"
    return {"public": "yayında", "unlisted": "liste dışı", "private": "özel"}.get(v.get("gizlilik"), "?")


def production(registry_path: Path | None = None) -> dict:
    from .ozgunluk import load_registry
    projects = sorted(p.parent.name for p in config.PROJECTS_DIR.glob("*/script.yaml"))
    done = {e["project"] for e in load_registry(registry_path)}
    return {"senaryo": len(projects), "kayitta": len([p for p in projects if p in done]),
            "bekleyen": [p for p in projects if p not in done]}


def render(report: dict | None, tutma: dict | None = None, radar: dict | None = None, prod: dict | None = None,
           now: dt.datetime | None = None) -> str:
    now = now or dt.datetime.now(dt.timezone.utc)
    parts = []
    if not report:
        body = "<p>Henüz rapor yok: haftalık \"Izlenme raporu\" iş akışı ilk kez çalışınca panel dolar.</p>"
        return _page("Curvelore paneli", body)
    k = report["kanal"]
    s, e = report["donem"]
    gun = report.get("gunluk", [])
    views = [float(d.get("views", 0)) for d in gun]
    net = sum(int(d.get("subscribersGained", 0)) - int(d.get("subscribersLost", 0)) for d in gun)
    y = report.get("ypp") or {}
    hours = float(y.get("uzun_saat", 0.0))
    long_min = sum(float(v.get("estimatedMinutesWatched", 0)) for v in report["videolar"] if v.get("tur") == "long")
    if not y:
        hours = long_min / 60          # eski rapor: yalnız dönem içi uzun video dakikası
    parts.append(f"<h1>{html.escape(k['ad'])} paneli</h1><div class='muted'>Dönem {s} – {e} · oluşturma "
                 f"{html.escape(report.get('olusturma_utc', ''))} · Analytics 2–3 gün gecikmeli</div>")
    parts.append("<div class='tiles'>"
                 + _tile("Abone", f"{k['abone']:,}", f"dönemde net {net:+d} · eşik {YPP_SUBS:,}", k["abone"] / YPP_SUBS)
                 + _tile("Uzun video izlenme saati (12 ay)", f"{hours:,.1f}",
                         f"eşik {YPP_HOURS:,} saat · Short izlenmesi sayılmaz" + ("" if y else " · dönem içi, tahmini"),
                         hours / YPP_HOURS)
                 + _tile("Dönem izlenmesi", f"{int(sum(views)):,}", f"toplam {k['toplam_izlenme']:,} · {k['video_sayisi']} video")
                 + "</div>")
    parts.append("<h2>Günlük izlenme</h2><div class='card'>"
                 + sparkline(views, [gun[0]["day"], gun[-1]["day"]] if gun else ["", ""]) + "</div>")
    rows = []
    for v in sorted(report["videolar"], key=lambda v: (-int(v.get("views", 0)), v.get("yayin", ""))):
        hold = f"{_pct(100 * v['tutma'])} ({v.get('tutma_ilk_sn')} sn)" if v.get("tutma") is not None else "–"
        rows.append(f"<tr><td>{'Short' if v.get('tur') == 'short' else 'Uzun'}</td><td>{html.escape(v['baslik'])}</td>"
                    f"<td><span class='pill'>{html.escape(status_of(v, now))}</span></td>"
                    f"<td class='n'>{int(v.get('views', 0)):,}</td><td class='n'>"
                    f"{_pct(v.get('averageViewPercentage')) if int(v.get('views', 0)) else '–'}"
                    f"</td><td class='n'>{hold}</td></tr>")
    parts.append("<h2>Videolar</h2><div class='wrap'><table><thead><tr><th>Tür</th><th>Başlık</th><th>Durum</th>"
                 "<th>İzlenme</th><th>Ort. izleme</th><th>İlk sn tutma</th></tr></thead><tbody>"
                 + "".join(rows) + "</tbody></table></div>")
    if tutma and tutma.get("kurallar"):
        parts.append("<h2>Bir sonraki senaryo için kurallar (izlenme eğrisi)</h2><div class='card'><ol>"
                     + "".join(f"<li>{html.escape(r)}</li>" for r in tutma["kurallar"]) + "</ol></div>")
    if radar and radar.get("konular"):
        parts.append("<h2>Konu radarı: ilk 3</h2><div class='card'><ol>"
                     + "".join(f"<li><b>{html.escape(t['title'])}</b> <span class='muted'>({t['score']:g}; "
                               f"{html.escape('; '.join(t['reasons'][:2]))})</span></li>" for t in radar["konular"][:3])
                     + "</ol></div>")
    if prod:
        wait = ", ".join(prod["bekleyen"]) or "yok"
        parts.append(f"<h2>Üretim</h2><div class='card'>Senaryo: <b>{prod['senaryo']}</b> · üretilip kayda girmiş: "
                     f"<b>{prod['kayitta']}</b> · bekleyen: {html.escape(wait)}</div>")
    parts.append("<p class='muted'>Gösterim ve tıklanma oranı (CTR) API'de yok; Studio'da görünür. Rakamlar tahmin "
                 "değil, YouTube Analytics'in döndürdüğü değerlerdir; eşik ilerlemesinin kesin hali Studio → Kazanç.</p>")
    return _page(f"{k['ad']} paneli", "".join(parts))


def _page(title: str, body: str) -> str:
    return (f"<!DOCTYPE html><html lang='tr'><head><meta charset='utf-8'><meta name='viewport' "
            f"content='width=device-width,initial-scale=1'><title>{html.escape(title)}</title><style>{CSS}</style>"
            f"</head><body><main>{body}</main></body></html>\n")


def calistir(rapor_dizini: str, cikti: str | None = None) -> int:
    folder = Path(rapor_dizini)
    report = latest_report(folder)
    radar = _opt_json(folder / "radar.json") or _opt_json(config.BUILD_DIR / "radar.json")
    try:
        prod = production()
    except Exception:  # noqa: BLE001 - panel üretim bilgisi olmadan da çıkar
        prod = None
    out = Path(cikti) if cikti else folder / "panel.html"
    out.write_text(render(report, _opt_json(folder / "tutma.json"), radar, prod), encoding="utf-8")
    print("Panel:", out)
    return 0
