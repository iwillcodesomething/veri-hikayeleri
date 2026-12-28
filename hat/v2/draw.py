"""Pillow drawing helpers for Format V2 (fast, cached, antialiased)."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .style import C, col, font


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def ease_out(p):
    p = clamp(p)
    return 1 - (1 - p) ** 3


def ease_io(p):
    p = clamp(p)
    return 4 * p ** 3 if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2


def back_out(p, s=1.9):
    """Overshoot then settle: used for slams and pops."""
    p = clamp(p)
    p -= 1
    return p * p * ((s + 1) * p + s) + 1


@lru_cache(maxsize=8)
def background(w: int, h: int) -> Image.Image:
    """Vertical gradient + soft centre glow + vignette."""
    y = np.linspace(0, 1, h)[:, None]
    x = np.linspace(-1, 1, w)[None, :]
    top, bot = np.array(C["bg_top"], float), np.array(C["bg_bottom"], float)
    base = top[None, None, :] * (1 - y[..., None]) + bot[None, None, :] * y[..., None]
    yy = np.linspace(-1, 1, h)[:, None]
    r = np.sqrt((x * 0.9) ** 2 + ((yy + 0.25) * 0.55) ** 2)
    glow = np.clip(1 - r, 0, 1) ** 2 * 26
    vign = np.clip(r - 0.75, 0, 1) * 40
    img = base + glow[..., None] * np.array([0.6, 0.8, 1.4]) - vign[..., None]
    rng = np.random.default_rng(7)
    img += rng.normal(0, 1.6, img.shape[:2])[..., None]  # fine grain, kills banding
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")


@lru_cache(maxsize=4096)
def text_img(txt: str, style: str, size: int, fill: tuple, stroke: int = 0, stroke_fill: tuple = (0, 0, 0),
             glow: int = 0) -> Image.Image:
    f = font(style, size)
    l, t, r, b = f.getbbox(txt, stroke_width=stroke)
    pad = stroke + glow * 2 + 4
    w, h = r - l + 2 * pad, b - t + 2 * pad
    im = Image.new("RGBA", (max(w, 1), max(h, 1)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((pad - l, pad - t), txt, font=f, fill=fill + (255,), stroke_width=stroke, stroke_fill=stroke_fill + (255,))
    if glow:
        g = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(g).text((pad - l, pad - t), txt, font=f, fill=fill + (150,))
        g = g.filter(ImageFilter.GaussianBlur(glow))
        g.alpha_composite(im)
        im = g
    return im


def fit_size(txt: str, style: str, max_w: float, start: float, min_size: float = 20) -> int:
    s = start
    while s > min_size:
        l, _, r, _ = font(style, s).getbbox(txt)
        if r - l <= max_w:
            break
        s *= 0.94
    return int(s)


def place(canvas: Image.Image, im: Image.Image, cx: float, cy: float, scale: float = 1.0, alpha: float = 1.0,
          anchor: str = "mm") -> tuple[int, int, int, int]:
    """Composite `im` at (cx, cy). anchor: m=centre, l/r for x, t/b for y."""
    if alpha <= 0.003 or scale <= 0.01:
        return (0, 0, 0, 0)
    if abs(scale - 1) > 0.004:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    if alpha < 0.997:
        a = im.getchannel("A").point(lambda v: int(v * alpha))
        im = im.copy()
        im.putalpha(a)
    ax, ay = anchor[0], anchor[1]
    x = cx - im.width / 2 if ax == "m" else (cx if ax == "l" else cx - im.width)
    y = cy - im.height / 2 if ay == "m" else (cy if ay == "t" else cy - im.height)
    x, y = int(round(x)), int(round(y))
    canvas.alpha_composite(im, (x, y)) if canvas.mode == "RGBA" else canvas.paste(im, (x, y), im)
    return (x, y, x + im.width, y + im.height)


def text(canvas, txt, cx, cy, style="black", size=80, color="text", stroke=0, glow=0, scale=1.0, alpha=1.0,
         anchor="mm"):
    im = text_img(txt, style, int(size), col(color, "text"), int(stroke), (0, 0, 0), int(glow))
    return place(canvas, im, cx, cy, scale, alpha, anchor)


@lru_cache(maxsize=64)
def person_icon(size: int, color: tuple) -> Image.Image:
    """Simple person pictogram, drawn at 4x and downsampled for clean edges."""
    S = size * 4
    im = Image.new("RGBA", (S, int(S * 1.6)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = color + (255,)
    hr = S * 0.22
    d.ellipse([S / 2 - hr, 0, S / 2 + hr, 2 * hr], fill=c)
    top = 2 * hr + S * 0.08
    d.rounded_rectangle([S * 0.18, top, S * 0.82, S * 1.6], radius=S * 0.28, fill=c)
    return im.resize((size, int(size * 1.6)), Image.LANCZOS)


def rounded(canvas, box, radius, fill, alpha=1.0):
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(box, radius=radius, fill=tuple(fill) + (int(255 * alpha),))
    canvas.alpha_composite(layer)


def hook_banner(canvas, lines: list[str], ctx) -> None:
    """The Short's question, black on yellow, readable in frame 0 and at thumbnail size."""
    u, gap = ctx.u, 10 * ctx.u
    size = min(fit_size(ln, "black", ctx.W * 0.84, 92 * u) for ln in lines)
    h = size * 1.32
    y = 0.108 * ctx.H - (h * len(lines) + gap * (len(lines) - 1)) / 2
    for ln in lines:
        im = text_img(ln, "black", size, (12, 12, 14))
        w = im.width + 44 * u
        rounded(canvas, (ctx.W / 2 - w / 2, y, ctx.W / 2 + w / 2, y + h), 16 * u, C["yellow"])
        place(canvas, im, ctx.W / 2, y + h / 2)
        y += h + gap


def hook_pin(canvas, line: str, ctx) -> None:
    """The same question, small, above the chart until it is answered."""
    size = fit_size(line, "black", ctx.W * 0.74, 44 * ctx.u)
    im = text_img(line, "black", size, (12, 12, 14))
    w, h, y = im.width + 30 * ctx.u, size * 1.4, 0.072 * ctx.H
    rounded(canvas, (ctx.W / 2 - w / 2, y - h / 2, ctx.W / 2 + w / 2, y + h / 2), h * 0.3, C["yellow"])
    place(canvas, im, ctx.W / 2, y)


def watch_strip(canvas, spec: dict, ctx, t: float) -> None:
    """Closing call to action over the last chart (instead of a separate end card)."""
    line = f"{spec.get('text', '')}".upper()
    size = fit_size(line, "black", ctx.W * 0.72, 46 * ctx.u)
    im = text_img(line, "black", size, (255, 255, 255))
    w, h, y = im.width + 56 * ctx.u, size * 1.9, 0.776 * ctx.H
    rounded(canvas, (ctx.W / 2 - w / 2, y - h / 2, ctx.W / 2 + w / 2, y + h / 2), h / 2, (226, 34, 52), clamp(t / 0.12))
    place(canvas, im, ctx.W / 2, y, 1.0, clamp(t / 0.12))


class SS:
    """Supersampled drawing layer for a region (lines, polygons, bars)."""

    def __init__(self, box: tuple[int, int, int, int], k: int = 2):
        self.x0, self.y0, x1, y1 = box
        self.k = k
        self.w, self.h = x1 - self.x0, y1 - self.y0
        self.im = Image.new("RGBA", (self.w * k, self.h * k), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def p(self, x, y):
        return ((x - self.x0) * self.k, (y - self.y0) * self.k)

    def line(self, pts, fill, width, alpha=1.0):
        if len(pts) < 2:
            return
        self.d.line([self.p(*q) for q in pts], fill=tuple(fill) + (int(255 * alpha),), width=int(width * self.k),
                    joint="curve")
        r = width * self.k / 2
        for q in (pts[0], pts[-1]):
            x, y = self.p(*q)
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(fill) + (int(255 * alpha),))

    def dashed(self, pts, fill, width, dash=18, gap=14, alpha=1.0):
        # walk along the polyline and emit dash segments
        acc, on, seg = 0.0, True, [pts[0]]
        for a, b in zip(pts, pts[1:]):
            L = math.dist(a, b)
            pos = 0.0
            while pos < L:
                lim = dash if on else gap
                step = min(lim - acc, L - pos)
                pos += step
                acc += step
                q = (a[0] + (b[0] - a[0]) * pos / L, a[1] + (b[1] - a[1]) * pos / L)
                if on:
                    seg.append(q)
                if acc >= lim - 1e-6:
                    if on and len(seg) > 1:
                        self.line(seg, fill, width, alpha)
                    on, acc, seg = not on, 0.0, [q]
        if on and len(seg) > 1:
            self.line(seg, fill, width, alpha)

    def poly(self, pts, fill, alpha=1.0, outline=None, width=0):
        if len(pts) < 3:
            return
        self.d.polygon([self.p(*q) for q in pts], fill=tuple(fill) + (int(255 * alpha),),
                       outline=(tuple(outline) + (255,)) if outline else None, width=int(width * self.k))

    def rect(self, box, fill, radius=0, alpha=1.0):
        x0, y0 = self.p(box[0], box[1])
        x1, y1 = self.p(box[2], box[3])
        if x1 - x0 < 1 or y1 - y0 < 1:
            return
        self.d.rounded_rectangle([x0, y0, x1, y1], radius=radius * self.k, fill=tuple(fill) + (int(255 * alpha),))

    def circle(self, x, y, r, fill, alpha=1.0):
        x, y = self.p(x, y)
        r *= self.k
        self.d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(fill) + (int(255 * alpha),))

    def blit_feather(self, canvas, feather: int):
        """Blit with the top and bottom edges faded out (for layers that overflow their box)."""
        im = self.im.resize((self.w, self.h), Image.LANCZOS) if self.k != 1 else self.im
        ramp = np.ones(self.h)
        f = min(feather, self.h // 3)
        if f > 0:
            ramp[:f] = np.linspace(0, 1, f)
            ramp[-f:] = np.linspace(1, 0, f)
        a = np.asarray(im.getchannel("A"), dtype=np.float32) * ramp[:, None]
        im.putalpha(Image.fromarray(a.astype(np.uint8)))
        canvas.alpha_composite(im, (self.x0, self.y0))

    def blit(self, canvas, glow: float = 0):
        im = self.im.resize((self.w, self.h), Image.LANCZOS) if self.k != 1 else self.im
        if glow:
            g = im.filter(ImageFilter.GaussianBlur(glow))
            canvas.alpha_composite(g, (self.x0, self.y0))
        canvas.alpha_composite(im, (self.x0, self.y0))
