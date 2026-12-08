"""The brain: turns raw feeds into condition tags, and scores locked calls.
It never prescribes. It shows which of YOUR rules match today, and keeps
score on every rule and every call."""
from __future__ import annotations

from datetime import timedelta

import pandas as pd

COMPASS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
STRUCTURES = ["Channel ledge", "Channel swing", "Flooded timber", "Riprap", "Roadbed", "Rock-to-mud transition",
              "Secondary point", "Main-lake point", "Flat", "Creek arm", "Dam", "Bridge", "Brush pile", "Other"]
SUBSTRATES = ["Rock", "Chunk rock", "Gravel", "Sand", "Mud", "Clay", "Wood", "Vegetation", "Unknown"]
ALL_TAGS = ["water:rising", "water:falling", "water:stable", "water:above-pool", "water:below-pool",
            "pressure:falling", "pressure:rising", "pressure:steady",
            "wind:safe", "wind:chop", "wind:grind",
            "clarity:clear", "clarity:stained", "clarity:muddy",
            "temp:<50", "temp:50-60", "temp:60-70", "temp:70-80", "temp:80+",
            "sky:sunny", "sky:cloudy"]


def compass(deg: float) -> str:
    return COMPASS[int((deg % 360) / 22.5 + 0.5) % 16]


def change_over(df: pd.DataFrame, hours: int = 48) -> float | None:
    if df is None or df.empty:
        return None
    now = df["time"].max()
    past = df[df["time"] <= now - timedelta(hours=hours)]
    if past.empty:
        past = df.head(1)
    return float(df.loc[df["time"].idxmax(), "value"] - past.iloc[-1]["value"])


def water_trend(delta_ft: float | None, band: float = 0.2) -> str | None:
    if delta_ft is None:
        return None
    return "rising" if delta_ft > band else "falling" if delta_ft < -band else "stable"


def pressure_trend(wx: pd.DataFrame, now: pd.Timestamp, hours: int = 48, band: float = 3.0):
    past = wx[wx["time"] <= now]
    if past.empty:
        return None, None
    cur = past.iloc[-1]["pressure_hpa"]
    back = past[past["time"] <= now - timedelta(hours=hours)]
    ref = (back.iloc[-1] if not back.empty else past.iloc[0])["pressure_hpa"]
    d = float(cur - ref)
    return d, "falling" if d < -band else "rising" if d > band else "steady"


def wind_window(wx: pd.DataFrame, day, start_h: int = 6, end_h: int = 14) -> pd.DataFrame:
    w = wx[(wx["time"].dt.date == day) & (wx["time"].dt.hour >= start_h) & (wx["time"].dt.hour <= end_h)]
    return w


def wind_rating(sustained: float, gust: float, safe=(10, 15), grind=(15, 22)) -> str:
    if sustained >= grind[0] or gust >= grind[1]:
        return "Small-Craft Grind"
    if sustained < safe[0] and gust < safe[1]:
        return "Safe"
    return "Chop"


def clarity_tag(secchi_in: float | None) -> str | None:
    if secchi_in is None:
        return None
    return "muddy" if secchi_in < 12 else "stained" if secchi_in <= 36 else "clear"


def temp_tag(t: float | None) -> str | None:
    if t is None:
        return None
    return "<50" if t < 50 else "50-60" if t < 60 else "60-70" if t < 70 else "70-80" if t < 80 else "80+"


def build_tags(c: dict) -> list[str]:
    tags = []
    if c.get("water_trend"):
        tags.append(f"water:{c['water_trend']}")
    if c.get("pool_offset_ft") is not None:
        tags.append("water:above-pool" if c["pool_offset_ft"] > 0.25 else "water:below-pool" if c["pool_offset_ft"] < -0.25 else "")
    if c.get("pressure_trend"):
        tags.append(f"pressure:{c['pressure_trend']}")
    if c.get("wind_rating"):
        tags.append("wind:" + {"Safe": "safe", "Chop": "chop", "Small-Craft Grind": "grind"}[c["wind_rating"]])
    if c.get("clarity"):
        tags.append(f"clarity:{c['clarity']}")
    if c.get("temp_band"):
        tags.append(f"temp:{c['temp_band']}")
    if c.get("cloud_pct") is not None:
        tags.append("sky:cloudy" if c["cloud_pct"] >= 60 else "sky:sunny")
    return [t for t in tags if t]


def matching_rules(rules: pd.DataFrame, tags: list[str]) -> pd.DataFrame:
    if rules.empty:
        return rules
    s = set(tags)
    ok = rules["tags"].fillna("").apply(lambda x: bool(x) and set(t for t in x.split(",") if t) <= s)
    return rules[ok]


def score_call(g_location: bool, g_depth: bool, g_bait: bool, fish_caught: int, expect_fish: int, confidence_pct: float):
    held = (int(g_location) + int(g_depth) + int(g_bait)) >= 2
    good = fish_caught >= expect_fish
    quadrant = {(True, True): "Executed", (True, False): "Robbed", (False, True): "Lucked", (False, False): "Missed"}[(held, good)]
    p = confidence_pct / 100.0
    brier = round((p - (1.0 if held else 0.0)) ** 2, 4)
    return held, quadrant, brier


def rule_records(rules: pd.DataFrame, calls: pd.DataFrame) -> pd.DataFrame:
    """Hit rate of each rule across graded calls that cited it."""
    if rules.empty:
        return rules
    graded = calls[calls["held"].notna()] if not calls.empty else calls
    rec = []
    for _, r in rules.iterrows():
        used = graded[graded["rule_ids"].fillna("").apply(lambda x: str(r["id"]) in x.split(","))] if not graded.empty else graded
        n = len(used)
        hits = int(used["held"].astype(bool).sum()) if n else 0
        rec.append({"cited": n, "held": hits, "hit_rate": f"{hits / n:.0%}" if n else "–"})
    return pd.concat([rules.reset_index(drop=True), pd.DataFrame(rec)], axis=1)
