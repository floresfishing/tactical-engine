"""Where to Go: Kansas biologist sampling data, ranked.

The Kansas Department of Wildlife & Parks (KDWP) samples its lakes every year and publishes the results in the
Kansas Fishing Forecast (ksoutdoors.gov, Fishing > Fishing Forecast). For bass the forecast lists:
  - Density Rating:   how many bass of catchable size biologists sampled. More = more bites.
  - Preferred Rating: how many of those were "preferred" size (quality keepers).
  - Lunker Rating:    how many were true big fish.
  - Biggest Fish:     the heaviest bass in the sample (lb).
KDWP rates reservoirs and smaller lakes in separate groups; compare a lake against its own group. The exact length
cut-offs behind each rating are in the forecast itself.

The numbers live in data/kdwp_bass_sampling.csv, one row per lake and species, copied from the forecast by hand
with the survey year and the page they came from. A blank cell means "not entered yet", never zero. Nothing in
this file is a waypoint: it's whole-lake public data, so it can't burn anyone's spot.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

CSV = Path(__file__).with_name("data") / "kdwp_bass_sampling.csv"
RATINGS = ["density_rating", "preferred_rating", "lunker_rating", "biggest_fish_lbs"]
MODES = ["Numbers (Density)", "Big Fish (Lunker/Preferred)"]
LABELS = {"lake": "Lake", "kind": "Type", "species": "Species", "survey_year": "Survey",
          "density_rating": "Density", "preferred_rating": "Preferred", "lunker_rating": "Lunker",
          "biggest_fish_lbs": "Biggest fish (lb)", "source_url": "Source"}

# How to load each lake on the Scout screen: a 2027 KKA preset name, or a search for the lake lookup.
SCOUT_TARGET = {
    "Bone Creek": {"kka": "Bone Creek / Cedar Creek / Fort Scott (Mar 20)"},
    "Milford": {"kka": "Milford (Apr 24)"},
    "Wilson": {"kka": "Wilson (May 22)"},
    "Melvern": {"kka": "Melvern (Jul 31)"},
    "Big Hill": {"kka": "Big Hill (Aug 28)"},
    "Perry": {"kka": "Perry Championship (Sep 25–26)"},
}


def scout_target(lake: str) -> dict:
    """{'kka': preset} or {'search': text} for the Scout screen's lake picker."""
    if lake in SCOUT_TARGET:
        return SCOUT_TARGET[lake]
    name = lake.replace(" SFL", " State Fishing Lake").replace("#", "No. ")
    return {"search": f"{name} Kansas"}


def load(path: Path | str = CSV) -> pd.DataFrame:
    """The sampling table with numeric ratings (blank = NaN)."""
    try:
        df = pd.read_csv(path, dtype=str).fillna("")
    except FileNotFoundError:
        return pd.DataFrame(columns=list(LABELS))
    for c in LABELS:
        if c not in df.columns:
            df[c] = ""
    for c in RATINGS + ["survey_year"]:
        df[c] = pd.to_numeric(df[c].str.replace(",", ""), errors="coerce")
    return df[list(LABELS)]


def has_data(df: pd.DataFrame) -> bool:
    return bool(len(df)) and bool(df[RATINGS].notna().any(axis=None))


def rank(df: pd.DataFrame, mode: str, kinds: list[str] | None = None, species: str | None = None) -> pd.DataFrame:
    """Sort lakes for numbers or for big fish. Lakes with no numbers yet go to the bottom, never ranked as zero.

    Big Fish sorts by Lunker, then Preferred, then the biggest fish sampled."""
    d = df.copy()
    if kinds:
        d = d[d["kind"].isin(kinds)]
    if species:
        d = d[d["species"] == species]
    keys = ["density_rating", "preferred_rating"] if mode == MODES[0] else ["lunker_rating", "preferred_rating", "biggest_fish_lbs"]
    d["_has"] = d[keys[0]].notna()
    d = d.sort_values(["_has"] + keys, ascending=[False] + [False] * len(keys), na_position="last", kind="stable")
    d = d.drop(columns="_has").reset_index(drop=True)
    d.insert(0, "rank", [i + 1 if pd.notna(v) else None for i, v in enumerate(d[keys[0]])])
    return d


def display(d: pd.DataFrame) -> pd.DataFrame:
    """Reader-facing column names; survey year as a whole number."""
    out = d.rename(columns={**LABELS, "rank": "#"}).copy()
    out["Survey"] = out["Survey"].map(lambda y: "" if pd.isna(y) else str(int(y)))
    out["#"] = out["#"].map(lambda r: "" if r is None or pd.isna(r) else str(int(r)))
    return out
