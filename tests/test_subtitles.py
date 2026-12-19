from hat.subtitles import chunks_for, parse_srt, srt
from hat.tts import Line


def test_srt_roundtrip_and_bounds():
    lines = [Line("This is a short sentence.", 0.5, 2.0),
             Line("This sentence is quite a bit longer, so it should be split into more than one cue on screen.", 2.3, 8.0)]
    text = srt(lines, max_chars=50)
    cues = parse_srt(text)
    assert len(cues) >= 3
    assert cues[0][0] == 0.5 and abs(cues[-1][1] - 8.0) < 0.01
    assert all(a < b for a, b, _ in cues)
    assert all(len(row) <= 42 for c in text.split("\n\n") for row in c.splitlines()[2:])


def test_chunks_cover_sentence_time():
    ch = chunks_for([Line("one two three four five six seven eight nine ten", 1.0, 3.0)], max_chars=12)
    assert ch[0][0] == 1.0 and abs(ch[-1][1] - 3.0) < 1e-9
