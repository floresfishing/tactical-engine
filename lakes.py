"""Where each KKA lake is. The schedule (dates and names) lives in config.py; this file holds the map side:
lake center, map zoom, USGS gauges and the USACE conservation (multipurpose) pool in feet. `verify=True` marks a
value that was not confirmed from a primary source; check it before trusting the pool offset.

The dictionary key is the lake id that config.KKA_SCHEDULE points to. The database files records under that id,
so renaming an event in config.py never detaches logged calls, waypoints or conditions from the lake.
`statewide=True` marks an event that is not one lake (pick the lake by search).
"""
from datetime import date

import config

LAKE_INFO = {
    "Bone Creek": {
        "lat": 37.6212, "lon": -94.7481, "zoom": 13,
        "pool_ft": None, "verify": True,
        "note": "Bone Creek (540 ac, 44 ft max), Cedar Creek (220 ac, 50 ft max), Fort Scott (360 ac)",
    },
    "Milford": {
        "gauges": {"inflow": ["06856600"], "lake": ["06857050"], "outflow": ["06857100"]},
        "lat": 39.1235, "lon": -96.9355, "zoom": 11,
        "pool_ft": 1144.4, "verify": False, "note": "",
    },
    "Wilson": {
        "gauges": {"inflow": ["06867000", "06867500"], "lake": ["06868100"], "outflow": ["06868200"]},
        "lat": 38.9385, "lon": -98.4985, "zoom": 11,
        "pool_ft": 1516.0, "verify": False, "note": "",
    },
    "State Lake Roadrunner": {
        "statewide": True,
        "gauges": {"inflow": [], "lake": [], "outflow": []},
        "lat": 38.5000, "lon": -96.5000, "zoom": 7,
        "pool_ft": None, "verify": False,
        "note": "Use Statewide Kansas Lake Search at the top of the page to pick any KS State Fishing Lake",
    },
    "Melvern": {
        "gauges": {"inflow": ["06910800"], "lake": ["06910997"], "outflow": ["06911000"]},
        "lat": 38.5125, "lon": -95.7185, "zoom": 12,
        "pool_ft": 1036.0, "verify": True, "note": "",
    },
    "Big Hill": {
        "lat": 37.2701, "lon": -95.4703, "zoom": 13,
        "pool_ft": 858.0, "verify": True,
        "note": "USGS Gage 07170695 · Timber, rock points & creek channels",
    },
    "Perry": {
        "gauges": {"inflow": [], "lake": ["06890898"], "outflow": ["06890900"]},
        "lat": 39.1525, "lon": -95.4325, "zoom": 11,
        "pool_ft": 891.5, "verify": False, "note": "",
    },
}


def _label(start: str, end: str) -> str:
    """'2027-04-24' -> 'Apr 24'; with an end date in the same month -> 'Sep 25–26'."""
    a = date.fromisoformat(start)
    s = f"{a:%b} {a.day}"
    if end:
        b = date.fromisoformat(end)
        s += f"–{b.day}" if b.month == a.month else f" – {b:%b} {b.day}"
    return s


def _build() -> tuple[dict, dict]:
    lakes, dates = {}, {}
    for i, (start, end, shown, lake_id) in enumerate(config.KKA_SCHEDULE, 1):
        info = dict(LAKE_INFO[lake_id])
        info["key"] = lake_id
        tag = f"{config.SEASON} KKA Event #{i}"
        info["note"] = f"{tag} · {info['note']}" if info.get("note") else tag
        info["note"] += (" · 7:00 PM pre-fish cutoff the night before · public ramps only, no portaging"
                         " · optional $20 random-draw team side-pot")
        if config.EVENT_RULES.get(lake_id):
            info["note"] += f" · {config.EVENT_RULES[lake_id]}"
        name = f"{shown} ({_label(start, end)})"
        lakes[name] = info
        dates[name] = date.fromisoformat(start)
    return lakes, dates


# Preset name shown in the app ("Milford (Apr 24)") -> lake info, in schedule order.
LAKES, EVENT_DATES = _build()


def lake_key_for(preset: str) -> str:
    """Stable database key for a preset name."""
    return LAKES[preset].get("key") or preset.split(" (")[0]


def preset_for_key(lake_id: str) -> str | None:
    """The preset name for a lake id, or None."""
    return next((n for n, v in LAKES.items() if v.get("key") == lake_id), None)


def next_event(today: date | None = None) -> tuple[str, date | None]:
    """(preset name, date) of the next KKA event, or the last one once the season is over."""
    today = today or date.today()
    upcoming = [(d, n) for n, d in EVENT_DATES.items() if d >= today]
    if upcoming:
        d, n = min(upcoming)
        return n, d
    n = list(LAKES)[-1]
    return n, None


# ---------------------------------------------------------------------------------------------------------------
# Every Kansas lake in the picker: the 7 KKA presets first, then the statewide catalog (data/ks_lakes.json, built
# from Overture Maps / OpenStreetMap: named lakes and reservoirs of 40+ acres and every named State Fishing Lake).
# ---------------------------------------------------------------------------------------------------------------
import json as _json
from pathlib import Path as _Path

CATALOG_FILE = _Path(__file__).with_name("data") / "ks_lakes.json"
# The catalog's name for each preset's water (the public-access snapshot is filed under these names).
PRESET_CATALOG = {"Bone Creek": "Bone Creek Lake", "Milford": "Milford Lake", "Wilson": "Wilson Reservoir",
                  "Melvern": "Melvern Lake", "Big Hill": "Big Hill Lake", "Perry": "Perry Lake"}


def catalog() -> list[dict]:
    try:
        return _json.loads(CATALOG_FILE.read_text())["lakes"]
    except (OSError, ValueError, KeyError):
        return []


def preset_keys() -> list[str]:
    """The 7 KKA lake ids in schedule order: what the 1-tap pills show."""
    return [lake_key_for(n) for n in LAKES]


def lake_options() -> list[str]:
    taken = set(PRESET_CATALOG.values())
    return preset_keys() + sorted(c["name"] for c in catalog() if c["name"] not in taken)


def _zoom(acres: float) -> int:
    return 11 if acres > 5000 else 12 if acres > 1000 else 13 if acres > 200 else 14


def resolve(key: str | None) -> tuple[str, dict, str]:
    """(display name, lake dict, lake id) for a picker value; falls back to the next KKA stop."""
    pk = preset_for_key(key or "")
    if pk:
        return key, LAKES[pk], key
    hit = next((c for c in catalog() if c["name"] == key), None)
    if hit:
        return hit["name"], {"lat": hit["lat"], "lon": hit["lon"], "zoom": _zoom(hit["acres"]), "pool_ft": None,
                             "verify": False, "note": "", "key": hit["name"], "acres": hit["acres"]}, hit["name"]
    nk = lake_key_for(next_event()[0])
    return nk, LAKES[preset_for_key(nk)], nk


def access_key(lake_id: str) -> str:
    """The name the public-access snapshot uses for this lake."""
    return PRESET_CATALOG.get(lake_id, lake_id)
