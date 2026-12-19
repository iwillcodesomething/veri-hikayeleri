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
