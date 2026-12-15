"""The 5:00 AM Starting Point: where to launch and which shoreline to start on, from public data only.

Inputs are all public: the 5 AM forecast wind, the lake's mapped shoreline (USGS NHD), public launch ramps, the
USGS/Corps pool offset and the water temperature. No saved waypoints or logged spots are read, ever.

The fishing logic is general, widely published largemouth seasonal behaviour, written as a starting hypothesis:
  - temperature sets the season (cold, pre-spawn, spawn, post-spawn/summer, fall, using the month to tell
    spring from fall) and with it the depth band and the bank types bass tend to use;
  - pool offset moves the band: rising/high water pushes fish to newly flooded cover, low water pulls them to
    the first drop;
  - wind is the tiebreaker, and kayak safety wins: blown-out (crimson) banks are never a first stop.
"""
from __future__ import annotations

import math
from datetime import date

import numpy as np

import shore_engine as SE

TYPE_WORDS = {"cove": "coves and creek arms", "point": "points", "main": "main-lake banks",
              "secondary": "secondary banks and arm mouths"}
CLS_WORDS = {"calm": "Calm", "chop": "Wind-blown", "blown": "Blown-out"}

# How much each season likes each (wave band, bank type). Blown-out banks score low in every season: kayak first.
_PREF = {
    "cold":     {("calm", "main"): 3, ("calm", "secondary"): 3, ("calm", "point"): 2.5, ("chop", "main"): 1.5,
                 ("calm", "cove"): 1.5, ("chop", "point"): 1.2},
    "prespawn": {("calm", "secondary"): 3, ("calm", "point"): 3, ("chop", "point"): 2.5, ("chop", "secondary"): 2.2,
                 ("calm", "cove"): 2},
    "spawn":    {("calm", "cove"): 3.5, ("calm", "secondary"): 2.5, ("calm", "point"): 1.5, ("chop", "cove"): 1.2},
    "summer":   {("chop", "point"): 3.5, ("chop", "main"): 3, ("chop", "secondary"): 2.2, ("calm", "point"): 2,
                 ("calm", "main"): 1.6},
    "fall":     {("calm", "cove"): 3, ("chop", "cove"): 3, ("chop", "secondary"): 2.6, ("chop", "point"): 2.2,
                 ("calm", "secondary"): 2},
}
_DEPTH = {"cold": (12, 25), "prespawn": (4, 12), "spawn": (1, 6), "summer": (6, 15), "fall": (2, 10)}
_WHY = {
    "cold": "Cold water: bass sit deeper and move little. Start on calm banks near deep water where your bait can stay slow.",
    "prespawn": "Pre-spawn: bass stage on points and secondary banks on the way to spawning coves.",
    "spawn": "Spawn temperatures: bass move into calm, protected coves and creek arms to bed.",
    "summer": "Warm water: wind on a point pushes bait and stirs oxygen, so moderate chop is a plus at first light.",
    "fall": "Fall: bass follow shad into creek arms and coves, and wind-blown banks stack the bait.",
}


# Typical Kansas reservoir surface temperature by month (°F), used only when no live reading exists.
TYPICAL_TEMP_F = {1: 39, 2: 41, 3: 49, 4: 58, 5: 68, 6: 78, 7: 84, 8: 84, 9: 77, 10: 65, 11: 53, 12: 43}


def season(water_temp_f: float | None, today: date | None = None) -> str:
    m = (today or date.today()).month
    t = float(TYPICAL_TEMP_F[m] if water_temp_f is None else water_temp_f)
    spring = 1 <= m <= 6
    if t < 48:
        return "cold"
    if spring and t < 58:
        return "prespawn"
    if spring and t < 70:
        return "spawn"
    if not spring and t < 75 and m >= 9:
        return "fall"
    if t < 58:
        return "cold" if m in (11, 12) else "fall"
    return "summer"


def depth_zone(water_temp_f: float | None, pool_offset_ft: float | None, today: date | None = None) -> tuple[int, int, str]:
    """(shallow ft, deep ft, why) for the season, moved by the pool offset."""
    s = season(water_temp_f, today)
    lo, hi = _DEPTH[s]
    note = ""
    off = pool_offset_ft
    if off is not None and off >= 1.0:
        hi = int(round(hi + off))
        note = f" Pool is {off:+.1f} ft: check the newly flooded cover on the bank first."
    elif off is not None and off <= -1.0:
        lo, hi = int(round(lo + abs(off) / 2)), int(round(hi + abs(off) / 2))
        note = f" Pool is {off:+.1f} ft: fish pull to the first drop and channel edges."
    if s == "summer" and water_temp_f is not None and water_temp_f >= 82:
        lo, hi = lo + 2, hi + 3
    return lo, hi, _WHY[s] + note


def maps_url(lat: float, lon: float) -> str:
    return f"https://www.google.com/maps/dir/?api=1&destination={lat:.5f},{lon:.5f}"


def best_ramps(ramps: dict[str, tuple[float, float]], wind_from_deg: float, wind_mph: float,
               outers: list, inners: list, fetch_fn) -> list[dict]:
    """Public ramps ranked from most to least sheltered for this wind (shortest fetch, then name)."""
    out = []
    for name, (la, lo) in ramps.items():
        f_mi = float(fetch_fn(la, lo, wind_from_deg, outers, inners)) if outers else None
        hs_ft = float(SE.wave_height_m(wind_mph, (f_mi or 0) * 1609.34)) * 3.281 if f_mi is not None else None
        out.append({"name": name, "lat": la, "lon": lo, "fetch_mi": f_mi, "wave_ft": hs_ft, "url": maps_url(la, lo)})
    return sorted(out, key=lambda r: (r["fetch_mi"] is None, r["fetch_mi"] or 0, r["name"]))


def _side(facing_deg: float) -> str:
    """A bank that faces south sits on the north shore."""
    side = SE.compass8((facing_deg + 180) % 360)
    return {"N": "north", "S": "south", "E": "east", "W": "west", "NE": "northeast", "NW": "northwest",
            "SE": "southeast", "SW": "southwest"}[side]


def zones(res: dict, water_temp_f: float | None, pool_offset_ft: float | None, safe_only: bool = False,
          today: date | None = None, ref: tuple[float, float] | None = None, n: int = 3) -> list[dict]:
    """Top shoreline zones to start on: groups of the same wave band, bank type and facing, ranked by the season's
    preferences and by how much of that shoreline there is."""
    if not res.get("n"):
        return []
    s = season(water_temp_f, today)
    pref = _PREF[s]
    cls = np.array(SE.CLASS_NAMES, dtype=object)[res["cls"]]
    typ = SE.shore_type(res["open_m"], res["turn_deg"])
    face = np.array([SE.compass8(f) for f in res["facing_deg"]], dtype=object)
    keys = list(zip(cls, typ, face))
    groups: dict[tuple, list[int]] = {}
    for i, k in enumerate(keys):
        groups.setdefault(k, []).append(i)
    fr = res["frame"]
    lo_ft, hi_ft, why = depth_zone(water_temp_f, pool_offset_ft, today)
    cand = []
    for (c, t, f), idx in groups.items():
        if c == "blown" or (safe_only and c != "calm"):
            continue
        length_m = len(idx) * SE.SPACING_M
        if length_m < 160:                          # under ~4 pieces: too small to call a zone
            continue
        w = pref.get((c, t), 0.6)
        score = w * math.log1p(length_m / 400.0)
        # the zone's middle: the middle of its longest unbroken stretch
        ii = np.array(idx)
        cuts = np.flatnonzero(np.diff(ii) != 1) + 1
        best = max(np.split(ii, cuts), key=len)
        mid_xy = res["mid"][best[len(best) // 2]]
        la, lo = (float(v) for v in fr.latlon(mid_xy[None, :])[0])
        facing_deg = float(np.degrees(np.arctan2(res["normal"][best, 0].mean(), res["normal"][best, 1].mean())) % 360)
        cand.append({"cls": c, "type": t, "facing": f, "score": score, "length_mi": length_m / 1609.34,
                     "lat": la, "lon": lo, "side": _side(facing_deg),
                     "hs_ft": float(res["hs_m"][ii].max()) * 3.281})
    cand.sort(key=lambda z: -z["score"])
    picked, seen_types = [], set()
    for z in cand:                                   # prefer three different bank types, then fill
        if z["type"] not in seen_types:
            picked.append(z)
            seen_types.add(z["type"])
        if len(picked) == n:
            break
    for z in cand:
        if len(picked) == n:
            break
        if z not in picked:
            picked.append(z)
    out = []
    for z in picked:
        title = f"{CLS_WORDS[z['cls']]} {TYPE_WORDS[z['type']]} on the {z['side']} shore (banks facing {z['facing']})"
        wave = "under 0.5 ft" if z["cls"] == "calm" else f"up to ~{z['hs_ft']:.1f} ft"
        extra = {}
        if ref:
            d_mi, brg = _dist_brg(ref, (z["lat"], z["lon"]))
            extra = {"from_ramp_mi": d_mi, "from_ramp_dir": SE.compass8(brg)}
        out.append({**z, **extra, "title": title, "waves": wave, "depth": (lo_ft, hi_ft), "why": why,
                    "url": maps_url(z["lat"], z["lon"])})
    return out


def _dist_brg(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    d = 2 * math.asin(math.sqrt(math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)) * 3958.8
    brg = math.degrees(math.atan2(math.sin(lo2 - lo1) * math.cos(la2),
                                  math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(lo2 - lo1)))
    return d, (brg + 360) % 360


def wind_at(wx, day, hour: int = 5) -> dict | None:
    """The forecast wind at `hour` on `day` (a DataFrame from apis.get_weather), or None."""
    if wx is None or getattr(wx, "empty", True) or day is None:
        return None
    rows = wx[(wx["time"].dt.date == day) & (wx["time"].dt.hour == hour)]
    if rows.empty:
        return None
    r = rows.iloc[0]
    return {"mph": float(r["wind_mph"]), "gust": float(r["gust_mph"]), "from_deg": float(r["wind_from_deg"])}
