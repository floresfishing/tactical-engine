"""Free data feeds: USGS Water Services and Open-Meteo. No keys needed."""
from __future__ import annotations

import io
import math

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
    r = requests.get(METEO, headers=HEAD, timeout=20, params={
        "latitude": lat, "longitude": lon,
        "hourly": "temperature_2m,wind_speed_10m,wind_gusts_10m,wind_direction_10m,surface_pressure,cloud_cover",
        "wind_speed_unit": "mph", "temperature_unit": "fahrenheit",
        "timezone": "America/Chicago", "past_days": 2, "forecast_days": 7,
    })
    r.raise_for_status()
    return parse_meteo(r.json())
