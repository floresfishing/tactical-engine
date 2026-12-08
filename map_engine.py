"""Satellite tactical map with launch radius, wind streamlines, leeward shelter zones, and waypoints."""
from __future__ import annotations

import math
import folium
from folium.plugins import PolyLineTextPath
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


def sector_polygon(lat: float, lon: float, radius_mi: float, center_deg: float, half_angle: float = 42.0, steps: int = 24) -> list[tuple[float, float]]:
    pts = [(lat, lon)]
    start = center_deg - half_angle
    step_deg = (half_angle * 2) / steps
    for i in range(steps + 1):
        ang = (start + i * step_deg) % 360
        pts.append(offset(lat, lon, radius_mi, ang))
    pts.append((lat, lon))
    return pts


def wind_note(wind_from_deg: float, mph: float) -> str:
    to = (wind_from_deg + 180) % 360
    return (
        f"Wind blowing FROM the {compass(wind_from_deg)} at {mph:.0f} mph (pushing toward {compass(to)}). "
        f"Green zone = calm leeward pocket sheltered behind the {compass(wind_from_deg)} bank. "
        f"Red/Amber zone = exposed {compass(to)} banks taking direct wave fetch."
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
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Imagery",
        name="Satellite",
    ).add_to(m)
    folium.TileLayer(
        "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png",
        attr="CartoDB Dark",
        name="Tactical Dark",
    ).add_to(m)

    base = ramp or center
    span = max(radius_mi, 1.8)

    if wind_from_deg is not None and wind_mph:
        to_deg = (wind_from_deg + 180) % 360
        perp_deg = (to_deg + 90) % 360
        w_color = "#38bdf8" if wind_mph < 10 else "#f59e0b" if wind_mph < 15 else "#ef4444"

        # 1. Windward Wave Fetch vs. Calm Leeward Pocket wedges (when ramp is pinned)
        if ramp:
            exposed_poly = sector_polygon(ramp[0], ramp[1], radius_mi, to_deg, half_angle=40.0)
            folium.Polygon(
                exposed_poly,
                color=w_color,
                weight=1,
                fill=True,
                fill_color=w_color,
                fill_opacity=0.10,
                tooltip=f"Exposed Wave Fetch ({compass(to_deg)} banks)",
            ).add_to(m)

            calm_poly = sector_polygon(ramp[0], ramp[1], radius_mi, wind_from_deg, half_angle=40.0)
            folium.Polygon(
                calm_poly,
                color="#22c55e",
                weight=1,
                fill=True,
                fill_color="#22c55e",
                fill_opacity=0.10,
                tooltip=f"Sheltered Leeward Pocket ({compass(wind_from_deg)} shoreline)",
            ).add_to(m)

        # 2. Sweeping Radar Wind Streamlines with true directional arrowheads
        lanes = [-0.85, -0.55, -0.28, 0.0, 0.28, 0.55, 0.85]
        for lane in lanes:
            lat_off, lon_off = offset(base[0], base[1], abs(lane) * span, perp_deg if lane >= 0 else (perp_deg + 180) % 360)
            p_start = offset(lat_off, lon_off, -span * 0.9, to_deg)
            p_mid = (lat_off, lon_off)
            p_end = offset(lat_off, lon_off, span * 0.9, to_deg)

            line = folium.PolyLine(
                [p_start, p_mid, p_end],
                color=w_color,
                weight=2.2,
                opacity=0.55,
                dash_array="8, 10",
            ).add_to(m)

            PolyLineTextPath(
                line,
                "   ➤   ",
                repeat=True,
                offset=5,
                attributes={"fill": w_color, "font-weight": "bold", "font-size": "14"},
            ).add_to(m)

    if ramp:
        folium.Circle(
            ramp,
            radius=radius_mi * MI_TO_M,
            color="#f59e0b",
            weight=2,
            dash_array="6, 6",
            fill=True,
            fill_color="#f59e0b",
            fill_opacity=0.04,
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
    <div style="position: fixed; bottom: 22px; left: 14px; z-index: 9999; background: rgba(11, 14, 20, 0.88);
                border: 1px solid #263044; border-radius: 8px; padding: 8px 12px; color: #f1f5f9;
                font-family: sans-serif; font-size: 11px; line-height: 1.5; backdrop-filter: blur(6px);">
        <div style="font-weight: 700; color: #f59e0b; margin-bottom: 3px; letter-spacing: 0.05em;">WIND & FETCH KEY</div>
        <div><span style="color:#38bdf8;">➤</span> Safe (&lt;10 mph) &nbsp; <span style="color:#f59e0b;">➤</span> Chop (10–15) &nbsp; <span style="color:#ef4444;">➤</span> Grind (15+)</div>
        <div><span style="color:#22c55e;">■</span> Leeward Calm Pocket &nbsp; <span style="color:#f59e0b;">■</span> Windward Fetch</div>
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))
    folium.LayerControl(collapsed=True).add_to(m)
    return m
