"""Free data feeds: the USGS Water Data API (OGC, v1) and Open-Meteo. No keys needed. Every call goes through resilience.fetch
(5 s timeout, one retry, last-good fallback)."""
from __future__ import annotations

import math
import re

import pandas as pd

from resilience import fetch

# USGS turns its old WaterServices address off in early 2027. This is the one that replaces it.
USGS = "https://api.waterdata.usgs.gov/ogcapi/v1/collections"
METEO = "https://api.open-meteo.com/v1/forecast"
HEAD = {"User-Agent": "FloresFishing-TacticalEngine/1.0"}

# Lake level first, then stage, then flow.
PARAMS = {
    "62614": "Lake elevation (ft, NGVD29)",
    "62615": "Lake elevation (ft, NAVD88)",
    "00062": "Reservoir elevation (ft)",
    "00065": "Gage height (ft)",
    "00060": "Discharge (cfs)",
    "00010": "Water temp (C)",
}
LEVEL_CODES = ["62614", "62615", "00062", "00065"]


def bbox(lat: float, lon: float, miles: float) -> str:
    dlat = miles / 69.0
    dlon = miles / (69.0 * math.cos(math.radians(lat)))
    return f"{lon - dlon:.4f},{lat - dlat:.4f},{lon + dlon:.4f},{lat + dlat:.4f}"


def ogc(collection: str, **params) -> list[dict]:
    """Rows from one USGS collection. An empty list when USGS has nothing (404)."""
    js = fetch("usgs", f"{USGS}/{collection}/items", headers=HEAD, allow_404=True, params={"f": "json", **params})
    return (js or {}).get("features", [])


def _num(feature: dict) -> str:
    return str(feature["properties"].get("monitoring_location_id", "")).replace("USGS-", "")


def find_sites(lat: float, lon: float, miles: float = 12) -> pd.DataFrame:
    """Active USGS sites near a lake that report level or flow."""
    box = bbox(lat, lon, miles)
    empty = pd.DataFrame(columns=["site_no", "station_nm"])
    week = pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=14)
    live = {}
    for f in ogc("latest-continuous", bbox=box, parameter_code=",".join(PARAMS), limit=1000,
                 properties="monitoring_location_id,parameter_code,time"):
        if pd.Timestamp(f["properties"]["time"]) >= week and f.get("geometry"):
            live[_num(f)] = f["geometry"]["coordinates"]
    if not live:
        return empty
    names = {str(f["properties"].get("monitoring_location_number", "")): f["properties"].get("monitoring_location_name", "")
             for f in ogc("monitoring-locations", id=",".join(f"USGS-{s}" for s in sorted(live)[:80]), limit=100,
                          skipGeometry="true", properties="monitoring_location_number,monitoring_location_name")}
    df = pd.DataFrame([{"site_no": s, "station_nm": names.get(s, s), "dec_long_va": c[0], "dec_lat_va": c[1]}
                       for s, c in live.items()])
    df["miles"] = ((df["dec_lat_va"] - lat) ** 2 + ((df["dec_long_va"] - lon) * math.cos(math.radians(lat))) ** 2) ** 0.5 * 69
    lakeish = df["station_nm"].str.contains(r"\bL(?:K|AKE)\b|RES", case=False, regex=True)
    return df.assign(lake_gage=lakeish).sort_values(["lake_gage", "miles"], ascending=[False, True])[
        ["site_no", "station_nm", "miles", "dec_lat_va", "dec_long_va"]].reset_index(drop=True)


def parse_iv(features: list[dict]) -> dict[str, pd.DataFrame]:
    """One table of time and value for each thing the gauge measures."""
    rows: dict[str, list] = {}
    for f in features:
        q = f["properties"]
        rows.setdefault(str(q.get("parameter_code")), []).append((q.get("time"), q.get("value")))
    out: dict[str, pd.DataFrame] = {}
    for code, r in rows.items():
        df = pd.DataFrame(r, columns=["time", "value"])
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        df = df.dropna(subset=["value"])
        if df.empty:
            continue
        df["time"] = pd.to_datetime(df["time"], utc=True).dt.tz_convert("America/Chicago")
        out[code] = df.sort_values("time").reset_index(drop=True)
    return out


def get_iv(site: str, days: int = 7, codes: str | None = None) -> dict[str, pd.DataFrame]:
    return parse_iv(ogc("continuous", monitoring_location_id=f"USGS-{site}", parameter_code=codes or ",".join(PARAMS),
                        time=f"P{days}D", limit=10000, skipGeometry="true", properties="parameter_code,time,value"))


def parse_meteo(js: dict) -> pd.DataFrame:
    h = js["hourly"]
    df = pd.DataFrame(h)
    df["time"] = pd.to_datetime(df["time"]).dt.tz_localize("America/Chicago", nonexistent="shift_forward", ambiguous="NaT")
    return df.rename(columns={
        "wind_speed_10m": "wind_mph", "wind_gusts_10m": "gust_mph", "wind_direction_10m": "wind_from_deg",
        "surface_pressure": "pressure_hpa", "cloud_cover": "cloud_pct", "temperature_2m": "air_f",
    })


def get_weather(lat: float, lon: float) -> pd.DataFrame:
    """Hourly wind, pressure, clouds and air temp: 2 days back, 7 ahead. Raises SourceDown if the forecast is out."""
    js = fetch("meteo", METEO, headers=HEAD, params={
        "latitude": lat, "longitude": lon,
        "hourly": "temperature_2m,wind_speed_10m,wind_gusts_10m,wind_direction_10m,surface_pressure,cloud_cover",
        "wind_speed_unit": "mph", "temperature_unit": "fahrenheit",
        "timezone": "America/Chicago", "past_days": 2, "forecast_days": 7,
    })
    return parse_meteo(js)


# ---------------- River network: which gauges feed the lake, which measure it, which sit below the dam ----------------
NLDI = "https://api.water.usgs.gov/nldi/linked-data"


def _nldi_sites(comid: str, nav: str, km: int) -> list[dict]:
    js = fetch("usgs", f"{NLDI}/comid/{comid}/navigation/{nav}/nwissite", params={"f": "json", "distance": km},
               headers=HEAD, allow_404=True)
    if js is None:
        return []
    out = []
    for f in js.get("features", []):
        p = f.get("properties") or {}
        lon, lat = (f.get("geometry") or {}).get("coordinates", [None, None])[:2]
        sid = str(p.get("identifier", "")).replace("USGS-", "")
        if sid:
            out.append({"site_no": sid, "station_nm": p.get("name", ""), "lat": lat, "lon": lon})
    return out


def lake_gauges(lat: float, lon: float) -> dict:
    """Walk the USGS river network from the lake: inflow gauges upstream, the lake-level gauge, the outflow gauge
    just below the dam. Returns {'inflow': [...], 'lake': [...], 'outflow': [...]} (site dicts)."""
    js = fetch("usgs", f"{NLDI}/comid/position", params={"f": "json", "coords": f"POINT({lon:.5f} {lat:.5f})"},
               headers=HEAD) or {}
    feats = js.get("features", [])
    if not feats:
        return {"inflow": [], "lake": [], "outflow": []}
    comid = str(feats[0]["properties"]["comid"])
    up = _nldi_sites(comid, "UT", 80)
    down = _nldi_sites(comid, "DM", 25)
    is_lake = lambda s: bool(re.search(r"\bL(?:K|AKE)\b|\bRES(ERVOIR)?\b", s["station_nm"], re.I))
    dist = lambda s: ((s["lat"] - lat) ** 2 + ((s["lon"] - lon) * math.cos(math.radians(lat))) ** 2) ** 0.5 * 69 if s["lat"] else 999
    flowing = _active(set(x["site_no"] for x in up + down), "00060")
    levels = _active(set(x["site_no"] for x in up + down), "62614,62615,00062,00065")
    uniq = lambda xs: list({x["site_no"]: x for x in xs}.values())
    lake = sorted(uniq([x for x in down + up if is_lake(x) and x["site_no"] in levels]), key=dist)
    outflow = sorted(uniq([x for x in down if not is_lake(x) and x["site_no"] in flowing]), key=dist)
    inflow = sorted(uniq([x for x in up if not is_lake(x) and x["site_no"] in flowing]), key=dist)
    return {"inflow": inflow[:3], "lake": lake[:1], "outflow": outflow[:1]}


def _active(sites: set[str], params: str) -> set[str]:
    """Which of these sites report this parameter live right now."""
    out: set[str] = set()
    ids = sorted(sites)
    week = pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=14)
    for i in range(0, len(ids), 80):
        for f in ogc("latest-continuous", monitoring_location_id=",".join(f"USGS-{s}" for s in ids[i:i + 80]),
                     parameter_code=params, limit=1000, skipGeometry="true", properties="monitoring_location_id,time"):
            if pd.Timestamp(f["properties"]["time"]) >= week:
                out.add(_num(f))
    return out


def latest_flow(site: str) -> tuple[float | None, float | None, pd.DataFrame | None]:
    """Current discharge (cfs), its 48-hour change, and the 7-day series, or (None, None, None)."""
    s = get_iv(site, 7, "00060").get("00060")
    if s is None or s.empty:
        return None, None, None
    now = float(s["value"].iloc[-1])
    past = s[s["time"] <= s["time"].max() - pd.Timedelta(hours=48)]
    d48 = now - float(past["value"].iloc[-1]) if not past.empty else None
    return now, d48, s
