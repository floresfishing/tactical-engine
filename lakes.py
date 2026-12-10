"""The 2027 KKA lakes. Coordinates are lake centers; pools are the USACE
conservation (multipurpose) pool in feet. `verify=True` marks a value that
was not confirmed from a primary source; check it before trusting the
pool offset."""

LAKES = {
    "Bone Creek (Dirty South, Mar 20)": {
        "lat": 37.6212, "lon": -94.7481, "zoom": 14,
        "pool_ft": None, "verify": True,
        "note": "City water-supply lake; likely no USGS lake gage. Wind and weather still work.",
    },
    "Milford (Apr 24)": {
        "gauges": {"inflow": ["06856600"], "lake": ["06857050"], "outflow": ["06857100"]},
        "lat": 39.0833, "lon": -96.8978, "zoom": 11,
        "pool_ft": 1144.4, "verify": False, "note": "",
    },
    "Wilson (May 22)": {
        "gauges": {"inflow": ["06867000", "06867500"], "lake": ["06868100"], "outflow": ["06868200"]},
        "lat": 38.9403, "lon": -98.5567, "zoom": 12,
        "pool_ft": 1516.0, "verify": False, "note": "",
    },
    "Road Runner (Jun 26)": {
        "lat": 38.4, "lon": -96.2, "zoom": 9,
        "pool_ft": None, "verify": True,
        "note": "Lake not confirmed. Use Custom lake with the real coordinates.",
    },
    "Melvern (Jul 31)": {
        "gauges": {"inflow": ["06910800"], "lake": ["06910997"], "outflow": ["06911000"]},
        "lat": 38.4896, "lon": -95.7993, "zoom": 12,
        "pool_ft": 1036.0, "verify": True, "note": "",
    },
    "Big Hill (Aug 28)": {
        "lat": 37.27, "lon": -95.46, "zoom": 13,
        "pool_ft": 858.0, "verify": True, "note": "Coordinates approximate.",
    },
    "El Dorado (not on 2027 KKA)": {
        "lat": 37.85, "lon": -96.80, "zoom": 12,
        "pool_ft": 1339.0, "verify": True, "note": "Pool and coordinates not yet verified.",
    },
    "Perry (Sep 25-26)": {
        "gauges": {"inflow": [], "lake": ["06890898"], "outflow": ["06890900"]},
        "lat": 39.1772, "lon": -95.4517, "zoom": 11,
        "pool_ft": 891.5, "verify": False, "note": "",
    },
}
