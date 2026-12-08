"""Satellite tactical map with animated wind-fetch streamlines, impact gradients, and waypoints."""
from __future__ import annotations

import math
import folium
from folium.plugins import AntPath
import pandas as pd

from engine import compass

MI_TO_M = 1609.34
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


def wind_pt(
    base: tuple[float, float],
    radius_mi: float,
    to_deg: float,
    perp_deg: float,
    u: float,
    v: float,
) -> tuple[float, float]:
    """Project normalized wind-axis (u: -1 upwind to +1 downwind) and cross-wind (v) coords to lat/lon."""
    p1 = offset(base[0], base[1], u * radius_mi, to_deg)
    return offset(p1[0], p1[1], v * radius_mi, perp_deg)


def fetch_band_polygon(
    base: tuple[float, float],
    radius_mi: float,
    to_deg: float,
    perp_deg: float,
    u_start: float,
    u_end: float,
    steps: int = 12,
) -> list[tuple[float, float]]:
    """Build a curved circular slice perpendicular to wind flow from u_start to u_end."""
    right_pts = []
    left_pts = []
    for i in range(steps + 1):
        u = u_start + (u_end - u_start) * (i / steps)
        w = math.sqrt(max(0.0, 1.0 - u * u))
        right_pts.append(wind_pt(base, radius_mi, to_deg, perp_deg, u, w))
        left_pts.append(wind_pt(base, radius_mi, to_deg, perp_deg, u, -w))
    return right_pts + list(reversed(left_pts))


def wind_note(wind_from_deg: float, mph: float) -> str:
    to = (wind_from_deg + 180) % 360
    return (
        f"Wind FROM {compass(wind_from_deg)} at {mph:.0f} mph → slamming the {compass(to)} side hardest. "
        f"Green = sheltered leeward pocket · Amber = building chop · Red arc = maximum wave impact zone."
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

    # Alternate Layer: Topo & Creek Channels (free, no API key)
    folium.TileLayer(
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Topo",
        name="Topo / Creeks",
    ).add_to(m)

    # Default Active Layer: High-Res Satellite
    folium.TileLayer(
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Imagery",
        name="Satellite",
    ).add_to(m)

    base = ramp or center
    span = radius_mi if ramp else 2.4

    if wind_from_deg is not None and wind_mph:
        to_deg = (wind_from_deg + 180) % 360
        perp_deg = (to_deg + 90) % 360

        # Animation speed scales with real wind speed (faster pulse = stronger wind)
        anim_delay = max(180, min(1150, int(1350 - wind_mph * 45)))

        # 1. Four-Zone Progressive Wave-Fetch Gradient (Leeward Shelter -> Hardest-Hit Impact Shore)
        fetch_zones = [
            (-1.00, -0.42, "#22c55e", 0.18, f"Calm Leeward Pocket ({compass(wind_from_deg)} side — sheltered)"),
            (-0.42, 0.12, "#38bdf8", 0.13, "Transition Zone (light ripple / staging)"),
            (0.12, 0.58, "#f59e0b", 0.19, "Building Fetch (whitecaps / drifting bait)"),
            (0.58, 1.00, "#ef4444", 0.28, f"HARDEST HIT ZONE ({compass(to_deg)} shoreline — max wave impact)"),
        ]
        for u0, u1, z_col, z_op, z_tip in fetch_zones:
            poly = fetch_band_polygon(base, span, to_deg, perp_deg, u0, u1)
            folium.Polygon(
                poly,
                color=z_col,
                weight=0.5,
                opacity=0.35,
                fill=True,
                fill_color=z_col,
                fill_opacity=z_op,
                tooltip=z_tip,
            ).add_to(m)

        # 2. Glowing Crimson Impact Arc along the hardest-hit downwind edge
        impact_arc = []
        for i in range(25):
            u = 0.58 + 0.42 * math.sin((i / 24) * math.pi)
            v = math.cos((i / 24) * math.pi) * math.sqrt(max(0.0, 1.0 - 0.58**2))
            impact_arc.append(wind_pt(base, span, to_deg, perp_deg, u, v))
        folium.PolyLine(
            impact_arc,
            color="#ef4444",
            weight=5,
            opacity=0.85,
            tooltip=f"🔥 Max Wave Impact Shoreline ({compass(to_deg)})",
        ).add_to(m)

        # 3. Animated 3-Stage Color-Gradient Streamlines (Green -> Amber -> Crimson Red)
        lanes = [-0.76, -0.50, -0.25, 0.0, 0.25, 0.50, 0.76]
        for lane in lanes:
            u_max = math.sqrt(max(0.08, 0.92**2 - lane**2))
            p0 = wind_pt(base, span, to_deg, perp_deg, -u_max, lane)
            p1 = wind_pt(base, span, to_deg, perp_deg, -u_max * 0.22, lane)
            p2 = wind_pt(base, span, to_deg, perp_deg, u_max * 0.35, lane)
            p3 = wind_pt(base, span, to_deg, perp_deg, u_max, lane)

            segments = [
                ([p0, p1], "#22c55e", "#bbf7d0", 2.5),
                ([p1, p2], "#f59e0b", "#fef08a", 3.2),
                ([p2, p3], "#ef4444", "#fecaca", 4.2),
            ]
            for pts, col, p_col, wt in segments:
                AntPath(
                    locations=pts,
                    color=col,
                    pulse_color=p_col,
                    delay=anim_delay,
                    dash_array=[12, 22],
                    weight=wt,
                    opacity=0.85,
                ).add_to(m)

            # Arrowhead tip slamming into the impact zone
            folium.RegularPolygonMarker(
                p3,
                number_of_sides=3,
                radius=6,
                rotation=to_deg - 90,
                color="#ef4444",
                fill_color="#fca5a5",
                fill_opacity=0.95,
            ).add_to(m)

    if ramp:
        folium.Circle(
            ramp,
            radius=radius_mi * MI_TO_M,
            color="#f8fafc",
            weight=1.5,
            dash_array="5, 7",
            fill=False,
            tooltip=f"{radius_mi} mi kayak range",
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

    # Floating Tactical HUD Legend
    legend_html = """
    <div style="position: fixed; bottom: 22px; left: 14px; z-index: 9999; background: rgba(11, 14, 20, 0.90);
                border: 1px solid #2d3748; border-radius: 8px; padding: 9px 13px; color: #f1f5f9;
                font-family: sans-serif; font-size: 11px; line-height: 1.55; backdrop-filter: blur(6px);">
        <div style="font-weight: 700; color: #f59e0b; margin-bottom: 3px; letter-spacing: 0.06em;">WAVE FETCH & WIND GRADIENT</div>
        <div><span style="color:#22c55e;">■</span> Leeward Calm Pocket &nbsp; <span style="color:#38bdf8;">■</span> Light Chop</div>
        <div><span style="color:#f59e0b;">■</span> Building Fetch &nbsp; <span style="color:#ef4444;">■</span> Hardest-Hit Impact Shore</div>
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))
    folium.LayerControl(collapsed=True).add_to(m)
    return m
