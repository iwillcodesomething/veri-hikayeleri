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


def test_quiz_values_shown_and_counted_in_both_layouts():
    p = load_project("v2-tahmin-gunes")
    seg = next(s for s in p.shorts[0].segments if s.id == "t03")
    for w, h in ((540, 960), (960, 540)):
        b = make_beat(seg.visual, Ctx(p, w, h))
        assert b.shown == ["89.6", "39.8"]
        assert b._value_text(0, 0.0) == "89.6 TWh"      # Almanya sabit
        assert b._value_text(1, 5.0) == "39.8 TWh"      # Afrika sayarak gelir ve 39.8'de durur
        assert b._value_text(1, 0.3) != "39.8 TWh"
        c = background(w, h).convert("RGBA")
        b.draw(c, 0.6, 1.8)
    assert b.credits  # kaynak satırı görünür


def test_gate_accepts_quiz_hook_and_loop_only_for_quiz():
    src = open("hat/v2/build.py", encoding="utf-8").read()
    assert 'quiz = first.visual.get("type") == "quiz"' in src
    assert "loop = quiz and" in src
