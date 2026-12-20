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

_BASE = dict(C)

# Format V3 "looks": each video picks one, and the gate keeps two long videos in a row from sharing it, so the
# channel does not read as one template stamped out again and again (YouTube "inauthentic content" rule).
# Only the background and the accent change; yellow stays the colour of numbers, text stays white.
LOOKS: dict[str, dict[str, tuple]] = {
    "gece": {},  # V2 look: navy night, red accent
    "murekkep": {"bg_top": (4, 16, 18), "bg_bottom": (8, 38, 44), "red": (255, 122, 69), "ocean": (6, 30, 36),
                 "land": (36, 62, 66), "cyan": (120, 240, 220)},
    "bordo": {"bg_top": (20, 6, 12), "bg_bottom": (46, 12, 26), "red": (64, 220, 255), "ocean": (30, 10, 22),
              "land": (70, 40, 56), "cyan": (255, 150, 190)},
    "grafit": {"bg_top": (12, 12, 12), "bg_bottom": (34, 34, 36), "red": (255, 92, 160), "ocean": (22, 22, 26),
               "land": (60, 60, 66), "green": (170, 255, 90)},
    "gunes": {"bg_top": (24, 14, 4), "bg_bottom": (52, 30, 8), "red": (255, 70, 70), "ocean": (34, 22, 10),
              "land": (78, 58, 34), "cyan": (110, 200, 255)},
}


def apply_look(name: str | dict | None) -> str:
    """Set the palette for this process. Unknown names fall back to the V2 look.
    A dict is a client's own palette (Fiverr orders): {base: gece, bg_top: "#0b1f3a", red: "#ff6a00", …}."""
    if isinstance(name, dict):
        custom = dict(name)
        base = custom.pop("base", "gece")
        apply_look(base)
        for k, v in custom.items():
            if isinstance(v, str) and v.startswith("#"):
                h = v.lstrip("#")
                C[k] = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
        return "ozel"
    name = name if name in LOOKS else "gece"
    C.clear()
    C.update(_BASE)
    C.update(LOOKS[name])
    return name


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
