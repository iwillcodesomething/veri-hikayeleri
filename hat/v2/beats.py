"""Visual vocabulary of Format V2. One beat = one shot of 2-5 seconds.

Every number a beat writes on screen comes from a fact-checked claim
(`{claim: id}`) or straight from a data extract, never typed by hand.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from .. import data
from ..factcheck import _country_rows, evaluate, safe_eval
from . import geo
from .draw import SS, back_out, clamp, ease_io, ease_out, fit_size, person_icon, place, rounded, text, text_img
from .style import C, col


class Ctx:
    def __init__(self, project, w: int, h: int):
        self.project = project
        self.W, self.H = w, h
        self.u = min(w, h) / 1080
        self.vertical = h > w
        if self.vertical:
            self.zone = (0, int(0.155 * h), w, int(0.625 * h))
            self.title_y = 0.118 * h
            self.cap_y = 0.705 * h
            self.src_y = 0.787 * h
        else:
            self.zone = (0, int(0.15 * h), w, int(0.80 * h))
            self.title_y = 0.085 * h
            self.cap_y = 0.875 * h
            self.src_y = 0.955 * h

    # -- claims -------------------------------------------------------------
    def claim(self, cid: str) -> dict:
        if cid not in self.project.claims:
            raise KeyError(f"iddia yok: {cid}")
        return self.project.claims[cid]

    def value(self, v) -> float:
        if isinstance(v, dict) and "claim" in v:
            c = self.claim(v["claim"])
            return evaluate(c, self.project.claims) / float(c.get("scale", 1))
        return float(v)

    def shown(self, v) -> str:
        if isinstance(v, dict) and "claim" in v:
            return str(self.claim(v["claim"])["shown"])
        return str(v)

    def credit_for(self, v) -> str | None:
        from ..factcheck import claim_dataset
        if isinstance(v, dict) and "claim" in v:
            ds = claim_dataset(self.claim(v["claim"]), self.project.claims)
            return data.credit(ds).short if ds else None
        return None


def _decimals(s: str) -> int:
    s = s.replace(",", "")
    return len(s.split(".")[1]) if "." in s else 0


def _fmt_like(v: float, shown: str) -> str:
    d = _decimals(shown)
    out = f"{v:,.{d}f}" if "," in shown else f"{v:.{d}f}"
    return out


class Beat:
    sfx_default: list[str] = []

    def __init__(self, spec: dict, ctx: Ctx):
        self.spec = spec
        self.ctx = ctx
        self.u = ctx.u
        self.credits: list[str] = []
        self.prepare()

    def prepare(self):
        pass

    def add_credit(self, c: str | None):
        if c and c not in self.credits:
            self.credits.append(c)

    def anim(self, dur: float, default: float) -> float:
        return float(self.spec.get("anim", min(default, max(dur * 0.6, 0.4))))

    def title(self, canvas, t):
        tt = self.spec.get("title")
        if not tt:
            return
        a = clamp(t / 0.12)
        size = fit_size(tt.upper(), "xbold", self.ctx.W * 0.84, 50 * self.u)
        box = text(canvas, tt.upper(), self.ctx.W / 2, self.ctx.title_y, "xbold", size, "muted", alpha=a)
        w = (box[2] - box[0]) * ease_out(t / 0.3)
        rounded(canvas, (self.ctx.W / 2 - w / 2, box[3] + 8 * self.u, self.ctx.W / 2 + w / 2, box[3] + 14 * self.u),
                3 * self.u, col(self.spec.get("accent", "yellow")))

    def camera(self, t: float, dur: float) -> tuple[float, float, float]:
        """(scale, dx, dy): a snap zoom on the cut, then a slow push-in."""
        snap = 0.07 * (1 - ease_out(t / 0.16))
        push = 0.03 * clamp(t / max(dur, 0.1))
        return 1.0 + snap + push, 0.0, 0.0

    def draw(self, canvas, t, dur):
        raise NotImplementedError


# ---------------------------------------------------------------------------
class People(Beat):
    """A grid of people that goes dark one by one: 100 → 36 → 13 …"""

    def prepare(self):
        s = self.spec
        self.total = int(s.get("total", 100))
        self.cols = int(s.get("cols", 10))
        self.frm = self.ctx.value(s.get("from", self.total))
        self.to = self.ctx.value(s["to"])
        self.to_shown = self.ctx.shown(s["to"])
        self.add_credit(self.ctx.credit_for(s["to"]))
        rng = np.random.default_rng(int(s.get("seed", 11)))
        perm = rng.permutation(self.total)
        self.rank = np.empty(self.total, int)
        self.rank[perm] = np.arange(self.total)
        self.color = col(s.get("color", "yellow"))

    def draw(self, canvas, t, dur):
        ctx, u = self.ctx, self.u
        self.title(canvas, t)
        x0, y0, x1, y1 = ctx.zone
        zh = y1 - y0
        an = self.anim(dur, 1.6)
        p = ease_io((t - float(self.spec.get("delay", 0.3))) / an)
        lit = self.frm - (self.frm - self.to) * p
        # number
        num = self.to_shown if p >= 1 else f"{round(lit):d}"
        ny = y0 + 0.11 * zh
        pop = back_out(t / 0.22)
        thump = 1 + 0.08 * (1 - ease_out((t - float(self.spec.get("delay", 0.3)) - an) / 0.18)) * (p >= 1)
        prefix = self.spec.get("prefix", "")
        size = 230 * u
        big = text_img(num, "black", int(size), self.color if p < 1 else col(self.spec.get("end_color", "red")),
                       0, (0, 0, 0), int(18 * u))
        if prefix:
            pre = text_img(prefix, "black", int(size * 0.55), C["muted"])
            wtot = pre.width + big.width
            place(canvas, pre, ctx.W / 2 - wtot / 2, ny + size * 0.06, pop, 1, "lm")
            place(canvas, big, ctx.W / 2 - wtot / 2 + pre.width, ny, pop * thump, 1, "lm")
        else:
            place(canvas, big, ctx.W / 2, ny, pop * thump)
        if self.spec.get("label"):
            text(canvas, self.spec["label"], ctx.W / 2, ny + 0.14 * zh, "xbold", 64 * u, "text", alpha=clamp(t / 0.2))
        # grid
        gy0 = y0 + 0.31 * zh
        rows = math.ceil(self.total / self.cols)
        cell = min(ctx.W * 0.86 / self.cols, (y1 - gy0) / (rows * 1.3))
        iw = int(cell * 0.7)
        gx0 = ctx.W / 2 - cell * self.cols / 2
        on = person_icon(iw, self.color)
        off = person_icon(iw, C["dim"])
        for i in range(self.total):
            r, c = divmod(i, self.cols)
            cx = gx0 + (c + 0.5) * cell
            cy = gy0 + (r + 0.5) * cell * 1.3
            fade = clamp(self.rank[i] + 1 - lit)  # 0 = lit, 1 = gone
            appear = clamp((t - 0.012 * i) / 0.12) if self.spec.get("build") else 1.0
            if fade < 1:
                place(canvas, on, cx, cy, appear, (1 - fade) * appear)
            if fade > 0:
                place(canvas, off, cx, cy + fade * cell * 0.18, 1.0, 0.55 * fade * appear)


class Counter(Beat):
    """One huge number that counts up (or down) and lands with a thump."""

    def prepare(self):
        s = self.spec
        self.v = self.ctx.value(s["value"])
        self.shown = self.ctx.shown(s["value"])
        self.frm = float(s.get("from", 0))
        self.add_credit(self.ctx.credit_for(s["value"]))

    def draw(self, canvas, t, dur):
        ctx, u, s = self.ctx, self.u, self.spec
        self.title(canvas, t)
        x0, y0, x1, y1 = ctx.zone
        cy = (y0 + y1) / 2 + float(s.get("dy", 0)) * (y1 - y0)
        an = self.anim(dur, 1.1)
        p = ease_out((t - 0.08) / an)
        val = self.shown if p >= 1 else _fmt_like(self.frm + (self.v - self.frm) * p, self.shown)
        txt = f"{s.get('prefix', '')}{val}{s.get('suffix', '')}"
        final_txt = f"{s.get('prefix', '')}{self.shown}{s.get('suffix', '')}"
        size = fit_size(final_txt, "black", ctx.W * 0.88, float(s.get("size", 330)) * u)
        pop = back_out(t / 0.24)
        thump = 1 + 0.07 * (1 - ease_out((t - 0.08 - an) / 0.2)) * (p >= 1)
        color = col(s.get("color", "yellow"))
        if s.get("kicker"):
            ks = fit_size(s["kicker"], "xbold", ctx.W * 0.86, 56 * u)
            text(canvas, s["kicker"], ctx.W / 2, cy - size * 0.78, "xbold", ks, "muted", alpha=clamp(t / 0.15))
        text(canvas, txt, ctx.W / 2, cy, "black", size, color, glow=int(22 * u), scale=pop * thump)
        if s.get("label"):
            ls = fit_size(s["label"], "xbold", ctx.W * 0.86, 70 * u)
            text(canvas, s["label"], ctx.W / 2, cy + size * 0.72, "xbold", ls, s.get("label_color", "text"),
                 alpha=clamp((t - 0.15) / 0.2))
        if s.get("sub"):
            ss = fit_size(s["sub"], "semi", ctx.W * 0.86, 44 * u)
            text(canvas, s["sub"], ctx.W / 2, cy + size * 0.72 + 80 * u, "semi", ss, "muted",
                 alpha=clamp((t - 0.3) / 0.2))


class Globe(Beat):
    """Spin the planet to one country and light it up."""

    def prepare(self):
        s = self.spec
        self.iso = s["iso"]
        lon, lat = geo.centroid_lonlat(self.iso)
        self.target = (lon + float(s.get("offset", [0, 0])[0]), lat + float(s.get("offset", [0, 0])[1]))
        self.start = tuple(s.get("from", [self.target[0] - 110, 10]))
        self.zoom = float(s.get("zoom", 1.0))
        if "value" in s:
            self.add_credit(self.ctx.credit_for(s["value"]))
        for ds in s.get("credit", []):
            self.add_credit(data.credit(ds).short)
        self.add_credit("map: Natural Earth")

    def draw(self, canvas, t, dur):
        ctx, u, s = self.ctx, self.u, self.spec
        self.title(canvas, t)
        an = self.anim(dur, 1.7)
        p = ease_io(t / an)
        lon = self.start[0] + (self.target[0] - self.start[0]) * p
        lat = self.start[1] + (self.target[1] - self.start[1]) * p
        x0, y0, x1, y1 = ctx.zone
        cx, cy = ctx.W / 2, (y0 + y1) / 2 - 0.02 * (y1 - y0)
        R = min(ctx.W * 0.40, (y1 - y0) * 0.44) * (1 + (self.zoom - 1) * ease_io((t - an * 0.5) / an))
        box = (0, max(0, int(y0 - 0.05 * ctx.H)), ctx.W, min(ctx.H, int(y1 + 0.03 * ctx.H)))
        ss = SS(box, 2)
        ss.circle(cx, cy, R * 1.035, col("cyan"), 0.18)
        ss.circle(cx, cy, R, C["ocean"])
        hi = col(s.get("color", "red"))
        later = []
        for iso, x, y in geo.visible_rings(lon, lat, {self.iso}):
            pts = list(zip(cx + x * R, cy - y * R))
            if iso == self.iso:
                later.append(pts)
            else:
                ss.poly(pts, C["land"], 1.0, outline=C["ocean"], width=1.2)
        glow_a = clamp((t - an * 0.7) / 0.3)
        for pts in later:
            ss.poly(pts, hi, 0.55 + 0.45 * glow_a, outline=(255, 255, 255), width=2.0 * glow_a)
        ss.blit_feather(canvas, int(110 * u))
        if glow_a > 0 and later:
            # pulse ring around the target
            tx, ty, _ = geo.project(np.radians(self.target[0]), np.radians(self.target[1]), lon, lat)
            px, py = cx + float(tx) * R, cy - float(ty) * R
            ring = SS(box, 2)
            for k in range(2):
                ph = ((t - an * 0.7) * 0.9 + k * 0.5) % 1.0
                rr = (30 + 150 * ph) * u
                ring.circle(px, py, rr, hi, 0.0)
                ring.d.ellipse([*ring.p(px - rr, py - rr), *ring.p(px + rr, py + rr)],
                               outline=hi + (int(200 * (1 - ph) * glow_a),), width=int(5 * u * 2))
            ring.blit(canvas)
            label = s.get("label")
            if label:
                ly = cy + R * 0.62 if not ctx.vertical else min(cy + R * 0.78, y1 - 40 * u)
                ls = fit_size(label, "black", ctx.W * 0.86, 96 * u)
                text(canvas, label, ctx.W / 2, ly, "black", ls, "text", stroke=int(8 * u), alpha=glow_a,
                     scale=0.9 + 0.1 * back_out((t - an * 0.7) / 0.25))
            if "value" in s:
                v = f"{s.get('prefix', '')}{ctx.shown(s['value'])}{s.get('suffix', '')}"
                vy = cy - R * 0.62
                text(canvas, v, ctx.W / 2, vy, "black", 200 * u, s.get("value_color", "yellow"), stroke=int(10 * u),
                     glow=int(16 * u), alpha=glow_a, scale=back_out((t - an * 0.75) / 0.28))


class Rank(Beat):
    """Horizontal bars that race in; one country lit red."""

    def prepare(self):
        s = self.spec
        ds, colm, year = s["dataset"], s["column"], int(s["year"])
        self.add_credit(data.credit(ds).short)
        if "auto" in s:
            a = s["auto"]
            df = _country_rows(ds, year).dropna(subset=[colm])
            if a.get("where"):
                df = df[[bool(safe_eval(a["where"], r.to_dict())) for _, r in df.iterrows()]]
            df = df.sort_values(colm, ascending=bool(a.get("ascending", False)), kind="stable").head(int(a.get("n", 5)))
            ents = list(df.entity)
        else:
            ents = [it["entity"] for it in s["items"]]
        labels = {it["entity"]: it.get("label", it["entity"]) for it in s.get("items", [])}
        labels.update(s.get("labels", {}))
        self.items = [{"entity": e, "label": labels.get(e, e), "v": data.value(ds, e, year, colm)} for e in ents]
        for e in s.get("extra", []):
            self.items.append({"entity": e, "label": labels.get(e, e), "v": data.value(ds, e, year, colm), "extra": True})
        self.vmax = float(s.get("vmax", max(it["v"] for it in self.items) * 1.05))
        self.hl = set(s.get("highlight", []))

    def draw(self, canvas, t, dur):
        ctx, u, s = self.ctx, self.u, self.spec
        self.title(canvas, t)
        x0, y0, x1, y1 = ctx.zone
        n = len(self.items)
        row = (y1 - y0) / n
        bx0, bmax = ctx.W * 0.08, ctx.W * 0.66
        ss = SS((0, y0, ctx.W, y1), 2)
        labels = []
        for k, it in enumerate(self.items):
            p = ease_out((t - 0.1 - 0.1 * k) / 0.55)
            hl = it["entity"] in self.hl
            color = col("red") if hl else (C["muted"] if it.get("extra") else col(s.get("color", "cyan")))
            ry = y0 + row * (k + 0.5)
            bh = min(row * 0.36, 70 * u)
            w = bmax * it["v"] / self.vmax * p
            ss.rect((bx0, ry, bx0 + max(w, 2), ry + bh), color, radius=bh * 0.3, alpha=1.0 if hl else 0.85)
            labels.append((it, ry, bh, w, color, hl, p))
        ss.blit(canvas, glow=0)
        fmtv = s.get("value_fmt", "{:.2f}")
        for it, ry, bh, w, color, hl, p in labels:
            a = clamp((t - 0.05) / 0.2)
            text(canvas, it["label"], bx0, ry - 6 * u, "xbold" if hl else "bold", (58 if hl else 46) * u,
                 "text" if hl else "muted", alpha=a, anchor="lb")
            text(canvas, fmtv.format(it["v"] * p if p < 1 else it["v"]), bx0 + w + 18 * u, ry + bh / 2, "black",
                 (72 if hl else 54) * u, color, alpha=a, anchor="lm")


class Line(Beat):
    """A line that draws itself fast, with the value riding on its head."""

    def prepare(self):
        s = self.spec
        self.series = []
        for sp in s["series"]:
            ser = data.series(sp["dataset"], sp["entity"], sp["column"], s.get("start"), s.get("end"))
            ser = ser / float(sp.get("scale", 1))
            self.series.append((sp, ser))
            self.add_credit(data.credit(sp["dataset"]).short)
        allx = np.concatenate([np.asarray(sr.index, float) for _, sr in self.series])
        self.xa, self.xb = float(s.get("start", allx.min())), float(s.get("end", allx.max()))
        ally = np.concatenate([sr.values for _, sr in self.series])
        self.ya, self.yb = float(s.get("ymin", 0)), float(s.get("ymax", ally.max() * 1.1))

    def _box(self):
        x0, y0, x1, y1 = self.ctx.zone
        top = y0 + (0.30 if self.spec.get("ticker") else 0.10) * (y1 - y0)
        return self.ctx.W * 0.11, top, self.ctx.W * 0.86, y1 - 0.08 * (y1 - y0)

    def draw(self, canvas, t, dur):
        ctx, u, s = self.ctx, self.u, self.spec
        self.title(canvas, t)
        bx0, by0, bx1, by1 = self._box()

        def X(yr):
            return bx0 + (yr - self.xa) / (self.xb - self.xa) * (bx1 - bx0)

        def Y(v):
            return by1 - (v - self.ya) / (self.yb - self.ya) * (by1 - by0)

        an = self.anim(dur, 2.2)
        rf = float(s.get("reveal_from", self.xa))
        p = 1.0 if s.get("static") else ease_io((t - 0.1) / an)
        head = rf + (self.xb - rf) * p
        # big background year
        text(canvas, f"{int(round(head))}", (bx0 + bx1) / 2, (by0 + by1) / 2, "black", 260 * u, "dim", alpha=0.55)
        ss = SS((0, int(by0 - 120 * u), ctx.W, int(by1 + 70 * u)), 2)
        for yv in s.get("yticks", []):
            ss.line([(bx0, Y(yv)), (bx1, Y(yv))], C["dim"], 2 * u, 0.6)
        heads = []
        for sp, ser in self.series:
            c = col(sp.get("color", "yellow"))
            xs = np.asarray(ser.index, float)
            vs = ser.values
            keep = xs <= head
            pts = [(X(x), Y(v)) for x, v in zip(xs[keep], vs[keep])]
            if keep.sum() and keep.sum() < len(xs):  # interpolate the head between years
                j = int(keep.sum())
                f = (head - xs[j - 1]) / (xs[j] - xs[j - 1])
                hv = vs[j - 1] + (vs[j] - vs[j - 1]) * f
                pts.append((X(head), Y(hv)))
            else:
                hv = vs[keep][-1] if keep.sum() else vs[0]
            pf = sp.get("proj_from")
            if pf is not None:
                solid = [q for q, x in zip(pts, list(xs[keep]) + [head]) if x <= pf]
                dash = [q for q, x in zip(pts, list(xs[keep]) + [head]) if x >= pf]
                ss.line(solid, c, 9 * u)
                if len(dash) > 1:
                    ss.dashed(dash, c, 8 * u, dash=22 * u * 2, gap=16 * u * 2, alpha=0.9)
            else:
                ss.line(pts, c, 9 * u)
            if pts:
                heads.append((sp, pts[-1], hv, c))
        for h in s.get("hlines", []):
            at = float(h.get("at", 0))
            q = ease_out((t - at) / 0.45)
            if q > 0:
                hc = col(h.get("color", "text"))
                ss.dashed([(bx0, Y(h["y"])), (bx0 + (bx1 - bx0) * q, Y(h["y"]))], hc, 5 * u, dash=24, gap=18)
        for sp, (hx, hy), hv, c in heads:
            pulse = 1 + 0.25 * (0.5 + 0.5 * math.sin(t * 9))
            ss.circle(hx, hy, 22 * u * pulse, c, 0.25)
            ss.circle(hx, hy, 14 * u, c)
        ss.blit(canvas, glow=6 * u)
        for yv in s.get("yticks", []):
            text(canvas, s.get("yfmt", "{:g}").format(yv), bx0 - 14 * u, Y(yv), "semi", 34 * u, "muted", anchor="rm")
        for yr in s.get("xticks", [int(self.xa), int(self.xb)]):
            text(canvas, str(yr), X(yr), by1 + 34 * u, "semi", 36 * u, "muted")
        for h in s.get("hlines", []):
            q = clamp((t - float(h.get("at", 0)) - 0.2) / 0.2)
            if q > 0:
                left = h.get("side") == "left"
                text(canvas, h["label"], bx0 if left else bx1, Y(h["y"]) - 12 * u, "xbold", 50 * u,
                     h.get("color", "text"), alpha=q, anchor="lb" if left else "rb", stroke=int(5 * u))
        fmtv = s.get("value_fmt", "{:.2f}")
        for sp, (hx, hy), hv, c in heads:
            label = s.get("end_label") if p >= 1 and s.get("end_label") else fmtv.format(hv)
            if s.get("ticker"):
                x0, y0, x1, y1 = ctx.zone
                tk = f"{s.get('prefix', '')}{label}{s.get('suffix', '')}"
                text(canvas, tk, ctx.W / 2, y0 + 0.13 * (y1 - y0), "black", 190 * u, c, glow=int(16 * u))
            else:
                ax = "rb" if hx > (bx0 + bx1) / 2 else "lb"
                text(canvas, label, hx + (-22 if ax == "rb" else 22) * u, hy - 22 * u, "black", 96 * u, c,
                     stroke=int(7 * u), anchor=ax)


class Slam(Beat):
    """Words that hit the screen one line at a time."""

    sfx_default = ["impact"]

    def prepare(self):
        s = self.spec
        self.lines = s["lines"]
        self.colors = s.get("colors", ["text"] * len(self.lines))
        st = float(s.get("stagger", 0.32))
        self.times = s.get("times", [i * st for i in range(len(self.lines))])
        rng = np.random.default_rng(5)
        self.dirs = [rng.uniform(0, 2 * math.pi) for _ in self.lines]

    def draw(self, canvas, t, dur):
        ctx, u, s = self.ctx, self.u, self.spec
        self.title(canvas, t)
        x0, y0, x1, y1 = ctx.zone
        sizes = s.get("sizes") or [170] * len(self.lines)
        sz = [fit_size(ln, "black", ctx.W * 0.88, sizes[i] * u) for i, ln in enumerate(self.lines)]
        total = sum(z * 1.12 for z in sz)
        y = (y0 + y1) / 2 - total / 2
        for i, ln in enumerate(self.lines):
            lt = t - self.times[i]
            y += sz[i] * 0.56
            if lt >= 0:
                sc = 1 + 0.55 * (1 - ease_out(lt / 0.16))
                a = clamp(lt / 0.07)
                text(canvas, ln, ctx.W / 2, y, "black", sz[i], self.colors[i], glow=int(14 * u) if i else 0,
                     scale=sc, alpha=a)
            y += sz[i] * 0.56

    def camera(self, t, dur):
        sc, dx, dy = super().camera(t, dur)
        for ti, d in zip(self.times, self.dirs):
            lt = t - ti
            if 0 <= lt < 0.16:
                amp = 16 * self.u * (1 - lt / 0.16)
                dx += amp * math.cos(d + lt * 60)
                dy += amp * math.sin(d + lt * 60)
                sc = max(sc, 1.04)  # leave margin for the shake
        return sc, dx, dy


class Endcard(Beat):
    def draw(self, canvas, t, dur):
        from ..brand import channel
        ctx, u, s = self.ctx, self.u, self.spec
        ch = channel()
        x0, y0, x1, y1 = ctx.zone
        cy = (y0 + y1) / 2
        if s.get("text"):
            ts = fit_size(s["text"], "xbold", ctx.W * 0.86, 64 * u)
            text(canvas, s["text"], ctx.W / 2, cy - 230 * u, "xbold", ts, "muted", alpha=clamp(t / 0.2))
        text(canvas, ch["name"], ctx.W / 2, cy - 40 * u, "black", 170 * u, "text", scale=back_out(t / 0.25))
        text(canvas, ch["tagline"], ctx.W / 2, cy + 70 * u, "semi", 48 * u, "muted", alpha=clamp((t - 0.15) / 0.2))
        pulse = 1 + 0.05 * math.sin(t * 7)
        bw, bh = 420 * u * pulse, 110 * u * pulse
        by = cy + 220 * u
        a = clamp((t - 0.3) / 0.2)
        rounded(canvas, (ctx.W / 2 - bw / 2, by - bh / 2, ctx.W / 2 + bw / 2, by + bh / 2), bh / 2, col("red"), a)
        text(canvas, s.get("button", "FOLLOW"), ctx.W / 2, by, "black", 60 * u * pulse, "text", alpha=a)


BEATS = {"people": People, "counter": Counter, "globe": Globe, "rank": Rank, "line": Line, "slam": Slam,
         "endcard": Endcard}


def make_beat(spec: dict, ctx: Ctx) -> Beat:
    kind = spec.get("type")
    if kind not in BEATS:
        raise ValueError(f"bilinmeyen V2 görsel türü: {kind}")
    return BEATS[kind](spec, ctx)
