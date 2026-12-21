"""V6 topluluk ve yorum taslakları."""
from __future__ import annotations

import json
import urllib.parse

from hat import topluluk
from hat.script import Piece, Project, Segment
from hat.yayin import google
from tests.test_yayin import client


def proj(raw=None):
    segs = [Segment("a", "hook", "No numbers here. The US spends $12,434 per person on health.", {"type": "slam"})]
    return Project("demo", None, raw or {"family": "health", "angle": {"thesis": "More money does not buy years."}},
                   {}, Piece("demo", "long", segs, title="45 Countries Outlive America"), [])


def test_distractors_keep_format_and_years():
    d = topluluk.distractors("12,434", "x")
    assert len(d) == 3 and all("," in x for x in d) and "12,434" not in d
    y = topluluk.distractors("2084", "x")
    assert all(1800 <= int(v) <= 2200 for v in y) and "2084" not in y
    assert topluluk.distractors("10.29", "s") == topluluk.distractors("10.29", "s")  # kararlı


def test_drafts_poll_and_pinned():
    d = topluluk.drafts(proj())
    p = d["anket"]
    assert p["answer"] == "12,434" and p["answer"] in p["options"] and len(set(p["options"])) == 4
    assert "___" in p["question"] and "12,434" not in d["yarin"]
    assert d["sabit_yorum"].startswith("Our take: More money")
    md = topluluk.render_markdown(proj(), d)
    assert "Hiçbiri gönderilmedi" in md and "Sabit yorum" in md


def test_manual_poll_wins():
    raw = {"poll": {"question": "Q?", "options": ["a", "b"], "answer": "a", "sentence": "a is a."}}
    assert topluluk.drafts(proj(raw))["anket"]["question"] == "Q?"


def test_classify():
    assert topluluk.classify("Check my channel www.x.com") == "istenmeyen"
    assert topluluk.classify("That's not true, Japan is 84.") == "duzeltme"
    assert topluluk.classify("Why does Korea fall so fast?") == "soru"
    assert topluluk.classify("Great video, love the charts") == "ovgu"
    assert topluluk.classify("hmm") == "diger"


class FakeComments(google.Transport):
    def request(self, method, url, headers, body):
        if url == google.TOKEN_URL:
            return google.Response(200, {}, json.dumps({"access_token": "erisim", "expires_in": 3600}).encode())
        assert method == "GET"
        u = urllib.parse.urlparse(url)
        if u.path.endswith("/channels"):
            return google.Response(200, {}, json.dumps({"items": [{"id": "UCme"}]}).encode())
        if u.path.endswith("/commentThreads"):
            def th(i, text, author="UCx", replies=()):
                return {"id": i, "snippet": {"videoId": "v1", "topLevelComment": {"snippet": {
                    "textOriginal": text, "authorDisplayName": "A", "authorChannelId": {"value": author},
                    "publishedAt": "2026-12-20T10:00:00Z", "likeCount": 1}}},
                    "replies": {"comments": [{"snippet": {"authorChannelId": {"value": r}}} for r in replies]}}
            return google.Response(200, {}, json.dumps({"items": [
                th("t1", "Why is Japan so high?"), th("t2", "Wrong number for Italy", replies=("UCme",)),
                th("t3", "sub4sub"), th("t4", "Our own pinned comment", author="UCme")]}).encode())
        raise AssertionError(url)


def test_read_comments(tmp_path):
    rows = topluluk.read_comments(client(FakeComments()))
    by = {r["id"]: r for r in rows}
    assert set(by) == {"t1", "t2", "t3"}
    assert by["t1"]["tur"] == "soru" and by["t1"]["taslak"]
    assert by["t2"]["cevaplandi"] and by["t2"]["taslak"] is None
    assert by["t3"]["tur"] == "istenmeyen" and by["t3"]["taslak"] is None
    md = topluluk.write_comments(rows, tmp_path).read_text()
    assert md.index("Düzeltme") < md.index("Soru") and "gönderilmedi" in md
