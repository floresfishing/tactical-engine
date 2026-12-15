"""Dam release and inflow from the U.S. Army Corps of Engineers (CWMS Data API), with USGS as the backup.

Free and keyless: https://cwms-data.usace.army.mil/cwms-data/
Kansas federal reservoirs are run by two Corps districts: Kansas City (office NWK, the Kansas River basin) and
Tulsa (office SWT, the Arkansas basin). The Corps names its time series "Location.Parameter.Type.Interval.Duration.
Version" (for example "Milford.Elev.Inst.1Hour.0.Best"), and the location spellings vary by district. Rather than
hard-code names that can't be checked from here, each lake carries a search pattern, and the module asks the Corps
catalog which elevation, inflow and outflow series exist for it, then reads the newest values.

Calls go through resilience.fetch (5 s timeout, one retry, last-good fallback). Anything still missing falls back
to the USGS numbers the app already has. Nothing here needs a secret.
"""
from __future__ import annotations

import math
import re
from datetime import datetime, timedelta, timezone

import streamlit as st

from resilience import TIMEOUT, fetch

CWMS = "https://cwms-data.usace.army.mil/cwms-data"
HEAD = {"User-Agent": "FloresFishing-TacticalEngine/1.0", "Accept": "application/json;version=2"}

# key: (office, location regex for the Corps catalog, lake center, conservation pool ft, pool checked?)
# Pools for the KKA presets come from lakes.py; the others are approximate and flagged until checked.
RESERVOIRS: dict[str, dict] = {
    "Milford":      {"office": "NWK", "like": r"^Milford\.",            "lat": 39.1235, "lon": -96.9355, "pool_ft": 1144.4, "verify": False},
    "Perry":        {"office": "NWK", "like": r"^Perry\.",              "lat": 39.1525, "lon": -95.4325, "pool_ft": 891.5,  "verify": False},
    "Melvern":      {"office": "NWK", "like": r"^Melvern\.",            "lat": 38.5125, "lon": -95.7185, "pool_ft": 1036.0, "verify": True},
    "Wilson":       {"office": "NWK", "like": r"^Wilson\.",             "lat": 38.9385, "lon": -98.4985, "pool_ft": 1516.0, "verify": False},
    "Hillsdale":    {"office": "NWK", "like": r"^Hillsdale\.",          "lat": 38.6600, "lon": -94.9200, "pool_ft": 917.0,  "verify": True},
    "Tuttle Creek": {"office": "NWK", "like": r"^Tuttle[ _-]?Creek\.",  "lat": 39.3300, "lon": -96.6200, "pool_ft": 1075.0, "verify": True},
    "Clinton":      {"office": "NWK", "like": r"^Clinton\.",            "lat": 38.9300, "lon": -95.3500, "pool_ft": 875.5,  "verify": True},
    "El Dorado":    {"office": "SWT", "like": r"^El[ _-]?Dorado\.",     "lat": 37.8500, "lon": -96.8000, "pool_ft": 1339.0, "verify": True},
    "Big Hill":     {"office": "SWT", "like": r"^Big[ _-]?Hill\.",      "lat": 37.2701, "lon": -95.4703, "pool_ft": 858.0,  "verify": True},
    "Cheney":       {"office": "SWT", "like": r"^Cheney\.",             "lat": 37.7300, "lon": -97.8300, "pool_ft": 1421.6, "verify": True},
}

# Rule-of-thumb bands for how much current a release puts through the lower lake. These are not measured water
# speeds: a reservoir is wide, so the pull is felt mostly in the old river channel and near the dam.
SLACK_CFS = 300
HEAVY_CFS = 3000


def _norm(s: str) -> str:
    return re.sub(r"[^a-z]", "", (s or "").lower().replace("lake", "").replace("reservoir", ""))


def match_reservoir(lake_key: str, lat: float | None = None, lon: float | None = None) -> str | None:
    """Which Corps reservoir this lake is, by name and (when given) location. 'Wilson State Fishing Lake' won't
    match Wilson Lake: a state fishing lake isn't a Corps reservoir, and the location check catches the rest."""
    n = _norm(lake_key)
    if not n or "statefishing" in n or "sfl" == n[-3:]:
        return None
    for key, r in RESERVOIRS.items():
        k = _norm(key)
        if n == k or n.startswith(k):
            if lat is None or lon is None or (abs(lat - r["lat"]) < 0.3 and abs(lon - r["lon"]) < 0.3):
                return key
    return None


# ---------------- Corps catalog: which series exist for a lake ----------------
def _param(tsid: str) -> str:
    parts = tsid.split(".")
    return parts[1] if len(parts) > 1 else ""


def classify(tsid: str) -> str | None:
    """'elev', 'inflow', 'outflow' or None, from a Corps time-series id."""
    p = _param(tsid).lower()
    if p.startswith("elev") and "tw" not in p and "tail" not in p:
        return "elev"
    if p.startswith("flow"):
        if re.search(r"\bin\b|-in|res in|inflow", p):
            return "inflow"
        if re.search(r"\bout\b|-out|res out|outflow|release|total", p):
            return "outflow"
    return None


def _score(tsid: str) -> int:
    """Prefer the plain lake location, instantaneous, hourly, and a 'best' or revised version."""
    parts = tsid.split(".")
    loc, typ, intv, ver = parts[0], (parts[2] if len(parts) > 2 else ""), (parts[3] if len(parts) > 3 else ""), parts[-1]
    s = 0
    s += 0 if "-" in loc else 4                       # "Milford" beats "Milford-Tailwater"
    s += 3 if typ.lower() == "inst" else 1 if typ.lower() == "ave" else 0
    s += 3 if intv.lower() in ("1hour", "15minutes", "30minutes") else 0
    s += 2 if re.search(r"best|rev|ccp|raw", ver, re.I) else 0
    return s


def pick_series(names: list[str]) -> dict[str, str]:
    """Best elevation, inflow and outflow id from a catalog listing."""
    best: dict[str, tuple[int, str]] = {}
    for n in names:
        kind = classify(n)
        if kind and (kind not in best or _score(n) > best[kind][0]):
            best[kind] = (_score(n), n)
    return {k: v[1] for k, v in best.items()}


@st.cache_data(ttl=7 * 86400, show_spinner=False)
def catalog(office: str, like: str) -> list[str]:
    """Time-series ids the Corps publishes for a location pattern. Cached a week: the list rarely changes."""
    js = fetch("usace", f"{CWMS}/catalog/TIMESERIES", headers=HEAD, timeout=TIMEOUT,
               params={"office": office, "like": like, "page-size": 500}) or {}
    return [e.get("name", "") for e in js.get("entries", []) if e.get("name")]


# ---------------- Corps readings ----------------
def parse_values(js: dict) -> list[tuple[datetime, float]]:
    """(UTC time, value) pairs from a CWMS v2 time-series answer: {'values': [[epoch_ms, value, quality], ...]}."""
    out = []
    for row in js.get("values") or []:
        if not row or len(row) < 2 or row[1] is None:
            continue
        try:
            v = float(row[1])
        except (TypeError, ValueError):
            continue
        if math.isnan(v):
            continue
        out.append((datetime.fromtimestamp(row[0] / 1000, tz=timezone.utc), v))
    return sorted(out)


def _series(name: str, office: str, hours: int = 72) -> list[tuple[datetime, float]]:
    end = datetime.now(timezone.utc)
    js = fetch("usace", f"{CWMS}/timeseries", headers=HEAD, timeout=TIMEOUT, stale_key=f"cwms:{office}:{name}:{hours}", params={
        "name": name, "office": office, "unit": "EN",
        "begin": (end - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "end": end.strftime("%Y-%m-%dT%H:%M:%SZ")}) or {}
    return parse_values(js)


def change_48h(vals: list[tuple[datetime, float]]) -> float | None:
    if not vals:
        return None
    cut = vals[-1][0] - timedelta(hours=48)
    past = [v for t, v in vals if t <= cut]
    return vals[-1][1] - past[-1] if past else None


@st.cache_data(ttl=1800, show_spinner=False)
def corps_reading(res_key: str) -> dict:
    """Newest Corps pool elevation, inflow and outflow for a reservoir. Missing pieces come back as None.
    Never raises: a slow or down endpoint just means an empty reading."""
    r = RESERVOIRS[res_key]
    out: dict = {"elev_ft": None, "elev_d48": None, "inflow_cfs": None, "inflow_d48": None,
                 "outflow_cfs": None, "outflow_d48": None, "as_of": None, "ids": {}}
    try:
        ids = pick_series(catalog(r["office"], r["like"]))
    except Exception:
        return out
    out["ids"] = ids
    for kind, field in (("elev", "elev_ft"), ("inflow", "inflow_cfs"), ("outflow", "outflow_cfs")):
        if kind not in ids:
            continue
        try:
            vals = _series(ids[kind], r["office"])
        except Exception:
            break                                   # one slow answer: stop and let USGS cover the rest
        if vals:
            out[field] = vals[-1][1]
            out[field.replace("_ft", "_d48").replace("_cfs", "_d48")] = change_48h(vals)
            out["as_of"] = max(out["as_of"] or vals[-1][0], vals[-1][0])
    return out


def dam_flow(lake_key: str, lat: float | None, lon: float | None, usgs: dict) -> dict:
    """Merge the Corps reading with the USGS numbers already on screen. Each value says where it came from.

    usgs: {'water_level_ft', 'pool_offset_ft', 'inflow_cfs', 'inflow_d48', 'outflow_cfs'} (any may be None)
    Returns {'reservoir', 'pool_offset_ft', 'elev_ft', 'inflow_cfs', 'inflow_d48', 'outflow_cfs', 'source': {...},
             'pool_verify'} or {} when the lake isn't a Corps reservoir and USGS has no flows either."""
    key = match_reservoir(lake_key, lat, lon)
    corps = corps_reading(key) if key else {}
    res = RESERVOIRS.get(key, {})
    out: dict = {"reservoir": key, "source": {}, "pool_verify": bool(res.get("verify"))}

    def take(field, corps_val, usgs_val):
        if corps_val is not None:
            out[field], out["source"][field] = corps_val, "USACE"
        elif usgs_val is not None:
            out[field], out["source"][field] = usgs_val, "USGS"
        else:
            out[field] = None

    take("elev_ft", corps.get("elev_ft"), usgs.get("water_level_ft"))
    c_off = (corps["elev_ft"] - res["pool_ft"]) if (corps.get("elev_ft") is not None and res.get("pool_ft")) else None
    if c_off is not None and abs(c_off) > 40:      # wrong series or wrong datum; don't show a nonsense offset
        c_off = None
    take("pool_offset_ft", c_off, usgs.get("pool_offset_ft"))
    take("inflow_cfs", corps.get("inflow_cfs"), usgs.get("inflow_cfs"))
    take("inflow_d48", corps.get("inflow_d48") if corps.get("inflow_cfs") is not None else None, usgs.get("inflow_d48"))
    take("outflow_cfs", corps.get("outflow_cfs"), usgs.get("outflow_cfs"))
    _d = corps.get("elev_d48") if out["source"].get("elev_ft") == "USACE" else None
    out["elev_d48"] = _d if (_d is not None and abs(_d) <= 20) else None     # a 20+ ft swing in 2 days is a bad reading
    out["as_of"] = corps.get("as_of")
    if out["inflow_cfs"] is None and out["outflow_cfs"] is None and out["pool_offset_ft"] is None:
        return {}
    return out


# ---------------- Dam Flow & Current Index ----------------
def current_index(outflow_cfs: float | None, inflow_cfs: float | None = None, inflow_d48: float | None = None) -> dict:
    """'Dead Slack', 'Moderate Pull' or 'Heavy Release', with a plain-English read of what the current is doing to
    bait and bass. General reservoir biology, not a pattern for any one lake."""
    if outflow_cfs is None:
        return {"label": "Unknown", "level": 0, "lines": [
            "No dam release number for this lake right now, so there's no current read. Wind is the safe bet for "
            "what's moving the water."]}
    q = float(outflow_cfs)
    lines: list[str] = []
    if q < SLACK_CFS:
        label, level = "Dead Slack", 1
        lines.append(f"The dam is letting out about {q:,.0f} cfs. Away from the outlet you won't feel any current in "
                     "a kayak. Wind is the only thing moving water today, so the wind, not the dam, decides where "
                     "plankton and baitfish pile up.")
        lines.append("With no current to set them up, bass spread out along cover and the first drop-offs and roam "
                     "after bait schools.")
    elif q < HEAVY_CFS:
        label, level = "Moderate Pull", 2
        lines.append(f"The dam is letting out about {q:,.0f} cfs. In the lower lake that puts a slow drift through "
                     "the old river channel toward the dam. Out on the wide flats it's hard to notice.")
        lines.append("Baitfish (mostly gizzard shad in Kansas reservoirs) drift with the plankton they eat. Bass "
                     "save energy by holding just out of the flow, on the down-current side of points, channel "
                     "bends and humps, and letting the food come to them.")
    else:
        label, level = "Heavy Release", 3
        lines.append(f"The dam is letting out about {q:,.0f} cfs. That's a real pull through the lower lake and "
                     "along the river channel near the dam.")
        lines.append("Strong current pushes bait into the slack water behind points, humps and channel bends. Bass "
                     "stack in those breaks where they can sit out of the current and ambush what washes past.")
        lines.append("Below the dam the tailwater runs hard and the water level there can change fast. Stay out of "
                     "it in a kayak and respect the restricted zone at the outlet.")
    if inflow_cfs is not None:
        fin = float(inflow_cfs)
        if fin > max(500.0, 1.5 * q):
            lines.append(f"Rivers are bringing in about {fin:,.0f} cfs, more than the dam lets out, so the lake is "
                         "filling. The upper end and creek arms get the new water first: usually muddier and a "
                         "different temperature than the main lake. Bait often moves to the edge where the new water "
                         "meets the old.")
        elif inflow_d48 is not None and inflow_d48 > max(200.0, 0.5 * fin):
            lines.append(f"Inflow is climbing (up about {inflow_d48:,.0f} cfs in 48 hours). Watch the upper end for a "
                         "mud line.")
    return {"label": label, "level": level, "lines": lines}
