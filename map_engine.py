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

_POLY_CACHE: dict[tuple[float, float], tuple[list[list[tuple[float, float]]], list[list[tuple[float, float]]]]] = {}


def offset(lat: float, lon: float, miles: float, bearing_deg: float) -> tuple[float, float]:
    b = math.radians(bearing_deg)
    dlat = miles * math.cos(b) / 69.0
    dlon = miles * math.sin(b) / (69.0 * math.cos(math.radians(lat)))
    return lat + dlat, lon + dlon


def simplify_ring(ring: list[tuple[float, float]], max_pts: int = 340) -> list[tuple[float, float]]:
    if len(ring) <= max_pts:
        return ring
    step = max(1, len(ring) // max_pts)
    reduced = ring[::step]
    if reduced[-1] != ring[-1]:
        reduced.append(ring[-1])
    return reduced


def resample_ring(ring: list[tuple[float, float]], max_seg_mi: float = 0.14) -> list[tuple[float, float]]:
    """Subdivide long straight shoreline edges so color gradients transition smoothly along banks."""
    if len(ring) < 3:
        return ring
    out: list[tuple[float, float]] = [ring[0]]
    for i in range(len(ring) - 1):
        lat1, lon1 = ring[i]
        lat2, lon2 = ring[i + 1]
        dlat_mi = (lat2 - lat1) * 69.0
        dlon_mi = (lon2 - lon1) * 69.0 * math.cos(math.radians((lat1 + lat2) * 0.5))
        dist = math.hypot(dlat_mi, dlon_mi)
        if dist > max_seg_mi:
            steps = min(16, int(math.ceil(dist / max_seg_mi)))
            for s in range(1, steps):
                f = s / steps
                out.append((lat1 + (lat2 - lat1) * f, lon1 + (lon2 - lon1) * f))
        out.append((lat2, lon2))
    return out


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


def is_water(lat: float, lon: float, outers: list[list[tuple[float, float]]], inners: list[list[tuple[float, float]]]) -> bool:
    if not any(point_in_ring(lat, lon, r) for r in outers):
        return False
    if any(point_in_ring(lat, lon, r) for r in inners):
        return False
    return True


def extract_geojson_rings(geom: dict) -> tuple[list[list[tuple[float, float]]], list[list[tuple[float, float]]]]:
    outers: list[list[tuple[float, float]]] = []
    inners: list[list[tuple[float, float]]] = []
    gtype = geom.get("type")
    coords = geom.get("coordinates", [])

    if gtype == "Polygon" and coords:
        outers.append(resample_ring(simplify_ring([(pt[1], pt[0]) for pt in coords[0]])))
        for hole in coords[1:]:
            inners.append(resample_ring(simplify_ring([(pt[1], pt[0]) for pt in hole], 140)))
    elif gtype == "MultiPolygon":
        for poly in coords:
            if not poly:
                continue
            outers.append(resample_ring(simplify_ring([(pt[1], pt[0]) for pt in poly[0]])))
            for hole in poly[1:]:
                inners.append(resample_ring(simplify_ring([(pt[1], pt[0]) for pt in hole], 140)))
    return outers, inners


def search_kansas_lakes(query_text: str) -> list[dict]:
    """Search every named lake, reservoir, and state fishing lake in Kansas via USGS NHD."""
    clean = "".join(c for c in query_text.strip() if c.isalnum() or c in " -'").strip()
    if len(clean) < 2:
        return []
    params = {
        "where": f"UPPER(gnis_name) LIKE '%{clean.upper()}%' AND areasqkm >= 0.04",
        "geometry": KS_BBOX,
        "geometryType": "esriGeometryEnvelope",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": "gnis_name,areasqkm",
        "returnGeometry": "true",
        "outSR": "4326",
        "f": "geojson",
    }
    try:
        r = requests.get(NHD_WATERBODY_URL, params=params, timeout=12, headers={"User-Agent": "FloresFishing-TacticalEngine/1.0"})
        r.raise_for_status()
        feats = r.json().get("features", [])
    except Exception:
        return []

    results: list[dict] = []
    seen = set()
    # Sort largest waterbodies first
    feats.sort(key=lambda f: float((f.get("properties") or {}).get("areasqkm") or 0.0), reverse=True)

    for f in feats:
        props = f.get("properties") or {}
        name = (props.get("gnis_name") or "").strip()
        geom = f.get("geometry") or {}
        outers, inners = extract_geojson_rings(geom)
        if not name or not outers:
            continue
        all_pts = [pt for ring in outers for pt in ring]
        clat = sum(p[0] for p in all_pts) / len(all_pts)
        clon = sum(p[1] for p in all_pts) / len(all_pts)
        acres = round(float(props.get("areasqkm") or 0.0) * 247.105)
        dedup_key = (name.lower(), round(clat, 2), round(clon, 2))
        if dedup_key in seen:
            continue
        seen.add(dedup_key)

        zoom = 11 if acres > 6000 else 12 if acres > 1200 else 13 if acres > 250 else 14
        _POLY_CACHE[(round(clat, 4), round(clon, 4))] = (outers, inners)
        results.append({
            "label": f"{name}
