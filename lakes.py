"""The 2027 Kansas Kayak Anglers Roadrunner Series schedule. Coordinates are lake centers; pools are the USACE
conservation (multipurpose) pool in feet. `verify=True` marks a value that was not confirmed from a primary
source; check it before trusting the pool offset.

`key` (optional) is the stable name the database files records under. Set it when the display name changes so
logged calls, waypoints and conditions from earlier seasons stay attached to the lake. Without it, the key is
the display name before " (". `statewide=True` marks a preset that is not one lake (pick the lake by search).
"""

LAKES = {
    "Bone Creek / Cedar Creek / Fort Scott (Mar 20)": {
        "key": "Bone Creek",
        "lat": 37.6212, "lon": -94.7481, "zoom": 13,
        "pool_ft": None, "verify": True,
        "note": "2027 KKA Event #1 · Bone Creek (540 ac, 44 ft max), Cedar Creek (220 ac, 50 ft max), Fort Scott (360 ac)",
    },
    "Milford (Apr 24)": {
        "gauges": {"inflow": ["06856600"], "lake": ["06857050"], "outflow": ["06857100"]},
        "lat": 39.1235, "lon": -96.9355, "zoom": 11,
        "pool_ft": 1144.4, "verify": False, "note": "",
    },
    "Wilson (May 22)": {
        "gauges": {"inflow": ["06867000", "06867500"], "lake": ["06868100"], "outflow": ["06868200"]},
        "lat": 38.9385, "lon": -98.4985, "zoom": 11,
        "pool_ft": 1516.0, "verify": False, "note": "",
    },
    "State Lake Roadrunner (Jun 26)": {
        "key": "State Lake Roadrunner",
        "statewide": True,
        "gauges": {"inflow": [], "lake": [], "outflow": []},
        "lat": 38.5000, "lon": -96.5000, "zoom": 7,
        "pool_ft": None, "verify": False,
        "note": "2027 KKA Event #4 · Use Statewide Kansas Lake Search at the top of the page to pick any KS State Fishing Lake",
    },
    "Melvern (Jul 31)": {
        "gauges": {"inflow": ["06910800"], "lake": ["06910997"], "outflow": ["06911000"]},
        "lat": 38.5125, "lon": -95.7185, "zoom": 12,
        "pool_ft": 1036.0, "verify": True, "note": "",
    },
    "Big Hill (Aug 28)": {
        "lat": 37.2701, "lon": -95.4703, "zoom": 13,
        "pool_ft": 858.0, "verify": True,
        "note": "2027 KKA Event #6 · USGS Gage 07170695 · Timber, rock points & creek channels",
    },
    "Perry Championship (Sep 25–26)": {
        "key": "Perry",
        "gauges": {"inflow": [], "lake": ["06890898"], "outflow": ["06890900"]},
        "lat": 39.1525, "lon": -95.4325, "zoom": 11,
        "pool_ft": 891.5, "verify": False, "note": "",
    },
}


def lake_key_for(preset: str) -> str:
    """Stable database key for a preset name."""
    return LAKES[preset].get("key") or preset.split(" (")[0]
