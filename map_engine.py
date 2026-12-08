"""Satellite tactical map with shoreline-clipped wind fetch heatmap, animated water streamlines, and waypoints."""
from __future__ import annotations

from functools import lru_cache
import math
import folium
from folium.plugins import AntPath
import pandas as pd
import requests

from engine import compass

MI_TO_M = 1609.34
OVERPASS_URL = "https://overpass-api.de/api/interpreter"
STRUCT_COLORS = {
    "Channel ledge": "#38bdf8",
    "Channel swing": "#38bdf8",
    "Flooded timber": "#4ade80",
    "Riprap": "#f59e0b",
    "Roadbed": "#c084fc",
    "Rock-to-mud transition": "#fb7185",
}


def offset(lat: float, lon: float, miles: float, bearing_deg: float) -> tuple[float, float]:
    b = math.radians(bearing_deg)
    dlat = miles * math.cos(b) / 69.0
    dlon = miles * math.sin(b) / (69.0 * math.cos(math.radians(lat)))
    return lat + dlat, lon + dlon


def point_in_ring(lat: float, lon: float, ring: list[tuple[float, float]]) -> bool:
    inside = False
    n = len(ring)
    if n < 3:
        return False
    j = n - 1
    for i in range(n):
        yi, xi = ring[i]
        yj, xj = ring[j]
        if ((yi > lat) != (yj > lat)) and (lon < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def stitch_ways(ways: list[list[tuple[float, float]]]) -> list[list[tuple[float, float]]]:
    """Connect contiguous OSM way segments into closed polygon rings."""
    unused = [list(w) for w in ways if len(w) >= 2]
    rings: list[list[tuple[float, float]]] = []
    key = lambda pt: (round(pt[0], 6), round(pt[1], 6))

    while unused:
        ring = unused.pop(0)
        changed = True
        while changed and key(ring[0]) != key(ring[-1]):
            changed = False
            head, tail = key(ring[0]), key(ring[-1])
            for idx, seg in enumerate(unused):
                s_head, s_tail = key(seg[0]), key(seg[-1])
                if tail == s_head:
                    ring.extend(seg[1:])
                    unused.pop(idx)
                    changed = True
                    break
                if tail == s_tail:
                    ring.extend(reversed(seg[:-1]))
                    unused.pop(idx)
                    changed = True
                    break
                if head == s_tail:
                    ring = seg[:-1] + ring
                    unused.pop(idx)
                    changed = True
                    break
                if head == s_head:
                    ring = list(reversed(seg[1:])) + ring
                    unused.pop(idx)
                    changed = True
                    break
        if len(ring) >= 4:
            if key(ring[0]) != key(ring[-1]):
