"""Yayın aracı testleri. Google'a bağlanılmaz: FakeGoogle API'nin davranışını taklit eder."""
from __future__ import annotations

import datetime as dt
import json
import subprocess
import urllib.parse
from pathlib import Path

import pytest
import yaml

from hat.yayin import google, paket, rapor, tasima, yukle
from hat.yayin.cli import add_parsers, run

SRT = "1\n00:00:00,000 --> 00:00:02,000\nHello\n"
LONG_TEXT = """BAŞLIK
The Day Earth Stops Growing

YEDEK BAŞLIKLAR
Humanity Peaks in 2084

AÇIKLAMA
First paragraph.

Chapters
0:00 Intro

ETİKETLER
world population, 2084, demographics
"""


def short_text(n):
    return f"BAŞLIK\nShort number {n} #shorts\n\nAÇIKLAMA\nShort {n} intro.\n\nSources here.\nETİKETLER\npopulation, data\n"


@pytest.fixture
def pkg(tmp_path):
    d = tmp_path / "2026-12-20-test"
    d.mkdir()
    (d / "uzun-video.mp4").write_bytes(b"L" * 2500)
    (d / "uzun-video-kucuk-resim.png").write_bytes(b"\x89PNG" + b"0" * 100)
    (d / "uzun-video-altyazi.en.srt").write_text(SRT)
    (d / "uzun-video-yukleme-metni.txt").write_text(LONG_TEXT)
    for n, name in ((1, "peak"), (2, "billions")):
        key = f"short-{n}-{name}"
        (d / f"{key}.mp4").write_bytes(b"S" * 700)
        (d / f"{key}-kapak.png").write_bytes(b"\x89PNG" + b"1" * 50)
        (d / f"{key}-altyazi.en.srt").write_text(SRT)
        (d / f"{key}-yukleme-metni.txt").write_text(short_text(n))
    return d


class FakeGoogle(google.Transport):
    """Token, sürdürülebilir yükleme, küçük resim, altyazı, okuma ve Analytics uç noktaları."""

    def __init__(self, existing=None, fail_chunk_once=False, thumb_status=200, token_status=200,
                 scopes=google.SCOPES, analytics_enabled=True):
        self.scopes = scopes
        self.channel_id = "UCtest"  # tests/conftest.py: data/kanallar.json yerine ana=UCtest, global=UCglobal
        self.analytics_enabled = analytics_enabled
        self.calls = []
        self.uploads = {}  # oturum → {"body", "data", "total"}
        self.videos = {}
        self.existing = existing or {}
        self.fail_chunk_once = fail_chunk_once
        self.thumb_status = thumb_status
        self.token_status = token_status
        self.n = 0

    def _json(self, status, obj, headers=None):
        return google.Response(status, headers or {}, json.dumps(obj).encode())

    def request(self, method, url, headers, body):
        self.calls.append((method, url, dict(headers), body))
        u = urllib.parse.urlparse(url)
        q = dict(urllib.parse.parse_qsl(u.query))
        if url == google.TOKEN_URL:
            if self.token_status != 200:
                return self._json(self.token_status, {"error": "invalid_grant"})
            return self._json(200, {"access_token": "erisim", "expires_in": 3600})
        if url.startswith(google.TOKENINFO):
            assert q["access_token"] == "erisim"
            return self._json(200, {"scope": " ".join(self.scopes)})
        assert headers.get("Authorization") == "Bearer erisim"
        path = u.path
        if path.endswith("/upload/youtube/v3/videos") and method == "POST":
            sid = f"https://upload.example/oturum/{len(self.uploads)}"
            self.uploads[sid] = {"body": json.loads(body), "data": b"",
                                 "total": int(headers["X-Upload-Content-Length"])}
            return google.Response(200, {"location": sid}, b"")
        if url.startswith("https://upload.example/oturum/"):
            up = self.uploads[url]
            rng = headers["Content-Range"]
            if rng.startswith("bytes */"):  # Google: hiç bayt gelmediyse Range başlığı yok
                return google.Response(308, {"range": f"bytes=0-{len(up['data']) - 1}"} if up["data"] else {}, b"")
            if self.fail_chunk_once:
                self.fail_chunk_once = False
                return google.Response(503, {}, b"")
            start = int(rng.split()[1].split("-")[0])
            assert start == len(up["data"])
            up["data"] += body
            if len(up["data"]) < up["total"]:
                return google.Response(308, {"range": f"bytes=0-{len(up['data']) - 1}"}, b"")
            self.n += 1
            vid = f"vid{self.n}"
            self.videos[vid] = up
            return self._json(200, {"id": vid, **up["body"]})
        if path.endswith("/thumbnails/set"):
            if self.thumb_status != 200:
                return self._json(self.thumb_status, {"error": {"errors": [{"reason": "forbidden"}]}})
            self.videos[q["videoId"]]["thumb"] = body
            return self._json(200, {"items": []})
        if path.endswith("/upload/youtube/v3/captions"):
            assert b"Hello" in body and b'"videoId"' in body
            vid = json.loads(body.split(b"\r\n\r\n", 1)[1].split(b"\r\n", 1)[0])["snippet"]["videoId"]
            self.videos[vid]["caption"] = True
            return self._json(200, {"id": "cap1"})
        if path.endswith("/youtube/v3/channels"):
            return self._json(200, {"items": [{"id": self.channel_id, "snippet": {"title": "Curvelore"},
                                               "statistics": {"subscriberCount": "12", "viewCount": "3400",
                                                              "videoCount": "9"},
                                               "contentDetails": {"relatedPlaylists": {"uploads": "UUx"}}}]})
        if path.endswith("/youtube/v3/playlistItems"):
            items = [{"snippet": {"title": t, "resourceId": {"videoId": v}}, "contentDetails": {"videoId": v}}
                     for t, v in self.existing.items()]
            return self._json(200, {"items": items})
        if path.endswith("/youtube/v3/videos") and method == "GET":
            if "processingDetails" in q["part"]:
                return self._json(200, {"items": [{"processingDetails": {"processingStatus": "succeeded"}}]})
            return self._json(200, {"items": [
                {"id": "a1", "snippet": {"title": "Long one", "publishedAt": "2026-12-20T00:00:00Z"},
                 "contentDetails": {"duration": "PT8M9S"}, "statistics": {"viewCount": "900"},
                 "status": {"privacyStatus": "public"}},
                {"id": "b2", "snippet": {"title": "Short one #shorts", "publishedAt": "2026-12-20T00:00:00Z"},
                 "contentDetails": {"duration": "PT19S"}, "statistics": {"viewCount": "2500"},
                 "status": {"privacyStatus": "public"}}]})
        if url.startswith(google.ANALYTICS):
            if not self.analytics_enabled:
                return self._json(403, {"error": {"errors": [{"reason": "accessNotConfigured"}], "message": "off"}})
            if "dimensions" not in q:
                return self._json(200, {"columnHeaders": [{"name": "views"}], "rows": [[10]]})
            if q["metrics"] == "views,engagedViews":
                return self._json(200, {"columnHeaders": [{"name": n} for n in ("video", "views", "engagedViews")],
                                        "rows": [["a1", 800, 700], ["b2", 2400, 1080]]})
            if q.get("dimensions") == "video":
                return self._json(200, {"columnHeaders": [{"name": n} for n in ("video",) + rapor.METRICS],
                                        "rows": [["a1", 800, 2400, 180, 37.0, 5, 20, 2, 1],
                                                 ["b2", 2400, 600, 15, 78.0, 9, 80, 5, 3]]})
            if q.get("dimensions") == "day":
                return self._json(200, {"columnHeaders": [{"name": "day"}, {"name": "views"},
                                                          {"name": "subscribersGained"}, {"name": "subscribersLost"}],
                                        "rows": [["2026-12-18", 1000, 6, 1], ["2026-12-19", 2200, 8, 0]]})
            if q.get("dimensions") == "elapsedVideoTimeRatio":
                return self._json(200, {"columnHeaders": [{"name": "elapsedVideoTimeRatio"},
                                                          {"name": "audienceWatchRatio"}],
                                        "rows": [[0.01, 1.0], [0.06, 0.62], [0.16, 0.81], [0.5, 0.4]]})
        raise AssertionError(f"beklenmeyen istek: {method} {url}")


def client(fake):
    return google.Client(google.Credentials("id", "gizli", "yenile"), transport=fake, sleep=lambda s: None)


# ------------------------------------------------------------ paket okuma ve denetim

def test_parse_upload_text():
    m = paket.parse_upload_text(LONG_TEXT)
    assert m["title"] == "The Day Earth Stops Growing"
    assert m["alt_titles"] == ["Humanity Peaks in 2084"]
    assert m["description"].startswith("First paragraph.") and "0:00 Intro" in m["description"]
    assert m["tags"] == ["world population", "2084", "demographics"]


def test_discover_orders_long_first_and_finds_files(pkg):
    items = paket.discover(pkg, use_probe=False)
    assert [i.key for i in items] == ["uzun-video", "short-1-peak", "short-2-billions"]
    long = items[0]
    assert long.kind == "long" and long.thumb.name == "uzun-video-kucuk-resim.png"
    assert items[1].thumb.name == "short-1-peak-kapak.png" and items[1].srt.name.endswith(".srt")


def test_discover_build_layout(tmp_path):
    (tmp_path / "render").mkdir()
    (tmp_path / "render" / "v2-earth-peak.mp4").write_bytes(b"x")
    (tmp_path / "kucuk-resim.png").write_bytes(b"x")
    (tmp_path / "uzun-video.srt").write_text(SRT)
    (tmp_path / "uzun-video-yukleme-metni.txt").write_text(LONG_TEXT)
    (it,) = paket.discover(tmp_path, use_probe=False)
    assert it.video.name == "v2-earth-peak.mp4" and it.thumb.name == "kucuk-resim.png" and it.srt


def test_validate_ok_and_errors(pkg):
    items = paket.discover(pkg, use_probe=False)
    errors, _ = paket.validate(items)
    assert errors == []
    items[0].title = "x" * 101
    items[1].description = "uses <b>html</b>"
    items[2].video = None
    errors, _ = paket.validate(items)
    assert any("101 karakter" in e for e in errors)
    assert any("'<'" in e for e in errors)
    assert any("video dosyası yok" in e for e in errors)


def test_validate_probe_rules(pkg):
    items = paket.discover(pkg, use_probe=False)
    items[0].info = {"width": 1080, "height": 1920, "duration": 400}
    items[1].info = {"width": 1080, "height": 1920, "duration": 200}
    errors, _ = paket.validate(items)
    assert any("uzun video yatay" in e for e in errors) and any("en çok 180" in e for e in errors)


def test_tags_counting_and_trim():
    assert paket.tags_length(["a b", "cd"]) == 3 + 2 + 2 + 1
    tags = [f"tag number {i:03d}" for i in range(60)]
    keep, dropped = paket.fit_tags(tags + ["x"])
    assert paket.tags_length(keep) <= 500 and dropped and "x" in dropped


def test_schedule_v2_and_together(pkg):
    items = paket.discover(pkg, use_probe=False)
    start = paket.parse_time("2026-12-23T02:00")
    assert start == dt.datetime(2026, 12, 22, 23, 0, tzinfo=dt.timezone.utc)
    plan = {e.item.key: e for e in paket.schedule(items, start, "v2")}
    assert plan["short-1-peak"].publish_at == start
    assert plan["uzun-video"].publish_at == start + dt.timedelta(hours=48)
    assert plan["short-2-billions"].publish_at == start + dt.timedelta(hours=72)
    assert all(e.privacy == "private" for e in plan.values())
    v3 = {e.item.key: e.publish_at for e in paket.schedule(items, start, "v3")}
    longs = [i.key for i in items if i.kind == "long"]
    shorts = [i.key for i in items if i.kind == "short"]
    assert all(v3[k] == start for k in longs)
    assert sorted(v3[k] for k in shorts) == [start + dt.timedelta(days=n) for n in range(1, len(shorts) + 1)]
    together = paket.schedule(items, start, "birlikte")
    assert {e.publish_at for e in together} == {start}
    unscheduled = paket.schedule(items, None, privacy="unlisted")
    assert all(e.publish_at is None and e.privacy == "unlisted" for e in unscheduled)


def test_video_body(pkg):
    items = paket.discover(pkg, use_probe=False)
    e = paket.schedule(items, paket.parse_time("2026-12-23T02:00+03:00"))[1]
    body = paket.video_body(e.item, e, long_video_id="LONG1")
    st, sn = body["status"], body["snippet"]
    assert st["privacyStatus"] == "private" and st["publishAt"] == "2026-12-22T23:00:00Z"
    assert st["selfDeclaredMadeForKids"] is False and st["containsSyntheticMedia"] is False
    assert sn["categoryId"] == "27" and sn["defaultAudioLanguage"] == "en"
    assert "Full story: https://youtu.be/LONG1" in sn["description"]
    assert sn["description"].startswith("Short 1 intro.")


# ------------------------------------------------------------ yükleme

def test_publish_full_flow(pkg, monkeypatch):
    monkeypatch.setattr(yukle, "CHUNK", 1024)
    fake = FakeGoogle()
    items = paket.discover(pkg, use_probe=False)
    entries = paket.schedule(items, paket.parse_time("2026-12-23T02:00"))
    res_path = pkg / "yayin-sonucu.json"
    res = yukle.publish(client(fake), entries, res_path, log=lambda *a: None)
    v = res["videolar"]
    assert set(v) == {"uzun-video", "short-1-peak", "short-2-billions"}
    long_id = v["uzun-video"]["id"]
    up = fake.videos[long_id]
    assert up["data"] == (pkg / "uzun-video.mp4").read_bytes()  # parça parça, eksiksiz
    assert up["body"]["status"]["publishAt"] == "2026-12-24T23:00:00Z"
    assert up.get("caption") and up.get("thumb")
    short = fake.videos[v["short-1-peak"]["id"]]
    assert f"https://youtu.be/{long_id}" in short["body"]["snippet"]["description"]
    assert json.loads(res_path.read_text())["videolar"]["uzun-video"]["id"] == long_id
    # ikinci çalıştırma hiçbir şeyi yeniden yüklemez
    n_before = len(fake.uploads)
    yukle.publish(client(fake), entries, res_path, log=lambda *a: None)
    assert len(fake.uploads) == n_before


def test_publish_skips_title_already_on_channel(pkg):
    fake = FakeGoogle(existing={"The Day Earth Stops Growing": "OLD1"})
    items = paket.discover(pkg, use_probe=False)
    res = yukle.publish(client(fake), paket.schedule(items, None, privacy="private"),
                        pkg / "s.json", log=lambda *a: None)
    assert res["videolar"]["uzun-video"]["id"] == "OLD1"
    assert len(fake.uploads) == 2
    short = fake.videos[res["videolar"]["short-1-peak"]["id"]]
    assert "https://youtu.be/OLD1" in short["body"]["snippet"]["description"]


def test_resumable_upload_recovers_from_server_error(pkg):
    fake = FakeGoogle(fail_chunk_once=True)
    data = pkg / "uzun-video.mp4"
    out = yukle.resumable_upload(client(fake), data, {"snippet": {}, "status": {}}, log=lambda *a: None, chunk=1024)
    assert fake.videos[out["id"]]["data"] == data.read_bytes()
    assert any(h.get("Content-Range", "").startswith("bytes */") for _, _, h, _ in fake.calls)


def test_thumbnail_failure_is_warning_not_fatal(pkg):
    fake = FakeGoogle(thumb_status=403)
    items = paket.discover(pkg, use_probe=False)[:1]
    res = yukle.publish(client(fake), paket.schedule(items, None, privacy="private"), pkg / "s.json",
                        log=lambda *a: None)
    rec = res["videolar"]["uzun-video"]
    assert rec["id"] and any("küçük resim" in w and "telefonla" in w for w in rec["uyarilar"])


def test_bad_refresh_token_message():
    c = client(FakeGoogle(token_status=400))
    with pytest.raises(google.ApiError) as e:
        c.token()
    assert "7 günde" in str(e.value)


def test_credentials_from_env_never_prints_values():
    with pytest.raises(google.MissingCredentials) as e:
        google.Credentials.from_env({"YT_CLIENT_ID": "abc"})
    assert "YT_REFRESH_TOKEN" in str(e.value) and "abc" not in str(e.value)
    c = google.Credentials.from_env({"YT_CLIENT_ID": "a", "YT_CLIENT_SECRET": "b", "YT_REFRESH_TOKEN": "c"})
    assert "b" not in repr(c).replace("<gizli>", "")


# ------------------------------------------------------------ komut satırı

def _cli(argv):
    import argparse
    ap = argparse.ArgumentParser()
    add_parsers(ap.add_subparsers(dest="cmd"))
    return run(ap.parse_args(argv))


def test_cli_dry_run_sends_nothing(pkg, capsys, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("deneme modunda ağ kullanılmamalı")
    monkeypatch.setattr(google.Transport, "request", boom)
    assert _cli(["yayinla", str(pkg), "--zaman", "2099-01-01T02:00"]) == 0
    out = capsys.readouterr().out
    assert "deneme" in out and "01.01.2099 02:00 TR" in out


def test_cli_real_requires_time_or_privacy(pkg, capsys):
    assert _cli(["yayinla", str(pkg), "--gercek"]) == 1
    assert "--zaman ya da --gizlilik" in capsys.readouterr().out


def test_cli_real_rejects_past_time_and_public_schedule(pkg, capsys):
    assert _cli(["yayinla", str(pkg), "--gercek", "--zaman", "2020-01-01T02:00"]) == 1
    assert _cli(["yayinla", str(pkg), "--zaman", "2099-01-01T02:00", "--gizlilik", "public"]) == 1


def test_cli_real_upload_with_fake(pkg, monkeypatch):
    import hat.yayin.cli as ycli
    fake = FakeGoogle()
    monkeypatch.setattr(ycli, "_client", lambda *a: client(fake))
    assert _cli(["yayinla", str(pkg), "--gercek", "--zaman", "2099-01-01T02:00", "--yalniz", "short-2-billions"]) == 0
    assert len(fake.uploads) == 1
    assert _cli(["yayinla", str(pkg), "--yalniz", "short-9"]) == 1


# ------------------------------------------------------------ rapor

REPORT_VIDEOS = {"Long one": "a1", "Short one #shorts": "b2"}


def test_report_collect_and_markdown(tmp_path):
    data = rapor.collect(client(FakeGoogle(existing=REPORT_VIDEOS)), days=7, end=dt.date(2026, 12, 19))
    assert data["donem"] == ["2026-12-13", "2026-12-19"]
    by = {v["id"]: v for v in data["videolar"]}
    assert by["b2"]["tur"] == "short" and by["a1"]["tur"] == "long"
    assert by["b2"]["tutma_ilk_sn"] == 3 and by["b2"]["tutma"] == pytest.approx(0.81)  # 3/19 sn ≈ 0.16
    md = rapor.render_markdown(data)
    assert "Curvelore" in md and "net +13" in md and "tıklanma oranı" in md
    # Short kalma oranıyla değerlendirilir: 1080/2400 = %45, etkin izleme 0,45 × 78 = %35
    assert by["b2"]["engagedViews"] == 1080 and rapor.kalma(by["b2"]) == pytest.approx(0.45)
    assert "En iyi Short" in md and "kalma %45, etkin izleme %35" in md and "1/1 Short'ta" in md
    # YPP: only the long video's minutes count (a1: 2400 min = 40 h), Shorts (b2) do not
    assert data["ypp"]["uzun_saat"] == pytest.approx(40.0) and "40.0 / 8000" in md
    paths = rapor.write_report(data, tmp_path)
    assert (tmp_path / "son.md").read_text() == md and paths[2].suffix == ".json"


def test_etkin_izleme_dongu_sismesini_keser():
    """Açık kalan tek ekranın döngüsü (%887) Short'u en iyi göstermez; engagedViews yoksa sayı uydurulmaz."""
    dongu = {"views": 64, "engagedViews": 29, "averageViewPercentage": 886.65}
    assert rapor.etkin_izleme(dongu) == pytest.approx(45.3, abs=0.1)
    assert rapor.kalma({"views": 10, "engagedViews": None}) is None and rapor.etkin_izleme({"views": 0}) is None


def test_report_only_reads():
    fake = FakeGoogle(existing=REPORT_VIDEOS)
    rapor.collect(client(fake), days=7, end=dt.date(2026, 12, 19))
    assert {m for m, u, _, _ in fake.calls if u != google.TOKEN_URL} == {"GET"}


def test_iso_duration():
    assert rapor.iso_duration("PT8M9S") == 489 and rapor.iso_duration("PT1H") == 3600
    assert rapor.iso_duration("P1DT1S") == 86401 and rapor.iso_duration("") == 0


# ------------------------------------------------------------ taşıma

def test_split_join_roundtrip(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    big = bytes(range(256)) * 41  # 10.496 bayt
    (src / "video.mp4").write_bytes(big)
    (src / "metin.txt").write_text("merhaba")
    out = tmp_path / "out"
    man = tasima.split(src, out, part=4000)
    rec = next(f for f in man["dosyalar"] if f["ad"] == "video.mp4")
    assert len(rec["parcalar"]) == 3 and not (out / "video.mp4").exists()
    assert tasima.join(out) == ["metin.txt", "video.mp4"]
    assert (out / "video.mp4").read_bytes() == big and not list(out.glob("*.parca*"))


def test_join_detects_corruption(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "v.mp4").write_bytes(b"a" * 5000)
    out = tmp_path / "out"
    tasima.split(src, out, part=2000)
    (out / "v.mp4.parca001").write_bytes(b"b" * 2000)
    with pytest.raises(ValueError, match="SHA-256"):
        tasima.join(out)


def test_send_pushes_to_local_bare_repo(tmp_path, pkg):
    bare = tmp_path / "uzak.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    tasima.send(pkg, "paket/test", str(bare), batch_bytes=3000, log=lambda *a: None)
    files = subprocess.run(["git", "--git-dir", str(bare), "ls-tree", "--name-only", "paket/test"],
                           capture_output=True, text=True, check=True).stdout.split()
    assert "paket.json" in files and "uzun-video.mp4" in files
    n = subprocess.run(["git", "--git-dir", str(bare), "rev-list", "--count", "paket/test"],
                       capture_output=True, text=True, check=True).stdout.strip()
    assert int(n) >= 2  # parça parça itildi
    with pytest.raises(ValueError):
        tasima.send(pkg, "main", str(bare))


# ------------------------------------------------------------ iş akışları ve sırlar

ROOT = Path(__file__).resolve().parent.parent


def test_workflows_are_valid_and_dry_run_by_default():
    wf = yaml.safe_load((ROOT / ".github/workflows/yayinla.yml").read_text())
    on = wf[True] if True in wf else wf["on"]  # PyYAML 'on' anahtarını True okur
    inputs = on["workflow_dispatch"]["inputs"]
    assert inputs["gercek"]["default"] is False and inputs["paket_dali"]["required"] is True
    text = (ROOT / ".github/workflows/yayinla.yml").read_text()
    # girdiler betiklere doğrudan gömülmez (komut enjeksiyonuna karşı)
    for line in text.splitlines():
        if "${{ inputs." in line:
            assert line.strip().split(":")[0] in {"PAKET", "ZAMAN", "TAKVIM", "GIZLILIK", "YALNIZ", "GERCEK", "if"}
    rp = yaml.safe_load((ROOT / ".github/workflows/rapor.yml").read_text())
    assert (rp[True] if True in rp else rp["on"])["schedule"][0]["cron"] == "0 5 * * 1"


def test_no_secrets_committed():
    import re
    pat = re.compile(r"(1//0[A-Za-z0-9_-]{20,}|GOCSPX-[A-Za-z0-9_-]{10,}|ya29\.[A-Za-z0-9_-]{20,})")
    for p in list((ROOT / "hat").rglob("*.py")) + list((ROOT / ".github").rglob("*.yml")) + \
            list((ROOT / "docs").glob("*.md")) + list((ROOT / "tools").glob("*.py")):
        assert not pat.search(p.read_text(encoding="utf-8")), p


def test_token_tool_builds_pkce_url():
    import importlib.util
    spec = importlib.util.spec_from_file_location("yetki_al", ROOT / "tools" / "yetki_al.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    verifier, challenge = mod.pkce_pair()
    assert 43 <= len(verifier) <= 128 and "=" not in challenge
    url = mod.auth_url("cid", "http://127.0.0.1:5000/", "st", challenge)
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
    assert q["access_type"] == "offline" and q["prompt"] == "consent" and q["code_challenge_method"] == "S256"
    assert set(q["scope"].split()) == set(google.SCOPES)


def test_dry_run_checks_access_when_secrets_present(pkg, monkeypatch, capsys):
    import hat.yayin.cli as ycli
    for n in google.ENV_NAMES:
        monkeypatch.setenv(n, "x")
    fake = FakeGoogle()
    monkeypatch.setattr(ycli, "_client", lambda *a: client(fake))
    assert _cli(["yayinla", str(pkg), "--zaman", "2099-01-01T02:00"]) == 0
    out = capsys.readouterr().out
    assert "Kanal: Curvelore" in out and "Analiz API: erişilebilir" in out and "YOK" not in out
    assert not fake.uploads and all(m == "GET" or u == google.TOKEN_URL for m, u, _, _ in fake.calls)


def test_dry_run_reports_missing_scope_and_disabled_analytics(pkg, monkeypatch, capsys):
    import hat.yayin.cli as ycli
    for n in google.ENV_NAMES:
        monkeypatch.setenv(n, "x")
    monkeypatch.setattr(ycli, "_client", lambda *a: client(FakeGoogle(analytics_enabled=False)))
    assert _cli(["yayinla", str(pkg)]) == 3
    assert "Analytics API Google Cloud projesinde etkin değil" in capsys.readouterr().out
    monkeypatch.setattr(ycli, "_client", lambda *a: client(FakeGoogle(scopes=google.SCOPES[1:])))
    assert _cli(["yayinla", str(pkg)]) == 3
    assert "'yükleme/küçük resim/altyazı' izni verilmemiş" in capsys.readouterr().out


def test_package_language_and_category(pkg):
    """paket-ayar.json: Türkçe Short (dil, ses dili, ana altyazı) ve komedi kategorisi; yoksa en + Eğitim."""
    from hat.yayin import kuyruk
    items = {i.key: i for i in paket.discover(pkg, use_probe=False)}
    body = paket.video_body(items["short-1-peak"], paket.Entry(items["short-1-peak"], "private", None))
    assert body["snippet"]["defaultLanguage"] == "en" and body["snippet"]["categoryId"] == "27"

    (pkg / "paket-ayar.json").write_text('{"dil": "tr", "kategori": "komedi"}')
    (pkg / "short-1-peak-altyazi.tr.srt").write_text(SRT)
    items = {i.key: i for i in paket.discover(pkg, use_probe=False)}
    s = items["short-1-peak"]
    assert s.lang == "tr" and s.category == "23"
    assert s.srt.name == "short-1-peak-altyazi.tr.srt" and "en" in s.extra_srts and "tr" not in s.extra_srts
    body = paket.video_body(s, paket.Entry(s, "private", None), long_video_id="L1")
    sn = body["snippet"]
    assert sn["defaultLanguage"] == "tr" and sn["defaultAudioLanguage"] == "tr" and sn["categoryId"] == "23"
    assert "Videonun tamamı: https://youtu.be/L1" in sn["description"]
    assert kuyruk.steps_for(s)[0] == "altyazi:tr"

    (pkg / "paket-ayar.json").write_text('{"dil": "xx"}')
    with pytest.raises(ValueError):
        paket.discover(pkg, use_probe=False)
    (pkg / "paket-ayar.json").write_text('{"kategori": "comedy!"}')
    with pytest.raises(ValueError):
        paket.discover(pkg, use_probe=False)


def test_turkish_main_caption_uploaded_as_turkish(pkg):
    (pkg / "paket-ayar.json").write_text('{"dil": "tr"}')
    for k in ("uzun-video", "short-1-peak", "short-2-billions"):
        (pkg / f"{k}-altyazi.en.srt").rename(pkg / f"{k}-altyazi.tr.srt")
    fake = FakeGoogle()
    items = paket.discover(pkg, use_probe=False)
    yukle.publish(client(fake), paket.schedule(items, None, privacy="private"), pkg / "yayin-sonucu.json",
                  log=lambda *a: None)
    caps = [c for c in fake.calls if "/upload/youtube/v3/captions" in c[1]]
    assert caps and all(b'"language": "tr"' in c[3] and b"T\\u00fcrk\\u00e7e" in c[3] for c in caps)
