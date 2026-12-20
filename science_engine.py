"""Plain-English lake science and stewardship for FLORES FISHING // Kansas Lake Intel & Wind Scout.

Two jobs:
  1. fetch_open_science: find real, open-access papers that fit today's conditions (OpenAlex, no key needed).
  2. explain_lake_ecology: turn today's USGS + weather numbers into what's happening, why the fish act that way,
     and three things an angler can do today to protect the fishery.

Condition keys read from `cond` (same names engine.py and app.py use):
  water_temp_f, pool_offset_ft, water_trend, secchi_in, wind_mph, pressure_trend, fish_date
"""
from __future__ import annotations

import json
import os
import re
import time
from datetime import date
from pathlib import Path
from typing import Any

from resilience import fetch, mark

OPENALEX_URL = "https://api.openalex.org/works"
MAILTO = "theattempt@floresfishing.com"
TIMEOUT = 5   # seconds; the app never waits longer than this for research
HOT_F = 76.0  # above this, warm water holds little oxygen and handling stress climbs
COLD_F = 50.0
CACHE_FILE = Path(__file__).with_name(".science_cache.json")
CACHE_TTL_S = 24 * 3600

_MEM_CACHE: dict[str, tuple[float, list[dict]]] = {}


# ---------------------------------------------------------------- helpers
def _num(cond: dict, key: str) -> float | None:
    v = cond.get(key)
    try:
        return None if v is None or v == "" else float(v)
    except (TypeError, ValueError):
        return None


def _month(cond: dict) -> int:
    try:
        return date.fromisoformat(str(cond.get("fish_date"))[:10]).month
    except (TypeError, ValueError):
        return date.today().month


def _openalex_key() -> str | None:
    key = os.environ.get("OPENALEX_API_KEY")
    if key:
        return key
    try:
        import streamlit as st
        return st.secrets.get("openalex_key")
    except Exception:
        return None


def rebuild_abstract(inverted: dict[str, list[int]] | None) -> str:
    """OpenAlex stores abstracts as {word: [positions]}. Put the words back in order."""
    if not inverted:
        return ""
    slots: dict[int, str] = {}
    for word, positions in inverted.items():
        for p in positions:
            slots[p] = word
    return " ".join(slots[i] for i in sorted(slots))


_FINDING = re.compile(r"\b(we found|results? (show|suggest|indicate)|suggest(s|ed)?|indicat(e|es|ed)|show(s|ed)?|"
                      r"conclude|demonstrat|increase|decrease|higher|lower|greater|reduced)\b", re.I)


def plain_takeaway(abstract: str, max_chars: int = 420) -> str:
    """Two sentences from the abstract: the question, then the clearest finding. Quoted, not invented."""
    text = re.sub(r"\s+", " ", abstract).strip()
    if not text:
        return "No abstract published. Open the paper for the findings."
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", text) if len(s.strip()) > 30]
    if not sents:
        return text[:max_chars]
    first = sents[0]
    finding = next((s for s in sents[1:] if _FINDING.search(s)), sents[-1] if len(sents) > 1 else "")
    out = first if not finding or finding == first else f"{first} {finding}"
    return out if len(out) <= max_chars else out[: max_chars - 1].rsplit(" ", 1)[0] + "…"


def science_query(cond: dict, lake_key: str = "") -> tuple[str, str]:
    """Pick the research question today's conditions raise. Returns (search text, plain label)."""
    wt = _num(cond, "water_temp_f")
    off = _num(cond, "pool_offset_ft")
    trend = (cond.get("water_trend") or "").lower()
    if wt is not None and wt > HOT_F:
        return ('"largemouth bass" barotrauma OR thermal', "Hot water, deep fish and catch-and-release survival")
    if wt is not None and wt < COLD_F:
        return ('"largemouth bass" barotrauma OR thermal', "Cold water, deep fish and how bass handle it")
    if (off is not None and abs(off) >= 1.0) or trend in ("rising", "falling"):
        return ('"largemouth bass" reservoir water level', "How water-level swings change a reservoir's bass")
    if wt is not None and 58 <= wt <= 72 and _month(cond) in (3, 4, 5, 6):
        return ('"largemouth bass" nest guarding angling', "Spawning bass and what catching them does")
    return ('"gizzard shad" reservoir foraging', "Gizzard shad, the fuel of Kansas reservoirs")


# ---------------------------------------------------------------- 1. open science
def _disk_cache() -> dict[str, Any]:
    try:
        return json.loads(CACHE_FILE.read_text())
    except Exception:
        return {}


def _save_disk(query: str, papers: list[dict]) -> None:
    try:
        data = _disk_cache()
        data[query] = {"t": time.time(), "papers": papers}
        CACHE_FILE.write_text(json.dumps(data))
    except Exception:
        pass


def fetch_open_science(cond: dict, lake_key: str) -> list[dict]:
    """Up to 3 open-access papers that fit today's conditions, most cited first.

    Each dict: title, year, journal, url, takeaway, cited_by, topic, cached (bool).
    On a timeout or error it returns the last good result for that question (memory, then disk), else [].
    """
    query, label = science_query(cond, lake_key)
    now = time.time()
    hit = _MEM_CACHE.get(query)
    if hit and now - hit[0] < CACHE_TTL_S:
        return hit[1]

    params: dict[str, Any] = {
        "search": query,
        "filter": "is_oa:true,has_abstract:true",
        "per_page": 3,
        "sort": "cited_by_count:desc",
        "mailto": MAILTO,
        "select": "title,publication_year,primary_location,open_access,doi,abstract_inverted_index,cited_by_count",
    }
    key = _openalex_key()
    if key:
        params["api_key"] = key
    try:
        js = fetch("openalex", OPENALEX_URL, params=params, timeout=TIMEOUT, stale_ok=False,
                   headers={"User-Agent": f"FloresFishing-LakeScout/1.0 (mailto:{MAILTO})"}) or {}
        papers = [_paper(w, label) for w in js.get("results", [])]
        papers = [p for p in papers if p["title"]]
        if papers:
            _MEM_CACHE[query] = (now, papers)
            _save_disk(query, papers)
        return papers
    except Exception:
        if hit:
            mark("openalex", "stale", hit[0])
            return [dict(p, cached=True) for p in hit[1]]
        saved = _disk_cache().get(query)
        if saved:
            mark("openalex", "stale")
            return [dict(p, cached=True) for p in saved.get("papers", [])]
        return []


def _paper(w: dict, label: str) -> dict:
    loc = w.get("primary_location") or {}
    src = loc.get("source") or {}
    oa = w.get("open_access") or {}
    url = oa.get("oa_url") or loc.get("landing_page_url") or w.get("doi") or ""
    return {
        "title": (w.get("title") or "").strip(),
        "year": w.get("publication_year"),
        "journal": src.get("display_name") or "",
        "url": url if str(url).startswith("http") else "",
        "takeaway": plain_takeaway(rebuild_abstract(w.get("abstract_inverted_index"))),
        "cited_by": w.get("cited_by_count") or 0,
        "topic": label,
        "cached": False,
    }


# ---------------------------------------------------------------- 2. plain-English ecology
def explain_lake_ecology(cond: dict, lake_key: str, intel: dict | None = None) -> dict:
    """What's happening, why the fish act like this, and 3 things to do today. Plain words, no jargon.

    Returns: {"whats_happening": [str], "why_fish_behave": [str], "stewardship_actions": [str], "headline": str}
    """
    wt = _num(cond, "water_temp_f")
    off = _num(cond, "pool_offset_ft")
    if off is not None and abs(off) > 30:   # wrong gage, not a real pool offset
        off = None
    secchi = _num(cond, "secchi_in")
    wind = _num(cond, "wind_mph") or 0.0
    trend = (cond.get("water_trend") or "").lower()
    ptrend = (cond.get("pressure_trend") or "").lower()
    month = _month(cond)
    lake = lake_key or "the lake"

    happening: list[str] = []
    behave: list[str] = []
    acts: list[tuple[int, str]] = []  # (priority, text); lower number = more urgent

    # --- water level
    if off is not None and off >= 0.5:
        happening.append(f"{lake} is {off:+.1f} ft above its normal level, so water is sitting in grass, willows and brush "
                         "that are usually dry. Flooded ground releases nutrients and washes bugs, worms and small fish "
                         "into the shallows.")
        behave.append("Bass move up into that newly flooded cover because the food just moved there too. "
                      "Fresh shoreline cover can hold fish shallower than you'd expect for the time of year.")
        acts.append((3, "Launch from the ramp, not a soft flooded bank. Saturated shorelines erode fast, and the plants "
                        "holding that bank together are what keep the lake productive."))
    elif off is not None and off <= -1.0:
        happening.append(f"{lake} is {abs(off):.1f} ft below its normal level. Shallow cover is out of the water, and the "
                         "shoreline fish relied on is now dry ground.")
        behave.append("With the shallows gone, bait and bass pull back to the first deeper edge: points, channel bends "
                      "and the drop off the flats.")
    if trend == "rising" and (off is None or off < 0.5):
        happening.append("The water is coming up. New shoreline is getting wet each day.")
        behave.append("Rising water often pulls fish shallow, following food into the new edge.")
    elif trend == "falling" and (off is None or off > -1.0):
        happening.append("The water is dropping. Shallow cover is draining a little more each day.")
        behave.append("Falling water tends to push fish out toward deeper water before they get stranded.")

    # --- temperature
    if wt is not None:
        if wt < 50:
            happening.append(f"The water is cold ({wt:.0f}°F). A bass's body runs at the water's temperature, so "
                             "everything inside it, including digestion, has slowed way down.")
            behave.append("A cold bass needs food far less often and won't chase far for it. Fish tend to sit tight "
                          "near deeper water and steep rock that changes temperature slowly.")
        elif wt < 60:
            happening.append(f"The water is cool ({wt:.0f}°F) and in transition. Every few degrees changes how active "
                             "fish are.")
            behave.append("As water warms toward 60°F, bass eat more and start moving shallower. As it cools, they "
                          "feed hard and follow the bait.")
        elif wt <= HOT_F:
            happening.append(f"The water is in the comfortable range for bass ({wt:.0f}°F). Their bodies run fast "
                             "and they digest food quickly.")
            behave.append("Warm, comfortable water means bass need to eat often, so they spread out to wherever the "
                          "food is.")
        else:
            happening.append(f"The water is hot ({wt:.0f}°F). Warm water holds less oxygen. On calm, hot stretches "
                             "many Kansas reservoirs form a warm top layer over a cooler bottom layer, and that bottom "
                             "layer can run low on oxygen.")
            behave.append("Bass need both cooler water and enough oxygen, so they hold where both exist: shade, wind-"
                          "mixed banks and the depth just above where oxygen runs out.")
            acts.append((1, f"Keep air time under 15 seconds. Above {HOT_F:.0f}°F the water holds little oxygen and a "
                            "fought bass is already out of breath, so unhook it in the water when you can, take the "
                            "photo fast and get it back in."))
        if 58 <= wt <= 72 and month in (3, 4, 5, 6):
            happening.append("Spawning season: bass are building and guarding nests in the shallows.")
            acts.append((2, "If you catch a bass off a nest, release it right where you caught it, fast. Every minute "
                            "it's gone, sunfish can raid the eggs."))
        if month in (9, 10, 11) and wt < 70:
            happening.append("Fall cooling: the warm top layer is cooling down and mixing with the water below, and "
                             "bait moves into the creek arms.")
        if wt < COLD_F or wt > HOT_F:
            acts.append((2, "Bring a descending device. This is when bass sit deep, and fish pulled up from deeper "
                            "than about 18–20 ft can come up with a swollen swim bladder and can't swim back down. "
                            "Clip a floating fish to a descender and send it back to depth, or vent it properly "
                            "(follow KDWP's how-to), then release it right away."))

    # --- clarity
    if secchi is not None:
        if secchi < 12:
            happening.append(f"The water is muddy (you can see about {secchi:.0f} in down).")
            behave.append("In muddy water bass find food more by feel than by sight. A row of sensors along their sides "
                          "(the lateral line) picks up vibration, so they key on things that move water.")
        elif secchi > 36:
            happening.append(f"The water is clear (you can see about {secchi:.0f} in down).")
            behave.append("In clear water bass hunt by sight from farther away, and they can see you too.")

    # --- wind
    if wind >= 10:
        happening.append(f"Wind at {wind:.0f} mph is pushing the top layer of water toward the banks it blows into, "
                         "carrying tiny plankton and the baitfish that eat it. Waves stir up the bottom into a mud line.")
        behave.append("Bass often follow the bait to wind-blown banks and hunt the edge of the mud line, where the "
                      "stirred-up water hides them.")
    elif wind < 5:
        happening.append("The lake is calm. Light reaches deeper and sound and shadows carry.")

    # --- pressure
    if ptrend == "falling":
        behave.append("Pressure is dropping ahead of weather. Many anglers see a feeding burst before a front. The "
                      "science on why is honestly mixed: a whole weather front changes pressure about as much as a "
                      "fish swimming a few inches up or down.")
    elif ptrend == "rising":
        behave.append("Pressure is rising behind a front. Bright, clear skies after a front often push fish tight to "
                      "cover; the light change likely matters more than the pressure itself.")

    # --- always-on stewardship
    acts.append((4, "Clean, drain, dry. Pull plants and mud off the hull, rudder and paddle; drain the livewell, bilge "
                    "and any bait bucket and pull the drain plug before you leave the ramp (Kansas law); let the boat "
                    "dry before the next lake. Zebra mussels and invasive carp travel lake to lake this way."))
    acts.append((5, "Leave the shoreline standing. Willows, buttonbush and native grass hold the bank together, feed "
                    "the bugs and baitfish bass eat, and set how many fish a lake can carry. Launch at ramps and "
                    "don't cut or trample cover."))
    acts.append((5, "Pack out line and soft plastics. Old plastics don't break down, and fish and birds eat them."))
    acts.append((6, "Don't move live fish or wild-caught bait between lakes. It's how invasive species spread."))

    acts.sort(key=lambda x: x[0])
    stewardship = [t for _, t in acts[:3]]
    if not happening:
        happening.append("Load today's water and weather above to see what's going on in the lake.")
    if not behave:
        behave.append("Add the water temperature and clarity to see why fish are positioned the way they are.")

    headline = happening[0].split(". ")[0].rstrip(".") + "."
    return {"headline": headline, "whats_happening": happening, "why_fish_behave": behave,
            "stewardship_actions": stewardship}
