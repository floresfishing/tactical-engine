# map_engine.py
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


def simplify_ring(ring: list[tuple[float, float]], max_pts: int = 260) -> list[tuple[float, float]]:
    if len(ring) <= max_pts:
        return ring
    step = max(1, len(ring) // max_pts)
    reduced = ring[::step]
    if reduced[-1] != ring[-1]:
        reduced.append(ring[-1])
    return reduced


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
                ring.append(ring[0])
            rings.append(simplify_ring(ring))
    return rings


@lru_cache(maxsize=24)
def fetch_lake_polygons(lat: float, lon: float) -> tuple[tuple[tuple[tuple[float, float], ...], ...], tuple[tuple[tuple[float, float], ...], ...]]:
    query = f"""
    [out:json][timeout:12];
    (
      way["natural"="water"](around:4500,{lat},{lon});
      relation["natural"="water"](around:4500,{lat},{lon});
    );
    out geom;
    """
    try:
        r = requests.post(
            OVERPASS_URL,
            data={"data": query},
            timeout=14,
            headers={"User-Agent": "FloresFishing-TacticalEngine/1.0"},
        )
        r.raise_for_status()
        elements = r.json().get("elements", [])
    except Exception:
        return (), ()

    best_outers: list[list[tuple[float, float]]] = []
    best_inners: list[list[tuple[float, float]]] = []
    best_score = -1.0

    for el in elements:
        outers_raw: list[list[tuple[float, float]]] = []
        inners_raw: list[list[tuple[float, float]]] = []

        if el.get("type") == "way" and el.get("geometry"):
            outers_raw.append([(g["lat"], g["lon"]) for g in el["geometry"]])
        elif el.get("type") == "relation":
            for m in el.get("members", []):
                geom = m.get("geometry")
                if not geom:
                    continue
                pts = [(g["lat"], g["lon"]) for g in geom]
                if m.get("role") == "inner":
                    inners_raw.append(pts)
                else:
                    outers_raw.append(pts)

        outers = stitch_ways(outers_raw)
        inners = stitch_ways(inners_raw)
        if not outers:
            continue

        contains_center = any(point_in_ring(lat, lon, r_out) for r_out in outers)
        vertex_count = sum(len(r_out) for r_out in outers)
        score = (100000 if contains_center else 0) + vertex_count
        if score > best_score:
            best_score = score
            best_outers = outers
            best_inners = inners

    return (
        tuple(tuple(r) for r in best_outers),
        tuple(tuple(r) for r in best_inners),
    )


def is_water(lat: float, lon: float, outers, inners) -> bool:
    if not any(point_in_ring(lat, lon, r) for r in outers):
        return False
    if any(point_in_ring(lat, lon, r) for r in inners):
        return False
    return True


@lru_cache(maxsize=32)
def compute_fetch_grid(lat: float, lon: float, wind_from_deg: float):
    outers, inners = fetch_lake_polygons(lat, lon)
    if not outers:
        return (), 0.0, 0.0, 0.01

    all_pts = [pt for ring in outers for pt in ring]
    min_lat = min(p[0] for p in all_pts)
    max_lat = max(p[0] for p in all_pts)
    min_lon = min(p[1] for p in all_pts)
    max_lon = max(p[1] for p in all_pts)

    grid_n = 34
    dlat = (max_lat - min_lat) / grid_n
    dlon = (max_lon - min_lon) / grid_n
    step_mi = max(0.06, ((max_lat - min_lat) * 69.0) / 26.0)

    cells = []
    max_fetch = 0.01
    for i in range(grid_n):
        clat = min_lat + (i + 0.5) * dlat
        for j in range(grid_n):
            clon = min_lon + (j + 0.5) * dlon
            if not is_water(clat, clon, outers, inners):
                continue
            fetch_mi = 0.0
            for s in range(1, 28):
                tlat, tlon = offset(clat, clon, s * step_mi, wind_from_deg)
                if is_water(tlat, tlon, outers, inners):
                    fetch_mi += step_mi
                else:
                    break
            cells.append((clat, clon, fetch_mi))
            if fetch_mi > max_fetch:
                max_fetch = fetch_mi

    return tuple(cells), dlat, dlon, max_fetch


def wind_note(wind_from_deg: float, mph: float) -> str:
    to = (wind_from_deg + 180) % 360
    return (
        f"Wind FROM {compass(wind_from_deg)} at {mph:.0f} mph → slamming {compass(to)}-facing banks hardest. "
        f"Green water = sheltered upwind pockets · Amber = open-basin chop · Red = max wave impact banks."
    )


def build_map(
    center: tuple[float, float],
    zoom: int,
    ramp: tuple[float, float] | None,
    radius_mi: float,
    wind_from_deg: float | None,
    wind_mph: float | None,
    waypoints: pd.DataFrame,
) -> folium.Map:
    m = folium.Map(location=center, zoom_start=zoom, tiles=None, control_scale=True)

    folium.TileLayer(
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Topo",
        name="Topo / Creeks",
    ).add_to(m)
    folium.TileLayer(
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Imagery",
        name="Satellite",
    ).add_to(m)

    rlat, rlon = round(center[0], 4), round(center[1], 4)
    outers, inners = fetch_lake_polygons(rlat, rlon)

    for ring in outers:
        folium.PolyLine(ring, color="#38bdf8", weight=1.6, opacity=0.65).add_to(m)

    if wind_from_deg is not None and wind_mph and outers:
        to_deg = (wind_from_deg + 180) % 360
        anim_delay = max(180, min(1150, int(1350 - wind_mph * 45)))
        water_cells, dlat, dlon, max_fetch = compute_fetch_grid(rlat, rlon, round(wind_from_deg, 0))

        for clat, clon, fetch_mi in water_cells:
            ratio = fetch_mi / max_fetch
            if ratio < 0.25:
                col, op, label = "#22c55e", 0.30, "Protected Cove / Sheltered Water"
            elif ratio < 0.52:
                col, op, label = "#38bdf8", 0.30, "Light Ripple / Staging Water"
            elif ratio < 0.78:
                col, op, label = "#f59e0b", 0.36, "Building Wave Fetch / Chop"
            else:
                col, op, label = "#ef4444", 0.44, f"HARDEST HIT SHORELINE ({compass(to_deg)} bank)"

            folium.Rectangle(
                bounds=[
                    [clat - dlat * 0.52, clon - dlon * 0.52],
                    [clat + dlat * 0.52, clon + dlon * 0.52],
                ],
                stroke=False,
                fill=True,
                fill_color=col,
                fill_opacity=op,
                tooltip=f"{label} · Fetch: {fetch_mi:.2f} mi",
            ).add_to(m)

        all_pts = [pt for ring in outers for pt in ring]
        min_lat = min(p[0] for p in all_pts)
        max_lat = max(p[0] for p in all_pts)
        min_lon = min(p[1] for p in all_pts)
        max_lon = max(p[1] for p in all_pts)
        step_mi = max(0.06, ((max_lat - min_lat) * 69.0) / 26.0)

        ray_n = 10
        for r_idx in range(1, ray_n):
            frac = r_idx / ray_n
            starts = [
                (min_lat + frac * (max_lat - min_lat), min_lon),
                (min_lat + frac * (max_lat - min_lat), max_lon),
                (min_lat, min_lon + frac * (max_lon - min_lon)),
                (max_lat, min_lon + frac * (max_lon - min_lon)),
            ]
            for s_lat, s_lon in starts:
                seg: list[tuple[float, float]] = []
                for step in range(45):
                    plat, plon = offset(s_lat, s_lon, step * step_mi * 1.2, to_deg)
                    if not (min_lat <= plat <= max_lat and min_lon <= plon <= max_lon):
                        break
                    if is_water(plat, plon, outers, inners):
                        seg.append((plat, plon))
                    else:
                        if len(seg) >= 3:
                            mid = len(seg) // 2
                            AntPath(
                                locations=seg[: mid + 1],
                                color="#38bdf8",
                                pulse_color="#bae6fd",
                                delay=anim_delay,
                                dash_array=[8, 18],
                                weight=2.2,
                                opacity=0.80,
                            ).add_to(m)
                            AntPath(
                                locations=seg[mid:],
                                color="#ef4444",
                                pulse_color="#fecaca",
                                delay=anim_delay,
                                dash_array=[8, 18],
                                weight=3.2,
                                opacity=0.90,
                            ).add_to(m)
                            folium.RegularPolygonMarker(
                                seg[-1],
                                number_of_sides=3,
                                radius=5,
                                rotation=to_deg - 90,
                                color="#ef4444",
                                fill_color="#fca5a5",
                                fill_opacity=0.95,
                            ).add_to(m)
                        seg = []

    if ramp:
        folium.Circle(
            ramp,
            radius=radius_mi * MI_TO_M,
            color="#f8fafc",
            weight=1.8,
            dash_array="6, 6",
            fill=False,
            tooltip=f"{radius_mi} mi kayak range from launch",
        ).add_to(m)
        folium.Marker(
            ramp,
            tooltip="Launch Ramp",
            icon=folium.Icon(color="orange", icon="play"),
        ).add_to(m)

    for _, w in waypoints.iterrows():
        col = STRUCT_COLORS.get(w["structure"], "#f59e0b")
        tip = f"{w['name'] or w['structure']} · {w['structure']} · {w['substrate']}" + (
            f" · {w['depth_ft']:.0f} ft" if pd.notna(w["depth_ft"]) else ""
        )
        folium.CircleMarker(
            (w["lat"], w["lon"]),
            radius=7,
            color="#0b0e14",
            weight=2,
            fill=True,
            fill_color=col,
            fill_opacity=0.95,
            tooltip=tip,
        ).add_to(m)

    legend_html = """
    <div style="position: fixed; bottom: 22px; left: 14px; z-index: 9999; background: rgba(11, 14, 20, 0.90);
                border: 1px solid #2d3748; border-radius: 8px; padding: 9px 13px; color: #f1f5f9;
                font-family: sans-serif; font-size: 11px; line-height: 1.55; backdrop-filter: blur(6px);">
        <div style="font-weight: 700; color: #f59e0b; margin-bottom: 3px; letter-spacing: 0.06em;">SHORELINE WAVE FETCH</div>
        <div><span style="color:#22c55e;">■</span> Protected Cove &nbsp; <span style="color:#38bdf8;">■</span> Light Ripple</div>
        <div><span style="color:#f59e0b;">■</span> Open Chop &nbsp; <span style="color:#ef4444;">■</span> Hardest-Hit Bank</div>
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))
    folium.LayerControl(collapsed=True).add_to(m)
    return m
