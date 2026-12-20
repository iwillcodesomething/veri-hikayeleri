"""Format V3: originality fingerprints, registry comparison, script rules, looks and the voice-intro slot."""
import copy
import json
import shutil

import numpy as np
import pytest
import soundfile as sf
from PIL import Image, ImageDraw

from hat import ozgunluk as oz
from hat.quality import Gate
from hat.script import Segment, load_project


def v3_project(name="v2-earth-peak"):
    """An existing V2 project upgraded in memory with every V3 field."""
    p = load_project(name)
    p.raw.update({
        "format": "v3", "family": "population", "hook_type": "timeline", "thumbnail_pattern": "map", "look": "bordo",
        "angle": {"thesis": "The peak is decided by births that already happened.",
                  "counterpoint": "Projections have missed before, in both directions."},
    })
    segs = p.long.segments
    segs.insert(len(segs) // 3, Segment("take-1", "take", "Our read: the turn is already locked in.", {"type": "slam",
                                                                                                         "lines": ["LOCKED IN"]}))
    segs.insert(len(segs) - 3, Segment("take-2", "take", "Our read: the open question is speed, not direction.",
                                       {"type": "slam", "lines": ["SPEED"]}))
    p.raw["open_loop"] = {"promise": segs[1].id, "payoff": segs[-2].id}
    for k, s in enumerate([s for s in segs if s.role not in ("take",)][:7]):
        s.chapter = s.chapter or f"Part {k}"
    for sh in p.shorts:
        sh.segments[-1].visual = dict(sh.segments[-1].visual, text="Full story: link below", button="WATCH")
    return p


def check(g, start):
    return next(c for c in g.checks if c.name.startswith(start))


def test_format_v3_uses_v2_engine():
    p = load_project("v2-earth-peak")
    assert p.v2 and not p.v3
    p.raw["format"] = "v3"
    assert p.v2 and p.v3


@pytest.mark.parametrize("title,pattern", [
    ("Why Do Germans Work Less?", "question"),
    ("Germany vs Turkey: Hours Worked", "versus"),
    ("How Long You'd Live If Born Elsewhere", "you"),
    ("How the Internet Ate the World", "question"),
    ("Where Your Salary Makes You Rich", "you"),
    ("45 Countries Live Longer Than America", "number_first"),
    ("South Korea is disappearing: 100 people, 13 grandchildren", "two_part"),
    ("The Day Earth Stops Growing", "statement"),
])
def test_title_pattern(title, pattern):
    assert oz.title_pattern(title) == pattern


def _img(path, kind):
    im = Image.new("RGB", (1280, 720), (10, 12, 20))
    d = ImageDraw.Draw(im)
    if kind == "left":
        d.rectangle((0, 0, 600, 720), fill=(250, 210, 60))
    else:
        d.ellipse((700, 100, 1200, 650), fill=(250, 60, 80))
    im.save(path)
    return path


def test_dhash_tells_same_from_different(tmp_path):
    a = _img(tmp_path / "a.png", "left")
    b = _img(tmp_path / "b.png", "left")
    c = _img(tmp_path / "c.png", "right")
    assert oz.hamming(oz.dhash(a), oz.dhash(b)) == 0
    assert oz.hamming(oz.dhash(a), oz.dhash(c)) >= oz.THUMB_MIN_BITS


def test_registry_flags_a_copy_of_an_earlier_video(tmp_path):
    p = load_project("v2-earth-peak")
    earlier = copy.deepcopy(p)
    earlier.id = "earlier-copy"
    reg_path = tmp_path / "kayit.json"
    oz.register(earlier, {}, reg_path)
    g = Gate()
    oz.registry_checks(g, p, registry=oz.load_registry(reg_path))
    assert not check(g, "v2-earth-peak: metin örtüşmesi").ok
    assert not check(g, "v2-earth-peak: açılış cümlesi yeni").ok
    assert not check(g, "v2-earth-peak: başlık önceki").ok


def test_registry_passes_against_the_published_videos():
    """The seeded registry (pilots, Korea, Earth) does not trip a different project's text and openings."""
    p = load_project("v2-korea")
    reg = [e for e in oz.load_registry(oz.config.DATA_DIR / "ozgunluk-kaydi.json") if e["project"] != "v2-korea"]
    assert reg, "seed registry missing"
    g = Gate()
    oz.registry_checks(g, p, registry=reg)
    assert check(g, "short-v2-korea: metin örtüşmesi").ok
    assert check(g, "short-v2-korea: açılış cümlesi yeni").ok


def test_registry_keeps_long_patterns_rotating():
    p = v3_project()
    reg = [e for e in oz.load_registry(oz.config.DATA_DIR / "ozgunluk-kaydi.json") if e["project"] != p.id]
    g = Gate()
    oz.registry_checks(g, p, registry=reg)
    assert check(g, "Küçük resim kalıbı son 2").ok          # map vs chart, chart
    assert check(g, "Kanca türü ve görsel tema").ok         # timeline/bordo vs number/gece
    p.raw["thumbnail_pattern"] = "chart"
    g = Gate()
    oz.registry_checks(g, p, registry=reg)
    assert not check(g, "Küçük resim kalıbı son 2").ok


def test_registry_thumbnail_near_duplicate(tmp_path):
    p = v3_project()
    a = _img(tmp_path / "old.png", "left")
    new = _img(tmp_path / "new.png", "left")
    other = copy.deepcopy(p)
    other.id = "old"
    reg_path = tmp_path / "k.json"
    oz.register(other, {other.long.id: a}, reg_path)
    g = Gate()
    oz.registry_checks(g, p, {p.long.id: new}, registry=oz.load_registry(reg_path))
    assert not check(g, f"{p.long.id}: küçük resim").ok


def test_register_is_idempotent(tmp_path):
    p = load_project("v2-earth-peak")
    path = tmp_path / "k.json"
    oz.register(p, {}, path)
    oz.register(p, {}, path)
    entries = oz.load_registry(path)
    assert len(entries) == len(p.pieces())
    assert json.loads(path.read_text())["videos"][0]["ngrams"]


def test_content_checks_require_angle_and_commentary():
    p = load_project("v2-earth-peak")
    p.raw["format"] = "v3"
    g = Gate()
    oz.content_checks(g, p)
    assert not check(g, "Özgün açı").ok
    assert not check(g, "Kendi yorumumuz").ok
    assert not check(g, "Açık döngü").ok
    p = v3_project()
    g = Gate()
    oz.content_checks(g, p)
    bad = [c for c in g.checks if not c.ok and not c.warn_only]
    assert not bad, g.markdown()


def test_expert_persona_and_shouting_titles_are_caught():
    p = v3_project()
    p.long.segments[2].say = "As a doctor, I can tell you this is the number that matters."
    p.shorts[0].title = "SHOCKING collapse of everything"
    g = Gate()
    oz.content_checks(g, p)
    assert not check(g, "Anlatıcı uzman").ok
    assert not check(g, f"{p.shorts[0].id}: başlıkta").ok


def test_shorts_must_point_to_the_long_video():
    p = v3_project()
    p.shorts[0].segments[-1].visual = {"type": "endcard"}
    g = Gate()
    oz.content_checks(g, p)
    assert not check(g, "Short'lar uzun videoya").ok


def test_sensitive_family_adds_not_advice_and_suggests_voice():
    p = v3_project()
    p.raw["family"] = "health"
    assert oz.NOT_ADVICE in oz.describe_v3(p)
    g = Gate()
    oz.content_checks(g, p)
    c = check(g, "Para/sağlık konusu: Ekrem")
    assert not c.ok and c.warn_only and g.ok


def test_long_timing_checks():
    p = v3_project()
    g = Gate()
    oz.long_timing_checks(g, p, {"duration": 11 * 60, "chapters": [(0, "a"), (120, "b"), (240, "c"), (500, "d")],
                                   "shots": [3.0, 4.0, 9.5]})
    assert check(g, "Son kart").ok
    assert check(g, "Uzun video 9–16 dk").ok
    assert not check(g, "Hiçbir bölüm").ok          # c runs 260 s
    g = Gate()
    oz.long_timing_checks(g, p, {"duration": 8 * 60, "chapters": [(0, "a")], "shots": [3.0, 2.0]})
    assert not check(g, "Uzun video 9–16 dk").ok and not check(g, "Son kart").ok


def test_voice_intro_is_optional(tmp_path):
    p = v3_project()
    src = p.path
    shutil.copytree(src, tmp_path / "proj")
    p.path = tmp_path / "proj"
    p.raw["voice_intro"] = {"say": "I'm Ekrem. I look at open data so you do not have to."}
    n = len(p.long.segments)
    assert oz.apply_voice_intro(p, p.long) is False and len(p.long.segments) == n
    (p.path / "ses").mkdir()
    sf.write(p.path / "ses" / "giris.wav", (np.sin(np.linspace(0, 900, 48000)) * 0.2).astype(np.float32), 24000)
    assert oz.apply_voice_intro(p, p.long) is True
    seg = p.long.segments[1]
    assert seg.role == "intro" and seg.visual["audio_file"].endswith("giris.wav")
    assert oz.apply_voice_intro(p, p.long) is False  # not twice
    from hat.v2.render import load_voice
    a = load_voice(seg.visual["audio_file"], 24000)
    assert a.dtype == np.float32 and abs(len(a) / 24000 - 2.0) < 0.05 and abs(np.abs(a).max() - 0.89) < 0.01


def test_looks_switch_and_restore():
    from hat.v2 import style
    base = style.C["bg_top"]
    assert style.apply_look("bordo") == "bordo" and style.C["bg_top"] != base
    assert style.apply_look("nope") == "gece" and style.C["bg_top"] == base


def test_looks_draw_frames():
    from hat.v2 import style
    from hat.v2.beats import Ctx, make_beat
    from hat.v2.draw import background
    p = load_project("v2-korea")
    for name in style.LOOKS:
        style.apply_look(name)
        ctx = Ctx(p, 270, 480)
        b = make_beat(p.shorts[0].segments[0].visual, ctx)
        canvas = background(270, 480).convert("RGBA")
        b.draw(canvas, 1.0, 3.0)
    style.apply_look(None)


def test_v2_gate_runs_v3_groups(tmp_path, monkeypatch):
    """The production gate adds the V3 groups for a format: v3 project and drops V2's 8–12 min window."""
    from hat.v2.build import description, run_gate_v2
    monkeypatch.setenv("HAT_OZGUNLUK", str(tmp_path / "bos.json"))
    p = v3_project()
    thumb = tmp_path / "t.png"
    Image.new("RGB", (1280, 720), (30, 30, 30)).save(thumb)
    covers = {}
    for k, sh in enumerate(p.shorts):
        covers[sh.id] = _img(tmp_path / f"c{k}.png", "left" if k == 0 else "right")
    built = {"long": {"shots": [3.0] * 200 + [9.0], "chapters": [(i * 100, f"c{i}") for i in range(7)],
                      "duration": 11 * 60, "width": 1920, "height": 1080, "audio": True, "lufs": -14.0,
                      "sync": 0.1, "thumb": str(thumb)},
             "shorts": [{"id": sh.id, "beats": [3.0] * 10, "duration": 40.0, "width": 1080, "height": 1920,
                         "audio": True, "lufs": -14.0, "sync": 0.1, "cover": str(covers[sh.id])} for sh in p.shorts]}
    g = run_gate_v2(p, built)
    names = [c.name for c in g.checks]
    assert "Süre 8–12 dk" not in names
    assert any(n.startswith("Uzun video 9–16 dk") for n in names)
    assert any(c.group.startswith("6. Özgünlük — proje içi") for c in g.checks)
    assert check(g, "Short kapakları").ok is False  # c1 and c2 are the same picture
    assert "Our take: The peak is decided" in description(p, p.long)
