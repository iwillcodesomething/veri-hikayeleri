"""V1: izlenme eğrisi (audience retention) analizi ve bir sonraki senaryo için kurallar.

Salt okunur: yalnız YouTube Analytics `reports.query` (dimensions=elapsedVideoTimeRatio) ve rapor.py'nin kullandığı
channels/playlistItems/videos.list çağrılır. Hiçbir şey değiştirilmez.

Eğri: YouTube her videoyu 100 noktaya böler (elapsedVideoTimeRatio 0.01 … 1.00).
- audienceWatchRatio: o anda videoyu izleyenlerin oranı (1'in üstü = tekrar izlenen yer). Short'larda payda hemen
  kaydıranları içermiyor: kalması %16 olan Short'un eğrisi 3. saniyede hâlâ %100 (27.12.2026 incelemesi). Bu yüzden
  Short açılışı eğriyle değil kalma oranıyla (engagedViews / views) değerlendirilir.
- relativeRetentionPerformance: aynı uzunluktaki YouTube videolarına göre konum (0 = en kötü, 0,5 = orta, 1 = en iyi).

Bir düşüşün denk geldiği yer, videonun senaryosundaki (projects/<id>/script.yaml) bölüme kelime sayısıyla eşlenir;
paket klasörü verilirse SRT zamanlarıyla tam saniyesine eşlenir. Yalnız standart kütüphane; pyyaml yoksa eşleme atlanır.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .rapor import KALMA_EN_AZ, KALMA_ZAYIF, SHORT_MAX_SEC, channel_videos, engaged_views, iso_duration, query

CURVE_METRICS = ("audienceWatchRatio", "relativeRetentionPerformance")
DROP_MIN = 0.03          # iki komşu nokta arasında en az bu kadar kayıp "düşüş" sayılır (izlenme başına oran)
REWATCH_MIN = 0.03       # bir önceki noktadan bu kadar yükselme: tekrar izlenen / geri sarılan yer
HOLD_GOOD = {"short": 0.80, "long": 0.65}   # Short: 3. sn, uzun: 30. sn (tahmini eşikler; veri biriktikçe ayarlanır)
HOLD_MARK = {"short": 3.0, "long": 30.0}


# ------------------------------------------------------------------ zaman çizelgesi (bölüm/cümle eşlemesi)

@dataclass
class Span:
    start: float
    end: float
    segment: str
    role: str
    chapter: str
    text: str


def _srt_cues(text: str) -> list[tuple[float, float, str]]:
    cues = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [ln for ln in block.strip().splitlines() if ln.strip()]
        tline = next((ln for ln in lines if "-->" in ln), None)
        if not tline:
            continue
        a, b = (x.strip() for x in tline.split("-->"))

        def sec(x):
            h, m, s = x.replace(",", ".").split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
        body = " ".join(lines[lines.index(tline) + 1:])
        cues.append((sec(a), sec(b), body))
    return cues


def _norm(s: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", s.lower())


def timeline_from_segments(segments: list[dict], duration: float, srt: str | None = None) -> list[Span]:
    """Senaryo bölümlerini zamana yerleştirir. SRT varsa her bölümün ilk kelimeleri altyazıda aranır; yoksa
    kelime sayısıyla orantılı tahmin edilir (anlatım hızı sabit varsayılır)."""
    if not segments or duration <= 0:
        return []
    counts = [max(1, len(_norm(s.get("say", "")))) for s in segments]
    total = sum(counts)
    starts = []
    acc = 0
    for c in counts:
        starts.append(duration * acc / total)
        acc += c
    if srt:
        cues = _srt_cues(srt)
        cue_words = [(_norm(t), a) for a, _, t in cues]
        pos = 0  # aramayı bir önceki bölümün altyazısından sonra sürdür: aynı açılışlı iki bölüm karışmasın
        for i, s in enumerate(segments):
            first = _norm(s.get("say", ""))[:4]
            if len(first) < 2:
                continue
            for j in range(pos, len(cue_words)):
                words, a = cue_words[j]
                if words[:len(first)] == first:
                    starts[i] = a
                    pos = j + 1
                    break
        for i in range(1, len(starts)):   # eşleşmeyen bölümlerin tahmini sırayı bozmasın
            starts[i] = max(starts[i], starts[i - 1])
    spans = []
    chapter = ""
    for i, s in enumerate(segments):
        chapter = s.get("chapter") or chapter
        end = starts[i + 1] if i + 1 < len(segments) else duration
        spans.append(Span(starts[i], max(starts[i], end), s.get("id", f"b{i}"), s.get("role", ""), chapter,
                          " ".join(s.get("say", "").split())))
    return spans


def locate(spans: list[Span], t: float) -> Span | None:
    for sp in spans:
        if sp.start <= t < sp.end:
            return sp
    return spans[-1] if spans and t >= spans[-1].start else None


def sentence_at(span: Span, t: float) -> str:
    """Bölüm içindeki yaklaşık cümle (kelime oranıyla)."""
    sents = [x.strip() for x in re.split(r"(?<=[.!?])\s+", span.text) if x.strip()]
    if not sents:
        return ""
    if span.end <= span.start:
        return sents[0]
    pos = (t - span.start) / (span.end - span.start)
    counts = [len(x.split()) for x in sents]
    acc = 0
    for s, c in zip(sents, counts):
        acc += c
        if acc / sum(counts) >= pos:
            return s
    return sents[-1]


# ------------------------------------------------------------------ eğri ve analiz

@dataclass
class Analysis:
    id: str
    title: str
    kind: str
    duration: int
    views: int
    points: list[tuple[float, float, float | None]] = field(default_factory=list)  # (oran, izleme, göreli)
    hold: float | None = None
    hold_mark: float = 0.0
    end_ratio: float | None = None
    relative_mean: float | None = None
    drops: list[dict] = field(default_factory=list)
    rewatches: list[dict] = field(default_factory=list)
    project: str | None = None
    middle: float | None = None  # Short: 8. sn / 3. sn (cevap bekletiliyor mu; 28.12 denemesi, FORMAT-V3 §11)
    outro: float | None = None   # Short: son kare / bitişten 3 sn önce (kapanışta kaybedilmeyenler)
    stay: float | None = None   # kalma: engagedViews / views (Short açılışının gerçek ölçüsü)

    def as_dict(self) -> dict:
        d = self.__dict__.copy()
        d["points"] = [list(p) for p in self.points]
        return d


def fetch_curve(client, video_id: str, start: dt.date, end: dt.date) -> list[tuple[float, float, float | None]]:
    rows = query(client, start, end, CURVE_METRICS, dimensions="elapsedVideoTimeRatio", filters=f"video=={video_id}")
    pts = []
    for r in rows:
        rel = r.get("relativeRetentionPerformance")
        pts.append((float(r["elapsedVideoTimeRatio"]), float(r["audienceWatchRatio"]),
                    None if rel in (None, "") else float(rel)))
    return sorted(pts)


def _value_at(points, ratio: float) -> float | None:
    if not points:
        return None
    return min(points, key=lambda p: abs(p[0] - ratio))[1]


def _oran(a: float | None, b: float | None) -> float | None:
    return round(a / b, 3) if a is not None and b else None


def analyze(a: Analysis, spans: list[Span] | None = None, top: int = 3) -> Analysis:
    pts = a.points
    if not pts or a.duration <= 0:
        return a
    a.hold_mark = HOLD_MARK[a.kind]
    a.hold = _value_at(pts, min(1.0, a.hold_mark / a.duration))
    a.end_ratio = _value_at(pts, 0.95)
    if a.kind == "short" and a.duration > 12:
        a.middle = _oran(_value_at(pts, 8 / a.duration), _value_at(pts, 3 / a.duration))
        a.outro = _oran(_value_at(pts, 0.99), _value_at(pts, 1 - 3 / a.duration))
    rels = [p[2] for p in pts if p[2] is not None]
    a.relative_mean = round(sum(rels) / len(rels), 3) if rels else None
    steps = []
    for (r0, w0, _), (r1, w1, rel1) in zip(pts, pts[1:]):
        t = r1 * a.duration
        steps.append({"oran": r1, "sn": round(t, 1), "kayip": round(w0 - w1, 3), "goreli": rel1})
    drops = sorted((s for s in steps if s["kayip"] >= DROP_MIN and s["oran"] < 0.97), key=lambda s: -s["kayip"])[:top]
    rew = sorted((s for s in steps if -s["kayip"] >= REWATCH_MIN), key=lambda s: s["kayip"])[:top]
    for s in drops + rew:
        sp = locate(spans or [], s["sn"])
        if sp:
            s.update({"bolum": sp.segment, "rol": sp.role, "baslik_bolum": sp.chapter,
                      "cumle": sentence_at(sp, s["sn"])[:160]})
    a.drops = sorted(drops, key=lambda s: s["sn"])
    a.rewatches = sorted(rew, key=lambda s: s["sn"])
    return a


# ------------------------------------------------------------------ videoyu senaryoya eşleme

def project_index(projects_dir: Path) -> dict[str, tuple[str, str, list[dict]]]:
    """başlık (küçük harf) → (proje, parça, bölümler). pyyaml yoksa boş."""
    try:
        import yaml
    except ImportError:
        return {}
    idx = {}
    for script in sorted(Path(projects_dir).glob("*/script.yaml")):
        try:
            raw = yaml.safe_load(script.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        pid = raw.get("id", script.parent.name)
        if raw.get("long"):
            titles = [raw["long"].get("title", "")] + list(raw.get("title_options", []) or [])
            for t in titles:
                if t:
                    idx[_title_key(t)] = (pid, "long", raw["long"].get("segments", []))
        for i, sh in enumerate(raw.get("shorts", []) or [], start=1):
            if sh.get("title"):
                idx[_title_key(sh["title"])] = (pid, sh.get("id", f"short-{i}"), sh.get("segments", []))
    return idx


def _title_key(t: str) -> str:
    return " ".join(_norm(re.sub(r"#\w+", "", t)))


def package_srts(folders: list[Path]) -> dict[str, str]:
    """Paket klasörlerinden başlık → SRT metni."""
    from .paket import TEXT_SUFFIX, parse_upload_text
    out = {}
    for f in folders:
        for txt in Path(f).glob("*" + TEXT_SUFFIX):
            key = txt.name[: -len(TEXT_SUFFIX)]
            srt = Path(f) / f"{key}-altyazi.en.srt"
            title = parse_upload_text(txt.read_text(encoding="utf-8"))["title"]
            if srt.is_file() and title:
                out[_title_key(title)] = srt.read_text(encoding="utf-8")
    return out


# ------------------------------------------------------------------ kurallar

def _pct(x) -> str:
    return "-" if x is None else f"%{100 * x:.0f}"


def rules(analyses: list[Analysis]) -> list[str]:
    """Bulguları bir sonraki senaryo için uygulanabilir kurallara çevirir. Az veriyle aşırı genelleme yapmamak için her
    kural hangi videolara dayandığını söyler."""
    out = []
    have = [a for a in analyses if a.points]
    stays = [a for a in analyses if a.kind == "short" and a.stay is not None and a.views >= KALMA_EN_AZ]
    if stays:
        weak = sorted((a for a in stays if a.stay < KALMA_ZAYIF), key=lambda a: a.stay)
        best = max(stays, key=lambda a: a.stay)
        if weak:
            out.append(f"Short açılışı kaydırılıyor: {len(weak)}/{len(stays)} Short'ta izleyicinin "
                       f"%{100 - 100 * KALMA_ZAYIF:.0f}'ından fazlası ilk saniyelerde gidiyor (en zayıf \"{weak[0].title}\" "
                       f"{_pct(weak[0].stay)} kaldı, en iyi \"{best.title}\" {_pct(best.stay)}). Yeni Short en iyi kalanın "
                       "açılış türüyle ya da denenmemiş bir açılışla kurulsun; en zayıfın açılışı tekrarlanmasın.")
        else:
            out.append(f"Short açılışları tutuyor (kalma ≥ {_pct(KALMA_ZAYIF)}, {len(stays)} Short): kalıp korunsun.")
    for kind, label in (("short", "Short"), ("long", "uzun video")):
        group = [a for a in have if a.kind == kind and a.hold is not None]
        if not group or (kind == "short" and stays):   # eğri kaydıranları içermez; kalma varsa o esas alınır
            continue
        weak = [a for a in group if a.hold < HOLD_GOOD[kind]]
        mark = int(HOLD_MARK[kind])
        if weak:
            names = ", ".join(f"\"{a.title}\" {_pct(a.hold)}" for a in weak[:3])
            if kind == "short":
                out.append(f"Short kancası: {len(weak)}/{len(group)} Short'ta ilk {mark} sn'de izleyicinin "
                           f"%{100 - 100 * HOLD_GOOD[kind]:.0f}'inden fazlası gidiyor ({names}). Bir sonraki Short "
                           "rakamla ve hareketle açılsın; ilk cümle 8 kelimeyi geçmesin, logo/başlık kartı olmasın.")
            else:
                out.append(f"Uzun video girişi: {len(weak)}/{len(group)} uzun videoda ilk {mark} sn'de tutma "
                           f"{_pct(HOLD_GOOD[kind])}'in altında ({names}). Girişte vaat (open_loop) ilk 15 sn'ye "
                           "çekilsin; bağlam ve tanımlar ilk bölümden sonraya alınsın.")
        else:
            out.append(f"{label.capitalize()} girişleri tutuyor (ilk {mark} sn ≥ {_pct(HOLD_GOOD[kind])}, "
                       f"{len(group)} video): giriş kalıbı korunsun, yalnız konu değişsin.")
    roles: dict[str, list[str]] = {}
    for a in have:
        for d in a.drops:
            if d.get("rol"):
                roles.setdefault(d["rol"], []).append(a.title)
    for role, titles in sorted(roles.items(), key=lambda kv: -len(kv[1])):
        if len(titles) >= 2:
            out.append(f"'{role}' bölümlerinde tekrar eden düşüş ({len(titles)} düşüş, {len(set(titles))} video): bu "
                       "rol kısaltılsın (≤ 3 cümle) ve yeni bir rakamla ya da soruyla açılsın.")
    chapter_drops = [(a.title, d) for a in have if a.kind == "long" for d in a.drops if d.get("baslik_bolum")]
    if chapter_drops:
        t, d = max(chapter_drops, key=lambda x: x[1]["kayip"])
        out.append(f"En sert uzun video düşüşü: \"{t}\" {int(d['sn']) // 60}:{int(d['sn']) % 60:02d}, bölüm "
                   f"\"{d['baslik_bolum']}\" (−{_pct(d['kayip'])}). O andaki cümle: \"{d.get('cumle', '')}\". "
                   "Benzer geçişte bir sonraki videoda yeniden kanca (soru ya da rakam) kullanılsın.")
    rew = [(a.title, r) for a in have for r in a.rewatches if r.get("rol")]
    if rew:
        t, r = min(rew, key=lambda x: x[1]["kayip"])
        out.append(f"Tekrar izlenen an: \"{t}\" {int(r['sn'])}. sn ({r['rol']}). Bu görsel/rakam türü sonraki videoda "
                   "da kullanılsın (izleyici geri sarıyor).")
    rel = [a for a in have if a.relative_mean is not None]
    if rel:
        low = [a for a in rel if a.relative_mean < 0.35]
        if low:
            out.append(f"{len(low)}/{len(rel)} video aynı uzunluktaki videolara göre alt üçte birde (göreli tutma "
                       "< 0,35). Bu videoların konusu/kanca türü bir sonraki seçimde öne alınmasın.")
    if not have:
        out.append("Henüz eğri verisi yok (yeni videolar ve Analytics'in 2–3 günlük gecikmesi). Kurallar veri gelince "
                   "yazılır; şimdilik FORMAT-V3 kuralları geçerli.")
    elif len(have) < 4:
        out.append(f"Not: kurallar yalnız {len(have)} videoya dayanıyor; kesin değil, eğilim.")
    return out


# ------------------------------------------------------------------ toplama ve yazma

def collect(client, days: int = 28, end: dt.date | None = None, top_videos: int = 12,
            projects_dir: Path | None = None, packages: list[Path] | None = None) -> dict:
    end = end or (dt.date.today() - dt.timedelta(days=2))
    start = end - dt.timedelta(days=days - 1)
    _, vids = channel_videos(client)
    per = {r["video"]: r for r in query(client, start, end, ("views",), dimensions="video", sort="-views",
                                        max_results=200)}
    engaged = engaged_views(client, start, end)
    idx = project_index(projects_dir) if projects_dir else {}
    srts = package_srts(packages or [])
    analyses = []
    for v in vids:
        views = int(per.get(v["id"], {}).get("views", 0))
        if not views:
            continue
        dur = iso_duration(v["contentDetails"].get("duration", ""))
        analyses.append(Analysis(v["id"], v["snippet"]["title"], "short" if 0 < dur <= SHORT_MAX_SEC else "long",
                                 dur, views, stay=engaged[v["id"]] / views if v["id"] in engaged else None))
    analyses.sort(key=lambda a: -a.views)
    analyses = analyses[:top_videos]
    for a in analyses:
        a.points = fetch_curve(client, a.id, start, end)
        key = _title_key(a.title)
        hit = idx.get(key)
        spans = None
        if hit:
            a.project = f"{hit[0]}/{hit[1]}"
            spans = timeline_from_segments(hit[2], a.duration, srts.get(key))
        analyze(a, spans)
    return {"donem": [start.isoformat(), end.isoformat()],
            "olusturma_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "videolar": [a.as_dict() for a in analyses],
            "kurallar": rules(analyses)}


def _mmss(sec) -> str:
    sec = int(round(float(sec or 0)))
    return f"{sec // 60}:{sec % 60:02d}"


def render_markdown(data: dict) -> str:
    s, e = data["donem"]
    lines = [f"# İzlenme eğrisi analizi ({s} – {e})", "",
             "Salt okunur. Eğri: izlenme başına o anda izleyen oranı; göreli = aynı uzunluktaki YouTube videolarına "
             "göre (0,5 orta).", "", "## Bir sonraki senaryo için kurallar", ""]
    lines += [f"{i}. {r}" for i, r in enumerate(data["kurallar"], 1)]
    lines += ["", "## Videolar", ""]
    for v in data["videolar"]:
        kind = "Short" if v["kind"] == "short" else "Uzun"
        lines.append(f"### {kind}: {v['title']}")
        if not v["points"]:
            lines += ["", "Eğri verisi yok (izlenme az ya da veri henüz gelmedi).", ""]
            continue
        lines += ["", f"- İzlenme: {v['views']} · süre {_mmss(v['duration'])}"
                  + (f" · senaryo `{v['project']}`" if v.get("project") else ""),
                  f"- Kalma (kaydırmayanlar): {_pct(v.get('stay'))}",
                  f"- İlk {int(v['hold_mark'])} sn'de kalan: **{_pct(v['hold'])}** · sona (%95) kalan: "
                  f"{_pct(v['end_ratio'])} · göreli tutma ort.: "
                  + ("-" if v["relative_mean"] is None else f"{v['relative_mean']:.2f}")]
        if v.get("middle") is not None:
            lines.append(f"- 3. sn'de izleyenlerin 8. sn'de kalanı: **{_pct(v['middle'])}** · son 3 sn'de kalan: "
                         f"{_pct(v.get('outro'))}")
        for d in v["drops"]:
            where = f" · {d['rol']} / \"{d.get('baslik_bolum', '')}\": \"{d.get('cumle', '')}\"" if d.get("rol") else ""
            lines.append(f"- Düşüş {_mmss(d['sn'])}: −{_pct(d['kayip'])}{where}")
        for r in v["rewatches"]:
            where = f" · {r['rol']}: \"{r.get('cumle', '')}\"" if r.get("rol") else ""
            lines.append(f"- Tekrar izlenen {_mmss(r['sn'])}: +{_pct(-r['kayip'])}{where}")
        lines.append("")
    lines += [f"_Oluşturma: {data['olusturma_utc']}_", ""]
    return "\n".join(lines)


def write(data: dict, out_dir: Path) -> list[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    md = render_markdown(data)
    paths = [out_dir / "tutma.md", out_dir / "tutma.json", out_dir / "tutma-kurallari.md"]
    paths[0].write_text(md, encoding="utf-8")
    paths[1].write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    paths[2].write_text("# Tutma kuralları (otomatik, haftalık)\n\nDönem: " + " – ".join(data["donem"]) + "\n\n"
                        + "\n".join(f"{i}. {r}" for i, r in enumerate(data["kurallar"], 1)) + "\n", encoding="utf-8")
    return paths
