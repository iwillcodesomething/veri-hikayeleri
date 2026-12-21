"""V5: çok dilli altyazı ve yerelleştirilmiş başlık/açıklama.

Çeviriyi üretim oturumu yazar (harici çeviri API'si yok): `projects/<id>/translations/<dil>.yaml`

    lang: es
    title: "…"                 # uzun video başlığı
    description: |             # uzun videonun ilk paragrafları (kaynak/yöntem satırları İngilizce kalır)
    long: {<bölüm kimliği>: "…"}
    shorts: {<short kimliği>: {title: "…", segs: {<bölüm>: "…"}}}

Hat iki şeyi yapar:
1. **Rakam kapısı:** her bölümdeki sayılar İngilizce metindekilerle aynı olmalı (ondalık virgül / binlik nokta dile göre
   okunur; "1" sayma sözcüğü olarak yazılabildiği için sayılmaz). Tutmayan dil için dosya üretilmez.
2. **Çıktılar:** İngilizce SRT'nin bölüm zamanlarıyla `<anahtar>-altyazi.<dil>.srt` ve `<anahtar>-yerel.json`
   (YouTube `localizations`: başlık + açıklama). Yayın aracı bunları yüklemeye kendisi ekler.

Ayrı dilde ses kanalı (dublaj) herkese açık API'de yok: ses dosyalarını `hat/dublaj.py` üretir, Studio'ya elle
eklenir (docs/DUBLAJ.md).
"""
from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import config
from .subtitles import _ts, _two_lines
from .yayin.tutma import _srt_cues, timeline_from_segments

from .diller import LANGS  # noqa: E402
DECIMAL_COMMA = {"es", "pt", "de", "fr", "tr", "it", "ru", "id"}
SPACE_THOUSANDS = {"fr", "ru"}   # 192 000 (boşluk / bölünmez boşluk)
SCALED = {"ja"}                  # 億/万: değer aynı, yazım farklı → rakam imzasıyla karşılaştırılır
CUE_CHARS = 84
CUE_CHARS_CJK = 40
_JA_NUM = re.compile(r"(?<![\d.,])(\d+(?:\.\d+)?)(?:(億)(?:(\d+(?:\.\d+)?)万)?|(万)(\d+)?)?")


def _ja_numbers(text: str) -> Counter:
    """Japonca: 102億9000万 → 1.029e10, 19万2000 → 192000; 1,234 / 1.5 de okunur. Sayma sözcüğü 1 sayılmaz."""
    vals = Counter()
    for m in _JA_NUM.finditer(text.replace(",", "")):
        v = float(m.group(1))
        if m.group(2):
            v = v * 1e8 + (float(m.group(3)) * 1e4 if m.group(3) else 0)
        elif m.group(4):
            v = v * 1e4 + (float(m.group(5)) if m.group(5) else 0)
        if v != 1.0:
            vals[round(v, 4)] += 1
    return vals


def signature(v: float) -> str:
    """Ölçekten bağımsız rakam imzası: 10.29e9 → '1029', 8.16 → '816', 0.72 → '72'."""
    s = f"{v:.6f}".replace(".", "").strip("0")
    return s or "0"


def _comparable(text: str, lang: str, scaled: bool) -> Counter:
    vals = numbers(text, lang)
    if not scaled:
        return vals
    # "1 billion" İngilizcede 1 (sayılmaz), Japoncada 10億 olur: imzası '1' olanlar iki tarafta da sayılmaz
    return Counter(sig for sig in (signature(v) for v in vals.elements()) if sig != "1")


def numbers(text: str, lang: str = "en") -> Counter:
    """Metindeki sayıların değerleri (tamsayı 1 hariç)."""
    if lang in SCALED:
        return _ja_numbers(text)
    if lang in SPACE_THOUSANDS:
        text = re.sub(r"(?<=\d)[ \u00a0\u202f](?=\d{3}(?!\d))", "", text)
    if lang in DECIMAL_COMMA:
        pat = r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?"
        conv = lambda s: s.replace(".", "").replace(",", ".")  # noqa: E731
    else:
        pat = r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?"
        conv = lambda s: s.replace(",", "")  # noqa: E731
    vals = Counter()
    for m in re.finditer(r"(?<![\w.,])(" + pat + r")(?![\w])", text):
        v = float(conv(m.group(1)))
        if v != 1.0:
            vals[round(v, 4)] += 1
    return vals


@dataclass
class LangCheck:
    lang: str
    problems: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


def load_translations(project) -> dict[str, dict]:
    d = Path(project.path) / "translations"
    out = {}
    for f in sorted(d.glob("*.yaml")) if d.is_dir() else []:
        raw = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        out[raw.get("lang", f.stem)] = raw
    return out


def _pairs(project, tr: dict):
    """(parça, bölüm, İngilizce, çeviri|None) dörtlüleri."""
    if project.long is not None and tr.get("long"):
        for s in project.long.segments:
            yield project.long.id, s.id, s.say, tr["long"].get(s.id)
    for sh in project.shorts:
        t = (tr.get("shorts") or {}).get(sh.id)
        if t and t.get("segs"):
            for s in sh.segments:
                yield sh.id, s.id, s.say, t["segs"].get(s.id)


def check(project, lang: str, tr: dict) -> LangCheck:
    res = LangCheck(lang)
    for piece, sid, en, tx in _pairs(project, tr):
        if not tx:
            res.missing.append(f"{piece}/{sid}")
            continue
        scaled = lang in SCALED
        a, b = _comparable(en, "en", scaled), _comparable(tx, lang, scaled)
        if a != b:
            lost = sorted((a - b).elements())
            extra = sorted((b - a).elements())
            res.problems.append(f"{piece}/{sid}: rakamlar tutmuyor (eksik {lost or '-'}, fazla {extra or '-'})")
    if project.long is not None and tr.get("title"):
        a = _comparable(project.long.title, "en", lang in SCALED)
        b = _comparable(tr["title"], lang, lang in SCALED)
        if a - b:
            res.problems.append(f"başlık: İngilizce başlıktaki rakam çeviride yok ({sorted((a - b).elements())})")
    if res.missing:
        res.problems.append(f"{len(res.missing)} bölüm çevrilmemiş (ilk: {res.missing[0]})")
    return res


SENTENCE_SPLIT = re.compile(r"(?<=[.!?¿¡।])\s+|(?<=[。？！])\s*")


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in SENTENCE_SPLIT.split(text.strip()) if s and s.strip()]


def _chunks(text: str, max_chars: int = CUE_CHARS) -> list[str]:
    sents = split_sentences(text)
    out = []
    for s in sents:
        while len(s) > max_chars:
            cut = s.rfind(" ", 0, max_chars)
            cut = cut if cut > 0 else max_chars
            out.append(s[:cut].strip())
            s = s[cut:].strip()
        if s:
            if out and len(out[-1]) + 1 + len(s) <= max_chars // 2:
                out[-1] += " " + s
            else:
                out.append(s)
    return out


def translated_srt(segments: list[dict], texts: dict[str, str], en_srt: str, lang: str = "") -> str:
    """İngilizce SRT'den bölüm başlangıçlarını bulur, her bölümün çevirisini o zaman aralığına karakter oranıyla yayar."""
    cues = _srt_cues(en_srt)
    if not cues:
        raise ValueError("İngilizce SRT boş")
    duration = cues[-1][1]
    spans = timeline_from_segments(segments, duration, en_srt)
    out = []
    n = 0
    for sp, seg in zip(spans, segments):
        text = texts.get(seg.get("id"))
        if not text:
            continue
        # bölümün son sesli anı: o bölüme düşen son İngilizce altyazının bitişi
        speech_end = max((b for a, b, _ in cues if sp.start <= a < sp.end), default=sp.end)
        parts = _chunks(text, CUE_CHARS_CJK if lang in SCALED else CUE_CHARS)
        total = sum(len(p) for p in parts) or 1
        t = sp.start
        span = max(0.5, min(sp.end, speech_end) - sp.start)
        for p in parts:
            d = span * len(p) / total
            n += 1
            out.append(f"{n}\n{_ts(t)} --> {_ts(t + d - 0.04)}\n{_two_lines(p)}\n")
            t += d
    return "\n".join(out)


def _seg_dicts(piece) -> list[dict]:
    return [{"id": s.id, "role": s.role, "say": s.say, "chapter": s.chapter} for s in piece.segments]


def find_en_srt(folder: Path, key: str) -> Path | None:
    for p in (folder / f"{key}-altyazi.en.srt", folder / f"{key}.srt", folder / f"{key}-altyazi.srt"):
        if p.is_file():
            return p
    return None


def build(project, folder: Path, long_key: str = "uzun-video") -> dict:
    """Paket klasörüne çeviri altyazılarını ve yerel.json'u yazar. Short anahtarı = Short kimliği."""
    folder = Path(folder)
    report = {"diller": {}, "yazilan": []}
    trs = load_translations(project)
    locs: dict[str, dict] = {}
    for lang, tr in trs.items():
        c = check(project, lang, tr)
        report["diller"][lang] = {"ok": c.ok, "sorunlar": c.problems, "eksik": len(c.missing)}
        number_errors = [p for p in c.problems if "rakamlar tutmuyor" in p or "başlık:" in p]
        if number_errors:
            continue   # rakamı yanlış çeviri hiçbir çıktıya girmez
        if project.long is not None and tr.get("title"):
            locs.setdefault(long_key, {})[lang] = {"title": tr["title"][:100],
                                                   "description": (tr.get("description") or "").strip()}
        for sh in project.shorts:
            t = (tr.get("shorts") or {}).get(sh.id) or {}
            if t.get("title"):
                locs.setdefault(sh.id, {})[lang] = {"title": t["title"][:100], "description": t.get("description", "")}
        targets = []
        if project.long is not None and tr.get("long"):
            targets.append((long_key, project.long, tr["long"]))
        for sh in project.shorts:
            t = (tr.get("shorts") or {}).get(sh.id) or {}
            if t.get("segs"):
                targets.append((sh.id, sh, t["segs"]))
        for key, piece, texts in targets:
            if any(texts.get(s.id) is None for s in piece.segments):
                continue
            en = find_en_srt(folder, key)
            if not en:
                report["diller"][lang]["sorunlar"].append(f"{key}: İngilizce SRT yok, {lang} altyazısı yazılmadı")
                continue
            out = folder / f"{key}-altyazi.{lang}.srt"
            out.write_text(translated_srt(_seg_dicts(piece), texts, en.read_text(encoding="utf-8"), lang), encoding="utf-8")
            report["yazilan"].append(out.name)
    for key, loc in locs.items():
        out = folder / f"{key}-yerel.json"
        out.write_text(json.dumps(loc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        report["yazilan"].append(out.name)
    return report


def render_markdown(project, report: dict) -> str:
    lines = [f"# Çeviri kontrolü: {project.id}", ""]
    if not report["diller"]:
        lines.append("Çeviri yok (`projects/<id>/translations/<dil>.yaml`).")
    for lang, r in report["diller"].items():
        state = "✅" if r["ok"] else ("⚠️" if not any("rakamlar" in p for p in r["sorunlar"]) else "❌")
        lines.append(f"## {state} {LANGS.get(lang, lang)} ({lang})")
        lines += [f"- {p}" for p in r["sorunlar"]] or ["- Rakamlar İngilizceyle aynı, bütün bölümler çevrilmiş."]
        lines.append("")
    lines += ["## Yazılan dosyalar", ""] + [f"- {f}" for f in report["yazilan"]] + [""]
    return "\n".join(lines)


def calistir(proje: str, dizin: str | None = None) -> int:
    from .script import load_project
    project = load_project(proje)
    folder = Path(dizin) if dizin else config.BUILD_DIR / project.id
    rep = build(project, folder)
    md = render_markdown(project, rep)
    (folder / "ceviri-kontrolu.md").write_text(md, encoding="utf-8")
    print(md)
    return 1 if any("rakamlar tutmuyor" in p for r in rep["diller"].values() for p in r["sorunlar"]) else 0
