"""Country outlines (Natural Earth, public domain) and an orthographic globe."""
from __future__ import annotations

import json
from functools import lru_cache

import numpy as np

from .. import config

GEO_FILE = config.DATA_DIR / "geo" / "ne_50m_countries.json"


# Natural Earth writes its own codes for a few places; the data sets use ISO 3166-1 alpha-3.
NE_TO_ISO = {"SDS": "SSD", "PSX": "PSE", "SAH": "ESH"}


@lru_cache(maxsize=1)
def countries() -> dict[str, dict]:
    raw = json.loads(GEO_FILE.read_text(encoding="utf-8"))["countries"]
    out = {}
    for iso, c in raw.items():
        rings = [np.radians(np.asarray(r, dtype=float)) for r in c["rings"]]
        out_r = [r for r in rings if len(r) >= 12] or rings[:1]
        # a decimated copy for the background countries keeps the globe fast
        fast = [r[::3] if len(r) > 40 else r for r in out_r]
        lon = np.concatenate([r[:, 0] for r in rings])
        lat = np.concatenate([r[:, 1] for r in rings])
        # bounding cap (centre direction and angular radius) for quick culling
        v = np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], 1)
        c3 = v.mean(0)
        c3 /= np.linalg.norm(c3) + 1e-12
        cap = float(np.arccos(np.clip(v @ c3, -1, 1)).max())
        out[NE_TO_ISO.get(iso, iso)] = {"name": c["name"], "rings": rings, "fast": fast, "centre": c3, "cap": cap}
    return out


def centroid_lonlat(iso: str) -> tuple[float, float]:
    """Centre of the largest ring, in degrees (good label anchor)."""
    c = countries()[iso]
    r = max(c["rings"], key=len)
    lon, lat = np.degrees(r[:, 0]), np.degrees(r[:, 1])
    return float(lon.mean()), float(lat.mean())


def project(lon, lat, lon0, lat0):
    """Orthographic projection on the unit disc; returns x, y (y up) and visibility cos(c)."""
    lon0, lat0 = np.radians(lon0), np.radians(lat0)
    cosc = np.sin(lat0) * np.sin(lat) + np.cos(lat0) * np.cos(lat) * np.cos(lon - lon0)
    x = np.cos(lat) * np.sin(lon - lon0)
    y = np.cos(lat0) * np.sin(lat) - np.sin(lat0) * np.cos(lat) * np.cos(lon - lon0)
    return x, y, cosc


def visible_rings(lon0: float, lat0: float, detail: set[str] = frozenset()):
    """Yield (iso, ring_xy) for rings facing the viewer; hidden points are pushed to the rim."""
    lo, la = np.radians(lon0), np.radians(lat0)
    view = np.array([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)])
    for iso, c in countries().items():
        if np.arccos(np.clip(c["centre"] @ view, -1, 1)) - c["cap"] > np.pi / 2:
            continue
        for r in (c["rings"] if iso in detail else c["fast"]):
            x, y, cosc = project(r[:, 0], r[:, 1], lon0, lat0)
            if (cosc <= 0).all():
                continue
            hid = cosc <= 0
            if hid.any():
                n = np.hypot(x[hid], y[hid]) + 1e-9
                x[hid] /= n
                y[hid] /= n
            yield iso, x, y
