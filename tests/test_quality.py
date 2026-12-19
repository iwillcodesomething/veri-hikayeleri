import pytest

from hat.quality import disclosure_decision, run_gate
from hat.script import load_project


@pytest.mark.parametrize("name", ["p01-solar", "p02-cities"])
def test_pilots_pass_prebuild_gate(name):
    gate = run_gate(load_project(name), built=None)
    assert gate.ok, gate.markdown()


def test_disclosure_flags():
    p = load_project("p01-solar")
    assert disclosure_decision(p)[0] is False
    p.raw["disclosure"]["realistic_synthetic_people"] = True
    assert disclosure_decision(p)[0] is True


def test_gate_catches_highlight_missing_from_chart():
    p = load_project("p01-solar")
    seg = next(s for s in p.long.segments if s.id == "leaders")
    seg.visual["top"]["n"] = 10  # Pakistan is 11th, so it would drop off the chart
    gate = run_gate(p, built=None)
    check = next(c for c in gate.checks if c.name.startswith("Vurgulanan"))
    assert not check.ok and "Pakistan" in check.detail
