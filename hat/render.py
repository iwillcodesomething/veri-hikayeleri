"""Render a piece (long video or Short) to MP4: frames → ffmpeg, in parallel."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf

from . import config
from .config import VideoFormat
from .subtitles import chunks_for
from .tts import SegmentAudio, narrate

FFMPEG = shutil.which("ffmpeg") or "ffmpeg"


@dataclass
class Rendered:
    video: Path
    audio_wav: Path
    timings: list[SegmentAudio]
    duration: float


def _encode_args(f: VideoFormat, draft: bool) -> list[str]:
    return ["-c:v", "libx264", "-preset", "veryfast" if draft else "medium", "-tune", "animation",
            "-crf", "26" if draft else "19", "-pix_fmt", "yuv420p", "-r", str(config.FPS), "-threads", "2"]


def _render_segment(job: dict) -> str:
    import matplotlib.pyplot as plt

    from .scenes import make_scene
    f: VideoFormat = job["fmt"]
    w, h = f.width, f.height
    if job["draft"]:
        w, h = w // 2, h // 2
    scene = make_scene(job["visual"], job["project"], f)
    fig = plt.figure(figsize=(w / 100, h / 100), dpi=100)
    proc = subprocess.Popen(
        [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}",
         "-r", str(config.FPS), "-i", "-", *_encode_args(f, job["draft"]), job["out"]],
        stdin=subprocess.PIPE)
    n = job["frames"]
    for i in range(n):
        t = i / config.FPS
        overlay = None
        for a, b, txt in job["captions"]:
            if a <= job["t0"] + t < b:
                overlay = txt
                break
        scene.draw(fig, t, n / config.FPS, overlay=overlay)
        fig.canvas.draw()
        buf = np.asarray(fig.canvas.buffer_rgba())
        if buf.shape[0] != h or buf.shape[1] != w:
            raise RuntimeError(f"kare boyutu {buf.shape} != {h}x{w}")
        proc.stdin.write(buf.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg başarısız: {job['out']}")
    plt.close(fig)
    return job["out"]


def loudnorm(wav_in: Path, wav_out: Path, target: float = -14.0) -> dict:
    """Two-pass EBU R128 normalisation to YouTube's reference loudness."""
    p1 = subprocess.run([FFMPEG, "-hide_banner", "-i", str(wav_in), "-af",
                         f"loudnorm=I={target}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                        capture_output=True, text=True, check=True)
    js = p1.stderr[p1.stderr.rfind("{"): p1.stderr.rfind("}") + 1]
    m = json.loads(js)
    af = (f"loudnorm=I={target}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(wav_in), "-af", af, "-ar", "48000", "-ac", "2",
                    str(wav_out)], check=True)
    return m


def render_piece(project, piece, f: VideoFormat, out_dir: Path, burn_captions: bool = False,
                 draft: bool = False, workers: int | None = None) -> Rendered:
    out_dir.mkdir(parents=True, exist_ok=True)
    track, timings = narrate(piece, project.voice, project.speed)
    raw_wav = out_dir / f"{piece.id}.narration.wav"
    sf.write(raw_wav, track, config.AUDIO_RATE)
    norm_wav = out_dir / f"{piece.id}.audio.wav"
    loudnorm(raw_wav, norm_wav)
    duration = len(track) / config.AUDIO_RATE

    captions = []
    if burn_captions:
        lines = [ln for seg in timings for ln in seg.lines]
        captions = chunks_for(lines, max_chars=int(project.raw.get("short_caption_chars", 26)))

    tmp = Path(tempfile.mkdtemp(prefix=f"render-{piece.id}-", dir=out_dir))
    jobs = []
    for k, (seg, tm) in enumerate(zip(piece.segments, timings)):
        f0 = round(tm.start * config.FPS)
        f1 = round(tm.end * config.FPS) if k < len(timings) - 1 else round(duration * config.FPS)
        jobs.append({"fmt": f, "draft": draft, "visual": seg.visual, "project": project,
                     "frames": f1 - f0, "t0": f0 / config.FPS, "captions": captions,
                     "out": str(tmp / f"{k:03d}.mp4")})
    # Pre-flight: draw first/middle/last frame of every scene before the long render.
    import matplotlib.pyplot as plt

    from .scenes import make_scene
    fig = plt.figure(figsize=(f.width / 100, f.height / 100), dpi=100)
    for j in jobs:
        sc = make_scene(j["visual"], project, f)
        d = j["frames"] / config.FPS
        for t in (0.0, d / 2, max(d - 0.05, 0)):
            sc.draw(fig, t, d, overlay="preflight" if captions else None)
            fig.canvas.draw()
    plt.close(fig)
    # Segment cache: identical scene + timing + data → reuse the encoded file.
    cache_dir = out_dir / "segcache"
    cache_dir.mkdir(exist_ok=True)
    data_sig = "".join(f"{p.name}:{p.stat().st_mtime_ns}" for p in sorted(config.EXTRACTS_DIR.glob("*.csv")))
    render_modules = ("scenes.py", "render.py", "config.py", "data.py", "factcheck.py", "subtitles.py")
    code_sig = "".join(f"{p.name}:{p.stat().st_mtime_ns}" for p in sorted(Path(__file__).parent.glob("*.py"))
                       if p.name in render_modules)
    todo = []
    for j in jobs:
        key = json.dumps({"v": j["visual"], "n": j["frames"], "t0": round(j["t0"], 3), "fmt": f.name, "draft": draft,
                          "cap": [c for c in captions if j["t0"] - 1 < c[0] < j["t0"] + j["frames"] / config.FPS + 1],
                          "claims": project.claims, "d": data_sig, "c": code_sig}, sort_keys=True, default=str)
        cached = cache_dir / (hashlib.sha1(key.encode()).hexdigest() + ".mp4")
        if cached.exists() and cached.stat().st_size > 1000:
            j["out"] = str(cached)
        else:
            j["cache_to"] = str(cached)
            todo.append(j)
    workers = workers or max(1, (os.cpu_count() or 2))
    # longest jobs first for better packing
    todo.sort(key=lambda j: -j["frames"])
    with ProcessPoolExecutor(max_workers=workers) as ex:
        list(ex.map(_render_segment, todo))
    for j in todo:
        shutil.copy(j["out"], j["cache_to"])
    listing = tmp / "list.txt"
    listing.write_text("".join(f"file '{j['out']}'\n" for j in jobs))
    silent = tmp / "video.mp4"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                    "-c", "copy", str(silent)], check=True)
    final = out_dir / f"{piece.id}.mp4"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(silent), "-i", str(norm_wav), "-map", "0:v",
                    "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", str(final)], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    raw_wav.unlink(missing_ok=True)
    return Rendered(final, norm_wav, timings, duration)


def probe(path: Path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "format=duration:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def measure_loudness(path: Path) -> float:
    p = subprocess.run([FFMPEG, "-hide_banner", "-i", str(path), "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True, check=True)
    js = p.stderr[p.stderr.rfind("{"): p.stderr.rfind("}") + 1]
    return float(json.loads(js)["input_i"])


def sync_error(video: Path, timings) -> float:
    """Largest gap (s) between a subtitle's sentence start and the speech onset
    found by silence detection in the final video's audio."""
    import bisect
    import re
    p = subprocess.run([FFMPEG, "-hide_banner", "-i", str(video), "-af", "silencedetect=noise=-40dB:d=0.2",
                        "-f", "null", "-"], capture_output=True, text=True, check=True)
    onsets = [float(x) for x in re.findall(r"silence_end: ([0-9.]+)", p.stderr)]
    starts = [ln.start for seg in timings for ln in seg.lines][1:]
    if not onsets or not starts:
        return 0.0
    worst = 0.0
    for st in starts:
        i = bisect.bisect_left(onsets, st)
        worst = max(worst, min(abs(onsets[j] - st) for j in (i - 1, i) if 0 <= j < len(onsets)))
    return worst
