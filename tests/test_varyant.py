"""V2 başlık + küçük resim varyantları."""
from __future__ import annotations

import json

from PIL import Image, ImageDraw

from hat import varyant
from hat.script import Piece, Project, Segment

PREV = [{"project": "p01", "piece": "p01", "kind": "long", "title": "Solar Just Passed Wind. Nuclear Is Next.",
         "title_pattern": "statement", "dhash": "0000000000000000"}]


def project(n_titles=3):
    segs = [Segment("h", "hook", "Hook.", {"type": "counter", "to": 5}),
            Segment("m", "build", "Map.", {"type": "map", "column": "x"}),
            Segment("r", "build", "Rank.", {"type": "rank", "items": []}),
            Segment("l", "build", "Line.", {"type": "line", "series": []})]
    raw = {"id": "demo", "title_options": ["Why 45 Countries Outlive America",
                                           "America Spends More, Dies Sooner",
                                           "The $12,000 Gap"][:n_titles - 1],
           "title_basis": {"Outlive America": ["c1"]},
           "thumbnail_long": {"visual": {"type": "line", "series": []}, "overlay": [{"text": "X", "y": 0.3}]}}
    long = Piece("demo", "long", segs, title="45 Countries Outlive America While Spending Less")
    return Project("demo", None, raw, {}, long, [])


def test_score_title_rules():
    raw = project().raw
    good = varyant.score_title("45 Countries Outlive America", raw, PREV)
    bad = varyant.score_title("SHOCKING Insane Collapse of Everything You Know About Health Spending Today Now", raw,
                              PREV)
    assert good.score > bad.score
    assert any("büyük harf" in n for n in bad.notes) and any("abartı" in n for n in bad.notes)
    same = varyant.score_title("Solar Just Passed Wind. Nuclear Is Next.", {"id": "x"}, PREV)
    assert any("çok benziyor" in n for n in same.notes)


def test_rank_titles_no_viral():
    ranked = varyant.rank_titles(project(), PREV, use_viral=False)
    assert len(ranked) == 3 and ranked[0].score >= ranked[-1].score


def test_pick_distinct_skips_near_duplicates():
    hashes = [0x0, 0x1, 0xFFFF, 0xFFFFFFFF0000, None, 0xFFFFFFFFFFFFFFFF]
    chosen = varyant.pick_distinct(hashes, previous=[])
    assert chosen[0] == 0 and 1 not in chosen and len(chosen) == 3
    assert 0 not in varyant.pick_distinct(hashes, previous=[0x3])


def _fake_render(visual, t, overlay, path):
    im = Image.new("L", (128, 72), 0)
    d = ImageDraw.Draw(im)
    kind = visual.get("type")
    if kind == "line":
        d.polygon([(0, 72), (128, 0), (128, 72)], fill=255)
    elif kind == "counter":
        d.rectangle([0, 0, 64, 72], fill=255)
    elif kind == "map":
        for x in range(0, 128, 16):
            d.rectangle([x, 0, x + 7, 72], fill=255)
    else:
        d.rectangle([0, 0, 128, 36], fill=255)
    im.save(path)
    return path


def test_build_variants_writes_three_and_three(tmp_path, monkeypatch):
    monkeypatch.setattr(varyant, "load_registry", lambda: PREV)
    res = varyant.build_variants(project(), tmp_path, render=_fake_render, use_viral=False)
    assert [t["dosya"] for t in res["kucuk_resimler"]] == ["kucuk-resim-A.png", "kucuk-resim-B.png",
                                                            "kucuk-resim-C.png"]
    assert res["kucuk_resimler"][0]["kaynak"] == "thumbnail_long"
    assert res["kucuk_resimler"][1]["kalip"] == "big_number"
    assert not list(tmp_path.glob("aday-*.png"))
    guide = (tmp_path / "TEST-COMPARE.md").read_text()
    assert "Test & Compare" in guide and len((tmp_path / "basliklar.txt").read_text().splitlines()) == 3
    assert json.loads((tmp_path / "varyant.json").read_text())["uyarilar"] == []


def test_build_variants_warns_when_short_of_titles(tmp_path, monkeypatch):
    monkeypatch.setattr(varyant, "load_registry", lambda: [])
    res = varyant.build_variants(project(n_titles=1), tmp_path, render=_fake_render, use_viral=False)
    assert any("başlık" in w for w in res["uyarilar"])
