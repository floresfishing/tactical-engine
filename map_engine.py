"""Satellite map with the launch radius, wind vectors and saved waypoints."""
from __future__ import annotations

import math

import folium
import pandas as pd

from engine import compass

MI_TO_M = 1609.34
STRUCT_COLORS = {"Channel ledge": "#4c6a8f", "Channel swing": "#4c6a8f", "Flooded timber": "#6e6b3a",
                 "Riprap": "#e9a43c", "Roadbed": "#a3466f", "Rock-to-mud transition": "#e0603f"}


def offset(lat: float, lon: float, miles: float, bearing_deg: float):
    b = math.radians(bearing_deg)
    dlat = miles * math.cos(b) / 69.0
    dlon = miles * math.sin(b) / (69.0 * math.cos(math.radians(lat)))
    return lat + dlat, lon + dlon


def wind_note(wind_from_deg: float, mph: float) -> str:
    to = (wind_from_deg + 180) % 360
    return (f"Wind from the {compass(wind_from_deg)} at {mph:.0f} mph. "
            f"Banks facing {compass(wind_from_deg)} (on the {compass(to)} side of any point or cove) take the waves; "
            f"banks on the {compass(wind_from_deg)} side are the calm, protected pockets.")


def build_map(center: tuple[float, float], zoom: int, ramp: tuple[float, float] | None, radius_mi: float,
              wind_from_deg: float | None, wind_mph: float | None, waypoints) -> folium.Map:
    m = folium.Map(location=center, zoom_start=zoom, tiles=None, control_scale=True)
    folium.TileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
                     attr="Esri World Imagery", name="Satellite").add_to(m)
    folium.TileLayer("OpenStreetMap", name="Map").add_to(m)

    if ramp:
        folium.Marker(ramp, tooltip="Launch", icon=folium.Icon(color="orange", icon="play")).add_to(m)
        folium.Circle(ramp, radius=radius_mi * MI_TO_M, color="#e2802f", weight=2, fill=True,
                      fill_opacity=0.06, tooltip=f"{radius_mi} mi range").add_to(m)

    if wind_from_deg is not None and wind_mph:
        base = ramp or center
        to = (wind_from_deg + 180) % 360
        span = max(radius_mi, 1.5)
        n = 4
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                if i * i + j * j > n * n:
                    continue
                p = (base[0] + i * span / n / 69.0, base[1] + j * span / n / (69.0 * math.cos(math.radians(base[0]))))
                tail = offset(*p, -0.12 * span / 1.5, to)
                head = offset(*p, 0.12 * span / 1.5, to)
                folium.PolyLine([tail, head], color="#f3f1f5", weight=2, opacity=0.8).add_to(m)
                folium.RegularPolygonMarker(head, number_of_sides=3, radius=5, rotation=to - 90,
                                            color="#f3f1f5", fill_color="#f3f1f5", fill_opacity=0.9).add_to(m)

    for _, w in waypoints.iterrows():
        col = STRUCT_COLORS.get(w["structure"], "#e8b04b")
        tip = f"{w['name'] or w['structure']} · {w['structure']} · {w['substrate']}" + (f" · {w['depth_ft']:.0f} ft" if pd.notna(w["depth_ft"]) else "")
        folium.CircleMarker((w["lat"], w["lon"]), radius=7, color="#1c1a24", weight=2, fill=True,
                            fill_color=col, fill_opacity=1, tooltip=tip).add_to(m)

    folium.LayerControl(collapsed=True).add_to(m)
    return m
