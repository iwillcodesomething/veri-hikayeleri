"""V1 izlenme eğrisi analizi: sahte Analytics ile, Google'a bağlanmadan."""
from __future__ import annotations

import json
import urllib.parse

import yaml

from hat.yayin import google, tutma
from hat.yayin.cli import run
from tests.test_yayin import client


def curve(kind):
    """100 noktalı eğri. Short: 3. sn civarı sert düşüş; uzun: %40'ta düşüş ve %70'te tekrar izleme."""
    pts = []
    w = 1.0
    for i in range(1, 101):
        r = i / 100
        if kind == "short":
            w = 1.0 if i < 10 else (0.55 if i == 10 else w - 0.004)
        else:
            if i == 40:
                w -= 0.12
            elif i == 70:
                w += 0.08
            else:
                w -= 0.004
        pts.append([r, round(w, 3), 0.3 if kind == "short" else 0.6])
    return pts


class FakeAnalytics(google.Transport):
    def __init__(self, empty=False, engaged=None):
        self.empty = empty
        self.engaged = engaged
        self.calls = []

    def _json(self, obj):
        return google.Response(200, {}, json.dumps(obj).encode())

    def request(self, method, url, headers, body):
        self.calls.append((method, url))
        assert method in ("GET", "POST")
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
        if url == google.TOKEN_URL:
            return self._json({"access_token": "erisim", "expires_in": 3600})
        assert method == "GET", "eğri analizi yalnız okur"
        if url.endswith("/channels") or "/channels?" in url:
            return self._json({"items": [{"snippet": {"title": "Curvelore"}, "statistics": {},
                                          "contentDetails": {"relatedPlaylists": {"uploads": "UUx"}}}]})
        if "/playlistItems" in url:
            return self._json({"items": [{"contentDetails": {"videoId": v}} for v in ("L1", "S1")]})
        if "/videos" in url:
            return self._json({"items": [
                {"id": "L1", "snippet": {"title": "Mini Long Title"}, "contentDetails": {"duration": "PT10M"}},
                {"id": "S1", "snippet": {"title": "Mini short #shorts"}, "contentDetails": {"duration": "PT30S"}}]})
        if url.startswith(google.ANALYTICS):
            if q["metrics"] == "views,engagedViews":
                if self.engaged is None:   # ölçü okunamıyor: eski davranış (eğri) sürer
                    return google.Response(400, {}, b'{"error": {"errors": [{"reason": "badRequest"}]}}')
                return self._json({"columnHeaders": [{"name": n} for n in ("video", "views", "engagedViews")],
                                   "rows": [["S1", 900, self.engaged]]})
            if q.get("dimensions") == "video":
                return self._json({"columnHeaders": [{"name": "video"}, {"name": "views"}],
                                   "rows": [] if self.empty else [["L1", 400], ["S1", 900]]})
            if q.get("dimensions") == "elapsedVideoTimeRatio":
                kind = "short" if q["filters"] == "video==S1" else "long"
                assert q["metrics"] == "audienceWatchRatio,relativeRetentionPerformance"
                return self._json({"columnHeaders": [{"name": n} for n in
                                                     ("elapsedVideoTimeRatio", "audienceWatchRatio",
                                                      "relativeRetentionPerformance")],
                                   "rows": curve(kind)})
        raise AssertionError(url)


def projects(tmp_path):
    d = tmp_path / "projects" / "mini"
    d.mkdir(parents=True)
    segs = [{"id": f"s{i}", "role": role, "chapter": f"Ch {i}" if i % 2 == 0 else None,
             "say": f"Sentence number {i} has some words here. Another sentence follows {i}."}
            for i, role in enumerate(["hook", "context", "build", "context", "turn", "take", "payoff", "close"])]
    raw = {"id": "mini", "format": "v3", "datasets": [], "claims": {},
           "long": {"title": "Mini Long Title", "segments": segs},
           "shorts": [{"id": "short-1", "title": "Mini short #shorts",
                       "segments": [{"id": "h", "role": "hook", "say": "Ten words in the hook. Then more."}]}]}
    (d / "script.yaml").write_text(yaml.safe_dump(raw))
    return tmp_path / "projects"


def test_collect_maps_drops_to_script_and_writes_rules(tmp_path):
    fake = FakeAnalytics()
    data = tutma.collect(client(fake), projects_dir=projects(tmp_path))
    vids = {v["id"]: v for v in data["videolar"]}
    assert vids["S1"]["hold"] is not None and vids["S1"]["hold"] < 0.8
    long = vids["L1"]
    assert long["project"] == "mini/long"
    assert long["drops"] and any(abs(d["sn"] - 240) < 1 for d in long["drops"])
    d40 = next(d for d in long["drops"] if abs(d["sn"] - 240) < 1)
    assert d40["rol"] and d40["cumle"]
    assert long["rewatches"] and abs(long["rewatches"][0]["sn"] - 420) < 1
    text = "\n".join(data["kurallar"])
    assert "Short kancası" in text
    assert "En sert uzun video düşüşü" in text
    paths = tutma.write(data, tmp_path / "out")
    md = paths[0].read_text()
    assert "Bir sonraki senaryo için kurallar" in md and "Düşüş 4:00" in md
    assert all(m == "GET" for m, u in fake.calls if u != google.TOKEN_URL)


def test_short_opening_is_judged_by_stay_rate_not_curve(tmp_path):
    """Eğri kaydıranları içermez; kalma okunabiliyorsa Short açılışı kuralı ondan çıkar."""
    zayif = "\n".join(tutma.collect(client(FakeAnalytics(engaged=150)), projects_dir=projects(tmp_path))["kurallar"])
    assert "Short açılışı kaydırılıyor: 1/1" in zayif and "%17 kaldı" in zayif and "Short kancası" not in zayif
    iyi = tutma.collect(client(FakeAnalytics(engaged=700)), projects_dir=tmp_path / "projects")
    assert any("Short açılışları tutuyor" in r for r in iyi["kurallar"])
    assert "Kalma (kaydırmayanlar): %78" in tutma.render_markdown(iyi)


def test_no_data_does_not_crash(tmp_path):
    data = tutma.collect(client(FakeAnalytics(empty=True)), projects_dir=tmp_path)
    assert data["videolar"] == []
    assert "Henüz eğri verisi yok" in data["kurallar"][0]
    assert "kurallar" in tutma.render_markdown(data)


def test_timeline_uses_srt_when_given():
    segs = [{"id": "a", "role": "hook", "say": "Alpha beta gamma delta."},
            {"id": "b", "role": "build", "say": "Echo foxtrot golf hotel."}]
    srt = "1\n00:00:00,000 --> 00:00:02,000\nAlpha beta gamma delta.\n\n2\n00:00:07,500 --> 00:00:09,000\nEcho foxtrot golf hotel.\n"
    spans = tutma.timeline_from_segments(segs, 10, srt)
    assert spans[1].start == 7.5
    assert tutma.timeline_from_segments(segs, 10)[1].start == 5.0


def test_cli_without_credentials(monkeypatch, tmp_path, capsys):
    for n in google.ENV_NAMES:
        monkeypatch.delenv(n, raising=False)
    import argparse
    ns = argparse.Namespace(yayin_cmd="tutma", gun=28, cikti=str(tmp_path), en_cok=5, paket=[])
    assert run(ns) == 3
    assert "EĞRİ ALINAMADI" in capsys.readouterr().out


def test_timeline_same_opening_twice_stays_in_order():
    segs = [{"id": "a", "say": "In 1800, life expectancy was low."}, {"id": "b", "say": "Other words here."},
            {"id": "c", "say": "In 1800, life expectancy at birth again."}]
    srt = ("1\n00:00:01,000 --> 00:00:02,000\nIn 1800, life expectancy was low.\n\n"
           "2\n00:00:04,000 --> 00:00:05,000\nOther words here.\n\n"
           "3\n00:00:08,000 --> 00:00:09,000\nIn 1800, life expectancy at birth again.\n")
    assert [s.start for s in tutma.timeline_from_segments(segs, 10, srt)] == [1.0, 4.0, 8.0]


def test_short_bekletme_ve_kapanis_oranlari():
    """28.12: 8. sn / 3. sn (cevap bekletiliyor mu) ve son 3 sn'de kalan; uzun videoda hesaplanmaz."""
    from hat.yayin import tutma
    pts = [(i / 100, 1.0 if i <= 20 else 0.6 if i <= 88 else 0.3, None) for i in range(1, 101)]
    a = tutma.analyze(tutma.Analysis("x", "Baslik", "short", 25, 100, points=pts))
    assert a.middle == 0.6 and a.outro == 0.5
    assert tutma.analyze(tutma.Analysis("y", "Uzun", "long", 600, 100, points=pts)).middle is None
