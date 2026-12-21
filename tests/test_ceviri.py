"""V5 çeviri: rakam kapısı, çeviri altyazısı, yerelleştirilmiş meta ve yükleme gövdesi."""
from __future__ import annotations

import json
import urllib.parse

from hat import ceviri
from hat.script import Piece, Project, Segment, load_project
from hat.yayin import paket, yukle
from tests.test_yayin import FakeGoogle, client, pkg  # noqa: F401 (fikstür)


def test_numbers_locale():
    assert ceviri.numbers("10.29 billion, 192,000 a day, 1 in 3", "en") == {10.29: 1, 192000.0: 1, 3.0: 1}
    assert ceviri.numbers("10,29 mil millones, 192.000 al día, 1 de cada 3", "es") == {10.29: 1, 192000.0: 1, 3.0: 1}
    assert ceviri.numbers("en 2084 y 1,0 millón", "es") == {2084.0: 1}


def mini():
    segs = [Segment("a", "hook", "Humanity peaks at 10.29 billion in 2084.", {"type": "slam"}),
            Segment("b", "build", "Today we are 8.16 billion. Africa: 1 in 3.", {"type": "slam"})]
    return Project("mini", None, {}, {}, Piece("mini", "long", segs, title="The 2084 Peak"), [])


def test_check_catches_changed_number():
    good = {"title": "El máximo de 2084", "long": {"a": "La humanidad llega a 10,29 mil millones en 2084.",
                                                     "b": "Hoy somos 8,16 mil millones. África: 1 de cada 3."}}
    assert ceviri.check(mini(), "es", good).ok
    bad = {"title": "El máximo", "long": {"a": "La humanidad llega a 10,3 mil millones en 2084.", "b": "Hoy."}}
    c = ceviri.check(mini(), "es", bad)
    assert not c.ok
    text = " ".join(c.problems)
    assert "a: rakamlar tutmuyor" in text and "b: rakamlar tutmuyor" in text and "başlık" in text


def test_real_spanish_translation_passes():
    p = load_project("v2-earth-peak")
    trs = ceviri.load_translations(p)
    assert set(trs) >= {"es", "pt"}
    c = ceviri.check(p, "es", trs["es"])
    assert c.ok, c.problems


SRT_EN = ("1\n00:00:00,000 --> 00:00:03,000\nHumanity peaks at 10.29 billion in 2084.\n\n"
          "2\n00:00:03,500 --> 00:00:05,000\nToday we are 8.16 billion.\n\n"
          "3\n00:00:05,000 --> 00:00:06,500\nAfrica: 1 in 3.\n")


def test_build_writes_srt_and_localizations(tmp_path, monkeypatch):
    proj = mini()
    tr = {"es": {"lang": "es", "title": "El máximo de 2084", "description": "Resumen.",
                 "long": {"a": "La humanidad llega a 10,29 mil millones en 2084.",
                          "b": "Hoy somos 8,16 mil millones. África: 1 de cada 3."}},
          "de": {"lang": "de", "title": "Der Gipfel", "long": {"a": "Die Menschheit erreicht 10,3 Milliarden.",
                                                               "b": "Heute 8,16 Milliarden. Afrika: 1 von 3."}}}
    monkeypatch.setattr(ceviri, "load_translations", lambda p: tr)
    (tmp_path / "uzun-video-altyazi.en.srt").write_text(SRT_EN)
    rep = ceviri.build(proj, tmp_path)
    assert rep["diller"]["es"]["ok"] and not rep["diller"]["de"]["ok"]
    assert (tmp_path / "uzun-video-altyazi.es.srt").is_file()
    assert not (tmp_path / "uzun-video-altyazi.de.srt").exists()      # rakamı yanlış dil çıktıya girmez
    loc = json.loads((tmp_path / "uzun-video-yerel.json").read_text())
    assert set(loc) == {"es"}
    cues = ceviri._srt_cues((tmp_path / "uzun-video-altyazi.es.srt").read_text())
    assert cues[0][0] == 0.0 and abs(cues[1][0] - 3.5) < 0.01 and cues[-1][1] <= 6.5
    assert "❌" in ceviri.render_markdown(proj, rep)


def test_upload_body_and_extra_caption(pkg):  # noqa: F811
    (pkg / "uzun-video-altyazi.es.srt").write_text("1\n00:00:00,000 --> 00:00:02,000\nHello (es)\n")
    (pkg / "uzun-video-yerel.json").write_text(json.dumps({"es": {"title": "El día", "description": "Hola."}}))
    items = paket.discover(pkg, use_probe=False)
    long = items[0]
    assert set(long.extra_srts) == {"es"} and long.localizations["es"]["title"] == "El día"
    assert paket.validate(items)[0] == []
    entry = paket.Entry(long, "private", None)
    body = paket.video_body(long, entry)
    assert body["localizations"]["es"]["description"].startswith("Hola.") and "First paragraph." in \
        body["localizations"]["es"]["description"]
    assert paket.upload_parts(body) == "snippet,status,localizations"
    fake = FakeGoogle()
    res = yukle.publish(client(fake), [entry], pkg / "sonuc.json", thumb_wait_min=0)
    rec = res["videolar"]["uzun-video"]
    assert rec["ceviri_altyazi"] == ["es"]
    init = next(u for m, u, h, b in fake.calls if "uploadType=resumable" in u)
    assert "localizations" in urllib.parse.parse_qs(urllib.parse.urlparse(init).query)["part"][0]
    caps = [json.loads(b.split(b"\r\n\r\n", 1)[1].split(b"\r\n", 1)[0])["snippet"]["language"]
            for m, u, h, b in fake.calls if u.split("?")[0].endswith("/captions")]
    assert caps == ["en", "es"]
