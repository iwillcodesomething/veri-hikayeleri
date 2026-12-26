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
            self.zone = (0, int(0.15 * h), w, int(0.87 * h))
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
        land = not ctx.vertical
        ny = y0 + 0.11 * zh if not land else (y0 + y1) / 2 - 0.08 * zh
        numx = ctx.W / 2 if not land else ctx.W * 0.27
        pop = back_out(t / 0.22)
        thump = 1 + 0.08 * (1 - ease_out((t - float(self.spec.get("delay", 0.3)) - an) / 0.18)) * (p >= 1)
        prefix = self.spec.get("prefix", "")
        size = 230 * u
        big = text_img(num, "black", int(size), self.color if p < 1 else col(self.spec.get("end_color", "red")),
                       0, (0, 0, 0), int(18 * u))
        if prefix:
            pre = text_img(prefix, "black", int(size * 0.55), C["muted"])
            wtot = pre.width + big.width
            place(canvas, pre, numx - wtot / 2, ny + size * 0.06, pop, 1, "lm")
            place(canvas, big, numx - wtot / 2 + pre.width, ny, pop * thump, 1, "lm")
        else:
            place(canvas, big, numx, ny, pop * thump)
        if self.spec.get("label"):
            text(canvas, self.spec["label"], numx, ny + (0.14 if not land else 0.20) * zh, "xbold", 64 * u, "text",
                 alpha=clamp(t / 0.2))
        # grid
        rows = math.ceil(self.total / self.cols)
        if land:
            gy0 = y0 + 0.02 * zh
            cell = min(ctx.W * 0.40 / self.cols, (y1 - gy0) / (rows * 1.3))
            gx0 = ctx.W * 0.73 - cell * self.cols / 2
        else:
            gy0 = y0 + 0.31 * zh
            cell = min(ctx.W * 0.86 / self.cols, (y1 - gy0) / (rows * 1.3))
            gx0 = ctx.W / 2 - cell * self.cols / 2
        iw = int(cell * 0.7)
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

    sfx_default = ["count"]  # V7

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
                # yakınlaşınca etiket kadrajın altına taşmasın (yatay uzun videoda da)
                ly = min(cy + R * 0.62, y1 - 40 * u) if not ctx.vertical else min(cy + R * 0.78, y1 - 40 * u)
                ls = fit_size(label, "black", ctx.W * 0.86, 96 * u)
                text(canvas, label, ctx.W / 2, ly, "black", ls, "text", stroke=int(8 * u), alpha=glow_a,
                     scale=0.9 + 0.1 * back_out((t - an * 0.7) / 0.25))
            if "value" in s:
                v = f"{s.get('prefix', '')}{ctx.shown(s['value'])}{s.get('suffix', '')}"
                vy = cy - R * 0.62
                # zoom büyütünce rakam başlığın üstüne binmesin ve kadrajın dışına çıkmasın (dikey ve yatay)
                vy = max(vy, ctx.title_y + (160 if ctx.vertical else 150) * u)
                text(canvas, v, ctx.W / 2, vy, "black", 200 * u, s.get("value_color", "yellow"), stroke=int(10 * u),
                     glow=int(16 * u), alpha=glow_a, scale=back_out((t - an * 0.75) / 0.28))


class Rank(Beat):
    """Horizontal bars that race in; one country lit red."""

    sfx_default = ["pop"]  # V7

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
        sc = float(s.get("scale", 1))
        self.items = [{"entity": e, "label": labels.get(e, e), "v": data.value(ds, e, year, colm) / sc} for e in ents]
        for e in s.get("extra", []):
            self.items.append({"entity": e, "label": labels.get(e, e), "v": data.value(ds, e, year, colm) / sc,
                               "extra": True})
        self.vmax = float(s.get("vmax", max(it["v"] for it in self.items) * 1.05))
        self.hl = set(s.get("highlight", []))

    def draw(self, canvas, t, dur):
        ctx, u, s = self.ctx, self.u, self.spec
        self.title(canvas, t)
        x0, y0, x1, y1 = ctx.zone
        n = len(self.items)
        row = (y1 - y0) / n
        bx0, bmax = ctx.W * 0.08, ctx.W * float(s.get("bar_max", 0.66))
        ss = SS((0, y0, ctx.W, y1), 2)
        labels = []
        for k, it in enumerate(self.items):
            p = ease_out((t - 0.1 - 0.1 * k) / 0.55)
            hl = it["entity"] in self.hl
            color = col("red") if hl else (C["muted"] if it.get("extra") else col(s.get("color", "cyan")))
            ry = y0 + row * (k + 0.5)
            bh = min(row * 0.36, float(s.get("bar_h", 70)) * u)
            w = bmax * it["v"] / self.vmax * p
            ss.rect((bx0, ry, bx0 + max(w, 2), ry + bh), color, radius=bh * 0.3, alpha=1.0 if hl else 0.85)
            labels.append((it, ry, bh, w, color, hl, p))
        ss.blit(canvas, glow=0)
        fmtv = s.get("value_fmt", "{:.2f}")
        fs = float(s.get("font", 1))  # isteğe bağlı büyütme (dikey karede az öğeli sıralama için)
        for it, ry, bh, w, color, hl, p in labels:
            a = clamp((t - 0.05) / 0.2)
            text(canvas, it["label"], bx0, ry - 6 * u, "xbold" if hl else "bold", (58 if hl else 46) * fs * u,
                 "text" if hl else "muted", alpha=a, anchor="lb")
            text(canvas, fmtv.format(it["v"] * p if p < 1 else it["v"]), bx0 + w + 18 * u, ry + bh / 2, "black",
                 (72 if hl else 54) * fs * u, color, alpha=a, anchor="lm")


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
        bottom = 0.08 if self.ctx.vertical else 0.14
        return self.ctx.W * 0.11, top, self.ctx.W * 0.86, y1 - bottom * (y1 - y0)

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
        placed: list[float] = []
        for sp, (hx, hy), hv, c in sorted(heads, key=lambda h: h[1][1]):
            while any(abs(hy - q) < 95 * u for q in placed):
                hy += 95 * u
            placed.append(hy)
            label = s.get("end_label") if p >= 1 and s.get("end_label") else fmtv.format(hv)
            if sp.get("label") and not s.get("ticker"):
                label = f"{sp['label']} {label}"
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


class Map(Beat):
    """Flat world map; countries fill in by value (sweeping west to east)."""

    LAT_TOP, LAT_BOT = 84.0, -57.0

    def prepare(self):
        s = self.spec
        ds, colm = s["dataset"], s["column"]
        self.add_credit(data.credit(ds).short)
        self.add_credit("map: Natural Earth")
        df = data.table(ds)
        if "iso3" not in df.columns and "iso_code" in df.columns:  # OWID tabloları: ISO kodu iso_code sütununda
            df = df.assign(iso3=df.iso_code.where(~df.iso_code.astype(str).str.startswith("OWID")))
        if "change" in s:
            a, b = (int(x) for x in s["change"])
            va = df[df.year == a].set_index("iso3")[colm]
            vb = df[df.year == b].set_index("iso3")[colm]
            vals = ((vb / va - 1) * 100).dropna()
        else:
            vals = df[df.year == int(s["year"])].set_index("iso3")[colm].dropna()
        vals = vals[vals.index.notna()]
        bins = [float(x) for x in s["bins"]]
        cols = [col(c) for c in s["colors"]]
        self.fill = {}
        for iso, v in vals.items():
            for k in range(len(bins) - 1):
                if bins[k] <= v < bins[k + 1] or (k == len(bins) - 2 and v == bins[-1]):
                    self.fill[iso] = cols[k]
                    break
        self.cols = cols
        self.names = {iso: e for e, iso in df.dropna(subset=["iso3"]).groupby("entity")["iso3"].first().items()}
        self.iso_of = {e: iso for iso, e in self.names.items()}

    def _xy(self, lon, lat, box):
        x0, y0, x1, y1 = box
        x = x0 + (lon + 180) / 360 * (x1 - x0)
        y = y0 + (self.LAT_TOP - lat) / (self.LAT_TOP - self.LAT_BOT) * (y1 - y0)
        return x, y

    def draw(self, canvas, t, dur):
        ctx, u, s = self.ctx, self.u, self.spec
        self.title(canvas, t)
        x0, y0, x1, y1 = ctx.zone
        legend_h = 70 * u if s.get("legend") else 0
        avail_h = (y1 - y0) - legend_h
        mw = min(ctx.W * 0.94, avail_h * 360 / (self.LAT_TOP - self.LAT_BOT) * 0.78)
        mh = mw * (self.LAT_TOP - self.LAT_BOT) / 360 / 0.78
        bx0 = ctx.W / 2 - mw / 2
        box = (bx0, y0, bx0 + mw, y0 + mh)
        ss = SS((0, int(y0), ctx.W, int(y0 + mh + 2)), 2)
        an = self.anim(dur, 1.4)
        sweep = ease_io((t - 0.1) / an)
        hl = set(self.iso_of.get(e, e) for e in s.get("highlight", []))
        for iso, c in geo.countries().items():
            if iso == "ATA":
                continue
            fillc = self.fill.get(iso)
            for r in c["fast"] if iso not in hl else c["rings"]:
                lon, lat = np.degrees(r[:, 0]), np.degrees(r[:, 1])
                if lon.max() - lon.min() > 300:  # ring crossing the date line: skip the sliver
                    continue
                xs = box[0] + (lon + 180) / 360 * mw
                ys = box[1] + (self.LAT_TOP - lat) / (self.LAT_TOP - self.LAT_BOT) * mh
                pts = list(zip(xs, ys))
                reached = fillc is not None and (lon.mean() + 180) / 360 <= sweep
                ss.poly(pts, fillc if reached else C["land"], 1.0, outline=C["bg_top"], width=0.8)
                if iso in hl and reached:
                    ss.poly(pts, fillc, 1.0, outline=(255, 255, 255), width=2.2)
        ss.blit(canvas)
        for lab in s.get("labels", []):
            iso = self.iso_of.get(lab["entity"], lab["entity"])
            if iso not in geo.countries():
                continue
            lon, lat = geo.centroid_lonlat(iso)
            if (lon + 180) / 360 > sweep:
                continue
            lx, ly = self._xy(lon + float(lab.get("dx", 0)), lat + float(lab.get("dy", 0)), box)
            text(canvas, lab.get("text", lab["entity"]), lx, ly, "black", float(lab.get("size", 34)) * u, "text",
                 stroke=int(5 * u), alpha=clamp((t - 0.2) / 0.3))
        if s.get("legend"):
            items = list(zip(s["legend"], self.cols))
            sw = 34 * u
            widths = [text_img(lbl, "bold", int(32 * u), C["text"]).width + sw + 40 * u for lbl, _ in items]
            x = ctx.W / 2 - sum(widths) / 2
            ly = y0 + mh + legend_h * 0.55
            for (lbl, c), w in zip(items, widths):
                rounded(canvas, (x, ly - sw / 2, x + sw, ly + sw / 2), 6 * u, c, clamp(t / 0.3))
                text(canvas, lbl, x + sw + 12 * u, ly, "bold", 32 * u, "text", alpha=clamp(t / 0.3), anchor="lm")
                x += w


class Shares(Beat):
    """Stacked 100% bars: each row a year, each part a region's share of the world."""

    def prepare(self):
        s = self.spec
        ds = s["dataset"]
        self.add_credit(data.credit(ds).short)
        total = s.get("total", "World")
        colm = s.get("column", "pop")
        self.rows = []
        for y in s["years"]:
            tot = data.value(ds, total, int(y), colm)
            parts = [(pt.get("label", pt["entity"]), col(pt.get("color", "cyan")),
                      data.value(ds, pt["entity"], int(y), colm) / tot * 100) for pt in s["parts"]]
            self.rows.append((str(y), parts))

    def draw(self, canvas, t, dur):
        ctx, u, s = self.ctx, self.u, self.spec
        self.title(canvas, t)
        x0, y0, x1, y1 = ctx.zone
        n = len(self.rows)
        top = y0 + 0.14 * (y1 - y0)
        row = (y1 - top) / n
        bx0, bw = ctx.W * 0.17, ctx.W * 0.76
        bh = min(row * 0.55, 140 * u)
        # legend
        names = [lbl for lbl, _, _ in self.rows[0][1]]
        colors = [c for _, c, _ in self.rows[0][1]]
        lx = ctx.W / 2 - len(names) * 260 * u / 2
        for i, (nm, c) in enumerate(zip(names, colors)):
            rounded(canvas, (lx + i * 260 * u, y0 + 22 * u, lx + i * 260 * u + 30 * u, y0 + 52 * u), 6 * u, c)
            text(canvas, nm, lx + i * 260 * u + 42 * u, y0 + 37 * u, "bold", 34 * u, "text", anchor="lm")
        for k, (yr, parts) in enumerate(self.rows):
            p = ease_out((t - 0.15 - 0.45 * k) / 0.6)
            if p <= 0:
                continue
            ry = top + row * (k + 0.5)
            text(canvas, yr, bx0 - 24 * u, ry, "black", 64 * u, "text", anchor="rm", alpha=clamp(p * 3))
            ss = SS((0, int(ry - bh / 2 - 2), ctx.W, int(ry + bh / 2 + 2)), 2)
            x = bx0
            segs = []
            for lbl, c, v in parts:
                w = bw * v / 100 * p
                ss.rect((x, ry - bh / 2, x + max(w - 3 * u, 1), ry + bh / 2), c, radius=8 * u)
                segs.append((x, w, v, lbl))
                x += w
            ss.blit(canvas)
            for sx, w, v, lbl in segs:
                if w > 90 * u and p > 0.6:
                    text(canvas, f"{v:.0f}%", sx + w / 2, ry, "black", 50 * u, (10, 12, 20), alpha=clamp((p - 0.6) / 0.3))


class Milestones(Beat):
    """A timeline that pops each milestone in turn, with the gap since the previous one."""

    def prepare(self):
        s = self.spec
        self.items = []
        for it in s["items"]:
            y = self.ctx.value(it["year"])
            self.add_credit(self.ctx.credit_for(it["year"]))
            self.items.append((it["label"], int(round(y)), it.get("color")))
        self.a, self.b = float(s.get("start", self.items[0][1] - 10)), float(s.get("end", self.items[-1][1] + 10))

    def draw(self, canvas, t, dur):
        ctx, u, s = self.ctx, self.u, self.spec
        self.title(canvas, t)
        x0, y0, x1, y1 = ctx.zone
        ax0, ax1 = ctx.W * 0.06, ctx.W * 0.94
        ay = (y0 + y1) / 2 + 0.05 * (y1 - y0)

        def X(yr):
            return ax0 + (yr - self.a) / (self.b - self.a) * (ax1 - ax0)
        an = self.anim(dur, 3.0)
        n = len(self.items)
        step = an / max(n, 1)
        ss = SS((0, int(ay - 40 * u), ctx.W, int(ay + 40 * u)), 2)
        ss.line([(ax0, ay), (ax1, ay)], C["dim"], 6 * u)
        shown = [(lbl, yr, c, clamp((t - 0.1 - k * step) / 0.25)) for k, (lbl, yr, c) in enumerate(self.items)]
        vis = [it for it in shown if it[3] > 0]
        if vis:
            ss.line([(ax0, ay), (X(vis[-1][1]), ay)], col(s.get("color", "yellow")), 6 * u)
        for lbl, yr, c, q in vis:
            ss.circle(X(yr), ay, 16 * u * back_out(q), col(c or s.get("color", "yellow")))
        ss.blit(canvas)
        for k, (lbl, yr, c, q) in enumerate(shown):
            if q <= 0:
                continue
            up = k % 2 == 0
            ly = ay - 70 * u if up else ay + 70 * u
            text(canvas, lbl, X(yr), ly - (30 * u if up else -30 * u), "black", 64 * u, c or s.get("color", "yellow"),
                 scale=back_out(q), alpha=clamp(q * 2))
            text(canvas, str(yr), X(yr), ly + (24 * u if up else -24 * u), "bold", 34 * u, "muted", alpha=clamp(q * 2))
            if k and s.get("gaps", True):
                prev = shown[k - 1][1]
                gx = (X(prev) + X(yr)) / 2
                if X(yr) - X(prev) > 160 * u:
                    text(canvas, f"{yr - prev} yrs", gx, ay + (110 * u if up else -110 * u), "semi", 30 * u,
                         "text", alpha=clamp(q * 2) * 0.85)


class Scatter(Beat):
    """Countries as dots: x and y from one dataset and year. One country lit; an optional shaded zone
    ("spend less, live longer") is drawn relative to that country's own dot, so the zone is computed, not typed."""

    def prepare(self):
        s = self.spec
        ds, year = s["dataset"], int(s["year"])
        self.add_credit(data.credit(ds).short)
        df = _country_rows(ds, year).dropna(subset=[s["x"], s["y"]])
        if s.get("where"):
            df = df[[bool(safe_eval(s["where"], r.to_dict())) for _, r in df.fillna(float("nan")).iterrows()]]
        self.logx = bool(s.get("log_x", False))
        sx = float(s.get("x_scale", 1))
        self.pts = [(r.entity, float(r[s["x"]]) / sx, float(r[s["y"]])) for _, r in df.iterrows()]
        if self.logx:
            self.pts = [p for p in self.pts if p[1] > 0]
        self.pts.sort(key=lambda p: p[1])  # dots appear left to right
        xs = [p[1] for p in self.pts]
        ys = [p[2] for p in self.pts]
        self.xa, self.xb = float(s.get("xmin", min(xs))), float(s.get("xmax", max(xs)))
        self.ya, self.yb = float(s.get("ymin", min(ys))), float(s.get("ymax", max(ys)))
        self.hl = list(s.get("highlight", []))
        self.ref = s.get("ref")
        self.ref_pt = next(((x, y) for e, x, y in self.pts if e == self.ref), None)
        if self.ref and self.ref_pt is None:
            raise data.DataError(f"{self.ref} serpme grafiğinde yok")

    def _tx(self, v):
        if self.logx:
            return (math.log10(v) - math.log10(self.xa)) / (math.log10(self.xb) - math.log10(self.xa))
        return (v - self.xa) / (self.xb - self.xa)

    def draw(self, canvas, t, dur):
        ctx, u, s = self.ctx, self.u, self.spec
        self.title(canvas, t)
        x0, y0, x1, y1 = ctx.zone
        zh = y1 - y0
        bx0, bx1 = ctx.W * (0.13 if ctx.vertical else 0.10), ctx.W * 0.93
        by0, by1 = y0 + 0.10 * zh, y1 - (0.12 if ctx.vertical else 0.13) * zh

        def X(v):
            return bx0 + clamp(self._tx(v), -0.02, 1.02) * (bx1 - bx0)

        def Y(v):
            return by1 - (v - self.ya) / (self.yb - self.ya) * (by1 - by0)

        an = self.anim(dur, 1.6)
        ss = SS((0, int(by0 - 40 * u), ctx.W, int(by1 + 20 * u)), 2)
        for yv in s.get("yticks", []):
            ss.line([(bx0, Y(yv)), (bx1, Y(yv))], C["dim"], 2 * u, 0.5)
        # zone: up and to the left of the reference dot
        zq = clamp((t - float(s.get("zone_at", 99))) / 0.5)
        if self.ref_pt and zq > 0:
            rx, ry = X(self.ref_pt[0]), Y(self.ref_pt[1])
            ss.rect((bx0, by0, rx, ry), col(s.get("zone_color", "green")), alpha=0.16 * zq)
        if self.ref_pt and s.get("guides", True):
            gq = clamp((t - an * 0.8) / 0.4)
            if gq > 0:
                rx, ry = X(self.ref_pt[0]), Y(self.ref_pt[1])
                ss.dashed([(bx0, ry), (bx0 + (bx1 - bx0) * gq, ry)], C["muted"], 3 * u, dash=16, gap=12, alpha=0.8)
                ss.dashed([(rx, by1), (rx, by1 - (by1 - by0) * gq)], C["muted"], 3 * u, dash=16, gap=12, alpha=0.8)
        n = len(self.pts)
        base = col(s.get("color", "muted" if self.ref else "cyan"))
        zone_c = col(s.get("zone_dot_color", "green"))
        later = []
        for k, (e, xv, yv) in enumerate(self.pts):
            q = clamp((t - 0.1 - an * k / max(n, 1)) / 0.2)
            if q <= 0:
                continue
            if e in self.hl:
                later.append((e, xv, yv, q))
                continue
            c = base
            if self.ref_pt and zq > 0 and xv < self.ref_pt[0] and yv > self.ref_pt[1]:
                c = tuple(int(a + (b - a) * zq) for a, b in zip(base, zone_c))
            ss.circle(X(xv), Y(yv), 9 * u * back_out(q), c, 0.85)
        for e, xv, yv, q in later:
            hc = col("red") if e == self.ref else col(s.get("hl_color", "yellow"))
            pulse = 1 + 0.25 * (0.5 + 0.5 * math.sin(t * 8)) if e == self.ref else 1.0
            ss.circle(X(xv), Y(yv), 26 * u * pulse, hc, 0.25)
            ss.circle(X(xv), Y(yv), 15 * u * back_out(q), hc)
        ss.blit(canvas, glow=4 * u)
        for yv in s.get("yticks", []):
            text(canvas, s.get("yfmt", "{:g}").format(yv), bx0 - 12 * u, Y(yv), "semi", 32 * u, "muted", anchor="rm")
        for xv in s.get("xticks", []):
            text(canvas, s.get("xfmt", "{:g}").format(xv), X(xv), by1 + 34 * u, "semi", 32 * u, "muted")
        if s.get("xlabel"):
            text(canvas, s["xlabel"], (bx0 + bx1) / 2, by1 + 82 * u, "bold", 34 * u, "muted")
        if s.get("ylabel"):
            text(canvas, s["ylabel"], bx0, by0 - 26 * u, "bold", 34 * u, "muted", anchor="lm")
        if self.ref_pt and zq > 0 and s.get("zone_label"):
            zs = fit_size(s["zone_label"], "black", (X(self.ref_pt[0]) - bx0) * 0.92, 60 * u)
            text(canvas, s["zone_label"], (bx0 + X(self.ref_pt[0])) / 2, by0 + 50 * u, "black", zs,
                 s.get("zone_color", "green"), stroke=int(6 * u), alpha=zq)
        for lab in s.get("labels", []):
            hit = next(((xv, yv) for e, xv, yv in self.pts if e == lab["entity"]), None)
            if hit is None:
                continue
            k = [p[0] for p in self.pts].index(lab["entity"])
            q = clamp((t - 0.25 - an * k / max(n, 1)) / 0.25)
            if q <= 0:
                continue
            big = lab["entity"] == self.ref
            ax = lab.get("anchor", "lb")
            dx = float(lab.get("dx", 18 if ax.startswith("l") else -18)) * u
            dy = float(lab.get("dy", -14)) * u
            text(canvas, lab.get("text", lab["entity"]), X(hit[0]) + dx, Y(hit[1]) + dy, "black",
                 float(lab.get("size", 58 if big else 42)) * u, "red" if big else lab.get("color", "text"),
                 stroke=int(6 * u), alpha=q, anchor=ax)


class Quiz(Beat):
    """Deney (tahmin Short'u): iki seçenek kartı ve geri sayım; `reveal` verilirse kazanan parlar.

    spec: options: [str, str], countdown: saniye (0 = yok), reveal: 0 | 1 (isteğe bağlı), ask: kartların üstündeki soru,
    values: [değer|iddia, değer|iddia] (isteğe bağlı), show: kartta değeri görünen seçenekler, count: değeri sayarak
    gelen seçenek, unit: değerin arkasındaki birim.
    Dikey karede kartlar alt alta durur ve sahne alanını doldurur; sağdaki Shorts düğmelerine ve alttaki başlık
    alanına taşmaz. Geri sayım sahnenin sonuna hizalanır, böylece anlatım bittikten sonraki `hold` tahmin süresi olur.
    """

    sfx_default = ["whoosh"]

    def prepare(self):
        s = self.spec
        self.options = [str(o) for o in s["options"]]
        if len(self.options) != 2:
            raise ValueError("quiz: tam iki seçenek gerekir")
        self.count = int(s.get("countdown", 0))
        self.reveal = s.get("reveal")
        vals = s.get("values")
        if vals is not None and len(vals) != 2:
            raise ValueError("quiz: values iki öğe olmalı")
        self.vals = [self.ctx.value(v) for v in vals] if vals else None
        self.shown = [self.ctx.shown(v) for v in vals] if vals else None
        self.show = {int(i) for i in s.get("show", [0, 1] if vals else [])}
        self.counting = s.get("count")
        if vals:
            for v in vals:
                self.add_credit(self.ctx.credit_for(v))

    def _value_text(self, i, t):
        if not self.vals or i not in self.show:
            return None
        if self.counting is not None and int(self.counting) == i:
            p = ease_out((t - 0.15) / self.anim(99, 0.9))
            txt = self.shown[i] if p >= 1 else _fmt_like(self.vals[i] * p, self.shown[i])
        else:
            txt = self.shown[i]
        return f"{txt}{self.spec.get('unit', '')}"

    def _style(self, i):
        win = self.reveal is not None and int(self.reveal) == i
        lose = self.reveal is not None and not win
        fill = col("yellow") if win else col("dim") if lose else col("blue" if i == 0 else "orange")
        return win, lose, fill

    def draw(self, canvas, t, dur):
        if self.ctx.vertical:
            self._draw_vertical(canvas, t, dur)
        else:
            self._draw_wide(canvas, t, dur)

    def _countdown(self, canvas, t, dur, y, size, pop=0.6):
        if self.count > 0:
            left = dur - t
            if 0 < left <= self.count:
                n = int(math.ceil(left))
                frac = n - left
                sc = 1 + pop * (1 - ease_out(frac / 0.25))
                text(canvas, str(n), self.ctx.W / 2, y, "black", size, "yellow",
                     glow=int(16 * self.u), scale=sc, alpha=clamp(1.2 - frac))

    def _draw_vertical(self, canvas, t, dur):
        ctx, u, s = self.ctx, self.u, self.spec
        W, H = ctx.W, ctx.H
        self.title(canvas, t)
        ask = s.get("ask")
        if ask:
            size = fit_size(ask, "black", W * 0.84, 96 * u)
            text(canvas, ask, W / 2, 0.205 * H, "black", size, "text", alpha=clamp(t / 0.12))
        # Kartlar: x 0.10–0.86 W (sağ kenardaki düğmelerden uzak), y 0.25–0.56 H.
        cx, cw, ch = 0.48 * W, 0.76 * W, 0.135 * H
        centers = (0.318 * H, 0.512 * H)
        for i, opt in enumerate(self.options):
            cy = centers[i]
            p = back_out((t - 0.05 - 0.12 * i) / 0.3)
            if p <= 0:
                continue
            win, lose, fill = self._style(i)
            w, h = cw * p, ch * p
            rounded(canvas, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 40 * u, fill, alpha=0.45 if lose else 1.0)
            ink = "black" if win else "text"
            a = 0.5 if lose else 1.0
            lx = cx - w / 2 + 0.11 * w
            text(canvas, "AB"[i], lx, cy, "black", 150 * u * p, ink, alpha=a)
            val = self._value_text(i, t)
            nx = (lx + 0.09 * w + cx + w / 2) / 2  # metin alanının ortası
            room = (cx + w / 2) - (lx + 0.09 * w) - 0.06 * w
            if val:
                ns = fit_size(opt, "black", room, 74 * u) * p
                text(canvas, opt, nx, cy - h * 0.20, "black", max(ns, 1), ink, alpha=a)
                vs = fit_size(f"{self.shown[i]}{s.get('unit', '')}", "black", room, 128 * u) * p
                text(canvas, val, nx, cy + h * 0.15, "black", max(vs, 1), ink, alpha=a)
            else:
                ns = fit_size(opt, "black", room, 104 * u) * p
                text(canvas, opt, nx, cy, "black", max(ns, 1), ink, alpha=a)
        text(canvas, "OR", cx, (centers[0] + centers[1]) / 2, "black", 64 * u, "muted", alpha=clamp((t - 0.2) / 0.15))
        # B kartının altı (0,58 H) ile altyazının üstü (~0,68 H) arasındaki boşluğa sığar, büyüme anında da
        self._countdown(canvas, t, dur, 0.6285 * H, 160 * u, pop=0.25)

    def _draw_wide(self, canvas, t, dur):
        ctx, u, s = self.ctx, self.u, self.spec
        self.title(canvas, t)
        x0, y0, x1, y1 = ctx.zone
        ask = s.get("ask")
        if ask:
            size = fit_size(ask, "black", ctx.W * 0.88, 92 * u)
            text(canvas, ask, ctx.W / 2, y0 + 0.10 * (y1 - y0), "black", size, "text", alpha=clamp(t / 0.12))
        cw, ch = ctx.W * 0.39, (y1 - y0) * 0.44
        cy = y0 + 0.47 * (y1 - y0)
        for i, opt in enumerate(self.options):
            cx = ctx.W * (0.255 if i == 0 else 0.745)
            p = back_out((t - 0.05 - 0.12 * i) / 0.3)
            if p <= 0:
                continue
            win, lose, fill = self._style(i)
            w, h = cw * p, ch * p
            rounded(canvas, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 34 * u, fill, alpha=0.45 if lose else 1.0)
            ink = "black" if win else "text"
            a = 0.5 if lose else 1.0
            text(canvas, "AB"[i], cx, cy - h * 0.24, "black", 120 * u * p, ink, alpha=a)
            size = fit_size(opt, "black", cw * 0.86, 76 * u) * p
            text(canvas, opt, cx, cy + h * 0.10, "black", max(size, 1), ink, alpha=a)
            val = self._value_text(i, t)
            if val:
                vs = fit_size(f"{self.shown[i]}{s.get('unit', '')}", "black", cw * 0.86, 70 * u) * p
                text(canvas, val, cx, cy + h * 0.32, "black", max(vs, 1), ink, alpha=a)
        text(canvas, "OR", ctx.W / 2, cy, "black", 46 * u, "muted", alpha=clamp((t - 0.2) / 0.15))
        self._countdown(canvas, t, dur, y0 + 0.86 * (y1 - y0), 230 * u)


BEATS = {"map": Map, "shares": Shares, "milestones": Milestones, "people": People, "counter": Counter, "globe": Globe, "rank": Rank, "line": Line, "slam": Slam,
         "endcard": Endcard, "scatter": Scatter, "quiz": Quiz}


def make_beat(spec: dict, ctx: Ctx) -> Beat:
    kind = spec.get("type")
    if kind not in BEATS:
        raise ValueError(f"bilinmeyen V2 görsel türü: {kind}")
    return BEATS[kind](spec, ctx)
