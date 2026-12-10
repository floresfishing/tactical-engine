"""Free data feeds: USGS Water Services and Open-Meteo. No keys needed."""
from __future__ import annotations

import io
import math
import re

import pandas as pd
import requests

USGS_SITE = "https://waterservices.usgs.gov/nwis/site/"
USGS_IV = "https://waterservices.usgs.gov/nwis/iv/"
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


def parse_rdb(text: str) -> pd.DataFrame:
    lines = [l for l in text.splitlines() if l and not l.startswith("#")]
    if len(lines) < 3:
        return pd.DataFrame()
    body = "\n".join([lines[0]] + lines[2:])  # drop the format row
    return pd.read_csv(io.StringIO(body), sep="\t", dtype=str)


def find_sites(lat: float, lon: float, miles: float = 12) -> pd.DataFrame:
    """Active USGS sites near a lake that report level or flow."""
    r = requests.get(USGS_SITE, headers=HEAD, timeout=20, params={
        "format": "rdb", "bBox": bbox(lat, lon, miles), "siteStatus": "active",
        "hasDataTypeCd": "iv", "parameterCd": ",".join(PARAMS),
    })
    if r.status_code == 404:
        return pd.DataFrame(columns=["site_no", "station_nm"])
    r.raise_for_status()
    df = parse_rdb(r.text)
    if df.empty:
        return pd.DataFrame(columns=["site_no", "station_nm"])
    df["dec_lat_va"] = pd.to_numeric(df["dec_lat_va"], errors="coerce")
    df["dec_long_va"] = pd.to_numeric(df["dec_long_va"], errors="coerce")
    df["miles"] = ((df["dec_lat_va"] - lat) ** 2 + ((df["dec_long_va"] - lon) * math.cos(math.radians(lat))) ** 2) ** 0.5 * 69
    lakeish = df["station_nm"].str.contains(r"\bL(?:K|AKE)\b|RES", case=False, regex=True)
    return df.assign(lake_gage=lakeish).sort_values(["lake_gage", "miles"], ascending=[False, True])[
        ["site_no", "station_nm", "miles", "dec_lat_va", "dec_long_va"]].reset_index(drop=True)


def parse_iv(js: dict) -> dict[str, pd.DataFrame]:
    out: dict[str, pd.DataFrame] = {}
    for ts in js.get("value", {}).get("timeSeries", []):
        code = ts["variable"]["variableCode"][0]["value"]
        nodata = ts["variable"].get("noDataValue", -999999.0)
        vals = ts.get("values", [{}])[0].get("value", [])
        if not vals:
            continue
        df = pd.DataFrame(vals)
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        df = df[df["value"] != nodata].dropna(subset=["value"])
        df["time"] = pd.to_datetime(df["dateTime"], utc=True).dt.tz_convert("America/Chicago")
        if code not in out or len(df) > len(out[code]):
            out[code] = df[["time", "value"]].reset_index(drop=True)
    return out


def get_iv(site: str, days: int = 7) -> dict[str, pd.DataFrame]:
    r = requests.get(USGS_IV, headers=HEAD, timeout=25, params={
        "format": "json", "sites": site, "period": f"P{days}D",
        "parameterCd": ",".join(PARAMS), "siteStatus": "all",
    })
    r.raise_for_status()
    return parse_iv(r.json())


def parse_meteo(js: dict) -> pd.DataFrame:
    h = js["hourly"]
    df = pd.DataFrame(h)
    df["time"] = pd.to_datetime(df["time"]).dt.tz_localize("America/Chicago", nonexistent="shift_forward", ambiguous="NaT")
    return df.rename(columns={
        "wind_speed_10m": "wind_mph", "wind_gusts_10m": "gust_mph", "wind_direction_10m": "wind_from_deg",
        "surface_pressure": "pressure_hpa", "cloud_cover": "cloud_pct", "temperature_2m": "air_f",
    })


def get_weather(lat: float, lon: float) -> pd.DataFrame:
    try:
        return _get_weather(lat, lon)
    except Exception:
        import time
        time.sleep(1.5)          # one retry: the free forecast service hiccups now and then
        return _get_weather(lat, lon)


def _get_weather(lat: float, lon: float) -> pd.DataFrame:
    r = requests.get(METEO, headers=HEAD, timeout=20, params={
        "latitude": lat, "longitude": lon,
        "hourly": "temperature_2m,wind_speed_10m,wind_gusts_10m,wind_direction_10m,surface_pressure,cloud_cover",
        "wind_speed_unit": "mph", "temperature_unit": "fahrenheit",
        "timezone": "America/Chicago", "past_days": 2, "forecast_days": 7,
    })
    r.raise_for_status()
    return parse_meteo(r.json())


# ---------------- River network: which gauges feed the lake, which measure it, which sit below the dam ----------------
NLDI = "https://api.water.usgs.gov/nldi/linked-data"


def _nldi_sites(comid: str, nav: str, km: int) -> list[dict]:
    r = requests.get(f"{NLDI}/comid/{comid}/navigation/{nav}/nwissite", params={"f": "json", "distance": km},
                     headers=HEAD, timeout=20)
    if r.status_code == 404:
        return []
    r.raise_for_status()
    out = []
    for f in r.json().get("features", []):
        p = f.get("properties") or {}
        lon, lat = (f.get("geometry") or {}).get("coordinates", [None, None])[:2]
        sid = str(p.get("identifier", "")).replace("USGS-", "")
        if sid:
            out.append({"site_no": sid, "station_nm": p.get("name", ""), "lat": lat, "lon": lon})
    return out


def lake_gauges(lat: float, lon: float) -> dict:
    """Walk the USGS river network from the lake: inflow gauges upstream, the lake-level gauge, the outflow gauge
    just below the dam. Returns {'inflow': [...], 'lake': [...], 'outflow': [...]} (site dicts)."""
    r = requests.get(f"{NLDI}/comid/position", params={"f": "json", "coords": f"POINT({lon:.5f} {lat:.5f})"},
                     headers=HEAD, timeout=20)
    r.raise_for_status()
    feats = r.json().get("features", [])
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
    if not sites:
        return set()
    out: set[str] = set()
    ids = sorted(sites)
    for i in range(0, len(ids), 80):
        r = requests.get(USGS_SITE, headers=HEAD, timeout=20, params={
            "format": "rdb", "sites": ",".join(ids[i:i + 80]), "siteStatus": "active",
            "hasDataTypeCd": "iv", "parameterCd": params})
        if r.status_code == 404:
            continue
        r.raise_for_status()
        df = parse_rdb(r.text)
        if not df.empty:
            out |= set(df["site_no"].astype(str))
    return out


def latest_flow(site: str) -> tuple[float | None, float | None, pd.DataFrame | None]:
    """Current discharge (cfs), its 48-hour change, and the 7-day series, or (None, None, None)."""
    r = requests.get(USGS_IV, headers=HEAD, timeout=20, params={
        "format": "json", "sites": site, "period": "P7D", "parameterCd": "00060", "siteStatus": "all"})
    r.raise_for_status()
    s = parse_iv(r.json()).get("00060")
    if s is None or s.empty:
        return None, None, None
    now = float(s["value"].iloc[-1])
    past = s[s["time"] <= s["time"].max() - pd.Timedelta(hours=48)]
    d48 = now - float(past["value"].iloc[-1]) if not past.empty else None
    return now, d48, s
