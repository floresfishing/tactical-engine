"""High-density shoreline wave exposure: the lake's real shoreline, sampled every ~40 m, scored by wind fetch.

For every 40 m piece of shoreline (islands included) this finds:
  - which way the bank faces (the direction of open water from it),
  - fetch: how far the wind travels over open water before it reaches that bank (a ray cast upwind against
    the actual shoreline polygon, not grid steps),
  - open water straight out from the bank (narrow = a cove or creek arm, wide = main lake),
  - whether the bank is a point (shoreline sticking out into the lake) or a pocket (bending in),
  - an estimated significant wave height from the standard fetch-limited growth formula
    (JONSWAP / Shore Protection Manual deep-water form: Hs = 0.0016 · U · sqrt(F / g), capped at a fully developed
    sea), scaled down for banks the wind hits at an angle. It's a rule of thumb for kayak planning, not a forecast.

Three bands for the map:
  calm  (emerald #30D158) : waves under 0.4 ft at the bank (light-line bank fishing, safe launch)
  chop  (amber #FF9F0A)   : 0.4 to 1.1 ft (bait pushed onto windward rock and points)
  blown (crimson #FF453A) : over 1.1 ft (surge, muddy washout, kayak hazard)
Everything is numpy-vectorized so a big reservoir (6,000+ shoreline pieces) scores in about a second, then caches.
"""
from __future__ import annotations

import math

import numpy as np

SPACING_M = 40.0
G = 9.81
CALM_M, BLOWN_M = 0.4 / 3.281, 1.1 / 3.281   # wave-height band edges: 0.4 ft and 1.1 ft
MAX_FETCH_M = 16000.0
CLASS_NAMES = ("calm", "chop", "blown")
COLORS = {"calm": "#30D158", "chop": "#FF9F0A", "blown": "#FF453A"}   # Apple system green / orange / red
_PTS16 = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
_PTS8 = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


def compass8(deg: float) -> str:
    return _PTS8[int(((deg % 360) + 22.5) // 45) % 8]


def wave_height_m(wind_mph: float, fetch_m: np.ndarray | float) -> np.ndarray:
    """Fetch-limited significant wave height (m) for a steady wind (mph) over `fetch_m` of open water."""
    u = max(float(wind_mph), 0.0) * 0.44704
    f = np.maximum(np.asarray(fetch_m, dtype=float), 0.0)
    hs = 0.0016 * u * np.sqrt(f / G)
    return np.minimum(hs, 0.243 * u * u / G)            # never more than a fully developed sea


def wave_class(hs_m: np.ndarray | float) -> np.ndarray:
    h = np.asarray(hs_m, dtype=float)
    return np.where(h < CALM_M, 0, np.where(h < BLOWN_M, 1, 2))


class Frame:
    """Local flat x/y in metres around the lake (x east, y north). Plenty accurate across one reservoir."""

    def __init__(self, lat0: float, lon0: float):
        self.lat0, self.lon0 = lat0, lon0
        self.kx = 111320.0 * math.cos(math.radians(lat0))
        self.ky = 110540.0

    def xy(self, latlon: np.ndarray) -> np.ndarray:
        a = np.asarray(latlon, dtype=float)
        return np.column_stack(((a[:, 1] - self.lon0) * self.kx, (a[:, 0] - self.lat0) * self.ky))

    def latlon(self, xy: np.ndarray) -> np.ndarray:
        a = np.asarray(xy, dtype=float)
        return np.column_stack((a[:, 1] / self.ky + self.lat0, a[:, 0] / self.kx + self.lon0))


def _closed(xy: np.ndarray) -> np.ndarray:
    return xy if len(xy) and np.allclose(xy[0], xy[-1]) else np.vstack([xy, xy[:1]])


def _signed_area(xy: np.ndarray) -> float:
    x, y = xy[:, 0], xy[:, 1]
    return 0.5 * float(np.dot(x[:-1], y[1:]) - np.dot(x[1:], y[:-1]))


def densify(xy: np.ndarray, spacing: float = SPACING_M) -> np.ndarray:
    """Points every `spacing` metres along a closed ring (the ring's own corners kept)."""
    xy = _closed(xy)
    seg = np.diff(xy, axis=0)
    ln = np.hypot(seg[:, 0], seg[:, 1])
    out = []
    for p, d, n in zip(xy[:-1], seg, np.maximum(1, np.ceil(ln / spacing)).astype(int)):
        t = np.arange(n)[:, None] / n
        out.append(p + t * d)
    out.append(xy[-1:])
    return np.vstack(out)


def ray_distance(p: np.ndarray, d: np.ndarray, a: np.ndarray, b: np.ndarray, max_m: float,
                 chunk: int = 384) -> np.ndarray:
    """Distance from each point p[k] along direction d[k] (unit) to the nearest edge a[e]→b[e]; max_m if none."""
    p, d, a, b = (np.asarray(v, dtype=np.float32) for v in (p, d, a, b))   # float32: half the memory, ~2x faster
    e = b - a
    out = np.full(len(p), max_m)
    for s in range(0, len(p), chunk):
        pp, dd = p[s:s + chunk, None, :], d[s:s + chunk, None, :]
        ap = a[None, :, :] - pp                                       # (k, E, 2)
        den = dd[..., 0] * e[None, :, 1] - dd[..., 1] * e[None, :, 0]  # cross(d, e)
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (ap[..., 0] * e[None, :, 1] - ap[..., 1] * e[None, :, 0]) / den
            u = (ap[..., 0] * dd[..., 1] - ap[..., 1] * dd[..., 0]) / den
        ok = (np.abs(den) > 1e-12) & (t > 1e-6) & (u >= 0) & (u <= 1)
        t = np.where(ok, t, np.inf)
        out[s:s + chunk] = np.minimum(t.min(axis=1), max_m)
    return out


def points_in_water(p: np.ndarray, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Even-odd test against every ring edge at once: inside an outer ring and outside its islands = water."""
    y1, y2 = a[None, :, 1], b[None, :, 1]
    px, py = p[:, None, 0], p[:, None, 1]
    crosses = (y1 > py) != (y2 > py)
    with np.errstate(divide="ignore", invalid="ignore"):
        xi = a[None, :, 0] + (py - y1) * (b[None, :, 0] - a[None, :, 0]) / (y2 - y1)
    return (np.sum(crosses & (px < xi), axis=1) % 2) == 1


def exposure(outers: list, inners: list, wind_from_deg: float, wind_mph: float,
             spacing_m: float = SPACING_M) -> dict:
    """Score every ~40 m piece of shoreline for this wind. Returns parallel arrays plus the frame and edges."""
    rings = [(r, True) for r in (outers or []) if len(r) >= 3] + [(r, False) for r in (inners or []) if len(r) >= 3]
    if not rings:
        return {"n": 0}
    allpts = np.array([pt for r, _ in rings for pt in r], dtype=float)
    fr = Frame(float(allpts[:, 0].mean()), float(allpts[:, 1].mean()))

    edges_a, edges_b, p1s, p2s, normals, ring_id, turns = [], [], [], [], [], [], []
    for ri, (ring, is_outer) in enumerate(rings):
        xy = _closed(fr.xy(np.array(ring, dtype=float)))
        edges_a.append(xy[:-1])
        edges_b.append(xy[1:])
        dense = densify(xy, spacing_m)
        a, b = dense[:-1], dense[1:]
        d = b - a
        ln = np.hypot(d[:, 0], d[:, 1])
        keep = ln > 1e-6
        a, b, d, ln = a[keep], b[keep], d[keep], ln[keep]
        left = np.column_stack((-d[:, 1], d[:, 0])) / ln[:, None]
        ccw = _signed_area(xy) > 0
        water_left = ccw if is_outer else not ccw                    # outer ring: water inside; island: water outside
        nrm = left if water_left else -left
        # Shoreline bend over ±~200 m: turning away from the water = a point, turning toward it = a pocket.
        ang = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
        w = max(2, int(round(200.0 / spacing_m)))
        if len(ang) > 2 * w + 1:
            fwd = np.roll(ang, -w) - np.roll(ang, w)
            fwd[:w] = 0
            fwd[-w:] = 0
        else:
            fwd = np.zeros(len(ang))
        turn = np.degrees(fwd) * (1 if water_left else -1)          # + bends toward water (pocket), − point
        p1s.append(a)
        p2s.append(b)
        normals.append(nrm)
        ring_id.append(np.full(len(a), ri))
        turns.append(turn)

    A, B = np.vstack(edges_a), np.vstack(edges_b)
    p1, p2, nrm = np.vstack(p1s), np.vstack(p2s), np.vstack(normals)
    mid = (p1 + p2) / 2
    start = mid + nrm * 2.0                                          # 2 m off the bank, on the water side

    wr = math.radians(wind_from_deg)
    up = np.array([math.sin(wr), math.cos(wr)])                      # toward where the wind comes from
    fetch = ray_distance(start, np.tile(up, (len(start), 1)), A, B, MAX_FETCH_M)
    open_out = ray_distance(start, nrm, A, B, 5000.0)                # water straight out from the bank
    align = nrm @ up                                                 # 1 = bank faces straight into the wind
    hs = wave_height_m(wind_mph, fetch) * np.sqrt(np.clip(align, 0.0, 1.0))
    facing = (np.degrees(np.arctan2(nrm[:, 0], nrm[:, 1])) + 360) % 360

    return {"n": len(mid), "frame": fr, "A": A, "B": B, "p1": p1, "p2": p2, "mid": mid, "normal": nrm,
            "facing_deg": facing, "fetch_m": fetch, "open_m": open_out, "align": align, "hs_m": hs,
            "cls": wave_class(hs), "turn_deg": np.concatenate(turns), "ring": np.concatenate(ring_id),
            "wind_from_deg": float(wind_from_deg), "wind_mph": float(wind_mph)}


def shore_type(open_m: np.ndarray, turn_deg: np.ndarray) -> np.ndarray:
    """'point', 'cove' (narrow water: coves and creek arms), 'main' (main-lake bank) or 'secondary'."""
    t = np.where(turn_deg < -35, "point", np.where(open_m < 350, "cove", np.where(open_m > 1100, "main", "secondary")))
    return t.astype(object)


def runs(res: dict) -> list[dict]:
    """Merge neighbouring pieces of the same ring and band into lines (fewer map objects, smoother glow)."""
    if not res.get("n"):
        return []
    fr: Frame = res["frame"]
    cls, ring = res["cls"], res["ring"]
    brk = np.flatnonzero((np.diff(cls) != 0) | (np.diff(ring) != 0)) + 1
    out = []
    for s, e in zip(np.r_[0, brk], np.r_[brk, len(cls)]):
        pts = np.vstack([res["p1"][s:e], res["p2"][e - 1:e]])
        out.append({"cls": CLASS_NAMES[int(cls[s])], "latlon": fr.latlon(pts).tolist(),
                    "fetch_m": (float(res["fetch_m"][s:e].min()), float(res["fetch_m"][s:e].max())),
                    "hs_m": float(res["hs_m"][s:e].max()), "length_m": float((e - s) * SPACING_M)})
    return out


def wind_arrows(res: dict, n: int = 7) -> list[tuple[list, list]]:
    """Short downwind arrows on a grid over the open water: (shaft [start, end], head [left, tip, right]) in lat/lon."""
    if not res.get("n"):
        return []
    fr: Frame = res["frame"]
    lo, hi = res["A"].min(axis=0), res["A"].max(axis=0)
    span = float(max(hi - lo))
    xs = np.linspace(lo[0], hi[0], n + 2)[1:-1]
    ys = np.linspace(lo[1], hi[1], n + 2)[1:-1]
    grid = np.array([(x, y) for x in xs for y in ys])
    wet = grid[points_in_water(grid, res["A"], res["B"])]
    if not len(wet):
        return []
    wr = math.radians((res["wind_from_deg"] + 180) % 360)          # the way the air is moving
    dv = np.array([math.sin(wr), math.cos(wr)])
    L = span / (n + 1) * 0.55
    out = []
    for c in wet:
        tail, tip = c - dv * L / 2, c + dv * L / 2
        back = tip - dv * L * 0.32
        side = np.array([-dv[1], dv[0]]) * L * 0.2
        shaft = fr.latlon(np.vstack([tail, tip])).tolist()
        head = fr.latlon(np.vstack([back + side, tip, back - side])).tolist()
        out.append((shaft, head))
    return out
