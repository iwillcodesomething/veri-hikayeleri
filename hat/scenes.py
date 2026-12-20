"""Scene renderers: each visual type draws one frame with matplotlib.

All scenes share a layout that adapts to landscape (long video) and vertical
(Shorts) formats. Every number drawn comes either from a data extract or from
a fact-checked claim, so what viewers read matches what they hear.
"""
from __future__ import annotations

import math
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Rectangle  # noqa: E402

from . import data  # noqa: E402
from .config import THEME, VideoFormat, color  # noqa: E402
from .factcheck import evaluate  # noqa: E402

plt.rcParams.update({
    "font.family": [THEME["font"], "DejaVu Sans"],
    "text.color": THEME["text"],
    "axes.edgecolor": THEME["grid"],
    "axes.labelcolor": THEME["muted"],
    "xtick.color": THEME["muted"],
    "ytick.color": THEME["muted"],
    "axes.facecolor": "none",
    "figure.facecolor": THEME["bg"],
})


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def ease(p: float) -> float:
    return 1 - (1 - clamp(p)) ** 3


def ease_io(p: float) -> float:
    p = clamp(p)
    return 4 * p ** 3 if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2


def fmt(v: float, pattern: str = "{:,.0f}") -> str:
    return pattern.format(v)


class Layout:
    def __init__(self, f: VideoFormat):
        self.f = f
        self.s = f.scale
        if f.vertical:
            self.title_xy = (0.08, 0.835)
            self.title_wrap = 20
            self.title_size = 50
            self.sub_xy = (0.08, 0.735)
            self.sub_wrap = 34
            self.axes = [0.10, 0.415, 0.60, 0.27]
            self.source_xy = (0.08, 0.335)
            self.caption_xy = (0.46, 0.255)
            self.center = (0.46, 0.56)
            self.text_wrap = 18
        else:
            self.title_xy = (0.06, 0.905)
            self.title_wrap = 52
            self.title_size = 40
            self.sub_xy = (0.06, 0.845)
            self.sub_wrap = 90
            self.axes = [0.07, 0.13, 0.76, 0.64]
            self.source_xy = (0.06, 0.04)
            self.caption_xy = (0.5, 0.08)
            self.center = (0.5, 0.52)
            self.text_wrap = 36

    def pt(self, size: float) -> float:
        return size * self.s


class Scene:
    """Base class. Subclasses implement prepare() and draw_content()."""

    def __init__(self, spec: dict, project, fmt_: VideoFormat):
        self.spec = spec
        self.project = project
        self.L = Layout(fmt_)
        self.f = fmt_
        self.credits: list[str] = []
        self.prepare()

    # ---- helpers ---------------------------------------------------------
    def claim_value(self, cid: str) -> float:
        c = self.project.claims[cid]
        return evaluate(c, self.project.claims) / float(c.get("scale", 1))

    def claim_credit(self, cid: str):
        from .factcheck import claim_dataset
        ds = claim_dataset(self.project.claims[cid], self.project.claims)
        if ds:
            self.add_credit(ds)

    def claim_shown(self, cid: str) -> str:
        return str(self.project.claims[cid]["shown"])

    def add_credit(self, dataset_id: str):
        cr = data.credit(dataset_id).short
        if cr not in self.credits:
            self.credits.append(cr)

    def progress(self, t: float, dur: float, delay: float = 0.25) -> float:
        anim = float(self.spec.get("anim", min(max(dur * 0.62, 1.6), 7.0)))
        return clamp((t - delay) / anim)

    # ---- frame -----------------------------------------------------------
    def draw(self, fig, t: float, dur: float, overlay: str | None = None):
        fig.clf()
        fig.patch.set_facecolor(THEME["bg"])
        self.draw_header(fig, t)
        self.draw_content(fig, t, dur)
        if self.credits and not self.spec.get("hide_source"):
            x, y = self.L.source_xy
            fig.text(x, y, "Source: " + "; ".join(self.credits), fontsize=self.L.pt(15 if not self.f.vertical else 19),
                     color=THEME["muted"], ha="left", va="bottom", alpha=0.9)
        if overlay:
            self.draw_caption(fig, overlay)
        # fade in / out
        a = 0.0
        fi, fo = float(self.spec.get("fade_in", 0.35)), 0.3
        if t < fi:
            a = 1 - t / fi
        elif t > dur - fo:
            a = clamp((t - (dur - fo)) / fo)
        if a > 0:
            fig.add_artist(Rectangle((0, 0), 1, 1, transform=fig.transFigure, color=THEME["bg"], alpha=a, zorder=100))

    def draw_header(self, fig, t):
        title = self.spec.get("title")
        if not title:
            return
        p = ease(t / 0.6)
        x, y = self.L.title_xy
        wrapped = "\n".join(textwrap.wrap(title, self.L.title_wrap))
        fig.text(x, y - 0.012 * (1 - p), wrapped, fontsize=self.L.pt(self.L.title_size), fontweight="bold",
                 family=THEME["font_display"], ha="left", va="top", alpha=p, linespacing=1.05)
        sub = self.spec.get("subtitle")
        if sub:
            sx, sy = self.L.sub_xy
            n_lines = wrapped.count("\n") + 1
            if self.f.vertical:
                sy = y - 0.032 * n_lines - 0.012
            elif n_lines > 1:
                sy = y - 0.058 * n_lines - 0.004
            fig.text(sx, sy, "\n".join(textwrap.wrap(sub, self.L.sub_wrap)), fontsize=self.L.pt(24 if not self.f.vertical else 30),
                     color=THEME["muted"], ha="left", va="top", alpha=ease((t - 0.2) / 0.6))

    def draw_caption(self, fig, text: str):
        x, y = self.L.caption_xy
        size = self.L.pt(56 if self.f.vertical else 34)
        wrapped = "\n".join(textwrap.wrap(text, 22 if self.f.vertical else 60))
        fig.text(x, y, wrapped, fontsize=size, fontweight="heavy", ha="center", va="center", color="white",
                 family=THEME["font_display"], zorder=50, linespacing=1.1,
                 bbox=dict(boxstyle="round,pad=0.35,rounding_size=0.4", fc="#000000", ec="none", alpha=0.62))

    def draw_content(self, fig, t, dur):  # pragma: no cover - abstract
        raise NotImplementedError

    def prepare(self):
        pass

    def axes(self, fig, rect=None):
        ax = fig.add_axes(rect or self.L.axes)
        ax.set_facecolor("none")
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.spines["left"].set_visible(False)
        ax.tick_params(labelsize=self.L.pt(18 if not self.f.vertical else 24), length=0, pad=6)
        ax.grid(axis="y", color=THEME["grid"], lw=1, alpha=0.8)
        ax.set_axisbelow(True)
        return ax


# ---------------------------------------------------------------- scenes --
class TitleScene(Scene):
    def prepare(self):
        self.bg = None
        if bs := self.spec.get("bg_series"):
            self.bg = data.series(bs["dataset"], bs["entity"], bs["column"], bs.get("start"), bs.get("end"))
            self.bg_color = color(bs.get("color"))

    def draw_content(self, fig, t, dur):
        cx, cy = self.L.center
        if self.bg is not None:
            ax = fig.add_axes([0, 0.0, 1, 0.75] if not self.f.vertical else [0, 0.35, 1, 0.35])
            ax.axis("off")
            p = ease(t / max(dur * 0.8, 1))
            s = self.bg
            n = max(2, int(len(s) * p))
            ax.fill_between(s.index[:n], s.values[:n], color=self.bg_color, alpha=0.10, lw=0)
            ax.plot(s.index[:n], s.values[:n], color=self.bg_color, alpha=0.35, lw=3 * self.L.s)
            ax.set_xlim(s.index.min(), s.index.max())
            ax.set_ylim(0, s.max() * 1.05)
        kicker = self.spec.get("kicker")
        lines = self.spec.get("lines", [])
        size = self.L.pt(float(self.spec.get("size", 76 if not self.f.vertical else 84)))
        gap = size / 72 * 1.25 / (self.f.height / 100)
        total = len(lines) * gap
        y0 = cy + total / 2
        if kicker:
            fig.text(cx, y0 + gap * 0.6, kicker.upper(), ha="center", va="center", fontsize=self.L.pt(26),
                     color=THEME["accent"], fontweight="bold", alpha=ease(t / 0.5))
        for i, line in enumerate(lines):
            p = ease((t - 0.25 - 0.35 * i) / 0.6)
            wrapped = "\n".join(textwrap.wrap(line, self.L.text_wrap if self.f.vertical else 40))
            fig.text(cx, y0 - gap * (i + 0.5) - 0.02 * (1 - p), wrapped, ha="center", va="center",
                     fontsize=size, fontweight="heavy", family=THEME["font_display"], alpha=p,
                     color=color(self.spec.get("colors", [None] * 9)[i], "white") if self.spec.get("colors") else THEME["text"])


class BigNumberScene(Scene):
    def prepare(self):
        cid = self.spec["claim"]
        self.final_text = self.claim_shown(cid)
        self.value = self.claim_value(cid)
        self.decimals = len(self.final_text.split(".")[1]) if "." in self.final_text else 0
        self.target = float(self.final_text.replace(",", ""))
        self.claim_credit(cid)

    def draw_content(self, fig, t, dur):
        p = ease_io(self.progress(t, dur) * 1.0)
        start = float(self.spec.get("from", 0))
        if p >= 0.999:
            num = self.final_text
        else:
            v = start + (self.target - start) * p
            num = f"{v:,.{self.decimals}f}"
        cx, cy = self.L.center
        txt = f"{self.spec.get('prefix', '')}{num}{self.spec.get('suffix', '')}"
        final_txt = f"{self.spec.get('prefix', '')}{self.final_text}{self.spec.get('suffix', '')}"
        base = 190 if not self.f.vertical else 150
        fit = 13 if not self.f.vertical else 7  # characters that fit at the base size
        size = base * min(1.0, fit / max(len(final_txt), 1))
        fig.text(cx, cy + 0.04, txt, ha="center", va="center", fontsize=self.L.pt(size),
                 fontweight="heavy", family=THEME["font_display"], color=color(self.spec.get("color")))
        if unit := self.spec.get("unit"):
            fig.text(cx, cy - 0.10 if not self.f.vertical else cy - 0.06, unit, ha="center", va="center",
                     fontsize=self.L.pt(40), color=THEME["text"], alpha=ease((t - 0.4) / 0.6))
        if cap := self.spec.get("caption"):
            wrapped = "\n".join(textwrap.wrap(cap, 50 if not self.f.vertical else 26))
            fig.text(cx, cy - (0.20 if not self.f.vertical else 0.12), wrapped, ha="center", va="top",
                     fontsize=self.L.pt(30 if not self.f.vertical else 36), color=THEME["muted"], alpha=ease((t - 0.8) / 0.7))


class LineScene(Scene):
    def prepare(self):
        sp = self.spec
        self.start, self.end = sp.get("start"), sp.get("end")
        self.series = []
        for s in sp["series"]:
            ser = data.series(s["dataset"], s["entity"], s["column"], self.start, self.end) / float(s.get("scale", sp.get("scale", 1)))
            self.series.append((s, ser))
            self.add_credit(s["dataset"])
        self.x0 = min(ser.index.min() for _, ser in self.series)
        self.x1 = max(ser.index.max() for _, ser in self.series)
        self.ymax = max(ser.max() for _, ser in self.series)
        self.ymin = min(0, min(ser.min() for _, ser in self.series))

    def _visible(self, ser, xe):
        xs = [x for x in ser.index if x <= xe]
        ys = [ser.loc[x] for x in xs]
        nxt = [x for x in ser.index if x > xe]
        if xs and nxt:
            x_a, x_b = xs[-1], nxt[0]
            frac = (xe - x_a) / (x_b - x_a)
            xs.append(xe)
            ys.append(ser.loc[x_a] + (ser.loc[x_b] - ser.loc[x_a]) * frac)
        return xs, ys

    def draw_content(self, fig, t, dur):
        sp = self.spec
        ax = self.axes(fig)
        reveal = sp.get("reveal", True)
        p = ease_io(self.progress(t, dur)) if reveal else 1.0
        xe = self.x0 + (self.x1 - self.x0) * p
        log = sp.get("log", False)
        yfmt = sp.get("yfmt", "{:,.0f}")
        vis_max = 0
        labels: list[dict] = []
        for s, ser in self.series:
            xs, ys = self._visible(ser, xe)
            if not xs:
                continue
            c = color(s.get("color"))
            lw = float(s.get("width", 5)) * self.L.s
            alpha = float(s.get("alpha", 1))
            ax.plot(xs, ys, color=c, lw=lw, alpha=alpha, solid_capstyle="round", zorder=3)
            if s.get("fill"):
                ax.fill_between(xs, ys, color=c, alpha=0.12, lw=0)
            ax.scatter([xs[-1]], [ys[-1]], s=(14 * self.L.s) ** 2, color=c, zorder=4, alpha=alpha)
            vis_max = max(vis_max, max(ys))
            if sp.get("end_labels", True):
                lab = s.get("label", s["entity"])
                val = fmt(ys[-1], s.get("value_fmt", sp.get("value_fmt", yfmt)))
                labels.append({"x": xs[-1], "y": ys[-1], "text": f"{lab}  {val}" if sp.get("show_values", True) else lab,
                               "color": c, "alpha": alpha})
        if log:
            ax.set_yscale("log")
            ax.set_ylim(sp.get("ymin", max(min(ser.min() for _, ser in self.series), 1e-3) * 0.8), self.ymax * 2)
        else:
            top = self.ymax * 1.12
            if sp.get("ydynamic") and vis_max > 0:
                top = max(vis_max * 1.25, float(sp.get("ydynamic_min", 0)))
            ax.set_ylim(sp.get("ymin", self.ymin), sp.get("ymax", top))
        ax.set_xlim(self.x0, self.x1 + (self.x1 - self.x0) * (0.02 if self.f.vertical else 0.02))
        self._place_labels(fig, ax, labels)
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: fmt(v, yfmt)))
        ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(5 if self.f.vertical else 7, integer=True))
        if sp.get("year_counter", True) and reveal:
            ax.text(0.02, 0.95, f"{int(round(xe))}", transform=ax.transAxes, fontsize=self.L.pt(64),
                    color=THEME["muted"], alpha=0.35, fontweight="bold", va="top", ha="left")
        for ref in sp.get("hlines", []):
            ax.axhline(ref["y"], color=THEME["muted"], lw=2 * self.L.s, ls=(0, (4, 4)), alpha=0.8)
            ax.text(self.x0, ref["y"], " " + ref.get("label", ""), va="bottom", ha="left", color=THEME["muted"],
                    fontsize=self.L.pt(20))
        for an in sp.get("annotations", []):
            if xe + 1e-6 < an["year"]:
                continue
            s, ser = self.series[an.get("series", 0)]
            if an["year"] not in ser.index:
                continue
            y = ser.loc[an["year"]]
            a = ease((xe - an["year"]) / max((self.x1 - self.x0) * 0.08, 0.5)) if reveal else ease((t - 0.5) / 0.6)
            ax.annotate(an["text"], (an["year"], y), xytext=(an.get("dx", -40) * self.L.s, an.get("dy", 60) * self.L.s),
                        textcoords="offset points", ha=an.get("ha", "right"), va="center",
                        fontsize=self.L.pt(22 if not self.f.vertical else 26), color=THEME["text"], alpha=a,
                        arrowprops=dict(arrowstyle="-", color=THEME["muted"], lw=1.5 * self.L.s, alpha=a),
                        bbox=dict(boxstyle="round,pad=0.3", fc=THEME["panel"], ec="none", alpha=0.9 * a))
        if (mk := sp.get("mark_year")) and xe >= mk:
            ax.axvline(mk, color=THEME["accent"], lw=2 * self.L.s, alpha=0.7 * ease((xe - mk) / 1.0), ls=(0, (3, 3)))


    def _place_labels(self, fig, ax, labels):
        """End-of-line labels, pushed apart vertically so they never overlap."""
        if not labels:
            return
        size = self.L.pt(22 if not self.f.vertical else 26)
        min_gap = size * 1.25  # points
        to_pt = 72 / fig.dpi
        for lab in labels:
            lab["py"] = ax.transData.transform((lab["x"], lab["y"]))[1] * to_pt
        order = sorted(labels, key=lambda d: d["py"])
        placed = []
        for lab in order:
            y = lab["py"]
            if placed and y - placed[-1] < min_gap:
                y = placed[-1] + min_gap
            placed.append(y)
            lab["ty"] = y
        # recentre the stack so it stays near the line ends
        shift = sum(d["py"] - d["ty"] for d in order) / len(order)
        for lab in order:
            ax.annotate(lab["text"], (lab["x"], lab["y"]), xytext=(12 * self.L.s, lab["ty"] + shift - lab["py"]),
                        textcoords="offset points", va="center", ha="left", fontsize=size, color=lab["color"],
                        fontweight="bold", alpha=lab["alpha"], annotation_clip=False)


class BarsScene(Scene):
    def prepare(self):
        sp = self.spec
        items = []
        if top := sp.get("top"):
            df = data.table(top["dataset"])
            df = df[df.year == int(top["year"])]
            if "iso_code" in df.columns:
                df = df[df.iso_code.notna() & ~df.iso_code.astype(str).str.startswith("OWID")]
            df = df[df.entity != "World"]
            if top.get("where"):
                from .factcheck import safe_eval
                df = df[[bool(safe_eval(top["where"], r.to_dict())) for _, r in df.iterrows()]]
            df = df.dropna(subset=[top["column"]]).nlargest(int(top.get("n", 10)), top["column"])
            for _, r in df.iterrows():
                items.append({"label": top.get("labels", {}).get(r.entity, r.entity), "entity": r.entity,
                              "value": float(r[top["column"]]) / float(top.get("scale", 1))})
            self.add_credit(top["dataset"])
            for extra in top.get("include", []):
                if extra not in df.entity.values:
                    v = data.value(top["dataset"], extra, top["year"], top["column"]) / float(top.get("scale", 1))
                    items.append({"label": extra, "entity": extra, "value": v, "extra": True})
        for it in sp.get("items", []):
            v = data.value(it["dataset"], it["entity"], it["year"], it["column"]) / float(it.get("scale", 1))
            if sp.get("rise_from") is not None:
                v -= data.value(it["dataset"], it["entity"], sp["rise_from"], it["column"]) / float(it.get("scale", 1))
            items.append({"label": it.get("label", it["entity"]), "entity": it["entity"], "value": v, "color": it.get("color")})
            self.add_credit(it["dataset"])
        if sp.get("sort", True):
            items.sort(key=lambda x: x["value"], reverse=True)
        self.items = items
        self.vmax = max(i["value"] for i in items)

    def draw_content(self, fig, t, dur):
        sp = self.spec
        ax = self.axes(fig)
        ax.grid(False)
        n = len(self.items)
        hl = set(sp.get("highlight", []))
        vfmt = sp.get("value_fmt", "{:,.0f}")
        for i, it in enumerate(self.items):
            p = ease((t - 0.3 - i * 0.12) / 1.2)
            y = n - 1 - i
            c = color(it.get("color") or (sp.get("color") if (not hl or it["entity"] in hl) else "gray"))
            if hl and it["entity"] not in hl and not it.get("color"):
                c = "#3d4d6e"
            ax.barh(y, it["value"] * p, color=c, height=0.68, zorder=3)
            ax.text(-self.vmax * 0.015, y, it["label"], ha="right", va="center", fontsize=self.L.pt(22 if not self.f.vertical else 26),
                    color=THEME["text"], fontweight="bold" if it["entity"] in hl else "normal")
            ax.text(it["value"] * p + self.vmax * 0.015, y, fmt(it["value"] * p, vfmt), ha="left", va="center",
                    fontsize=self.L.pt(22 if not self.f.vertical else 26), color=THEME["text"], alpha=ease(p * 1.5))
        ax.set_xlim(0, self.vmax * 1.18)
        ax.set_ylim(-0.6, n - 0.4)
        ax.set_yticks([])
        ax.set_xticks([])
        ax.spines["bottom"].set_visible(False)
        # leave room for labels on the left
        pos = ax.get_position()
        lab_w = 0.20 if not self.f.vertical else 0.26
        ax.set_position([pos.x0 + lab_w, pos.y0, pos.width - lab_w, pos.height])


class CompareScene(Scene):
    def prepare(self):
        self.items = []
        for it in self.spec["items"]:
            if "claim" in it:
                v = self.claim_value(it["claim"])
                shown = self.claim_shown(it["claim"])
                self.claim_credit(it["claim"])
            else:
                v = data.value(it["dataset"], it["entity"], it["year"], it["column"]) / float(it.get("scale", 1))
                shown = None
                self.add_credit(it["dataset"])
            self.items.append({**it, "value": v, "shown": shown})
        self.vmax = max(i["value"] for i in self.items)

    def draw_content(self, fig, t, dur):
        sp = self.spec
        ax = self.axes(fig)
        ax.grid(False)
        n = len(self.items)
        vfmt = sp.get("value_fmt", "{:,.0f}")
        for i, it in enumerate(self.items):
            p = ease((t - 0.3 - i * 0.5) / 1.4)
            c = color(it.get("color"))
            ax.bar(i, it["value"] * p, color=c, width=0.58, zorder=3)
            txt = (it["shown"] if (it["shown"] and p > 0.999) else fmt(it["value"] * p, vfmt))
            txt = f"{sp.get('prefix', '')}{txt}{sp.get('suffix', '')}"
            ax.text(i, it["value"] * p + self.vmax * 0.03, txt, ha="center", va="bottom",
                    fontsize=self.L.pt(40 if not self.f.vertical else 40), fontweight="heavy", alpha=ease(p * 2),
                    family=THEME["font_display"])
            ax.text(i, -self.vmax * 0.05, it.get("label", ""), ha="center", va="top", fontsize=self.L.pt(26 if not self.f.vertical else 28),
                    color=THEME["text"])
            if it.get("note"):
                ax.text(i, -self.vmax * 0.14, it["note"], ha="center", va="top", fontsize=self.L.pt(19 if not self.f.vertical else 22),
                        color=THEME["muted"])
        ax.set_xlim(-0.6, n - 0.4)
        ax.set_ylim(0, self.vmax * 1.22)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.spines["bottom"].set_visible(False)


class StackedScene(Scene):
    def prepare(self):
        sp = self.spec
        self.layers = []
        for s in sp["series"]:
            ser = data.series(sp["dataset"], sp["entity"], s["column"], sp.get("start"), sp.get("end"))
            self.layers.append((s, ser))
        self.add_credit(sp["dataset"])
        self.years = sorted(set.intersection(*[set(s.index) for _, s in self.layers]))
        if rem := sp.get("remainder"):
            import pandas as pd
            total = sum(s.reindex(self.years) for _, s in self.layers)
            self.layers.append(({"label": rem.get("label", "Other"), "color": rem.get("color", "gray"), "alpha": 0.5},
                                (100 - total).clip(lower=0)))

    def draw_content(self, fig, t, dur):
        sp = self.spec
        ax = self.axes(fig)
        p = ease_io(self.progress(t, dur))
        x0, x1 = self.years[0], self.years[-1]
        xe = x0 + (x1 - x0) * p
        ys = [y for y in self.years if y <= xe] or [x0]
        bottom = [0.0] * len(ys)
        labels = []
        for s, ser in self.layers:
            vals = [ser.loc[y] for y in ys]
            top = [b + v for b, v in zip(bottom, vals)]
            c = color(s.get("color"))
            ax.fill_between(ys, bottom, top, color=c, alpha=float(s.get("alpha", 0.85)), lw=0, step=None)
            if p > 0.98:
                labels.append(((bottom[-1] + top[-1]) / 2, f"{s.get('label') or s.get('column')} {vals[-1]:.0f}%", c))
            bottom = top
        ax.set_xlim(x0, x1)
        ax.set_ylim(0, 100)
        if labels:
            # spread labels so that thin layers do not overlap (min gap in data units)
            gap = 5.2 if not self.f.vertical else 6.5
            placed = []
            for y, txt, c in sorted(labels):
                y2 = max(y, placed[-1][0] + gap) if placed else y
                placed.append((y2, txt, c))
            over = placed[-1][0] - 98
            if over > 0:
                placed = [(y - over, txt, c) for y, txt, c in placed]
            a = ease((p - 0.98) * 50)
            for y, txt, c in placed:
                ax.text(x1 + (x1 - x0) * 0.015, y, txt, va="center", fontsize=self.L.pt(20 if not self.f.vertical else 24),
                        color=c, fontweight="bold", alpha=a, clip_on=False)
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
        ax.text(0.02, 0.95, f"{int(round(xe))}", transform=ax.transAxes, fontsize=self.L.pt(60), color="white",
                alpha=0.5, fontweight="bold", va="top")


class DotsScene(Scene):
    def prepare(self):
        cid = self.spec["claim"]
        self.value = self.claim_value(cid)
        self.claim_credit(cid)

    def draw_content(self, fig, t, dur):
        sp = self.spec
        n_fill = int(round(self.value))
        cols = 10
        cx, cy = self.L.center
        size = 0.44 if not self.f.vertical else 0.52
        w = size * (self.f.height / self.f.width) if not self.f.vertical else size
        h = w * self.f.width / self.f.height
        lift = 0.02 if not self.f.vertical else 0.10
        ax = fig.add_axes([cx - w / 2, cy - h / 2 + lift, w, h])
        ax.axis("off")
        ax.set_xlim(-0.6, cols - 0.4)
        ax.set_ylim(-0.6, cols - 0.4)
        ax.set_aspect("equal")
        k_on = int(n_fill * ease(self.progress(t, dur)))
        fill = color(sp.get("color"))
        idx = 0
        for r in range(cols):
            for c_ in range(cols):
                on = idx < k_on
                ax.add_patch(plt.Circle((c_, cols - 1 - r), 0.36, color=fill if on else THEME["grid"], alpha=1 if on else 0.7))
                idx += 1
        if cap := sp.get("caption"):
            fig.text(cx, cy - h / 2 + lift - 0.02, "\n".join(textwrap.wrap(cap, 60 if not self.f.vertical else 30)), ha="center", va="top",
                     fontsize=self.L.pt(28 if not self.f.vertical else 34), color=THEME["text"], alpha=ease((t - 1) / 0.6))


class TextScene(Scene):
    def draw_content(self, fig, t, dur):
        cx, cy = self.L.center
        lines = self.spec.get("lines", [])
        size = self.L.pt(float(self.spec.get("size", 54 if not self.f.vertical else 62)))
        step = size / 72 * 1.35 / (self.f.height / 100)
        wrapped = ["\n".join(textwrap.wrap(l, self.L.text_wrap if self.f.vertical else 44)) for l in lines]
        heights = [w.count("\n") + 1 for w in wrapped]
        total = sum(heights) * step + (len(lines) - 1) * step * 0.5
        y = cy + total / 2
        emph = set(self.spec.get("emphasis", [0]))
        for i, (w, hgt) in enumerate(zip(wrapped, heights)):
            p = ease((t - 0.2 - 0.7 * i) / 0.6)
            y_mid = y - hgt * step / 2
            fig.text(cx, y_mid - 0.015 * (1 - p), w, ha="center", va="center", fontsize=size,
                     fontweight="heavy" if i in emph else "medium", family=THEME["font_display"],
                     color=color(self.spec.get("color")) if i in emph else THEME["text"], alpha=p, linespacing=1.1)
            y -= hgt * step + step * 0.5


class MultiplesScene(Scene):
    def prepare(self):
        sp = self.spec
        self.panels = []
        for e in sp["entities"]:
            ent = e if isinstance(e, str) else e["entity"]
            lab = ent if isinstance(e, str) else e.get("label", ent)
            ser = data.series(sp["dataset"], ent, sp["column"], sp.get("start"), sp.get("end"))
            self.panels.append((lab, ser))
        self.add_credit(sp["dataset"])

    def draw_content(self, fig, t, dur):
        sp = self.spec
        n = len(self.panels)
        cols = int(sp.get("cols", 3 if not self.f.vertical else 2))
        rows = math.ceil(n / cols)
        x0, y0, W, H = self.L.axes
        if not self.f.vertical:
            y0, H = 0.10, 0.68
        else:
            y0, H = 0.40, 0.34
        p = ease_io(self.progress(t, dur))
        thr = sp.get("threshold")
        for i, (lab, ser) in enumerate(self.panels):
            r, c = divmod(i, cols)
            cw, ch = W / cols, H / rows
            ax = fig.add_axes([x0 + c * cw + cw * 0.08, y0 + (rows - 1 - r) * ch + ch * 0.18, cw * 0.84, ch * 0.62])
            ax.set_facecolor("none")
            for s_ in ax.spines.values():
                s_.set_visible(False)
            ax.tick_params(labelsize=self.L.pt(15 if not self.f.vertical else 19), length=0)
            xa, xb = ser.index.min(), ser.index.max()
            xe = xa + (xb - xa) * p
            xs = [x for x in ser.index if x <= xe]
            ys = [ser.loc[x] for x in xs]
            col = color(sp.get("color"))
            if thr is not None:
                ax.axhline(thr, color=THEME["muted"], lw=1.5 * self.L.s, ls=(0, (3, 3)))
                cross = next((x for x in ser.index if ser.loc[x] >= thr), None)
                if cross is not None and xe >= cross:
                    ax.scatter([cross], [ser.loc[cross]], s=(12 * self.L.s) ** 2, color="white", zorder=5)
                    lab_c = str(cross) if cross > xa else f"before {xa}"
                    ax.text(cross, thr + (sp.get("ymax", 100) * 0.08), lab_c, ha="center", fontsize=self.L.pt(17 if not self.f.vertical else 20),
                            color="white", fontweight="bold")
            ax.fill_between(xs, ys, color=col, alpha=0.18, lw=0)
            ax.plot(xs, ys, color=col, lw=3.5 * self.L.s)
            ax.set_xlim(xa, xb)
            ax.set_ylim(0, sp.get("ymax", 100))
            ax.set_xticks([xa, xb])
            ax.set_yticks([])
            last = f"{ys[-1]:.0f}%" if ys else ""
            ax.set_title(f"{lab}  {last}", loc="left", fontsize=self.L.pt(21 if not self.f.vertical else 24), color=THEME["text"],
                         fontweight="bold", pad=4)


class EndcardScene(Scene):
    def draw_content(self, fig, t, dur):
        cx, cy = self.L.center
        name = self.project.raw.get("channel_name")
        if name is None:
            from .brand import channel
            name = channel().get("name", "")
        fig.text(cx, cy + 0.18, self.spec.get("question", ""), ha="center", va="center",
                 fontsize=self.L.pt(44), fontweight="bold", family=THEME["font_display"], alpha=ease(t / 0.6),
                 wrap=True)
        fig.text(cx, cy + 0.10, self.spec.get("note", "All sources are listed in the description."), ha="center",
                 va="center", fontsize=self.L.pt(26), color=THEME["muted"], alpha=ease((t - 0.4) / 0.6))
        if not self.f.vertical:
            # empty frames where the creator can place YouTube end-screen elements
            for x in (0.18, 0.52):
                fig.add_artist(FancyBboxPatch((x, 0.16), 0.30, 0.30, boxstyle="round,pad=0,rounding_size=0.015",
                                              transform=fig.transFigure, fc=THEME["panel"], ec=THEME["grid"], lw=2, alpha=0.6))
        if name:
            fig.text(cx, 0.08, name, ha="center", fontsize=self.L.pt(24), color=THEME["accent"], fontweight="bold")


SCENES = {
    "title": TitleScene, "big_number": BigNumberScene, "line": LineScene, "bars": BarsScene,
    "compare": CompareScene, "stacked": StackedScene, "dots": DotsScene, "text": TextScene,
    "multiples": MultiplesScene, "endcard": EndcardScene,
}


def make_scene(spec: dict, project, f: VideoFormat) -> Scene:
    return SCENES[spec["type"]](spec, project, f)
