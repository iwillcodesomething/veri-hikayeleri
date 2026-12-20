"""Paths, video formats and visual theme shared by the pipeline."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
EXTRACTS_DIR = DATA_DIR / "extracts"
SOURCES_FILE = DATA_DIR / "sources.yaml"
MANIFEST_FILE = DATA_DIR / "manifest.json"
PROJECTS_DIR = ROOT / "projects"
CACHE_DIR = Path(os.environ.get("HAT_CACHE", ROOT / ".cache"))
BUILD_DIR = Path(os.environ.get("HAT_BUILD", ROOT / "build"))
MODELS_DIR = Path(os.environ.get("HAT_MODELS", ROOT / "models"))

KOKORO_MODEL = MODELS_DIR / "kokoro-v1.0.onnx"
KOKORO_VOICES = MODELS_DIR / "voices-v1.0.bin"
# Model files: Kokoro-82M weights (Apache-2.0, hexgrad) converted to ONNX by
# the kokoro-onnx project (MIT). See KARARLAR.md for the license check.
KOKORO_URLS = {
    "kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
    "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
}

FPS = 30
AUDIO_RATE = 24000


@dataclass(frozen=True)
class VideoFormat:
    name: str
    width: int
    height: int

    @property
    def vertical(self) -> bool:
        return self.height > self.width

    @property
    def scale(self) -> float:
        """Font scale relative to a 1080 px short side."""
        return min(self.width, self.height) / 1080


LONG = VideoFormat("long", 1920, 1080)
SHORT = VideoFormat("short", 1080, 1920)
THUMB = VideoFormat("thumb", 1280, 720)

# Dark, calm palette. Series colours are chosen per topic in scripts; these are
# the defaults and the named colours scripts may refer to.
THEME = {
    "bg": "#0f1724",
    "panel": "#16213a",
    "grid": "#2a3654",
    "text": "#eef2f8",
    "muted": "#9aa7bd",
    "accent": "#ffb627",
    "font": "Inter",
    "font_display": "Inter Display",
}

COLORS = {
    "solar": "#ffb627",
    "wind": "#4cc9f0",
    "coal": "#8d99ae",
    "gas": "#c77dff",
    "nuclear": "#80ed99",
    "hydro": "#4895ef",
    "accent": "#ffb627",
    "city": "#ff7b54",
    "rural": "#7bd389",
    "blue": "#4cc9f0",
    "red": "#ef476f",
    "green": "#80ed99",
    "purple": "#c77dff",
    "gray": "#8d99ae",
    "white": "#eef2f8",
}


def color(name: str | None, default: str = "accent") -> str:
    if not name:
        return COLORS[default]
    return COLORS.get(name, name)
