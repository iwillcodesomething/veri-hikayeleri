"""Look of Format V2: high contrast, few colours, very large type."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

FONT_DIRS = [Path("/usr/share/fonts/opentype/inter"), Path("/usr/share/fonts/truetype/inter"),
             Path.home() / ".fonts", Path("/Library/Fonts")]
FONTS = {
    "black": ["InterDisplay-Black.otf", "Inter-Black.otf"],
    "xbold": ["InterDisplay-ExtraBold.otf", "Inter-ExtraBold.otf"],
    "bold": ["Inter-Bold.otf", "InterDisplay-Bold.otf"],
    "semi": ["Inter-SemiBold.otf"],
    "medium": ["Inter-Medium.otf"],
}
FALLBACK = ["DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]

C = {
    "bg_top": (6, 8, 14),
    "bg_bottom": (14, 18, 34),
    "text": (255, 255, 255),
    "muted": (139, 147, 167),
    "dim": (58, 65, 82),
    "red": (255, 59, 79),
    "yellow": (255, 210, 63),
    "cyan": (56, 217, 255),
    "green": (61, 255, 158),
    "orange": (255, 140, 66),
    "purple": (180, 120, 255),
    "blue": (70, 125, 255),
    "ocean": (12, 28, 52),
    "land": (44, 54, 76),
    "black": (0, 0, 0),
}


def col(name: str | tuple | None, default: str = "yellow") -> tuple:
    if name is None:
        return C[default]
    if isinstance(name, (tuple, list)):
        return tuple(name)
    if name.startswith("#"):
        h = name.lstrip("#")
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    return C.get(name, C[default])


@lru_cache(maxsize=None)
def _font_path(style: str) -> str:
    for name in FONTS.get(style, FONTS["bold"]):
        for d in FONT_DIRS:
            p = d / name
            if p.exists():
                return str(p)
    for p in FALLBACK:
        try:
            ImageFont.truetype(p, 10)
            return p
        except OSError:
            continue
    raise RuntimeError("Inter ya da DejaVu fontu bulunamadı")


@lru_cache(maxsize=512)
def font(style: str, size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(_font_path(style), max(6, int(round(size))))
