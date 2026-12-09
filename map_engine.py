# map_engine.py
from __future__ import annotations

import math
import folium
from folium.plugins import AntPath
import pandas as pd
import requests

from engine import compass

MI_TO_M = 1609.34
NHD_WATERBODY_URL = "https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer/12/query"
OVERPASS_URL = "https://overpass-api.de/api/interpreter"
KS_BBOX = "-102.05,36.99,-94.58,40.01"

STRUCT_COLORS = {
    "Channel ledge": "#38bdf8",
    "Channel swing": "#38bdf8",
    "Flooded timber": "#4ade80",
    "Riprap": "#f59e0b",
    "Roadbed": "#c084fc",
    "Rock-to-mud transition": "#fb7185",
}

_POLY_CACHE: dict[tuple[float, float, str], tuple[list[list[tuple[float, float]]], list[list[tuple[float, float]]]]] = {}
_SHORE_CACHE: dict[tuple, list[tuple[tuple[float, float], tuple[float, float], float, float, str]]] = {}


def offset(lat: float, lon: float, miles: float, bearing_deg: float) -> tuple[float, float]:
    b = math.radians(bearing_deg)
    dlat = miles * math.cos(b) / 69.0
    dlon = miles * math.sin(b) / (69.0 * math.cos(math.radians(lat)))
    return lat + dlat, lon + dlon


def ring_area_sq_mi(ring: list[tuple[float, float]]) -> float:
    """Compute approximate area in square miles using planar shoelace projection."""
    if len(ring) < 3:
        return 0.0
    avg_lat = sum(p[0] for p in ring) / len(ring)
    cos_lat = math.cos(math.radians(avg_lat))
    area = 0.0
    n = len(ring)
    for i in range(n):
        lat1, lon1 = ring[i]
        lat2, lon2 = ring[(i + 1) % n]
        x1, y1 = lon1 * 69.0 * cos_lat, lat1 * 69.0
        x2, y2 = lon2 * 69.0 * cos_lat, lat2 * 69.0
        area += x1 * y2 - x2 * y1
    return abs(area) * 0.5


def simplify_ring(ring: list[tuple[float, float]], max_pts: int = 260) -> list[tuple[float, float]]:
    if len(ring) <= max_pts:
        return ring
    step = max(1, len(ring) // max_pts)
    reduced = ring[::step]
    if reduced[-1] != ring[-1]:
        reduced.append(ring[-1])
    return reduced


def resample_ring(ring: list[tuple[float, float]], max_seg_mi: float = 0.20) -> list[tuple[float, float]]:
    """Subdivide long straight shoreline edges so color gradients transition smoothly along banks."""
    if len(ring) < 3:
        return ring
    out: list[tuple[float, float]] = [ring[0]]
    for i in range(len(ring) - 1):
        lat1, lon1 = ring[i
