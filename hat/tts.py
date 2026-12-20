"""Local text-to-speech with Kokoro-82M (Apache-2.0) via kokoro-onnx (MIT).

Speech is synthesised one sentence at a time so subtitle timings are exact at
sentence level. Results are cached by (text, voice, speed).
"""
from __future__ import annotations

import hashlib
import urllib.request
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
import soundfile as sf

from . import config

SENTENCE_GAP = 0.28  # seconds of silence between sentences
SEGMENT_GAP = 0.55   # extra silence after a segment


def ensure_model() -> None:
    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    for name, url in config.KOKORO_URLS.items():
        target = config.MODELS_DIR / name
        if target.exists():
            continue
        print("indiriliyor:", url)
        tmp = target.with_suffix(".part")
        with urllib.request.urlopen(url, timeout=600) as resp, open(tmp, "wb") as out:
            while chunk := resp.read(1 << 20):
                out.write(chunk)
        tmp.replace(target)


@lru_cache(maxsize=1)
def _engine():
    from kokoro_onnx import Kokoro
    ensure_model()
    return Kokoro(str(config.KOKORO_MODEL), str(config.KOKORO_VOICES))


# Pronunciation fixes applied only to the spoken text (subtitles keep the original).
SPOKEN_FIXES = {
    "TWh": "terawatt-hours",
    "%": " percent",
    "km²": "square kilometres",
}


def spoken(text: str) -> str:
    for a, b in SPOKEN_FIXES.items():
        text = text.replace(a, b)
    return text


def synth(text: str, voice: str, speed: float) -> np.ndarray:
    key = hashlib.sha1(f"{voice}|{speed}|{text}".encode()).hexdigest()
    cache = config.CACHE_DIR / "tts" / f"{key}.wav"
    if cache.exists():
        audio, _ = sf.read(cache, dtype="float32")
        return audio
    audio, sr = _engine().create(spoken(text), voice=voice, speed=speed, lang="en-us")
    assert sr == config.AUDIO_RATE, sr
    audio = _trim(np.asarray(audio, dtype=np.float32))
    cache.parent.mkdir(parents=True, exist_ok=True)
    sf.write(cache, audio, sr)
    return audio


def _trim(audio: np.ndarray, thresh: float = 0.004) -> np.ndarray:
    idx = np.flatnonzero(np.abs(audio) > thresh)
    if idx.size == 0:
        return audio
    pad = int(0.03 * config.AUDIO_RATE)
    return audio[max(0, idx[0] - pad): idx[-1] + pad]


@dataclass
class Line:
    text: str
    start: float
    end: float


@dataclass
class SegmentAudio:
    segment_id: str
    start: float
    end: float          # end of scene (includes trailing gap)
    lines: list[Line]


def narrate(piece, voice: str, speed: float, lead_in: float = 0.35) -> tuple[np.ndarray, list[SegmentAudio]]:
    """Return the full narration track and per-segment / per-sentence timings."""
    sr = config.AUDIO_RATE
    chunks = [np.zeros(int(lead_in * sr), np.float32)]
    t = lead_in
    out: list[SegmentAudio] = []
    for seg in piece.segments:
        seg_start = t if out else 0.0
        lines = []
        for i, sentence in enumerate(seg.sentences()):
            audio = synth(sentence, voice, speed)
            dur = len(audio) / sr
            lines.append(Line(sentence, t, t + dur))
            chunks.append(audio)
            t += dur
            gap = SENTENCE_GAP if i < len(seg.sentences()) - 1 else SEGMENT_GAP
            hold = float(seg.visual.get("hold", 0)) if i == len(seg.sentences()) - 1 else 0
            chunks.append(np.zeros(int((gap + hold) * sr), np.float32))
            t += gap + hold
        out.append(SegmentAudio(seg.id, seg_start, t, lines))
    tail = 1.2
    chunks.append(np.zeros(int(tail * sr), np.float32))
    out[-1].end += tail
    track = np.concatenate(chunks)
    return track, out
