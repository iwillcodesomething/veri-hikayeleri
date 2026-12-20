"""End-to-end build of one project: check → render → package."""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

from PIL import Image

from . import config
from .config import LONG, SHORT
from .factcheck import check_project
from .package import build_package, chapters
from .quality import run_gate
from .render import measure_loudness, probe, render_piece, sync_error
from .script import load_project
from .subtitles import parse_srt, srt
from .thumbnails import render_all


def _info(path: Path, srt_text: str) -> dict:
    pr = probe(path)
    v = next(s for s in pr["streams"] if s["codec_type"] == "video")
    a = [s for s in pr["streams"] if s["codec_type"] == "audio"]
    cues = parse_srt(srt_text)
    return {"path": path, "duration": float(pr["format"]["duration"]), "width": v["width"], "height": v["height"],
            "audio": bool(a), "lufs": measure_loudness(path), "srt": srt_text, "srt_end": cues[-1][1] if cues else 0}


def contact_sheet(videos: list[tuple[Path, list[float]]], out: Path) -> Path:
    """One frame per segment: landscape rows of 6 tiles, then vertical rows of 9."""
    tmp = out.parent / "_frames"
    tmp.mkdir(parents=True, exist_ok=True)
    land, vert = [], []
    k = 0
    for path, times in videos:
        for t in times:
            f = tmp / f"{k:03d}.png"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(path), "-frames:v", "1",
                            str(f)], check=True)
            im = Image.open(f).convert("RGB")
            (vert if im.height > im.width else land).append(im)
            k += 1
    blocks = []
    for tiles, cols, size in ((land, 6, (480, 270)), (vert, 9, (270, 480))):
        if not tiles:
            continue
        rows = (len(tiles) + cols - 1) // cols
        b = Image.new("RGB", (cols * size[0], rows * size[1]), (15, 23, 36))
        for i, t in enumerate(tiles):
            b.paste(t.resize(size), ((i % cols) * size[0], (i // cols) * size[1]))
        blocks.append(b)
    W = max(b.width for b in blocks)
    sheet = Image.new("RGB", (W, sum(b.height for b in blocks) + 20 * (len(blocks) - 1)), (40, 50, 70))
    y = 0
    for b in blocks:
        sheet.paste(b, (0, y))
        y += b.height + 20
    sheet.save(out, quality=85)
    return out


def build_project(name: str, only: str | None = None, draft: bool = False) -> int:
    t0 = time.time()
    project = load_project(name)
    rep = check_project(project)
    print(rep.markdown())
    if not rep.ok:
        print("\nDOĞRULAMA BAŞARISIZ: üretim durduruldu.")
        return 1
    out = config.BUILD_DIR / project.id
    out.mkdir(parents=True, exist_ok=True)
    built: dict = {"shorts": []}
    frames_for_sheet = []
    if only in (None, "long"):
        r = render_piece(project, project.long, LONG, out / "render", draft=draft)
        lines = [ln for seg in r.timings for ln in seg.lines]
        built["long"] = _info(r.video, srt(lines))
        built["long"]["sync"] = sync_error(r.video, r.timings)
        built["chapters"] = chapters(project.long, r.timings)
        frames_for_sheet.append((r.video, [min(tm.start + 0.75 * (tm.end - tm.start), r.duration - 0.2) for tm in r.timings]))
        print(f"uzun video: {built['long']['duration'] / 60:.1f} dk, {built['long']['lufs']:.1f} LUFS")
    if only in (None, "shorts"):
        for piece in project.shorts:
            r = render_piece(project, piece, SHORT, out / "render", burn_captions=True, draft=draft)
            lines = [ln for seg in r.timings for ln in seg.lines]
            info = _info(r.video, srt(lines, max_chars=60))
            info["id"] = piece.id
            info["sync"] = sync_error(r.video, r.timings)
            built["shorts"].append(info)
            frames_for_sheet.append((r.video, [min(tm.start + 0.75 * (tm.end - tm.start), r.duration - 0.2) for tm in r.timings]))
            print(f"{piece.id}: {info['duration']:.1f} sn")
    thumbs = render_all(project, out / "thumbs")
    built["thumbs"] = thumbs
    built["thumb_count"] = len(thumbs)
    built["thumbs_ok"] = bool(thumbs) and all(Image.open(t).size == (1280, 720) and t.stat().st_size < 2_000_000 for t in thumbs)
    built["contact"] = contact_sheet(frames_for_sheet, out / "onizleme-kareler.jpg")
    if only is None:
        gate = run_gate(project, built)
        print(gate.markdown())
        z = build_package(project, built, out, gate.markdown(), rep.markdown())
        print(f"paket: {z} ({z.stat().st_size / 1e6:.1f} MB)")
        if not gate.ok:
            print("KALİTE KAPISI KALDI: paket yalnızca inceleme içindir, yayınlanmamalı.")
            return 2
    print(f"süre: {(time.time() - t0) / 60:.1f} dk")
    return 0
