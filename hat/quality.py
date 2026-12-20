"""Quality gate: checks a video must pass before it is offered for upload.

Covers the risks named in the roadmap: wrong numbers, repetitive/templated
content (YouTube's "inauthentic content" rule), missing narrative arc, AI
disclosure, and technical upload requirements.
"""
from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import config
from .factcheck import check_project
from .script import Project, load_project, word_count


@dataclass
class Check:
    group: str
    name: str
    ok: bool
    detail: str = ""
    warn_only: bool = False


@dataclass
class Gate:
    checks: list[Check] = field(default_factory=list)

    def add(self, *a, **k):
        self.checks.append(Check(*a, **k))

    @property
    def ok(self) -> bool:
        return all(c.ok or c.warn_only for c in self.checks)

    def markdown(self) -> str:
        out = [f"# Kalite kapısı: {'GEÇTİ ✅' if self.ok else 'KALDI ❌'}", ""]
        group = None
        for c in self.checks:
            if c.group != group:
                group = c.group
                out += ["", f"## {group}", ""]
            mark = "✅" if c.ok else ("⚠️" if c.warn_only else "❌")
            out.append(f"- {mark} **{c.name}**" + (f": {c.detail}" if c.detail else ""))
        return "\n".join(out) + "\n"


def _ngrams(text: str, n: int = 6) -> set[tuple[str, ...]]:
    w = re.findall(r"[a-z0-9']+", text.lower())
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


def _signature(project: Project) -> list[str]:
    return [f"{s.role}:{s.visual['type']}" for s in project.long.segments]


def other_projects(project: Project) -> list[Project]:
    out = []
    for d in sorted(config.PROJECTS_DIR.glob("*/script.yaml")):
        if d.parent.resolve() == project.path.resolve():
            continue
        try:
            p = load_project(d.parent)
            if p.long is not None:  # V2 Shorts-only projects have no long video to compare
                out.append(p)
        except Exception:  # noqa: BLE001 - a broken sibling should not block this gate
            continue
    return out


def disclosure_decision(project: Project) -> tuple[bool, str]:
    d = project.raw.get("disclosure", {})
    reasons = [k for k in ("realistic_synthetic_people", "real_person_likeness_or_voice", "altered_real_events",
                           "realistic_synthetic_scenes") if d.get(k)]
    if reasons:
        return True, "Gerekli: Studio'da 'Altered or synthetic content' = Yes (" + ", ".join(reasons) + ")"
    return False, ("Gerekmiyor: gerçekçi olmayan grafik animasyon, yapay zekâ destekli senaryo ve sentetik anlatıcı "
                   "sesi (gerçek bir kişiyi taklit etmiyor). Studio'da 'Altered or synthetic content' = No.")


def run_gate(project: Project, built: dict | None) -> Gate:
    g = Gate()
    # 1. Sources
    rep = check_project(project)
    bad = [r for r in rep.results if not r.ok]
    g.add("1. Kaynak doğrulama", "Senaryodaki her rakam veriyle eşleşiyor", not bad and not rep.uncovered,
          f"{len(rep.results)} iddia kontrol edildi" + (f"; hatalı: {[r.id for r in bad]}" if bad else "")
          + (f"; kaynaksız rakam: {rep.uncovered[:5]}" if rep.uncovered else ""))
    from .data import load_sources
    src = load_sources()
    lic = [ds for ds in project.datasets if ds not in src or not src[ds].get("license")]
    g.add("1. Kaynak doğrulama", "Veri setleri açık lisanslı ve kayıtlı", not lic, ", ".join(
        f"{ds}: {src[ds]['license']}" for ds in project.datasets if ds in src))
    from .data import load_manifest
    man = load_manifest()["files"]
    unrecorded = [ds for ds in project.datasets if not any(v["dataset"] == ds for v in man.values())]
    g.add("1. Kaynak doğrulama", "İndirme kaydı (SHA-256) var", not unrecorded, ", ".join(unrecorded))

    from .config import LONG, SHORT
    from .scenes import make_scene
    missing_hl = []
    for piece in project.pieces():
        for seg in piece.segments:
            hl = seg.visual.get("highlight") or []
            if seg.visual["type"] == "bars" and hl:
                sc = make_scene(seg.visual, project, LONG if piece.kind == "long" else SHORT)
                shown = {it["entity"] for it in sc.items}
                missing_hl += [f"{piece.id}/{seg.id}: {e}" for e in hl if e not in shown]
    g.add("1. Kaynak doğrulama", "Vurgulanan (anlatımda adı geçen) her ülke grafikte görünüyor", not missing_hl,
          ", ".join(missing_hl))

    # 2. Repetition / templating
    long = project.long
    types = [s.visual["type"] for s in long.segments]
    run, worst = 1, 1
    for a, b in zip(types, types[1:]):
        run = run + 1 if a == b else 1
        worst = max(worst, run)
    g.add("2. Tekrar ve şablon", "Aynı görsel tür art arda en fazla 3 kez", worst <= 3, f"en uzun seri {worst}")
    g.add("2. Tekrar ve şablon", "En az 5 farklı görsel tür", len(set(types)) >= 5, f"{len(set(types))} tür: {sorted(set(types))}")
    me = _ngrams(" ".join(s.say for s in long.segments))
    for other in other_projects(project):
        sig = difflib.SequenceMatcher(None, _signature(project), _signature(other)).ratio()
        g.add("2. Tekrar ve şablon", f"Yapı benzerliği / {other.id}", sig < 0.6, f"oran {sig:.2f} (sınır 0.60)")
        them = _ngrams(" ".join(s.say for s in other.long.segments))
        j = len(me & them) / max(1, len(me | them))
        g.add("2. Tekrar ve şablon", f"Metin örtüşmesi / {other.id}", j < 0.03, f"6-gram Jaccard {j:.3f} (sınır 0.03)")
        o1 = " ".join(long.segments[0].say.split()[:8]).lower()
        o2 = " ".join(other.long.segments[0].say.split()[:8]).lower()
        g.add("2. Tekrar ve şablon", f"Açılış cümlesi farklı / {other.id}", o1 != o2)

    # 3. Narrative arc
    roles = [s.role for s in long.segments]
    g.add("3. Anlatı yayı", "Kanca ile açılıyor", roles[0] == "hook", roles[0])
    hook_words = len(long.segments[0].say.split())
    g.add("3. Anlatı yayı", "Kanca ilk ~15 saniyede biter", hook_words <= 45, f"{hook_words} kelime")
    g.add("3. Anlatı yayı", "Soru ilk 3 bölümde soruluyor", "question" in roles[:3])
    g.add("3. Anlatı yayı", "Gelişme bölümleri var (≥3)", sum(r in ("context", "build") for r in roles) >= 3)
    g.add("3. Anlatı yayı", "Dönüm noktası var", "turn" in roles)
    g.add("3. Anlatı yayı", "Sonuç (cevap) var", "payoff" in roles)
    g.add("3. Anlatı yayı", "Çekince / sınırlılık söyleniyor", "caveat" in roles,
          "verinin sınırını dürüstçe söylemek güven ve özgünlük sağlar", warn_only=True)
    g.add("3. Anlatı yayı", "Kapanışla bitiyor", roles[-1] == "close", roles[-1])
    if "turn" in roles and "payoff" in roles:
        g.add("3. Anlatı yayı", "Sıra: soru → dönüm → sonuç", roles.index("question") < roles.index("turn") <= roles.index("payoff")
              if "question" in roles else False)
    wc = word_count(long)
    g.add("3. Anlatı yayı", "Uzun video kelime sayısı 1.100–1.900", 1100 <= wc <= 1900, f"{wc} kelime")
    for sh in project.shorts:
        swc = word_count(sh)
        g.add("3. Anlatı yayı", f"{sh.id}: 60–140 kelime ve kanca ile açılış", 60 <= swc <= 140 and sh.segments[0].role == "hook",
              f"{swc} kelime")

    # 4. Disclosure
    need, text = disclosure_decision(project)
    g.add("4. Yapay zekâ açıklaması", "Karar verildi", True, text)
    g.add("4. Yapay zekâ açıklaması", "Gerçekçi sentetik insan / ses klonu yok",
          not need or project.raw.get("disclosure", {}).get("acknowledged", False))

    # 5. Technical (after build)
    if built:
        lng = built["long"]
        g.add("5. Teknik", "Uzun video 8–12 dk", 480 <= lng["duration"] <= 720, f"{lng['duration'] / 60:.1f} dk")
        g.add("5. Teknik", "Uzun video 1920×1080, 30 fps, AAC ses", lng["width"] == 1920 and lng["height"] == 1080
              and lng["audio"], f"{lng['width']}×{lng['height']}")
        g.add("5. Teknik", "Ses yüksekliği −14 LUFS ±1.5", abs(lng["lufs"] + 14) <= 1.5, f"{lng['lufs']:.1f} LUFS")
        g.add("5. Teknik", "Altyazı süreyi aşmıyor", lng["srt_end"] <= lng["duration"] + 0.1,
              f"son altyazı {lng['srt_end']:.1f} sn / video {lng['duration']:.1f} sn")
        g.add("5. Teknik", "Altyazı-konuşma senkronu ≤ 0,25 sn (sessizlik analizi)",
              lng.get("sync", 0) <= 0.25, f"en büyük sapma {lng.get('sync', 0) * 1000:.0f} ms")
        ch = built["chapters"]
        ch_ok = len(ch) >= 3 and ch[0][0] == 0 and all(b[0] - a[0] >= 10 for a, b in zip(ch, ch[1:]))
        g.add("5. Teknik", "Bölümler (chapters) YouTube kurallarına uygun", ch_ok, f"{len(ch)} bölüm")
        for sh in built["shorts"]:
            ok = 15 <= sh["duration"] <= 60 and sh["width"] == 1080 and sh["height"] == 1920 and sh.get("sync", 0) <= 0.25
            g.add("5. Teknik", f"{sh['id']}: dikey 1080×1920, 15–60 sn", ok, f"{sh['duration']:.1f} sn, {sh['lufs']:.1f} LUFS, senkron {sh.get('sync', 0) * 1000:.0f} ms")
        g.add("5. Teknik", "Küçük resimler 1280×720 ve < 2 MB", built["thumbs_ok"], f"{built['thumb_count']} varyant")
    return g


def write(gate: Gate, path: Path) -> None:
    path.write_text(gate.markdown(), encoding="utf-8")
