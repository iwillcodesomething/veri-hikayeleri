"""V2: uzun video için 3 başlık + 3 küçük resim varyantı (YouTube Studio "Test & Compare" için hazır).

- Başlıklar: senaryodaki `long.title` + `title_options`. Yerel kurallarla puanlanır (mobilde kesilmeyen uzunluk, rakam,
  abartı sözcüğü, büyük harf, verideki dayanak `title_basis`, kanalın önceki başlıklarına benzerlik, başlık kalıbının bir
  önceki uzun videodan farklı olması); gizli beceri deposu varsa `hat viral` puanı da eklenir. İlk 3 seçilir.
- Küçük resimler: A = `thumbnail_long`; B ve C = senaryodaki `thumbnail_variants` ya da kendiliğinden, uzun videonun
  farklı türdeki bir sahnesinden (sayaç / harita / sıralama / çizgi…) ve sıradaki başlıktan kısa bir üst yazıyla. Her
  varyant birbirinden ve kanalın önceki küçük resimlerinden dHash ile yeterince farklı olmalı.

Hiçbir şey yüklenmez; çıktı `build/<id>/varyantlar/`.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import config
from .ozgunluk import (ALLOWED_CAPS, SENSATIONAL, THUMB_MIN_BITS, TITLE_MAX, hamming, load_registry, title_pattern,
                       title_similarity, words)

MOBILE_MAX = 60       # karakter: mobil ana sayfada kesilmeden görünen yaklaşık uzunluk
HARD_MAX = 70
AUTO_TYPES = ("counter", "map", "rank", "shares", "people", "milestones", "globe", "line", "slam", "scatter")
TEXT_VISUALS = {"counter", "slam"}   # sahnenin kendisi büyük yazı: üst yazı eklenmez (çakışır)
PATTERN_OF = {"counter": "big_number", "slam": "big_number", "map": "map", "globe": "map", "rank": "rank",
              "shares": "chart", "people": "chart", "line": "chart", "milestones": "before_after", "scatter": "chart"}
LETTERS = "ABC"


@dataclass
class TitleScore:
    title: str
    score: int
    pattern: str
    notes: list[str] = field(default_factory=list)


def score_title(title: str, project_raw: dict, previous: list[dict], viral: dict | None = None) -> TitleScore:
    notes = []
    s = 0
    n = len(title)
    if n <= MOBILE_MAX:
        s += 25
    elif n <= HARD_MAX:
        s += 10
        notes.append(f"{n} karakter: mobilde sonu kesilebilir")
    else:
        notes.append(f"{n} karakter: çok uzun")
    if re.search(r"\d", title):
        s += 15
    else:
        notes.append("rakam yok")
    sens = [w for w in words(title) if w in SENSATIONAL]
    basis = " ".join(project_raw.get("title_basis", {}) or {}).lower()
    if not sens:
        s += 15
    elif len(sens) == 1 and sens[0] in basis:
        s += 10
    else:
        notes.append("abartı sözcüğü: " + ", ".join(sens))
    caps = [w for w in re.findall(r"\b[A-Z]{3,}\b", title) if w not in ALLOWED_CAPS]
    if caps:
        s -= 10 * len(caps)
        notes.append("büyük harf: " + ", ".join(caps))
    backed = [k for k in (project_raw.get("title_basis") or {}) if k.lower() in title.lower()]
    if backed:
        s += 10
    elif project_raw.get("title_basis"):
        notes.append("title_basis'te dayanağı olan ifade yok")
    longs = [e for e in previous if e.get("kind") == "long" and e.get("project") != project_raw.get("id")]
    sim = max((title_similarity(title, e["title"]) for e in previous if e.get("project") != project_raw.get("id")),
              default=0.0)
    if sim < 0.5:
        s += 20
    elif sim < TITLE_MAX:
        s += 10
        notes.append(f"önceki bir başlığa %{100 * sim:.0f} benziyor")
    else:
        notes.append(f"önceki bir başlığa çok benziyor (%{100 * sim:.0f})")
    pat = title_pattern(title)
    if longs and longs[-1].get("title_pattern") == pat:
        notes.append(f"kalıp '{pat}' bir önceki uzun videoyla aynı")
    else:
        s += 15
    if viral:
        weak = [k["ad"] for k in viral.get("kontroller", []) if k.get("durum") in ("dikkat", "geliştirilebilir")
                and k.get("ozellik") not in ("aciklama_karakter", "etiket_sayisi")]
        s -= 5 * len(weak)
        if weak:
            notes.append("viral-ortak: " + ", ".join(weak))
    return TitleScore(title, max(0, s), pat, notes)


def rank_titles(project, previous: list[dict], use_viral: bool = True) -> list[TitleScore]:
    raw = project.raw
    cands = []
    for t in [project.long.title] + list(raw.get("title_options", []) or []):
        if t and t not in cands:
            cands.append(t)
    viral = None
    if use_viral:
        from .viral import puanla, puanla_yolu
        if puanla_yolu().is_file():
            viral = {t: puanla(t) for t in cands}
    scored = [score_title(t, raw, previous, (viral or {}).get(t)) for t in cands]
    return sorted(scored, key=lambda x: -x.score)


def _overlay(title: str) -> list[dict]:
    """Başlıktan en çok 2 satır, satır başına en çok 3 kelimelik üst yazı (rakam varsa rakamlı kısım)."""
    parts = [p.strip() for p in re.split(r"[:.?!]\s*", title) if p.strip()]
    pick = next((p for p in parts if re.search(r"\d", p)), parts[0] if parts else title)
    w = pick.upper().split()[:6]
    lines = [" ".join(w[:3]), " ".join(w[3:6])] if len(w) > 3 else [" ".join(w)]
    return [{"text": ln, "x": 0.30, "y": 0.30 + 0.17 * i, "size": 130 if i else 115, "w": 0.55,
             "color": "red" if i == len(lines) - 1 and len(lines) > 1 else "text"} for i, ln in enumerate(lines) if ln]


def thumbnail_specs(project, titles: list[TitleScore]) -> list[dict]:
    raw = project.raw
    specs = []
    base = raw.get("thumbnail_long")
    if base:
        specs.append({"source": "thumbnail_long", "pattern": raw.get("thumbnail_pattern", "chart"),
                      "visual": base.get("visual") or project.long.segments[0].visual,
                      "t": float(base.get("t", 9.0)), "overlay": base.get("overlay", [])})
    for v in raw.get("thumbnail_variants", []) or []:
        seg = next((s for s in project.long.segments if s.id == v.get("beat")), None)
        specs.append({"source": "thumbnail_variants", "pattern": v.get("pattern", "?"),
                      "visual": v.get("visual") or (seg.visual if seg else project.long.segments[0].visual),
                      "t": float(v.get("t", 9.0)), "overlay": v.get("overlay", [])})
    used = {json.dumps(s["visual"], sort_keys=True) for s in specs}
    alt_titles = [t.title for t in titles[1:]] or [project.long.title]
    i = 0
    for kind in AUTO_TYPES:
        for seg in project.long.segments:
            if seg.visual.get("type") != kind:
                continue
            key = json.dumps(seg.visual, sort_keys=True)
            if key in used:
                continue
            used.add(key)
            overlay = [] if kind in TEXT_VISUALS else _overlay(alt_titles[i % len(alt_titles)])
            specs.append({"source": f"otomatik ({seg.id})", "pattern": PATTERN_OF.get(kind, kind),
                          "visual": seg.visual, "t": 9.0, "overlay": overlay, "segment": seg.id})
            i += 1
            break
    return specs


def pick_distinct(hashes: list[int | None], previous: list[int], need: int = 3) -> list[int]:
    """Birbirinden ve önceki küçük resimlerden en az THUMB_MIN_BITS farklı olan ilk `need` varyantın sırası."""
    chosen: list[int] = []
    for i, h in enumerate(hashes):
        if h is None:
            continue
        if any(hamming(h, hashes[j]) < THUMB_MIN_BITS for j in chosen):
            continue
        if any(hamming(h, p) < THUMB_MIN_BITS for p in previous):
            continue
        chosen.append(i)
        if len(chosen) == need:
            break
    return chosen


GUIDE = """# Test & Compare: {title}

Başlık ve küçük resimler yüklenmedi; aşağıdakiler Studio'da elle seçilir (API'de A/B testi yok).

1. Studio → İçerik → videoyu aç → **Küçük resim** bölümünde **Test & Compare** (A/B testi).
2. `kucuk-resim-A.png`, `kucuk-resim-B.png`, `kucuk-resim-C.png` dosyalarını yükle. Kazananı YouTube izlenme süresine
   göre seçer (birkaç gün – 2 hafta).
3. Studio başlık testini de gösteriyorsa aşağıdaki 3 başlığı aynı sırayla ekle; göstermiyorsa 1 numarayı kullan.

## Başlıklar (puan sırası)

{titles}

## Küçük resimler

{thumbs}

Puan yereldir ve tıklanma oranını ölçmez; asıl sonuç Studio'daki testtir. Kazananı `docs/OLCUM-VE-KONU-SECIMI.md`'deki
deftere yaz ki sonraki konu seçiminde kullanılsın.
"""


def build_variants(project, out_dir: Path | None = None, render=None, use_viral: bool = True) -> dict:
    """3 başlık + 3 küçük resim. `render(visual, t, overlay, path)` testte değiştirilebilir."""
    from .ozgunluk import dhash
    if project.long is None:
        raise ValueError("Bu projede uzun video yok; varyantlar uzun video içindir.")
    out_dir = Path(out_dir or config.BUILD_DIR / project.id / "varyantlar")
    out_dir.mkdir(parents=True, exist_ok=True)
    registry = load_registry()
    titles = rank_titles(project, registry, use_viral)
    if render is None:
        from .config import THUMB
        from .v2.render import still

        def render(visual, t, overlay, path):
            return still(project, visual, THUMB, t, 9.0, path, overlay)
    specs = thumbnail_specs(project, titles)
    tmp = []
    for k, spec in enumerate(specs):
        p = out_dir / f"aday-{k}.png"
        render(spec["visual"], spec["t"], spec["overlay"], p)
        tmp.append((spec, p, dhash(p)))
    previous = [int(e["dhash"], 16) for e in registry if e.get("dhash") and e.get("project") != project.id]
    chosen = pick_distinct([h for _, _, h in tmp], previous)
    thumbs = []
    for letter, idx in zip(LETTERS, chosen):
        spec, p, h = tmp[idx]
        dest = out_dir / f"kucuk-resim-{letter}.png"
        p.replace(dest)
        thumbs.append({"dosya": dest.name, "kaynak": spec["source"], "kalip": spec["pattern"], "dhash": f"{h:016x}"})
    for _, p, _ in tmp:
        p.unlink(missing_ok=True)
    warnings = []
    if len(titles) < 3:
        warnings.append(f"Yalnız {len(titles)} başlık var: senaryoya title_options ile en az 3 başlık yaz.")
    if len(thumbs) < 3:
        warnings.append(f"Yalnız {len(thumbs)} yeterince farklı küçük resim çıktı: senaryoya thumbnail_variants ekle "
                        "(farklı sahne ya da kalıp).")
    result = {"proje": project.id, "basliklar": [t.__dict__ for t in titles[:3]], "kucuk_resimler": thumbs,
              "uyarilar": warnings}
    title_md = "\n".join(f"{i}. **{t.title}** (puan {t.score}, kalıp {t.pattern})"
                         + (f": {'; '.join(t.notes)}" if t.notes else "") for i, t in enumerate(titles[:3], 1))
    thumb_md = "\n".join(f"- {t['dosya']}: {t['kalip']} ({t['kaynak']})" for t in thumbs)
    guide = GUIDE.format(title=project.long.title, titles=title_md, thumbs=thumb_md)
    if warnings:
        guide += "\n## Uyarılar\n\n" + "\n".join(f"- {w}" for w in warnings) + "\n"
    (out_dir / "TEST-COMPARE.md").write_text(guide, encoding="utf-8")
    (out_dir / "basliklar.txt").write_text("\n".join(t.title for t in titles[:3]) + "\n", encoding="utf-8")
    (out_dir / "varyant.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return result


def calistir(proje: str) -> int:
    from .script import load_project
    project = load_project(proje)
    res = build_variants(project)
    out = config.BUILD_DIR / project.id / "varyantlar"
    print((out / "TEST-COMPARE.md").read_text(encoding="utf-8"))
    print("Klasör:", out)
    return 0 if not res["uyarilar"] else 2
