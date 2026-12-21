"""Public bank-fishing and launch access, and how today's wind treats each spot.

Only official public infrastructure is used: OpenStreetMap's public boat/kayak ramps (leisure=slipway), fishing
piers and docks (man_made=pier), public fishing spots (leisure=fishing), dams and their riprap (waterway=dam),
weirs and spillways, jetties/breakwaters, and named public parks on the shoreline. Anything tagged private is
dropped. No waypoints, brush piles or "honey holes" exist anywhere in this module, and none can be added.

Where the points come from, in order:
  1. live: the OpenStreetMap Overpass API around the lake (cached a day by the app);
  2. snapshot: data/public_access.json, the same query saved into the repo (see tools/build_access_snapshot.py),
     so the app still works when Overpass is slow or down;
  3. draft ramps from lake_intel.py, clearly marked "unverified" (their coordinates were never checked).

Every spot is then scored against the live wind with the same ~40 m shoreline physics as the map
(shore_engine.py): the wave height at the nearest bank, how squarely the wind hits it, the dam release for
tailrace and riprap spots, and the pool offset (flooded or exposed bank).
"""
from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path

import numpy as np

import resilience as RES
import shore_engine as SE

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
SNAPSHOT = Path(__file__).with_name("data") / "public_access.json"

KIND_LABEL = {
    "ramp": "Public boat / kayak ramp",
    "pier": "Fishing pier / dock",
    "dam": "Dam riprap",
    "spillway": "Spillway / tailrace",
    "jetty": "Jetty / breakwater",
    "fishing": "Public fishing access",
    "park": "Public park shoreline",
}
KIND_ICON = {"ramp": "🚤", "pier": "🎣", "dam": "🪨", "spillway": "🌊", "jetty": "🪨", "fishing": "🎣", "park": "🌳"}
BANK_KINDS = ("pier", "dam", "spillway", "jetty", "fishing", "park")
NEAR_SHORE_M = {"park": 250.0, "dam": 200.0, "spillway": 600.0}   # how far from the lake's water a spot may sit
DEFAULT_NEAR_M = 150.0
SLACK_CFS, HEAVY_CFS = 300.0, 3000.0          # same rule-of-thumb bands as usace_engine.py
TAGS = {"push": "Wind-in-Face Bait Push", "cross": "Cross-Wind Chop", "calm": "Sheltered Leeward", "surge": "Heavy Surge"}
RAMP_TAGS = {"calm": "Sheltered Launch", "chop": "Choppy Launch", "blown": "Exposed · Hazard"}


# ----------------------------------------------------------------------------------------------- fetching
def overpass_query(s: float, w: float, n: float, e: float, timeout: int = 25) -> str:
    bb = f"({s:.5f},{w:.5f},{n:.5f},{e:.5f})"
    parts = ['nwr["leisure"="slipway"]', 'nwr["leisure"="fishing"]', 'nwr["man_made"="pier"]',
             'nwr["waterway"="dam"]', 'nwr["waterway"="weir"]', 'nwr["waterway"="spillway"]',
             'nwr["man_made"~"^(breakwater|groyne)$"]', 'nwr["leisure"="park"]["name"]']
    return f"[out:json][timeout:{timeout}];(" + "".join(p + bb + ";" for p in parts) + ");out tags center;"


def classify(tags: dict) -> str | None:
    t = {k: str(v) for k, v in (tags or {}).items()}
    if t.get("access") in ("private", "no") or t.get("fishing") in ("no", "private"):
        return None
    if t.get("leisure") == "slipway":
        return "ramp"
    if t.get("man_made") == "pier":
        return "pier"
    if t.get("waterway") in ("weir", "spillway"):
        return "spillway"
    if t.get("waterway") == "dam":
        return "dam"
    if t.get("man_made") in ("breakwater", "groyne"):
        return "jetty"
    if t.get("leisure") == "fishing":
        return "fishing"
    if t.get("leisure") == "park" and t.get("name"):
        return "park"
    return None


def parse_overpass(data: dict, source: str = "OpenStreetMap") -> list[dict]:
    out = []
    for el in (data or {}).get("elements", []):
        kind = classify(el.get("tags", {}))
        lat = el.get("lat", (el.get("center") or {}).get("lat"))
        lon = el.get("lon", (el.get("center") or {}).get("lon"))
        if not kind or lat is None or lon is None:
            continue
        tags = el.get("tags", {})
        name = tags.get("name") or {"ramp": "Public ramp", "pier": "Fishing pier", "dam": "Dam",
                                     "spillway": "Spillway / weir", "jetty": "Jetty", "fishing": "Fishing access",
                                     "park": "Park"}[kind]
        out.append({"name": str(name), "kind": kind, "lat": float(lat), "lon": float(lon),
                    "osm": f"{el.get('type', 'node')}/{el.get('id')}", "source": source,
                    "fee": tags.get("fee") == "yes", "verified": True})
    return out


def bbox_of(outers: list, pad_deg: float = 0.01) -> tuple[float, float, float, float] | None:
    pts = [p for r in (outers or []) for p in r]
    if not pts:
        return None
    la = [p[0] for p in pts]
    lo = [p[1] for p in pts]
    return min(la) - pad_deg, min(lo) - pad_deg, max(la) + pad_deg, max(lo) + pad_deg


def fetch_live(bbox: tuple[float, float, float, float]) -> list[dict] | None:
    """Overpass answer for this box, or None when Overpass is down and nothing is saved."""
    try:
        data = RES.fetch("osm", OVERPASS_URL, params={"data": overpass_query(*bbox)})
    except Exception:
        return None
    return parse_overpass(data)


def load_snapshot(path: Path | str = SNAPSHOT) -> dict:
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return {}


def snapshot_points(lake_key: str, path: Path | str = SNAPSHOT) -> list[dict]:
    rec = load_snapshot(path).get(lake_key) or {}
    built = rec.get("built", "")
    return [{**p, "source": f"OpenStreetMap snapshot {built}".strip(), "verified": True} for p in rec.get("points", [])]


def draft_ramps(ramps: dict[str, tuple[float, float]]) -> list[dict]:
    return [{"name": n, "kind": "ramp", "lat": float(la), "lon": float(lo), "osm": None, "fee": False,
             "source": "draft list (coordinates unverified)", "verified": False} for n, (la, lo) in (ramps or {}).items()]


def dedupe(points: list[dict], within_m: float = 60.0) -> list[dict]:
    keep: list[dict] = []
    for p in points:
        if not any(q["kind"] == p["kind"] and _dist_m((p["lat"], p["lon"]), (q["lat"], q["lon"])) < within_m for q in keep):
            keep.append(p)
    return keep


def near_shore(points: list[dict], outers: list, inners: list) -> list[dict]:
    """Keep spots that touch this lake's water (a farm-pond dam a mile away doesn't count)."""
    if not outers or not points:
        return points
    lat0 = np.mean([p[0] for r in outers for p in r])
    lon0 = np.mean([p[1] for r in outers for p in r])
    fr = SE.Frame(float(lat0), float(lon0))
    segs = [SE._closed(fr.xy(np.array(r, dtype=float))) for r in list(outers) + list(inners or []) if len(r) >= 3]
    A = np.vstack([s[:-1] for s in segs])
    B = np.vstack([s[1:] for s in segs])
    xy = fr.xy(np.array([[p["lat"], p["lon"]] for p in points], dtype=float))
    d = _point_seg_dist(xy, A, B)
    inside = SE.points_in_water(xy, A, B)
    return [p for p, dd, ins in zip(points, d, inside)
            if ins or dd <= NEAR_SHORE_M.get(p["kind"], DEFAULT_NEAR_M)]


def access_points(lake_key: str, outers: list, inners: list, draft: dict | None = None,
                  live: list[dict] | None = None, snap_key: str | None = None) -> tuple[list[dict], str]:
    """(spots, where they came from: live | snapshot | draft | none). `live` is the Overpass answer (None = not
    available). When neither source has a ramp, the draft ramps fill in, marked unverified."""
    pts, src = (list(live), "live") if live else (snapshot_points(snap_key or lake_key), "snapshot")
    if not pts:
        src = "draft"
    if draft and not any(p["kind"] == "ramp" for p in pts):
        pts = pts + draft_ramps(draft)
    pts = dedupe(near_shore(pts, outers, inners) if outers else pts)
    return pts, (src if pts else "none")


# ----------------------------------------------------------------------------------------------- scoring
def _dist_m(a, b) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(h))


def _point_seg_dist(P: np.ndarray, A: np.ndarray, B: np.ndarray) -> np.ndarray:
    AB = B - A
    L2 = np.maximum((AB ** 2).sum(1), 1e-9)
    out = np.empty(len(P))
    for i, p in enumerate(P):
        t = np.clip(((p - A) * AB).sum(1) / L2, 0, 1)
        proj = A + AB * t[:, None]
        out[i] = np.sqrt(((proj - p) ** 2).sum(1)).min()
    return out


def maps_url(lat: float, lon: float) -> str:
    return f"https://www.google.com/maps/dir/?api=1&destination={lat:.5f},{lon:.5f}"


def _nearest_piece(res: dict, lat: float, lon: float) -> tuple[int, float]:
    xy = res["frame"].xy(np.array([[lat, lon]], dtype=float))[0]
    d = np.hypot(*(res["mid"] - xy).T)
    i = int(np.argmin(d))
    return i, float(d[i])


def wind_tag(hs_m: float, align: float) -> str:
    if hs_m < SE.CALM_M:
        return TAGS["calm"]
    if hs_m >= SE.BLOWN_M:
        return TAGS["surge"]
    return TAGS["push"] if align >= 0.35 else TAGS["cross"]


def evaluate(points: list[dict], res: dict, wind_mph: float, pool_offset: float | None = None,
             outflow_cfs: float | None = None, season: str = "summer", fetch_fn=None,
             outers: list | None = None, inners: list | None = None, wind_from_deg: float | None = None) -> list[dict]:
    """Each spot with its wave height, wind tag, notes and a score. Ramps use the open water upwind of the ramp
    itself (what you paddle out into); bank spots use the nearest scored shoreline piece (what hits your feet)."""
    out = []
    have = bool(res.get("n"))
    if not have:
        return []          # no shoreline means no wave reading. Never call a launch sheltered on missing data.
    for p in points:
        q = dict(p)
        notes: list[str] = []
        if have:
            i, _ = _nearest_piece(res, p["lat"], p["lon"])
            hs, align, fetch_m = float(res["hs_m"][i]), float(res["align"][i]), float(res["fetch_m"][i])
            facing = float(res["facing_deg"][i])
        else:
            hs, align, fetch_m, facing = 0.0, 0.0, 0.0, None
        if p["kind"] == "ramp" and fetch_fn and outers and wind_from_deg is not None:
            fetch_m = float(fetch_fn(p["lat"], p["lon"], wind_from_deg, outers, inners or [])) * 1609.34
            hs = float(SE.wave_height_m(wind_mph, fetch_m))
        q.update(hs_ft=hs * 3.281, align=align, fetch_mi=fetch_m / 1609.34, facing=facing, url=maps_url(p["lat"], p["lon"]))
        cls = SE.CLASS_NAMES[SE.wave_class(hs)]
        q["cls"] = cls
        if p["kind"] == "ramp":
            q["tag"] = RAMP_TAGS[cls]
            q["score"] = -hs - 0.05 * q["fetch_mi"] - (0.5 if not p.get("verified", True) else 0)
            if not p.get("verified", True):
                notes.append("Coordinates not verified yet: check the ramp on the satellite map before you drive.")
        else:
            q["tag"] = wind_tag(hs, align)
            q["score"], notes = _bank_score(p["kind"], q["tag"], hs, align, wind_mph, pool_offset, outflow_cfs, season, notes)
        q["notes"] = notes
        out.append(q)
    return sorted(out, key=lambda z: -z["score"])


_BASE = {"dam": 3.0, "spillway": 2.6, "jetty": 2.8, "pier": 2.5, "fishing": 2.2, "park": 1.6}


def _bank_score(kind, tag, hs, align, mph, pool, outflow, season, notes):
    s = _BASE.get(kind, 1.5)
    if tag == TAGS["push"]:
        s += 2.0 if season in ("prespawn", "summer", "fall") else 1.0
        notes.append("Wind is pushing bait onto this bank: fish the windward rock and the first drop.")
    elif tag == TAGS["cross"]:
        s += 1.2
        notes.append("Crosswind: easy casting along the bank, with some bait push.")
    elif tag == TAGS["calm"]:
        s += 1.5 if season in ("cold", "spawn") else 0.8
        notes.append("Calm water: light line and finesse baits work here.")
    else:
        s -= 2.0
        notes.append("Heavy surge: waves are breaking on this bank. Muddy, hard to cast, slick footing.")
    if tag in (TAGS["push"], TAGS["surge"]) and align > 0.75 and mph >= 15:
        s -= 0.5
        notes.append("Wind straight in your face: cast heavier baits, or angle your casts.")
    if kind in ("dam", "spillway") and outflow is not None:
        if outflow >= HEAVY_CFS:
            s += 0.8
            notes.append(f"Heavy release ({outflow:,.0f} cfs): bait washes through the tailrace, but stay well back "
                         "from the water and off wet riprap.")
        elif outflow >= SLACK_CFS:
            s += 1.5
            notes.append(f"Dam releasing {outflow:,.0f} cfs: current below the dam pulls bait to waiting fish.")
        else:
            notes.append("Little or no release: the tailrace is slack.")
    if pool is not None and pool >= 2:
        if kind in ("park", "fishing"):
            s -= 0.5
            notes.append(f"Lake {pool:+.1f} ft: low bank and trails here may be underwater.")
        elif kind in ("dam", "jetty"):
            s += 0.5
            notes.append(f"Lake {pool:+.1f} ft: rising water floods new rock and grass; fish push up shallow.")
    elif pool is not None and pool <= -2:
        if kind in ("dam", "jetty"):
            s += 0.5
            notes.append(f"Lake {pool:+.1f} ft: rock shelves are exposed and walkable; fish the new waterline drop.")
        elif kind == "pier":
            s -= 0.4
            notes.append(f"Lake {pool:+.1f} ft: the pier may sit over skinny water; fish its deep end.")
    return s, notes


def basin_status(res: dict, wind_mph: float, rating: str | None = None) -> tuple[str, str]:
    """('glassy'|'choppy'|'blown', label) for the open basin: the longest fetch at today's wind, with the kayak
    wind rating (gusts) able to raise it, never lower it."""
    fmax = float(res["fetch_m"].max()) if res.get("n") else 0.0
    lvl = SE.wave_class(float(SE.wave_height_m(wind_mph or 0, fmax)))
    lvl = max(lvl, {"Safe": 0, "Chop": 1, "Small-Craft Grind": 2}.get(rating or "", 0))
    return (("glassy", "GLASSY · GOOD TO LAUNCH"), ("choppy", "CHOPPY · LEEWARD COVES ONLY"),
            ("blown", "BLOWN OUT · MAIN BASIN HAZARD"))[lvl]


def bank_status(best: dict | None) -> tuple[str, str]:
    if not best:
        return "none", "NO PUBLIC BANK ACCESS MAPPED"
    return {TAGS["push"]: ("push", "BAIT PUSH · WINDWARD BANKS ARE ON"),
            TAGS["cross"]: ("push", "CROSSWIND · BANK CASTING IS EASY"),
            TAGS["calm"]: ("calm", "CALM · FINESSE THE LEEWARD BANKS"),
            TAGS["surge"]: ("surge", "SURGE · FISH SHELTERED BANKS")}[best["tag"]]


def today_season(water_temp_f: float | None, today: date | None = None) -> str:
    import starting_point as SP
    return SP.season(water_temp_f, today)
