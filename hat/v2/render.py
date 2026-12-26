"""Render a Format V2 piece: tight narration, hard cuts, captions, music, SFX."""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf

from .. import config
from ..config import VideoFormat
from ..render import FFMPEG, loudnorm
from ..tts import Line, SegmentAudio, synth
from . import audio

SENTENCE_GAP = 0.10
BEAT_GAP = 0.05
LEAD_IN = 0.04
PRE_CUT = 0.06   # the picture cuts this much before the new line starts
TAIL = 1.1


# Long videos: every new sentence inside a segment is a new shot of the same scene,
# framed differently (zoom, offset as fractions of the frame). Hard cut, no flash.
# A sentence longer than LONG_LINE seconds is itself cut into shots (at a comma when one is near the even split).
LONG_LINE = 5.2
FRAMINGS = [(1.07, -0.02, 0.012), (1.10, 0.022, 0.016), (1.04, 0.0, -0.01), (1.08, -0.012, 0.018)]


def line_cuts(text: str, start: float, end: float, limit: float = LONG_LINE) -> list[float]:
    """Extra cut times inside one spoken sentence so that no shot runs longer than `limit` seconds."""
    dur = end - start
    if dur <= limit:
        return []
    n = math.ceil(dur / limit)
    marks = [m.end() / len(text) * dur for m in re.finditer(r"[,:;](?=\s)", text)]
    out, prev = [], 0.0
    for k in range(1, n):
        even = prev + (dur - prev) / (n - k + 1)
        # a comma is usable only if this shot and all the remaining ones still fit the limit
        ok = [m for m in marks if 1.5 <= m - prev <= limit and dur - m <= limit * (n - k)]
        prev = min(ok, key=lambda m: abs(m - even)) if ok else even
        out.append(start + prev)
    return out


@dataclass
class RenderedV2:
    video: Path
    narration_wav: Path
    timings: list[SegmentAudio]
    duration: float
    beat_durations: list[float]
    shot_durations: list[float]


def load_voice(path: str, sr: int) -> np.ndarray:
    """Any audio file a phone records (m4a, mp3, wav…) → mono float32 at the narration rate, peak −1 dBFS."""
    p = subprocess.run([FFMPEG, "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                       capture_output=True, check=True)
    a = np.frombuffer(p.stdout, np.float32).copy()
    if not len(a):
        raise RuntimeError(f"ses dosyası boş: {path}")
    peak = float(np.abs(a).max())
    return a * (0.89 / peak) if peak > 0 else a


def narrate(piece, voice: str, speed: float) -> tuple[np.ndarray, list[SegmentAudio]]:
    sr = config.AUDIO_RATE
    chunks = [np.zeros(int(LEAD_IN * sr), np.float32)]
    t = LEAD_IN
    out: list[SegmentAudio] = []
    for k, seg in enumerate(piece.segments):
        sents = seg.sentences()
        lines = []
        v = seg.visual.get("voice", voice)
        sp = float(seg.visual.get("speed", speed))
        if seg.visual.get("audio_file"):  # Format V3: a recorded human voice (one caption line for the segment)
            sents = [seg.say]
        for i, s in enumerate(sents):
            a = load_voice(seg.visual["audio_file"], sr) if seg.visual.get("audio_file") else synth(s, v, sp)
            d = len(a) / sr
            lines.append(Line(s, t, t + d))
            chunks.append(a)
            t += d
            gap = SENTENCE_GAP if i < len(sents) - 1 else BEAT_GAP + float(seg.visual.get("hold", 0))
            chunks.append(np.zeros(int(gap * sr), np.float32))
            t += gap
        start = 0.0 if k == 0 else max(0.0, lines[0].start - PRE_CUT)
        out.append(SegmentAudio(seg.id, start, t, lines))
    for a, b in zip(out, out[1:]):
        a.end = b.start
    chunks.append(np.zeros(int(TAIL * sr), np.float32))
    t += TAIL
    out[-1].end = t
    return np.concatenate(chunks), out


def _render_beat(job: dict) -> str:
    from PIL import Image

    from .beats import Ctx, make_beat
    from .captions import Captions, Word
    from .draw import background, fit_size, text
    from .style import apply_look
    apply_look(job.get("look"))
    W, H = job["size"]
    ctx = Ctx(job["project"], W, H)
    beat = make_beat(job["visual"], ctx)
    caps = Captions([Word(*w) for w in job["words"]], ctx.u, W) if job["words"] else None
    bg = background(W, H).convert("RGBA")
    proc = subprocess.Popen(
        [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(config.FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast" if job["draft"] else "medium",
         "-crf", "24" if job["draft"] else "17", "-pix_fmt", "yuv420p", "-r", str(config.FPS), "-threads", "2",
         job["out"]], stdin=subprocess.PIPE)
    n, dur = job["frames"], job["frames"] / config.FPS
    src = ("Data: " + "; ".join(beat.credits)) if beat.credits and not job["visual"].get("hide_source") else ""
    cuts = job.get("cuts", [])
    for i in range(n):
        t = i / config.FPS
        canvas = bg.copy()
        beat.draw(canvas, t, dur)
        k = sum(1 for c in cuts if c <= t)
        if k:
            tc = t - cuts[k - 1]
            nxt = cuts[k] if k < len(cuts) else dur
            sc, dx, dy = beat.camera(tc, nxt - cuts[k - 1])
            z, fx, fy = FRAMINGS[(k - 1 + job["index"]) % len(FRAMINGS)]
            sc, dx, dy = sc * z, dx + fx * W, dy + fy * H
        else:
            sc, dx, dy = beat.camera(t, cuts[0] if cuts else dur)
        sc = max(sc, 1.0)
        if abs(sc - 1) > 1e-3:
            cw, ch = W / sc, H / sc
            x0 = min(max((W - cw) / 2 - dx / sc, 0.0), W - cw)
            y0 = min(max((H - ch) / 2 - dy / sc, 0.0), H - ch)
            canvas = canvas.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
        if caps:
            caps.draw(canvas, job["t0"] + t, ctx.cap_y)
        if src:
            text(canvas, src, W / 2, ctx.src_y, "semi", fit_size(src, "semi", W * 0.9, 30 * ctx.u), "muted",
                 alpha=0.85)
        if job["index"] > 0 and t < 0.1 and job.get("flash", True):
            flash = Image.new("RGBA", (W, H), (255, 255, 255, int(255 * 0.20 * (1 - t / 0.1))))
            canvas.alpha_composite(flash)
        proc.stdin.write(canvas.convert("RGB").tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg başarısız: {job['out']}")
    return job["out"]


def music_kwargs(project, piece, timings) -> dict:
    """music: optional drum drop over named beats (e.g. the twist)."""
    mk = dict(project.raw.get("music", {}))
    drop_ids = mk.pop("drop_beats", [])
    if drop_ids:
        spans = [(tm.start, tm.end) for seg, tm in zip(piece.segments, timings) if seg.id in drop_ids]
        mk["drop"] = (min(a for a, _ in spans), max(b for _, b in spans))
    return mk


def sfx_events(piece, timings, project) -> list[tuple[float, str]]:
    from .beats import BEATS
    ev: list[tuple[float, str]] = [(0.0, "impact")]
    for k, (seg, tm) in enumerate(zip(piece.segments, timings)):
        kinds = seg.visual.get("sfx")
        if kinds is None:
            kinds = list(getattr(BEATS.get(seg.visual.get("type")), "sfx_default", []))
        if k > 0:
            ev.append((tm.start - 0.12, "whoosh"))
        for kind in kinds:
            if kind == "riser":
                ev.append((tm.start - 1.15, "riser"))
            elif kind == "impact" and seg.visual.get("type") == "slam":
                st = float(seg.visual.get("stagger", 0.32))
                times = seg.visual.get("times", [i * st for i in range(len(seg.visual["lines"]))])
                ev += [(tm.start + x, "impact") for x in times]
            elif kind != "none":
                ev.append((tm.start, kind))
    return sorted(e for e in ev if e[0] >= 0 or e[1] == "riser")


def render_piece(project, piece, f: VideoFormat, out_dir: Path, draft: bool = False,
                 workers: int | None = None, captions: bool | None = None) -> RenderedV2:
    from .captions import words_for
    out_dir.mkdir(parents=True, exist_ok=True)
    voice, speed = project.voice, project.speed
    if not f.vertical:
        speed = float(project.raw.get("long_speed", speed))
    track, timings = narrate(piece, voice, speed)
    duration = len(track) / config.AUDIO_RATE
    narr = out_dir / f"{piece.id}.narration.wav"
    sf.write(narr, track, config.AUDIO_RATE)
    # V11: dublaj aynı zamanlamayla aynı müzik ve efektleri yeniden üretir
    (out_dir / f"{piece.id}.zamanlama.json").write_text(json.dumps(
        {"duration": duration, "segments": [{"id": tm.segment_id, "start": tm.start, "end": tm.end,
                                             "lines": [[ln.text, ln.start, ln.end] for ln in tm.lines]}
                                            for tm in timings]}, ensure_ascii=False) + "\n", encoding="utf-8")
    mk = music_kwargs(project, piece, timings)
    voice_mix = track if project.raw.get("voice_chain") is False else audio.process_voice(track, config.AUDIO_RATE)
    mixed, stats = audio.mix_with_stats(voice_mix, config.AUDIO_RATE, duration, sfx_events(piece, timings, project),
                                        music_kw=mk, music_db=float(project.raw.get("music_db", -17)))
    (out_dir / f"{piece.id}.ses.json").write_text(json.dumps(stats) + "\n", encoding="utf-8")
    mix_wav = out_dir / f"{piece.id}.mix.wav"
    sf.write(mix_wav, mixed, audio.SR)
    norm = out_dir / f"{piece.id}.audio.wav"
    loudnorm(mix_wav, norm)
    mix_wav.unlink(missing_ok=True)

    lines = [ln for seg in timings for ln in seg.lines]
    emph = set(project.raw.get("caption_emphasis", []))
    words = [(w.text, w.start, w.end, w.emph) for w in words_for(lines, emph)]
    if captions is None:
        captions = f.vertical  # long videos ship an SRT instead of burned-in captions
    if not captions:
        words = []
    subcuts = not f.vertical
    W, H = (f.width // 2, f.height // 2) if draft else (f.width, f.height)
    tmp = Path(tempfile.mkdtemp(prefix=f"v2-{piece.id}-", dir=out_dir))
    jobs, durs, shots = [], [], []
    for k, (seg, tm) in enumerate(zip(piece.segments, timings)):
        f0 = round(tm.start * config.FPS)
        f1 = round(tm.end * config.FPS)
        durs.append((f1 - f0) / config.FPS)
        t0 = f0 / config.FPS
        wk = [w for w in words if w[1] < t0 + (f1 - f0) / config.FPS + 1 and w[2] > t0 - 1]
        cuts = []
        if subcuts:
            cuts = [round(ln.start - PRE_CUT - t0, 3) for ln in tm.lines[1:] if ln.start - PRE_CUT - t0 > 0.8]
            cuts = sorted(cuts + [round(c - t0, 3) for ln in tm.lines for c in line_cuts(ln.text, ln.start, ln.end)])
        edges = [0.0, *cuts, durs[-1]]
        shots += [b - a for a, b in zip(edges, edges[1:])]
        jobs.append({"size": (W, H), "draft": draft, "visual": seg.visual, "project": project, "frames": f1 - f0,
                     "t0": t0, "words": wk, "index": k, "cuts": cuts, "flash": not subcuts,
                     "look": project.raw.get("look"), "out": str(tmp / f"{k:03d}.mp4")})
    cache = out_dir / "segcache-v2"
    cache.mkdir(exist_ok=True)
    code_sig = "".join(f"{p.name}:{p.stat().st_mtime_ns}" for p in sorted(Path(__file__).parent.glob("*.py")))
    data_sig = "".join(f"{p.name}:{p.stat().st_mtime_ns}" for p in sorted(config.EXTRACTS_DIR.glob("*.csv")))
    todo = []
    for j in jobs:
        key = json.dumps({k: j[k] for k in ("size", "draft", "visual", "frames", "t0", "words", "index", "cuts", "look")} |
                         {"claims": project.claims, "c": code_sig, "d": data_sig}, sort_keys=True, default=str)
        cached = cache / (hashlib.sha1(key.encode()).hexdigest() + ".mp4")
        if cached.exists() and cached.stat().st_size > 1000:
            j["out"] = str(cached)
        else:
            j["cache_to"] = str(cached)
            todo.append(j)
    todo.sort(key=lambda j: -j["frames"])
    with ProcessPoolExecutor(max_workers=workers or max(1, os.cpu_count() or 2)) as ex:
        list(ex.map(_render_beat, todo))
    for j in todo:
        shutil.copy(j["out"], j["cache_to"])
    listing = tmp / "list.txt"
    listing.write_text("".join(f"file '{j['out']}'\n" for j in jobs))
    silent = tmp / "video.mp4"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                    "-c", "copy", str(silent)], check=True)
    final = out_dir / f"{piece.id}.mp4"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(silent), "-i", str(norm), "-map", "0:v",
                    "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", str(final)], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    return RenderedV2(final, narr, timings, duration, durs, shots)


def still(project, visual: dict, f: VideoFormat, t: float, dur: float, out: Path, overlay: list[dict] | None = None):
    """One frame of a beat (no captions) as PNG — used for the Shorts cover."""
    from PIL import Image

    from .beats import Ctx, make_beat
    from .draw import background, fit_size, text
    from .style import apply_look
    apply_look(project.raw.get("look"))
    ctx = Ctx(project, f.width, f.height)
    beat = make_beat(visual, ctx)
    canvas = background(f.width, f.height).convert("RGBA")
    beat.draw(canvas, t, dur)
    for o in overlay or []:
        size = fit_size(o["text"], "black", f.width * float(o.get("w", 0.9)), float(o.get("size", 120)) * ctx.u)
        text(canvas, o["text"], float(o.get("x", 0.5)) * f.width, float(o["y"]) * f.height, "black", size,
             o.get("color", "text"), stroke=int(10 * ctx.u))
    canvas.convert("RGB").save(out)
    return out
