"""V11 dublaj: sığdırma, taşma, birleştirme, rakam okunuşu ve Japonca rakam kapısı (ses motoru yok, sahte sentez)."""
from __future__ import annotations

import numpy as np

from hat import ceviri, dublaj
from hat.script import Piece, Project, Segment
from hat.tts import Line, SegmentAudio

SR = 24000


def fake(seconds_per_char: float):
    def fn(text: str, speed: float) -> np.ndarray:
        return np.full(int(len(text) * seconds_per_char / speed * SR), 0.1, np.float32)
    return fn


def test_fit_inside_room_keeps_speed():
    slot = dublaj.Slot("a", 1.0, 5.0, "Hola. Adiós.")
    p = dublaj.fit(slot, "es", fake(0.1))
    assert p.speed == 1.0 and p.stretch == 1.0 and p.overflow == 0
    assert p.sentences[0][1] == 1.0 and len(p.sentences) == 2


def test_fit_speeds_up_then_reports_overflow():
    slot = dublaj.Slot("a", 0.0, 1.0, "x" * 12)     # 1,2 sn konuşma, 1 sn yer
    p = dublaj.fit(slot, "es", fake(0.1))
    assert 1.0 < p.speed <= dublaj.ENGINE_MAX_SPEED and p.overflow < 0.01
    long = dublaj.Slot("b", 0.0, 1.0, "x" * 40)     # 4 sn → sığmaz
    q = dublaj.fit(long, "es", fake(0.1))
    assert q.speed * q.stretch <= dublaj.STRETCH_MAX + 1e-6 and q.overflow > 1.0


def test_assemble_places_at_start():
    p = dublaj.Placed("a", 0.5, [], np.ones(SR // 2, np.float32), 1, 1, 0)
    tr = dublaj.assemble([p], 2.0)
    assert len(tr) == 2 * SR and tr[int(0.4 * SR)] == 0 and tr[int(0.6 * SR)] == 1


def test_slots_follow_english_timing():
    segs = [Segment("a", "hook", "One.", {}), Segment("b", "build", "Two.", {})]
    piece = Piece("p", "short", segs)
    tms = [SegmentAudio("a", 0.0, 2.0, [Line("One.", 0.04, 1.5)]), SegmentAudio("b", 1.94, 4.0, [Line("Two.", 2.0, 3.0)])]
    sl = dublaj.slots_from_timings(piece, tms, 4.1, {"a": "Uno.", "b": "Dos."})
    assert sl[0].start == 0.04 and abs(sl[0].limit - (2.0 - dublaj.SAFETY)) < 1e-9 and sl[1].text == "Dos."


def test_spoken_numbers_tr_ru_id():
    import pytest
    pytest.importorskip("num2words")
    assert dublaj.spoken_numbers("10,29 milyar, 2084'te", "tr") == "on virgül yirmi dokuz milyar, iki bin seksen dört'te"
    assert "целых" in dublaj.spoken_numbers("10,29 млрд", "ru")
    assert dublaj.spoken_numbers("192.000 per hari", "id").startswith("seratus sembilan puluh dua ribu")


def test_ja_numbers_scaled():
    assert ceviri._comparable("10.29 billion in 2084", "en", True) == ceviri._comparable("2084年に102億9000万人", "ja", True)
    assert ceviri.numbers("1日あたり約19万2000人", "ja") == {192000.0: 1}
    assert ceviri._comparable("1 billion", "en", True) == ceviri._comparable("10億人", "ja", True)


def test_space_thousands_fr_ru():
    assert ceviri.numbers("environ 192 000 par jour", "fr") == {192000.0: 1}
    assert ceviri.numbers("Около 192 000 в день", "ru") == {192000.0: 1}


def test_cjk_and_danda_split():
    assert ceviri.split_sentences("今です。次は？はい") == ["今です。", "次は？", "はい"]
    assert ceviri.split_sentences("अब। फिर") == ["अब।", "फिर"]


def test_dub_piece_refuses_wrong_numbers(tmp_path, monkeypatch):
    segs = [Segment("a", "hook", "We are 8.16 billion.", {})]
    proj = Project("mini", tmp_path, {}, {}, None, [Piece("short-x", "short", segs, title="t")])
    monkeypatch.setattr(dublaj, "load_translations",
                        lambda p: {"es": {"shorts": {"short-x": {"segs": {"a": "Somos 8,2 mil millones."}}}}})
    r = dublaj.dub_piece(proj, proj.shorts[0], "es", tmp_path, "short-x", synth_fn=fake(0.05),
                         timings=([SegmentAudio("a", 0, 2, [Line("We are 8.16 billion.", 0.04, 1.8)])], 2.0))
    assert not r.ok and any("rakamlar" in p for p in r.problems)


def test_yerel_plan_skips_existing_and_respects_quota(tmp_path):
    import json
    from hat.yayin import yerel

    (tmp_path / "uzun-video-yerel.json").write_text(json.dumps({"es": {"title": "T", "description": "D"}}))
    for lg in ("es", "de", "fr"):
        (tmp_path / f"uzun-video-altyazi.{lg}.srt").write_text("1\n00:00:00,000 --> 00:00:01,000\nx\n")

    class C:
        def get(self, url, params, where=""):
            if url.endswith("/videos"):
                return {"items": [{"snippet": {"title": "E", "description": "EN"}, "localizations": {}}]}
            return {"items": [{"snippet": {"language": "es"}}]}
    p = yerel.plan(C(), tmp_path, {"uzun-video": "vid"}, quota=1 + 50 + 50 + 400)
    v = p["videolar"][0]
    assert v["yerel_ekle"] == ["es"] and [x[0] for x in v["altyazi_ekle"]] == ["de"]
    assert p["kalan_altyazi"] == ["uzun-video:fr"]
    assert v["localizations"]["es"]["description"].endswith("EN")
