"""V4 kanal düzeni: deneme yazmaz, --gercek yalnız eksikleri kurar."""
from __future__ import annotations

import json
import urllib.parse

from hat.yayin import duzen, google
from tests.test_yayin import client

REG = [{"title": "45 Countries Outlive America", "family": "health", "kind": "long"},
       {"title": "Solar Just Passed Wind", "family": "energy", "kind": "long"}]


class FakeChannel(google.Transport):
    def __init__(self, with_energy_list=True):
        self.calls = []
        self.lists = [{"id": "PLe", "snippet": {"title": "Old name", "description": "x\n\n[curvelore:energy]"}}] \
            if with_energy_list else []
        self.items = {"PLe": ["E1"]}

    def _j(self, obj):
        return google.Response(200, {}, json.dumps(obj).encode())

    def request(self, method, url, headers, body):
        self.calls.append((method, url, body))
        u = urllib.parse.urlparse(url)
        q = dict(urllib.parse.parse_qsl(u.query))
        if url == google.TOKEN_URL:
            return self._j({"access_token": "erisim", "expires_in": 3600})
        if u.path.endswith("/channels"):
            return self._j({"items": [{"snippet": {"title": "C"}, "statistics": {},
                                       "contentDetails": {"relatedPlaylists": {"uploads": "UU"}}}]})
        if u.path.endswith("/playlistItems") and method == "GET":
            if q["playlistId"] == "UU":
                return self._j({"items": [{"contentDetails": {"videoId": v}} for v in ("H1", "E1", "S1", "S2")]})
            return self._j({"items": [{"contentDetails": {"videoId": v}} for v in self.items.get(q["playlistId"], [])]})
        if u.path.endswith("/videos"):
            def v(i, t, d, desc=""):
                return {"id": i, "snippet": {"title": t, "description": desc}, "contentDetails": {"duration": d},
                        "status": {"privacyStatus": "public"}}
            return self._j({"items": [v("H1", "45 Countries Outlive America", "PT12M"),
                                      v("E1", "Solar Just Passed Wind", "PT9M"),
                                      v("S1", "Japan lives 7 years longer #shorts", "PT40S", "Hi.\n\nMore."),
                                      v("S2", "Solar short #shorts", "PT30S", "Full story: https://youtu.be/E1xxxxxxxxx")]})
        if u.path.endswith("/playlists") and method == "GET":
            return self._j({"items": self.lists})
        if u.path.endswith("/playlists") and method == "POST":
            return self._j({"id": "PLnew"})
        if u.path.endswith("/playlistItems") and method == "POST":
            return self._j({"id": "item"})
        raise AssertionError(url)


def test_plan_and_dry_run_writes_nothing(tmp_path):
    fake = FakeChannel()
    assert duzen.run(client(fake), REG, tmp_path) == 0
    assert not [c for c in fake.calls if c[0] == "POST" and c[1] != google.TOKEN_URL]
    plan = json.loads((tmp_path / "kanal-duzeni.json").read_text())
    assert [c["family"] for c in plan["create"]] == ["health"]
    assert [a["video_id"] for a in plan["add"]] == ["H1"]          # E1 zaten enerji listesinde
    assert [s["video_id"] for s in plan["short_links"]] == ["S1", "S2"]  # S2'nin bağlantısı uzun videoya gitmiyor
    md = (tmp_path / "kanal-duzeni.md").read_text()
    assert "Health and life, in data" in md and "Sabitle" in md and "kanala yazılmadı" in md


def test_real_creates_missing_and_adds(tmp_path):
    fake = FakeChannel(with_energy_list=False)
    duzen.run(client(fake), REG, tmp_path, real=True)
    posts = [c for c in fake.calls if c[0] == "POST" and c[1] != google.TOKEN_URL]
    lists = [json.loads(b) for m, u, b in posts if "/playlists?" in u]
    items = [json.loads(b) for m, u, b in posts if "/playlistItems?" in u]
    assert {x["snippet"]["title"] for x in lists} == {"Health and life, in data", "The energy transition, in data"}
    assert all("[curvelore:" in x["snippet"]["description"] for x in lists)
    assert {x["snippet"]["resourceId"]["videoId"] for x in items} == {"H1", "E1"}


def test_pinned_comment_from_package(tmp_path):
    (tmp_path / "uzun-video-yukleme-metni.txt").write_text(
        "BAŞLIK\n45 Countries Outlive America\n\nAÇIKLAMA\nIntro.\n\nOur take: money alone does not buy years.\n\n"
        "ETİKETLER\na\n")
    vids = [duzen.Video("H1", "45 Countries Outlive America", "long", "", "public", "health")]
    c = duzen.comments_from_packages([tmp_path], vids)
    assert c["H1"].startswith("Our take: money alone does not buy years.") and "surprise" in c["H1"]


def test_short_link_prefers_same_project_and_never_guesses():
    reg = [{"title": "Earth Long", "family": "population", "project": "earth", "kind": "long"},
           {"title": "Cities Long", "family": "population", "project": "cities", "kind": "long"},
           {"title": "Cities short one #shorts", "family": "population", "project": "cities", "kind": "short"}]
    vids = [duzen.Video("E", "Earth Long", "long", "", "public", "population", "earth"),
            duzen.Video("C", "Cities Long", "long", "", "public", "population", "cities"),
            duzen.Video("s1", "Cities short one #shorts", "short", "", "public", "population", "cities"),
            duzen.Video("s2", "Unknown short #shorts", "short", "", "public", None, None)]
    plan = duzen.make_plan(vids, [])
    links = {x["video_id"]: x for x in plan.short_links}
    assert links["s1"]["oneri"] == "C" and links["s1"]["neden"] == "aynı proje"
    assert links["s2"]["oneri"] is None
    assert "elle seç" in duzen.render_markdown(plan, vids, {})
    assert duzen._registry_entry("Cities short one, renamed #shorts", reg)["project"] == "cities"
