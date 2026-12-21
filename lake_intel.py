# lake_intel.py
from __future__ import annotations

import json
import math
from pathlib import Path

from engine import compass
from map_engine import fetch_lake_polygons, score_shoreline_segments

# DRAFT notes, not verified. Species percentages and biology lines were AI-drafted and are NOT from KDWP.
# Replace them with KDWP survey data before showing them publicly. Ramp coordinates need checking on the map.
KANSAS_INTEL: dict[str, dict] = {
    "Milford": {
        "species": "Largemouth (55%) · Smallmouth (35%) · Spotted (10%)",
        "forage": "Gizzard Shad (primary) · Crawfish · Bluegill",
        "biology": "High gizzard shad density drives open-water suspending bass; rocky main-lake points & riprap hold quality smallmouth with strong relative weight (Wr).",
        "ramps": {
            "Farnum Creek Ramp": (39.1068, -96.9125),
            "Rolling Hills Ramp": (39.0785, -96.8982),
            "Curtis Creek Ramp": (39.1384, -96.9395),
            "School Creek Ramp": (39.1842, -96.9688),
        },
    },
    "El Dorado": {
        "species": "Largemouth (75%) · Smallmouth (20%) · Spotted (5%)",
        "forage": "Gizzard Shad · Sunfish/Bluegill · Crawfish",
        "biology": "Heavy flooded timber & brush in river arms; high-water years push largemouth shallow into willows while main-lake rock points hold staging smallmouth.",
        "ramps": {
            "Shady Creek Marina / Ramp": (37.8445, -96.8092),
            "Bluestem Point Ramp": (37.8682, -96.7895),
            "Boulder Bluff Ramp": (37.8340, -96.8260),
            "Walnut River Ramp": (37.8920, -96.7745),
        },
    },
    "Perry": {
        "species": "Largemouth (85%) · Spotted (10%) · Smallmouth (5%)",
        "forage": "Gizzard Shad · Bluegill · Crappie Fry",
        "biology": "Classic lowland Kansas flood-control reservoir; creek-channel swings, laydowns, and riprap causeways dominate when pool fluctuates.",
        "ramps": {
            "Perry State Park Ramp": (39.1245, -95.4310),
            "Slough Creek Ramp": (39.1680, -95.4245),
            "Rock Creek Marina Ramp": (39.1462, -95.4620),
            "Old Town / Dam Ramp": (39.1155, -95.4095),
        },
    },
    "Melvern": {
        "species": "Largemouth (60%) · Smallmouth (30%) · Spotted (10%)",
        "forage": "Gizzard Shad · Crawfish · Logperch",
        "biology": "Clearer rock-and-gravel highland basin; steep bluff ledges, roadbeds, and chunk-rock points.",
        "ramps": {
            "Coeur d'Alene Ramp": (38.5042, -95.7145),
            "Turkey Point Ramp": (38.5195, -95.7480),
            "Outlet / Dam Ramp": (38.5110, -95.6915),
        },
    },
    "Clinton": {
        "species": "Largemouth (80%) · Smallmouth (15%) · Spotted (5%)",
        "forage": "Gizzard Shad · Bluegill · Crawfish",
        "biology": "Stained-to-clear rock & timber reservoir; wind-blown rock points and flooded creek timber concentrate active feeding schools.",
        "ramps": {
            "Bloomington West Ramp": (38.9285, -95.3620),
            "Clinton State Park Ramp": (38.9482, -95.3345),
            "Rockhaven Ramp": (38.9065, -95.3490),
        },
    },
    "Hillsdale": {
        "species": "Largemouth (88%) · Spotted (8%) · Smallmouth (4%)",
        "forage": "Gizzard Shad · Bluegill",
        "biology": "Heavy standing timber and dense brush piles; bass relate tightly to cover.",
        "ramps": {
            "Jayhawk Marina Ramp": (38.6625, -94.9045),
            "Scott Creek Ramp": (38.6880, -94.9280),
        },
    },
    "Cheney": {
        "species": "Largemouth (70%) · Smallmouth (20%) · White/Wiper Mix",
        "forage": "Gizzard Shad · Crawfish",
        "biology": "Wide open wind-swept basin; riprap dam, marina jetties, and protected west-side coves are critical in high Kansas winds.",
        "ramps": {
            "Ninnescah Sailing / West Ramp": (37.7340, -97.8120),
            "Heimerman Point Ramp": (37.7560, -97.8195),
        },
    },
    "Tuttle Creek": {
        "species": "Largemouth (65%) · Smallmouth (25%) · Spotted (10%)",
        "forage": "Gizzard Shad · Emerald Shiner · Crawfish",
        "biology": "Steep limestone bluffs, deep creek arms, and heavy current influence; smallmouth stack on main-lake shale/chunk rock.",
        "ramps": {
            "River Pond / State Park Ramp": (39.2565, -96.5940),
            "Stockdale Ramp": (39.3540, -96.6520),
        },
    },
    "Wilson": {
        "species": "Largemouth (50%) · Smallmouth (40%) · Spotted (10%)",
        "forage": "Gizzard Shad · Crawfish · Alewife/Shiner",
        "biology": "Clearest major reservoir in Kansas; deep rock ledges, submerged cedars, and bluff walls.",
        "ramps": {
            "Hell Creek Ramp": (38.9225, -98.4890),
            "Minooka Park Ramp": (38.9510, -98.5140),
        },
    },
    # 2027 KKA Event #1. Ramp coordinates supplied by the owner (Dec 2026); check them on the satellite map.
    "Bone Creek": {
        "species": "Largemouth · Spotted",
        "forage": "Gizzard Shad · Bluegill · Crawfish",
        "biology": "Deep, clear city water-supply lake (44–50 ft max across Bone Creek and Cedar Creek). Standing timber, "
                   "old creek channels and stump flats hold bass; a 2026 largemouth stocking means plenty of small fish "
                   "in the mix, so handle and release the young ones fast.",
        "ramps": {
            "Bone Creek Main Ramp": (37.6226, -94.7442),
        },
    },
    # 2027 KKA Event #6 (USACE Tulsa District). Ramp coordinates supplied by the owner (Dec 2026).
    "Big Hill": {
        "species": "Largemouth · Smallmouth",
        "forage": "Gizzard Shad · Crawfish · Bluegill",
        "biology": "Clear-to-stained highland creek basin. Standing timber in the creek arms, chunk-rock points on the "
                   "main lake, and old creek channels that bass follow between deep and shallow water.",
        "ramps": {
            "Mound Valley Recreation Area Ramp": (37.2694, -95.4583),
        },
    },
}


def get_lake_intel(lake_key: str) -> dict:
    clean = lake_key.split(" (")[0].strip()
    for k, val in KANSAS_INTEL.items():
        if k.lower() in clean.lower():
            return val
    return {
        "species": "Largemouth (85%) · Spotted / Smallmouth (15%)",
        "forage": "Gizzard Shad · Bluegill / Sunfish · Crawfish",
        "biology": "Kansas public impoundment; prioritize rock-to-mud transitions, creek channel bends, and wind-sheltered timber pockets.",
        "ramps": {},
    }


def get_ramps_for_lake(lake_key: str) -> dict[str, tuple[float, float]]:
    """Mapped ramps only (data/ramps.json). The hand-typed ones were up to 7 miles off, some in open water, so they're not used."""
    try:
        real = json.loads((Path(__file__).with_name("data") / "ramps.json").read_text())["ramps"]
    except (OSError, ValueError, KeyError):
        return {}
    clean = lake_key.split(" (")[0].strip().lower()
    return next(({n: tuple(p) for n, p in v.items()} for k, v in real.items() if k.lower() in clean), {})


def _dist_and_bearing(lat1: float, lon1: float, lat2: float, lon2: float) -> tuple[float, float]:
    dlat_mi = (lat2 - lat1) * 69.0
    dlon_mi = (lon2 - lon1) * 69.0 * math.cos(math.radians((lat1 + lat2) * 0.5))
    dist = math.hypot(dlat_mi, dlon_mi)
    brg = (math.degrees(math.atan2(dlon_mi, dlat_mi)) + 360.0) % 360.0
    return dist, brg


def _sector_summaries(
    center: tuple[float, float],
    lake_key: str,
    wind_from_deg: float | None,
    wind_mph: float | None,
    ramp: tuple[float, float] | None = None,
) -> list[dict]:
    """Shoreline wave exposure grouped into compass sectors of the lake: exposure (0 calm .. 1 blown out),
    longest fetch, and distance/heading from the launch (or the lake center)."""
    if wind_from_deg is None or not wind_mph:
        return []

    outers, inners = fetch_lake_polygons(center[0], center[1], lake_key)
    if not outers:
        return []

    skey = (round(center[0], 4), round(center[1], 4), lake_key.lower(), round(wind_from_deg, 0), round(wind_mph, 0))
    scored = score_shoreline_segments(outers, inners, wind_from_deg, wind_mph, cache_key=skey)
    if not scored:
        return []

    ref = ramp or center
    octants: dict[str, list[tuple[float, float, float, float]]] = {}

    for p1, p2, fetch_mi, norm, _ in scored:
        mlat = (p1[0] + p2[0]) * 0.5
        mlon = (p1[1] + p2[1]) * 0.5
        _, basin_brg = _dist_and_bearing(center[0], center[1], mlat, mlon)
        sector = compass(basin_brg)
        dist_from_ref, brg_from_ref = _dist_and_bearing(ref[0], ref[1], mlat, mlon)
        octants.setdefault(sector, []).append((norm, fetch_mi, dist_from_ref, brg_from_ref))

    summaries = []
    for sec, rows in octants.items():
        avg_norm = sum(r[0] for r in rows) / len(rows)
        max_fetch = max(r[1] for r in rows)
        avg_dist = sum(r[2] for r in rows) / len(rows)
        avg_brg = rows[len(rows) // 2][3]
        summaries.append({
            "sector": sec,
            "norm": avg_norm,
            "max_fetch": max_fetch,
            "dist_mi": avg_dist,
            "heading": f"{avg_brg:.0f}° ({compass(avg_brg)})",
        })
    return summaries


def calm_pockets(
    center: tuple[float, float],
    lake_key: str,
    wind_from_deg: float | None,
    wind_mph: float | None,
    ramp: tuple[float, float] | None = None,
    n: int = 3,
) -> list[dict]:
    """The n most sheltered (leeward) shoreline sectors, calmest first; ties go to the closer one."""
    rows = _sector_summaries(center, lake_key, wind_from_deg, wind_mph, ramp)
    return sorted(rows, key=lambda x: (round(x["norm"], 2), x["dist_mi"]))[:n]


def rank_shoreline_plays(
    center: tuple[float, float],
    lake_key: str,
    wind_from_deg: float | None,
    wind_mph: float | None,
    ramp: tuple[float, float] | None = None,
) -> list[dict]:
    """Group shoreline wave exposure into 8 lake sectors and return top tactical kayak plays."""
    summaries = _sector_summaries(center, lake_key, wind_from_deg, wind_mph, ramp)
    if not summaries:
        return []

    plays: list[dict] = []

    # 1. Best Protected Leeward Pocket (lowest exposure, closest to launch)
    calm = sorted(summaries, key=lambda x: (x["norm"] > 0.30, x["norm"] * 0.7 + x["dist_mi"] * 0.12))
    if calm:
        c = calm[0]
        plays.append({
            "role": "🟩 BEST CALM POCKET",
            "target": f"{c['sector']} Shoreline / Coves",
            "stats": f"{c['dist_mi']:.1f} mi @ {c['heading']} · Max fetch {c['max_fetch']:.2f} mi",
            "tactic": "Wind is blowing away from this bank, so the water stays flat: easy boat control and a calm paddle.",
            "color": "#22c55e",
        })

    # 2. Best Wind-Blown Staging Point (moderate-to-strong fetch without extreme blowout)
    staging = sorted(summaries, key=lambda x: abs(x["norm"] - 0.62) + x["dist_mi"] * 0.08)
    if staging:
        s = staging[0]
        plays.append({
            "role": "🟧 BEST WIND-BLOWN BAIT BANK",
            "target": f"{s['sector']} Main Points & Riprap",
            "stats": f"{s['dist_mi']:.1f} mi @ {s['heading']} · Max fetch {s['max_fetch']:.2f} mi",
            "tactic": "Moderate chop: wind-driven current pushes plankton and baitfish toward this bank, and waves stir up a mud line.",
            "color": "#f59e0b",
        })

    # 3. Worst Blown-Out Zone to Avoid
    worst = sorted(summaries, key=lambda x: x["norm"], reverse=True)
    if worst and worst[0]["norm"] >= 0.50:
        w = worst[0]
        plays.append({
            "role": "🟥 BLOWN-OUT IMPACT ZONE (SKIP)",
            "target": f"{w['sector']}-Facing Exposed Banks",
            "stats": f"{w['dist_mi']:.1f} mi @ {w['heading']} · Open fetch {w['max_fetch']:.2f} mi",
            "tactic": "Heavy wave slam and whitecaps—burn battery and lose boat control if you try to fish this stretch.",
            "color": "#ef4444",
        })

    return plays
