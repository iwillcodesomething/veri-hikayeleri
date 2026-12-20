"""Format V2: script, fact check, every beat type, captions and generated audio."""
import numpy as np
from PIL import Image

from hat.factcheck import check_project, evaluate
from hat.script import load_project
from hat.tts import Line
from hat.v2 import audio
from hat.v2.beats import BEATS, Ctx, make_beat
from hat.v2.captions import chunk, words_for
from hat.v2.draw import background


def test_korea_script_loads_and_checks():
    p = load_project("v2-korea")
    assert p.v2 and p.long is None and len(p.shorts) == 1
    rep = check_project(p)
    assert rep.ok, rep.markdown()


def test_lowest_rank_is_strict_and_un_only():
    p = load_project("v2-korea")
    c = dict(p.claims["kor_lowest_2023"])
    assert evaluate(c, p.claims) == 1.0
    c.pop("where")  # Hong Kong (a territory) ties at 0.72 → no longer a clean #1
    assert evaluate(c, p.claims) > 1.0


def test_every_beat_type_draws_small_frames():
    p = load_project("v2-korea")
    ctx = Ctx(p, 270, 480)
    used = set()
    for seg in p.shorts[0].segments:
        b = make_beat(seg.visual, ctx)
        for t in (0.0, 1.0, 4.0):
            canvas = background(270, 480).convert("RGBA")
            b.draw(canvas, t, 3.0)
            sc, dx, dy = b.camera(t, 3.0)
            assert sc >= 1.0
        used.add(seg.visual["type"])
    assert used <= set(BEATS) and len(used) >= 6


def test_people_ends_on_claimed_number():
    p = load_project("v2-korea")
    ctx = Ctx(p, 270, 480)
    b = make_beat(p.shorts[0].segments[0].visual, ctx)
    assert b.to_shown == "13" and round(b.to) == 13


def test_caption_chunks_are_short():
    words = words_for([Line("At today's birth rate, 100 adults have 36 children.", 0.0, 3.0)])
    assert words[0].start == 0.0 and abs(words[-1].end - 3.0) < 1e-6
    assert any(w.emph for w in words if "36" in w.text)
    for g in chunk(words):
        assert len(g) <= 3 and len(" ".join(w.text for w in g)) <= 18 or len(g) == 1


def test_generated_audio_is_clean():
    m = audio.music(4.0)
    assert m.shape == (4 * audio.SR, 2) and np.isfinite(m).all() and np.abs(m).max() < 1.0
    for k in ("whoosh", "impact", "riser", "tick"):
        s = audio.sfx(k)
        assert np.isfinite(s).all() and np.abs(s).max() < 1.5
    v = np.sin(np.linspace(0, 200, 24000 * 2)).astype(np.float32) * 0.3
    out = audio.mix(v, 24000, 2.5, [(0.0, "impact"), (1.0, "whoosh")])
    assert out.shape == (int(2.5 * audio.SR), 2) and np.abs(out).max() <= 0.981
    assert "CC0" in audio.LICENSE


def test_earth_peak_checks_and_long_rules():
    p = load_project("v2-earth-peak")
    rep = check_project(p)
    assert rep.ok, rep.markdown()
    assert p.long is not None and len(p.shorts) == 3
    chapters = [s for s in p.long.segments if s.chapter]
    assert len(chapters) >= 5
    for s in chapters[1:]:
        first = s.sentences()[0]
        assert any(ch.isdigit() for ch in first) or first.rstrip().endswith("?"), s.id


def test_new_count_kinds():
    p = load_project("v2-earth-peak")
    assert evaluate(p.claims["n_peaked_by_2024"], p.claims) == 43
    assert evaluate(p.claims["n_smaller_2100"], p.claims) == 81


def test_landscape_beats_draw():
    p = load_project("v2-earth-peak")
    ctx = Ctx(p, 480, 270)
    kinds = set()
    for seg in p.long.segments:
        if seg.visual["type"] in kinds and seg.visual["type"] not in ("map",):
            continue
        b = make_beat(seg.visual, ctx)
        for t in (0.0, 2.0, 9.0):
            canvas = background(480, 270).convert("RGBA")
            b.draw(canvas, t, 6.0)
        kinds.add(seg.visual["type"])
    assert {"map", "shares", "milestones"} <= kinds
