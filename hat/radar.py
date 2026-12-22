"""V3: konu radarı. Hangi konu bu hafta öne alınmalı?

Girdiler (API yok):
- `docs/KONULAR.md` tablosundaki konular (aile, başlık, veri durumu),
- `data/radar.yaml`: açık veri yayın takvimi (yaklaşık ay), BM uluslararası günleri ve izlenen veri depoları,
- veri depolarının son commit'i (`git ls-remote`; internet yoksa atlanır) ve `data/radar-durum.json`'daki önceki hali,
- özgünlük kaydı (yapılmış videolar tekrar önerilmez; bir önceki uzun videonun ailesi bir hafta geri itilir).

V21: kanalın kendi verisi varsa aile ağırlığı, o ailenin videolarının günlük izlenme endeksiyle (aynı türdeki
videoların ortancasına oranı) çarpılır; en az 3 olgun video olan ailelerde, ×0,7–×1,5 aralığında.

Puan = aile ağırlığı × (V21 endeksi) × 10 + zamanlama (yaklaşan yayın/gün, 0–21 gün) + veri hazır + veri deposu yeni değişti
− son videoyla aynı aile. Puan bir sıralamadır; izlenme tahmini değildir.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import config
from .ozgunluk import load_registry, title_similarity

RADAR_FILE = config.DATA_DIR / "radar.yaml"
# Üretim oturumları ortak klasördeki durumu kullanır: HAT_RADAR_DURUM=/mnt/project-files/youtube/radar-durum.json
STATE_FILE = Path(os.environ.get("HAT_RADAR_DURUM", config.DATA_DIR / "radar-durum.json"))
KONULAR_FILE = config.ROOT / "docs" / "KONULAR.md"
WINDOW = 21          # gün: bu kadar yakın yayın/gün konuyu öne alır
DONE_SIM = 0.7       # başlık benzerliği: yapılmış sayılır


@dataclass
class Topic:
    title: str
    families: list[str]
    source: str                 # "KONULAR #3" | "takvim: …"
    data_ready: bool = False
    datasets: list[str] = field(default_factory=list)
    score: float = 0.0
    reasons: list[str] = field(default_factory=list)
    event: str | None = None
    days: int | None = None


def load_radar(path: Path = RADAR_FILE) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def parse_konular(text: str) -> list[Topic]:
    """KONULAR.md tablosu: | # | Aile | Başlık | … | Veri durumu | … |"""
    out = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6 or not cells[0].isdigit():
            continue
        fam = [f.strip() for f in re.split(r"[+,/]", cells[1]) if f.strip()]
        title = re.sub(r"\*+", "", cells[2]).strip()
        state = cells[5]
        ready = state.startswith("✓") or ("✓" in state and "eklenecek" not in state)
        out.append(Topic(title, fam, f"KONULAR #{cells[0]}", data_ready=ready,
                         datasets=[] if ready else ["gapminder_urban"]))
    return out


def next_date(today: dt.date, month: int, day: int = 15, years: str | None = None) -> dt.date:
    for y in (today.year, today.year + 1, today.year + 2):
        if years == "cift" and y % 2:
            continue
        try:
            d = dt.date(y, month, day)
        except ValueError:
            continue
        if d >= today:
            return d
    return dt.date(today.year + 2, month, min(day, 28))


def upcoming(radar: dict, today: dt.date, horizon: int = 42) -> list[dict]:
    ev = []
    for r in radar.get("yayinlar", []):
        for m in r["ay"]:
            d = next_date(today, m, r.get("gun", 15), r.get("yillar"))
            ev.append({**r, "tarih": d, "tur": "yayın (yaklaşık)" if "gun" not in r else "yayın"})
    for g in radar.get("gunler", []):
        ev.append({**g, "tarih": next_date(today, g["ay"], g["gun"]), "tur": "gün"})
    ev = [e for e in ev if (e["tarih"] - today).days <= horizon]
    return sorted(ev, key=lambda e: e["tarih"])


def repo_heads(repos: dict[str, str], timeout: int = 20) -> dict[str, str | None]:
    out = {}
    for name, url in repos.items():
        try:
            r = subprocess.run(["git", "ls-remote", url, "HEAD"], capture_output=True, text=True, timeout=timeout)
            out[name] = r.stdout.split()[0] if r.returncode == 0 and r.stdout.strip() else None
        except (subprocess.SubprocessError, OSError):
            out[name] = None
    return out


def changed_repos(heads: dict[str, str | None], state: dict) -> list[str]:
    old = state.get("depolar", {})
    return [k for k, v in heads.items() if v and old.get(k) and old[k] != v]


PERF_MIN = 3          # V21: endeks için ailede en az bu kadar olgun video
PERF_RANGE = (0.7, 1.5)
PERF_MATURE = 3       # gün


def family_performance(report: dict | None, done: list[dict]) -> dict[str, dict]:
    """V21: aile başına günlük izlenme endeksi. Videolar özgünlük kaydındaki başlıkla aileye eşlenir; Short ve uzun
    video kendi türünün ortancasına bölünür ki ikisi bir arada sayılabilsin."""
    import statistics
    if not report:
        return {}
    end = dt.date.fromisoformat(report["donem"][1])
    fam_of = {e["title"]: e.get("family") for e in done}
    rows = []
    for v in report.get("videolar", []):
        fam = fam_of.get(v.get("baslik"))
        try:
            age = (end - dt.date.fromisoformat(v.get("yayin", "")[:10])).days
        except ValueError:
            continue
        if not fam or age < PERF_MATURE or v.get("gizlilik", "public") != "public":
            continue
        rows.append((fam, v.get("tur"), float(v.get("views", 0)) / max(1, min(age, 28))))
    med = {k: statistics.median([r[2] for r in rows if r[1] == k]) for k in {r[1] for r in rows}}
    out = {}
    for fam in {r[0] for r in rows}:
        idx = [r[2] / med[r[1]] for r in rows if r[0] == fam and med[r[1]] > 0]
        if len(idx) >= PERF_MIN:
            m = statistics.median(idx)
            out[fam] = {"n": len(idx), "endeks": round(m, 2),
                        "carpan": round(min(max(m, PERF_RANGE[0]), PERF_RANGE[1]), 2)}
    return out


def score(topics: list[Topic], radar: dict, today: dt.date, done: list[dict], changed: list[str],
          perf: dict[str, dict] | None = None) -> list[Topic]:
    weights = radar.get("aile_agirligi", {})
    perf = perf or {}
    events = upcoming(radar, today, WINDOW)
    longs = [e for e in done if e.get("kind") == "long"]
    last_family = longs[-1].get("family") if longs else None
    done_titles = [e["title"] for e in done]
    keep = []
    for t in topics:
        if any(title_similarity(t.title, d) >= DONE_SIM for d in done_titles):
            continue
        w = max((weights.get(f, 1) for f in t.families), default=1)
        k = max((perf[f]["carpan"] for f in t.families if f in perf), default=1.0)
        t.score = round(10 * w * k, 1)
        t.reasons.append(f"aile {'+'.join(t.families)} (ağırlık {w})")
        if k != 1.0:
            best_f = max((f for f in t.families if f in perf), key=lambda f: perf[f]["carpan"])
            t.reasons.append(f"kanal verisi: {best_f} ×{k:g} (n={perf[best_f]['n']})")
        best = None
        for e in events:
            same_idea = title_similarity(t.title, e.get("fikir", "")) >= 0.6
            if same_idea or (e["aile"] in t.families and best is None):
                days = (e["tarih"] - today).days
                bonus = round(25 * (1 - days / (WINDOW + 1)) * (1.0 if same_idea else 0.5), 1)
                if best is None or bonus > best[0]:
                    best = (bonus, e, days)
        if best and best[0] > 0:
            t.score += best[0]
            t.event, t.days = best[1]["ad"], best[2]
            t.reasons.append(f"{best[1]['ad']} {best[2]} gün sonra (+{best[0]:g})")
        if t.data_ready:
            t.score += 15
            t.reasons.append("veri depoda hazır (+15)")
        else:
            t.score += 5
            t.reasons.append("veri eklenecek (+5)")
        if any(d in changed for d in t.datasets):
            t.score += 10
            t.reasons.append("veri deposu son taramadan beri değişti (+10)")
        if last_family and last_family in t.families:
            t.score -= 10
            t.reasons.append(f"bir önceki uzun video da {last_family} (−10)")
        keep.append(t)
    return sorted(keep, key=lambda t: -t.score)


def event_topics(radar: dict, today: dt.date, known: list[Topic]) -> list[Topic]:
    """Yaklaşan yayın/günlerin fikirlerinden KONULAR'da olmayanlar (yeni aday)."""
    out = []
    for e in upcoming(radar, today, WINDOW):
        idea = e.get("fikir")
        if not idea or any(title_similarity(idea, k.title) >= 0.6 for k in known + out):
            continue
        ds = [e["veri"]] if e.get("veri") else []
        out.append(Topic(idea, [e["aile"]], f"takvim: {e['ad']}", data_ready=bool(ds), datasets=ds))
    return out


def build(today: dt.date | None = None, online: bool = True, konular_text: str | None = None,
          radar: dict | None = None, done: list[dict] | None = None, state_path: Path = STATE_FILE,
          heads: dict | None = None, report: dict | None = None) -> dict:
    today = today or dt.date.today()
    radar = radar or load_radar()
    konular = parse_konular(konular_text if konular_text is not None else KONULAR_FILE.read_text(encoding="utf-8"))
    done = load_registry() if done is None else done
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {}
    if heads is None:
        heads = repo_heads(radar.get("depolar", {})) if online else {}
    changed = changed_repos(heads, state)
    perf = family_performance(report, done)
    topics = score(konular + event_topics(radar, today, konular), radar, today, done, changed, perf)
    return {"tarih": today.isoformat(), "konular": [t.__dict__ for t in topics],
            "takvim": [{**{k: v for k, v in e.items() if k != "tarih"}, "tarih": e["tarih"].isoformat()}
                       for e in upcoming(radar, today)],
            "depolar": heads, "degisen": changed, "cevrimici": bool(heads) and any(heads.values()),
            "aile_performansi": perf, "rapor_donemi": report["donem"] if report else None}


def save_state(data: dict, path: Path = STATE_FILE) -> None:
    heads = {k: v for k, v in data["depolar"].items() if v}
    if not heads:
        return
    old = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    old.setdefault("depolar", {}).update(heads)
    old["son_tarama"] = data["tarih"]
    path.write_text(json.dumps(old, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def render_markdown(data: dict, top: int = 10) -> str:
    lines = [f"# Konu radarı ({data['tarih']})", "",
             "Puan sıralamadır, izlenme tahmini değildir. Yayın ayları yaklaşıktır (geçmiş yıllara göre).", "",
             "## Öneri sırası", "", "| # | Puan | Konu | Kaynak | Neden |", "|---:|---:|---|---|---|"]
    for i, t in enumerate(data["konular"][:top], 1):
        lines.append(f"| {i} | {t['score']:g} | {t['title']} | {t['source']} | {'; '.join(t['reasons'])} |")
    new = [t for t in data["konular"] if t["source"].startswith("takvim")]
    if new:
        lines += ["", "## KONULAR.md'ye eklenebilecek yeni adaylar", "",
                  "Veri ve rakamlar eklemeden önce `python -m hat dogrula` ile kontrol edilir.", ""]
        lines += [f"- **{t['title']}** ({'+'.join(t['families'])}; {t['source'][8:]}"
                  + (f", {t['days']} gün sonra" if t.get("days") is not None else "") + ")" for t in new]
    lines += ["", "## Kanal verisi: aile performansı (V21)", ""]
    perf = data.get("aile_performansi") or {}
    if not perf:
        lines.append("- Veri yetersiz ya da rapor yok: aile ağırlıkları değişmedi "
                     f"(her ailede en az {PERF_MIN} olgun video gerekir).")
    for fam, d in sorted(perf.items(), key=lambda kv: -kv[1]["endeks"]):
        lines.append(f"- {fam}: günlük izlenme endeksi {d['endeks']} (n={d['n']}) → çarpan ×{d['carpan']}")
    lines += ["", "## Önümüzdeki 6 hafta", ""]
    lines += [f"- {e['tarih']}: {e['ad']} ({e['tur']}, {e['aile']})" for e in data["takvim"]] or ["- (yok)"]
    lines += ["", "## Veri depoları", ""]
    if not data["cevrimici"]:
        lines.append("- Çevrimdışı tarama: depo değişikliği bakılmadı.")
    for k, v in data["depolar"].items():
        mark = " — **son taramadan beri değişti**" if k in data["degisen"] else ""
        lines.append(f"- {k}: {v[:10] if v else 'erişilemedi'}{mark}")
    return "\n".join(lines) + "\n"


def calistir(tarih: str | None = None, cevrimdisi: bool = False, kaydet: bool = True,
             rapor: str | None = None) -> int:
    today = dt.date.fromisoformat(tarih) if tarih else None
    report = None
    rp = Path(rapor) if rapor else config.BUILD_DIR / "raporlar"
    if rp.exists():
        from .olcum import load_report
        try:
            report = load_report(rp)
        except (FileNotFoundError, ValueError):
            report = None
    data = build(today, online=not cevrimdisi, report=report)
    out = config.BUILD_DIR / "radar.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    md = render_markdown(data)
    out.write_text(md, encoding="utf-8")
    (config.BUILD_DIR / "radar.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n",
                                                encoding="utf-8")
    if kaydet:
        save_state(data)
    print(md)
    print("Yazıldı:", out)
    return 0
