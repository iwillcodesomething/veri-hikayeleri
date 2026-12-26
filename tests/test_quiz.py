"""Tahmin Short deneyi: quiz görseli ve geri sayım sesleri."""
import pytest

from hat.script import load_project
from hat.factcheck import check_project
from hat.v2.beats import Ctx, make_beat
from hat.v2.draw import background


def test_quiz_project_numbers_verified():
    rep = check_project(load_project("v2-tahmin-gunes"))
    assert rep.ok


def test_quiz_beat_draws_and_reveals():
    p = load_project("v2-tahmin-gunes")
    ctx = Ctx(p, 540, 960)
    for seg in (p.shorts[0].segments[0], p.shorts[0].segments[-1]):
        b = make_beat(seg.visual, ctx)
        c = background(540, 960).convert("RGBA")
        for t in (0.0, 0.5, 2.0, 4.6):
            b.draw(c, t, 4.7)


def test_quiz_needs_two_options():
    p = load_project("v2-tahmin-gunes")
    with pytest.raises(ValueError):
        make_beat({"type": "quiz", "options": ["A", "B", "C"]}, Ctx(p, 540, 960))


def test_countdown_ticks_align_with_scene_end():
    from types import SimpleNamespace
    from hat.v2.render import sfx_events
    seg = SimpleNamespace(visual={"type": "quiz", "options": ["a", "b"], "countdown": 3})
    tm = SimpleNamespace(start=0.0, end=4.7)
    ev = sfx_events(SimpleNamespace(segments=[seg]), [tm], None)
    ticks = [round(t, 2) for t, k in ev if k == "tick"]
    assert ticks == [1.7, 2.7, 3.7]
