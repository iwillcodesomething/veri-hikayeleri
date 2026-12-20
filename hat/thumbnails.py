"""Code-generated thumbnails (1280×720), 2–3 variants per video."""
from __future__ import annotations

import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from . import data  # noqa: E402
from .config import THEME, THUMB, color  # noqa: E402
from .factcheck import evaluate  # noqa: E402


def _bg_chart(fig, spec, rect):
    ax = fig.add_axes(rect)
    ax.axis("off")
    for s in spec:
        ser = data.series(s["dataset"], s["entity"], s["column"], s.get("start"), s.get("end"))
        c = color(s.get("color"))
        ax.plot(ser.index, ser.values, color=c, lw=float(s.get("width", 14)), solid_capstyle="round")
        ax.scatter([ser.index[-1]], [ser.values[-1]], s=900, color=c, zorder=3)
    ax.margins(x=0.02, y=0.08)


def render_variant(project, v: dict, out: Path) -> Path:
    W, H = THUMB.width, THUMB.height
    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100)
    fig.patch.set_facecolor(v.get("bg", THEME["bg"]))
    if chart := v.get("chart"):
        _bg_chart(fig, chart, v.get("chart_rect", [0.42, 0.10, 0.54, 0.80]))
    y = 0.84
    if v.get("claim"):
        c = project.claims[v["claim"]]
        txt = f"{v.get('prefix', '')}{c['shown']}{v.get('suffix', '')}"
        evaluate(c, project.claims)  # fails loudly if the claim cannot be computed
        fig.text(0.06, y, txt, fontsize=150, fontweight="heavy", family=THEME["font_display"],
                 color=color(v.get("color")), va="top", ha="left")
        y -= 0.40
    big = v.get("big", "")
    wrapped = "\n".join(textwrap.wrap(big.upper(), int(v.get("wrap", 12))))
    fig.text(0.06, y, wrapped, fontsize=float(v.get("size", 92)), fontweight="heavy", family=THEME["font_display"],
             color=THEME["text"], va="top", ha="left", linespacing=0.98)
    if small := v.get("small"):
        fig.text(0.06, 0.07, small, fontsize=34, color=color(v.get("small_color"), "accent"), fontweight="bold",
                 va="bottom", ha="left")
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=100, facecolor=fig.get_facecolor())
    plt.close(fig)
    return out


def render_all(project, out_dir: Path) -> list[Path]:
    variants = project.raw.get("thumbnail", {}).get("variants", [])
    return [render_variant(project, v, out_dir / f"kucuk-resim-{chr(65 + i)}.png") for i, v in enumerate(variants)]
