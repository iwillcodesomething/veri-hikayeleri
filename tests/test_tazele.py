"""V8 tazeleme: değişen veriyle eskiyen rakamlar, güncelleme satırı, deneme/gerçek uygulama."""
from __future__ import annotations

import datetime as dt
import json
import urllib.parse

from hat import tazele
from hat.factcheck import ClaimResult
from hat.script import Piece, Project, Segment
from hat.yayin import google
from tests.test_yayin import client


def proj():
    claims = {"pop": {"dataset": "d", "entity": "World", "year": 2024, "column": "pop", "scale": 1e9, "shown": "8.16"},
              "peak": {"kind": "assert", "says": "Peak after 2080", "expr": "a > 2080", "vars": {}}}
    segs = [Segment("a", "hook", "We are 8.16 billion.", {"type": "slam"})]
    return Project("demo", None, {"datasets": ["d"]}, claims, Piece("demo", "long", segs, title="Earth at 8.16"), [])


def fake_check(new_pop, peak_ok=True):
    def check(cid, c, claims=None):
        if cid == "pop":
            ok = abs(new_pop - 8.16e9) < 0.005e9
            return ClaimResult(cid, "8.16", new_pop, ok, "" if ok else "veri farklı", "Gapminder")
        return ClaimResult(cid, "Peak after 2080", 1.0 if peak_ok else 0.0, peak_ok, "", "Gapminder")
    return check


def test_stale_and_note(monkeypatch):
    monkeypatch.setattr(tazele, "check_claim", fake_check(8.21e9, peak_ok=False))
    monkeypatch.setattr(tazele, "dataset_age", lambda today: {"d": 45})
    data = tazele.build([proj()], dt.date(2027, 1, 5), registry=[{"project": "demo"}])
    row = data["projeler"][0]
    assert row["yayinda"] and {s["iddia"] for s in row["eskiyen"]} == {"pop", "peak"}
    pop = next(s for s in row["eskiyen"] if s["iddia"] == "pop")
    assert pop["yeni"] == "8.21"
    assert row["not"].startswith("Data update (2027-01-05)") and "8.16 → 8.21" in row["not"]
    md = tazele.render_markdown(data)
    assert "30 günden eski" in md and "artık doğru değil" in md


def test_all_fresh(monkeypatch):
    monkeypatch.setattr(tazele, "check_claim", fake_check(8.16e9))
    monkeypatch.setattr(tazele, "dataset_age", lambda today: {})
    data = tazele.build([proj()], dt.date(2027, 1, 5), registry=[])
    assert data["projeler"][0]["not"] is None and "bütün rakamlar" in tazele.render_markdown(data)


class FakeVideos(google.Transport):
    def __init__(self):
        self.puts = []

    def request(self, method, url, headers, body):
        if url == google.TOKEN_URL:
            return google.Response(200, {}, json.dumps({"access_token": "erisim", "expires_in": 3600}).encode())
        if method == "PUT":
            self.puts.append((urllib.parse.urlparse(url).query, json.loads(body)))
            return google.Response(200, {}, b"{}")
        raise AssertionError(url)


def test_plan_and_apply(monkeypatch):
    data = {"projeler": [{"basliklar": ["Earth at 8.16"], "not": "Data update (2027-01-05): x."},
                         {"basliklar": ["Other"], "not": None}]}
    vids = [{"id": "V1", "snippet": {"title": "Earth at 8.16", "description": "Old.", "categoryId": "27"}},
            {"id": "V2", "snippet": {"title": "Other", "description": "z"}}]
    plan = tazele.plan_updates(data, vids)
    assert [p["video"] for p in plan] == ["V1"]
    fake = FakeVideos()
    assert tazele.apply_updates(client(fake), plan, real=False, log=lambda s: None) == [] and not fake.puts
    assert tazele.apply_updates(client(fake), plan, real=True, log=lambda s: None) == ["V1"]
    q, body = fake.puts[0]
    assert "part=snippet" in q and body["snippet"]["description"].startswith("Data update (2027-01-05)")
    assert body["snippet"]["title"] == "Earth at 8.16" and body["snippet"]["categoryId"] == "27"
    # aynı satır zaten varsa yeniden eklenmez
    vids[0]["snippet"]["description"] = "Data update (2027-01-05): x.\n\nOld."
    assert tazele.plan_updates(data, vids) == []
