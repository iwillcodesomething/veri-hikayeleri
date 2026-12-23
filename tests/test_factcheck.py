import pytest

from hat.factcheck import check_claim, check_project, evaluate, safe_eval
from hat.script import load_project, numbers_in


def test_safe_eval_arithmetic_and_logic():
    assert safe_eval("(b - a) / a * 100", {"a": 2, "b": 3}) == 50
    assert safe_eval("x > 1 and y < 2", {"x": 2, "y": 1}) is True


@pytest.mark.parametrize("expr", ["__import__('os')", "a.__class__", "open('x')", "[1, 2]"])
def test_safe_eval_rejects_code(expr):
    with pytest.raises(Exception):
        safe_eval(expr, {"a": 1})


def test_numbers_extracted_with_commas_and_decimals():
    assert numbers_in("In 2025 it made 2,779 TWh, or 8.7 percent.") == ["2025", "2779", "8.7"]


def test_rounding_tolerance():
    ok = check_claim("x", {"dataset": "owid_energy", "entity": "World", "year": 2025,
                           "column": "solar_share_elec", "shown": "8.7"})
    assert ok.ok
    bad = check_claim("x", {"dataset": "owid_energy", "entity": "World", "year": 2025,
                            "column": "solar_share_elec", "shown": "8.9"})
    assert not bad.ok


def test_floor_claim_means_more_than():
    base = {"kind": "derived", "expr": "b / a", "floor": True, "vars": {
        "a": {"dataset": "owid_energy", "entity": "World", "year": 2000, "column": "solar_electricity"},
        "b": {"dataset": "owid_energy", "entity": "World", "year": 2025, "column": "solar_electricity"}}}
    assert check_claim("x", {**base, "shown": "2,700"}).ok
    assert not check_claim("x", {**base, "shown": "3,000"}).ok


def test_uncovered_number_is_reported(tmp_path):
    p = load_project("tests/fixtures/mini")
    p.long.segments[0].say += " It grew 999 times."
    rep = check_project(p)
    assert any(n == "999" for _, _, n in rep.uncovered)
    assert not rep.ok


@pytest.mark.parametrize("name", ["p01-solar", "p02-cities"])
def test_pilots_fully_verified(name):
    rep = check_project(load_project(name))
    assert rep.ok, rep.markdown()


def test_share_kind_weights_by_population():
    from hat import factcheck as F
    c = {"kind": "share", "dataset": "gapminder_fasttrack", "year": 2023, "where": "un_state > 0 and tfr > 0",
         "cond": "tfr < 2.1"}
    v = F.evaluate(c)
    assert 50 < v < 80
    c["cond"] = "tfr < 0"
    assert F.evaluate(c) == 0.0


def test_wmean_kind_is_population_weighted():
    from hat import factcheck as F
    c = {"kind": "wmean", "dataset": "gapminder_fasttrack", "year": 2023, "column": "lex", "where": "un_state > 0"}
    v = F.evaluate(c)
    assert 70 < v < 76  # population-weighted mean life expectancy, close to the world figure (74.0)


def test_total_kind_sums_an_expression():
    from hat import factcheck as F
    c = {"kind": "total", "dataset": "gapminder_fasttrack", "year": 2023, "where": "un_state > 0 and pop > 0",
         "needs": ["pop"], "expr": "pop / 1000000000"}
    assert 7.5 < F.evaluate(c) < 8.5  # billions of people in UN member states


def test_span_rank_ascending_ranks_biggest_fall_first():
    up = evaluate({"kind": "span_rank", "dataset": "gapminder_work", "entity": "South Korea", "column": "hours",
                   "start": 2000, "end": 2024})
    down = evaluate({"kind": "span_rank", "dataset": "gapminder_work", "entity": "South Korea", "column": "hours",
                     "start": 2000, "end": 2024, "ascending": True})
    assert down == 1 and up > 1
