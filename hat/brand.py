"""Channel identity proposals: logo (800×800) and banner (2560×1440, safe area
1546×423 in the centre) for each candidate name, drawn with code."""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Circle, FancyBboxPatch  # noqa: E402

from .config import BUILD_DIR, COLORS, THEME  # noqa: E402

def channel() -> dict:
    """The channel's chosen identity (data/channel.yaml)."""
    import yaml

    from .config import DATA_DIR
    with open(DATA_DIR / "channel.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


# Chosen identity first. The crossing-lines mark is kept from the original
# "Plot Twist Data" proposal so the channel's look stays the same.
CANDIDATES = [
    {"name": "Curvelore", "short": "C", "tagline": "The stories behind the curves",
     "accent": COLORS["solar"], "mark": "twist"},
    {"name": "Plot Twist Data", "short": "PT", "tagline": "The surprising stories inside open data",
     "accent": COLORS["solar"], "mark": "twist"},
    {"name": "The Long Curve", "short": "LC", "tagline": "How the world changes, one chart at a time",
     "accent": COLORS["wind"], "mark": "curve"},
    {"name": "Hundred Dots", "short": "", "tagline": "The world, explained out of 100",
     "accent": COLORS["city"], "mark": "dots"},
]


def _mark(ax, kind: str, accent: str, scale: float = 1.0):
    if kind == "twist":
        x = np.linspace(0, 1, 200)
        y1 = 0.2 + 0.55 * x ** 2.2
        y2 = 0.62 - 0.25 * x
        ax.plot(x, y2, color=COLORS["wind"], lw=14 * scale, solid_capstyle="round")
        ax.plot(x, y1, color=accent, lw=14 * scale, solid_capstyle="round")
        ax.add_patch(Circle((1, y1[-1]), 0.06, color=accent))
    elif kind == "curve":
        x = np.linspace(0, 1, 200)
        y = 0.15 + 0.7 / (1 + np.exp(-9 * (x - 0.55)))
        ax.fill_between(x, y, 0.1, color=accent, alpha=0.18, lw=0)
        ax.plot(x, y, color=accent, lw=16 * scale, solid_capstyle="round")
    else:
        for i in range(10):
            for j in range(10):
                on = i * 10 + j < 58
                ax.add_patch(Circle((0.05 + j * 0.1, 0.95 - i * 0.1), 0.036,
                                    color=accent if on else THEME["grid"]))
    ax.set_xlim(-0.08, 1.08)
    ax.set_ylim(0, 1.05)
    ax.set_aspect("equal")
    ax.axis("off")


def logo(c: dict, out: Path) -> Path:
    fig = plt.figure(figsize=(8, 8), dpi=100)
    fig.patch.set_facecolor(THEME["bg"])
    # YouTube crops the profile picture to a circle: keep the mark inside the
    # central ~60% so nothing touches the edge of that circle.
    ax = fig.add_axes([0.22, 0.22, 0.56, 0.56])
    _mark(ax, c["mark"], c["accent"], scale=1.8)
    fig.savefig(out, dpi=100, facecolor=fig.get_facecolor())
    plt.close(fig)
    return out


def banner(c: dict, out: Path) -> Path:
    W, H = 2560, 1440
    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100)
    fig.patch.set_facecolor(THEME["bg"])
    bg = fig.add_axes([0, 0, 1, 1])
    bg.axis("off")
    xs = np.linspace(0, 1, 400)
    for k in range(7):
        bg.plot(xs, 0.12 + 0.11 * k + 0.05 * np.sin(xs * math.tau * (1 + k * 0.3) + k), color=THEME["grid"],
                lw=2, alpha=0.5)
    bg.set_xlim(0, 1)
    bg.set_ylim(0, 1)
    # safe area (visible on every device): 1546×423 centred
    sw, sh = 1546 / W, 423 / H
    x0, y0 = (1 - sw) / 2, (1 - sh) / 2
    mk = fig.add_axes([x0 + 0.01, y0 + 0.02, sh * H / W * 0.9, sh * 0.9])
    _mark(mk, c["mark"], c["accent"], scale=0.6)
    fig.text(x0 + sh * H / W + 0.02, 0.5 + 0.03, c["name"], fontsize=92, fontweight="heavy",
             family=THEME["font_display"], color=THEME["text"], va="center")
    fig.text(x0 + sh * H / W + 0.022, 0.5 - 0.06, c["tagline"], fontsize=40, color=c["accent"], va="center")
    fig.add_artist(FancyBboxPatch((x0, y0), sw, sh, boxstyle="square,pad=0", transform=fig.transFigure,
                                  fill=False, ec=THEME["muted"], lw=1, ls=(0, (6, 6)), alpha=0.0))
    fig.savefig(out, dpi=100, facecolor=fig.get_facecolor())
    plt.close(fig)
    return out


def export_for_youtube(c: dict, out_dir: Path) -> list[Path]:
    """Upload-ready files for the chosen name: PNG and JPG, checked sizes."""
    from PIL import Image
    slug = c["name"].lower().replace(" ", "-")
    made = []
    b = banner(c, out_dir / f"{slug}-kapak-2560x1440.png")
    lg = logo(c, out_dir / f"{slug}-profil-800x800.png")
    for png in (b, lg):
        im = Image.open(png).convert("RGB")
        jpg = png.with_suffix(".jpg")
        im.save(jpg, quality=92)
        made += [png, jpg]
    for f in made:
        w, h = Image.open(f).size
        assert (w, h) in {(2560, 1440), (800, 800)}, (f, w, h)
        assert f.stat().st_size < 6_000_000, f
    return made


def build_brand(out_dir: Path | None = None) -> str:
    out_dir = out_dir or BUILD_DIR / "kimlik"
    out_dir.mkdir(parents=True, exist_ok=True)
    made = []
    for i, c in enumerate(CANDIDATES, start=1):
        slug = c["name"].lower().replace(" ", "-")
        made.append(logo(c, out_dir / f"{i}-{slug}-logo.png"))
        made.append(banner(c, out_dir / f"{i}-{slug}-kapak.png"))
    return "\n".join(str(m) for m in made)
