"""V9 uzun videodan Short kesme ve haftalık plan."""
from __future__ import annotations

import json
import shutil
import subprocess

import pytest

from hat import kes
from hat.script import Piece, Project, Segment
from hat.yayin import paket
from hat.yayin.tutma import Span

SAYS = [("hook", "Ch A", "Humanity peaks at 10.29 billion in 2084. Then it falls."),
        ("build", None, "In 1963 women had 5.4 children each. Today it is 2.2, less than half."),
        ("context", None, "So it keeps going like that for a while, slowly."),
        ("turn", "Ch B", "Why is the world still growing? Because people live to 74 now, not 31."),
        ("build", None, "And there are 2 billion young parents. Momentum carries growth to 2084."),
        ("take", "Ch C", "Our read: 43 countries already shrink, and 81 will by 2100."),
        ("close", None, "Follow for more.")]


def spans(step=12.0):
    out = []
    for i, (role, ch, say) in enumerate(SAYS):
        chapter = ch or out[-1].chapter
        out.append(Span(i * step, (i + 1) * step, f"s{i}", role, chapter, say))
    return out


def test_candidates_and_pick_rules():
    c = kes.candidates(spans())
    assert c and all(kes.MIN_SEC <= x.duration <= kes.MAX_SEC for x in c)
    assert not any(x.segments[0] == "s6" for x in c)                 # kapanış bölümü başlangıç olamaz
    chosen = kes.pick(c, existing_texts=["Humanity peaks at 10.29 billion in 2084."])
    assert chosen and all(x.hook != SAYS[0][2].split(". ")[0] + "." for x in chosen)   # var olan Short'la aynı açılış yok
    for a, b in zip(chosen, chosen[1:]):
        assert a.end <= b.start                                       # çakışma yok
    assert len({x.chapter for x in chosen}) == len(chosen)            # önce her bölüm başlığından bir


def test_context_reference_penalised():
    sp = spans()
    sp[2] = Span(sp[2].start, sp[2].end, "s2", "turn", "Ch A", "That line was crossed in 2033 and 1963.")
    by_start = {x.segments[0]: x.score for x in kes.candidates(sp)}
    assert by_start.get("s2", -99) < by_start["s1"]


def test_ass_and_texts():
    clip = kes.Clip(10.0, 40.0, ["s1"], "Ch A", "In 1963 women had 5.4 children each.", "x", 1)
    cues = [(9.0, 12.0, "first cue"), (20.0, 25.0, "middle cue"), (39.0, 45.0, "last cue"), (50, 52, "out")]
    ass = kes.ass_for(clip, cues)
    assert "PlayResY: 1920" in ass and "FULL STORY" in ass and "out" not in ass.split("[Events]")[1]
    assert kes.srt_for(clip, cues).startswith("1\n00:00:00,000 --> 00:00:02,000\nfirst cue")
    t = kes.upload_text(clip, "The Day Earth Stops Growing", {"description": "Intro.\n\nSources\n- UN", "tags": ["a"]})
    meta = paket.parse_upload_text(t)
    assert meta["title"].endswith("#shorts") and "Sources" in meta["description"] and meta["tags"] == ["a"]


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_build_cuts_vertical_clips_and_plan(tmp_path):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=640x360:rate=30:duration=84",
                    "-f", "lavfi", "-i", "sine=frequency=300:duration=84", "-c:v", "libx264", "-preset", "ultrafast",
                    "-c:a", "aac", "-shortest", str(tmp_path / "uzun-video.mp4")], check=True)
    srt = "\n".join(f"{i + 1}\n00:00:{i * 12:02d},000 --> 00:00:{i * 12 + 10:02d},000\n{say}\n"
                    for i, (_, _, say) in enumerate(SAYS)).replace("00:00:60", "00:01:00").replace("00:00:72", "00:01:12")
    srt = srt.replace("00:00:70", "00:01:10").replace("00:00:82", "00:01:22")
    (tmp_path / "uzun-video-altyazi.en.srt").write_text(srt)
    (tmp_path / "uzun-video-yukleme-metni.txt").write_text("BAŞLIK\nLong\n\nAÇIKLAMA\nA.\n\nSources\n- x\n\nETİKETLER\nt\n")
    segs = [Segment(f"s{i}", r, say, {"type": "slam"}, ch) for i, (r, ch, say) in enumerate(SAYS)]
    project = Project("demo", tmp_path, {}, {}, Piece("demo", "long", segs, title="Long"), [])
    res = kes.build(project, tmp_path, n=2)
    assert res["kesitler"]
    k = res["kesitler"][0]["anahtar"]
    probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height,codec_type",
                                       "-of", "json", str(tmp_path / f"{k}.mp4")], capture_output=True, text=True).stdout)
    v = next(s for s in probe["streams"] if s["codec_type"] == "video")
    assert (v["width"], v["height"]) == (1080, 1920) and any(s["codec_type"] == "audio" for s in probe["streams"])
    assert (tmp_path / f"{k}-kapak.png").is_file()
    items = paket.discover(tmp_path)
    assert paket.validate(items)[0] == []
    plan = kes.weekly_plan(tmp_path, "2027-01-04T02:00")
    assert "python -m hat yayinla" in plan and "Pzt 04.01 02:00" in plan and k in plan
