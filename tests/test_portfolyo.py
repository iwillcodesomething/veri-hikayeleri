"""Fiverr portföy örnekleri: rakamlar veriyle tutuyor, kanal adı yok, paylar 100'e tamamlanıyor."""
import pytest

from hat.factcheck import check_project
from hat.script import load_project

PROJECTS = ["pf-a-yasam", "pf-b-tanitim", "pf-c-rapor"]


@pytest.mark.parametrize("name", PROJECTS)
def test_portfolio_facts(name):
    rep = check_project(load_project(name))
    assert rep.ok, rep.markdown()


@pytest.mark.parametrize("name", PROJECTS)
def test_portfolio_has_no_channel_name(name):
    p = load_project(name)
    assert p.raw.get("portfolio") is True
    for piece in p.pieces():
        end = piece.segments[-1].visual
        assert end["type"] == "endcard" and "name" in end
        assert "Curvelore" not in str(p.raw)


def test_shares_rest_fills_to_100():
    from hat.v2.beats import Ctx, make_beat
    p = load_project("pf-c-rapor")
    spec = next(s.visual for s in p.long.segments if s.visual["type"] == "shares")
    beat = make_beat(spec, Ctx(p, 1920, 1080))
    for _, parts in beat.rows:
        assert abs(sum(v for _, _, v in parts) - 100) < 1e-6


def test_client_palette():
    from hat.v2.style import C, apply_look
    assert apply_look({"base": "grafit", "red": "#ff6a00"}) == "ozel"
    assert C["red"] == (255, 106, 0)
    apply_look(None)
