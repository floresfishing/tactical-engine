"""Storage. Uses `db_url` from Streamlit secrets (a free Supabase Postgres
URL keeps data forever) and falls back to a local SQLite file."""
from __future__ import annotations

import os
from datetime import datetime, timezone

import pandas as pd
from sqlalchemy import (Boolean, Column, Float, ForeignKey, Integer, MetaData, String, Table, Text, create_engine, delete,
                        func, insert, select, update)

meta = MetaData()

waypoints = Table("waypoints", meta,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("lake", String(80)), Column("name", String(120)), Column("lat", Float), Column("lon", Float),
    Column("structure", String(60)), Column("substrate", String(40)), Column("depth_ft", Float),
    Column("notes", Text), Column("created", String(40)))

rules = Table("rules", meta,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("text", Text), Column("tags", Text), Column("active", Boolean, default=True), Column("created", String(40)))

calls = Table("calls", meta,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("lake", String(80)), Column("fish_date", String(20)), Column("locked_at", String(40)),
    Column("area", Text), Column("structure", String(60)), Column("depth_ft", String(20)), Column("bait", Text),
    Column("expect_fish", Integer), Column("confidence", Float), Column("why", Text),
    Column("conditions", Text), Column("tags", Text), Column("rule_ids", Text),
    Column("graded_at", String(40)), Column("g_location", Boolean), Column("g_depth", Boolean), Column("g_bait", Boolean),
    Column("fish_caught", Integer), Column("held", Boolean), Column("quadrant", String(20)), Column("brier", Float),
    Column("grade_notes", Text))

# ---- Pattern database: four linked tables ----
env_t = Table("Environmental_Conditions", meta,
    Column("Environment_ID", Integer, primary_key=True, autoincrement=True),
    Column("Location_Name", String(120)), Column("Observation_Date", String(20)), Column("Water_Temp_F", Float),
    Column("Secchi_Visibility_Inches", Float), Column("Flow_Rate_CFS", Float), Column("Water_Level_Ft", Float),
    Column("Pool_Offset_Ft", Float), Column("Water_Level_Trend", String(20)), Column("Barometric_Pressure_Trend", String(20)),
    Column("Wind_Speed_Mph", Float), Column("Cloud_Cover", String(40)), Column("Source", Text))

event_t = Table("Tournament_Events", meta,
    Column("Event_ID", Integer, primary_key=True, autoincrement=True),
    Column("Event_Name", String(160)), Column("Circuit_Format", String(120)), Column("Event_Date", String(20)),
    Column("Season", String(30)), Column("Environment_ID", Integer, ForeignKey("Environmental_Conditions.Environment_ID")),
    Column("Source", Text))

bait_t = Table("Bait_Catalog", meta,
    Column("Bait_ID", Integer, primary_key=True, autoincrement=True),
    Column("Category", String(60)), Column("Profile_Length_Inches", Float), Column("Weight_Oz", String(10)),
    Column("Color_Class", String(60)), Column("Action_Type", String(80)))

exec_t = Table("Tactical_Executions", meta,
    Column("Execution_ID", Integer, primary_key=True, autoincrement=True),
    Column("Event_ID", Integer, ForeignKey("Tournament_Events.Event_ID")), Column("Angler_Name", String(120)),
    Column("Primary_Structure", String(60)), Column("Substrate_Type", String(40)), Column("Depth_Strata_Feet", String(20)),
    Column("Presentation_Category", String(60)), Column("Sonar_Targeting_Type", String(60)),
    Column("Fish_Reaction_Notes", Text), Column("Bait_ID", Integer, ForeignKey("Bait_Catalog.Bait_ID")),
    Column("Finish", String(20)), Column("Verified", Boolean, default=False))

# ---- Trip & Sonar Log: one row per trip, with the live read saved at log time ----
trips = Table("trips", meta,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("created", String(40)), Column("lake", String(80)), Column("fish_date", String(20)),
    Column("trip_type", String(30)), Column("drive_folder", String(160)),
    Column("structure", String(60)), Column("depth_strata", String(20)),
    Column("sonar_behavior", String(40)), Column("sonar_notes", Text),
    Column("head_oz", String(10)), Column("plastic_color", String(120)), Column("line", String(80)),
    Column("hypothesis", Text), Column("keepers", Integer), Column("total_lbs", Float), Column("outcome", String(20)),
    Column("notes", Text),
    Column("pool_elev_ft", Float), Column("pool_offset_ft", Float), Column("level_change_48h", Float),
    Column("level_trend", String(20)), Column("water_temp_f", Float), Column("wind_mph", Float),
    Column("gust_mph", Float), Column("wind_dir", String(8)), Column("pressure_inhg", Float),
    Column("pressure_trend", String(20)), Column("gage", String(20)))

PATTERN_TABLES = {"trips": (trips, "id"), "Environmental_Conditions": (env_t, "Environment_ID"), "Tournament_Events": (event_t, "Event_ID"),
                  "Tactical_Executions": (exec_t, "Execution_ID"), "Bait_Catalog": (bait_t, "Bait_ID"),
                  "waypoints": (waypoints, "id"), "rules": (rules, "id")}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


FALLBACK_URL = "sqlite:///attempt.db"   # temporary storage when no db_url is set or the permanent database is down


def get_engine(url: str | None = None):
    url = url or os.environ.get("DB_URL")
    if not url:
        try:
            import streamlit as st
            url = st.secrets.get("db_url")
        except Exception:
            url = None
    url = url or FALLBACK_URL
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    try:
        if url.startswith("sqlite"):
            eng = create_engine(url, pool_pre_ping=True)
        else:   # Supabase/Postgres: never wait more than 5 s to connect
            eng = create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 5})
        meta.create_all(eng)
        seed(eng)
        _mark("live")
        return eng
    except Exception:
        if url.startswith("sqlite"):
            raise
        # The permanent database didn't answer. Fall back to temporary storage so the app keeps working;
        # Owner mode shows its "temp storage" warning because is_persistent() is now False.
        _mark("down")
        eng = create_engine(FALLBACK_URL, pool_pre_ping=True)
        meta.create_all(eng)
        seed(eng)
        return eng


def _mark(state: str) -> None:
    try:
        from resilience import mark
        mark("db", state)
    except Exception:
        pass


BAIT_SEED = [
    ("Ned Rig", 2.75, "1/10", "Natural Green Pumpkin", "Mushroom head, bottom contact"),
    ("Ned Rig", 2.75, "1/8", "Natural Green Pumpkin", "Mushroom head, bottom contact"),
    ("Ned Rig", 2.75, "3/16", "Natural Green Pumpkin", "Mushroom head, bottom contact"),
    ("Ned Rig", 2.75, "1/4", "Natural Green Pumpkin", "Weedless head, cover"),
    ("Ned Rig", 2.75, "1/8", "High-Contrast Black/Blue", "Mushroom head, bottom contact"),
    ("Ned Rig", 2.75, "1/8", "Shad/Translucent", "Mushroom head, midstroll"),
    ("Flipping Jig", 4.0, "3/8", "Natural Green Pumpkin", "Pitch and hop"),
    ("Flipping Jig", 4.0, "3/8", "High-Contrast Black/Blue", "Pitch and hop"),
    ("Squarebill", 2.5, "3/8", "Shad/Translucent", "Deflect off cover"),
    ("Mid-Stroll Minnow", 3.0, "1/8", "Shad/Translucent", "Swim, FFS targeted"),
    ("Tokyo Rig", 4.5, "1/4", "Natural Green Pumpkin", "Drag and hop"),
]


def seed(eng) -> None:
    """First launch only: the bait catalog and the two starter entries."""
    with eng.begin() as c:
        if c.execute(select(func.count()).select_from(bait_t)).scalar():
            return
        for cat, ln, wt, col, act in BAIT_SEED:
            c.execute(insert(bait_t).values(Category=cat, Profile_Length_Inches=ln, Weight_Oz=wt, Color_Class=col, Action_Type=act))
        ned = c.execute(select(bait_t.c.Bait_ID).where(bait_t.c.Category == "Ned Rig", bait_t.c.Weight_Oz == "1/8")).scalar()
        # 001 — WBE The Champions, Old Hickory. Only sourced facts are marked verified.
        e1 = c.execute(insert(env_t).values(Location_Name="Old Hickory (TN)", Observation_Date="2026-10-31",
            Source="Field & Stream final-day story; Visit Music City press release (Oct 31, 2026). Water temp, clarity not reported.")).inserted_primary_key[0]
        ev1 = c.execute(insert(event_t).values(Event_Name="WBE The Champions", Circuit_Format="World Bass Enterprises, 3 days, top-15 Championship Saturday",
            Event_Date="2026-10-31", Season="Late Fall", Environment_ID=e1,
            Source="https://www.fieldandstream.com/stories/fishing/freshwater-fishing/bass-fishing/champions-bass-tournament-final")).inserted_primary_key[0]
        c.execute(insert(exec_t).values(Event_ID=ev1, Angler_Name="Matt Robertson", Primary_Structure="Current Seam",
            Substrate_Type=None, Depth_Strata_Feet="", Presentation_Category="", Sonar_Targeting_Type="",
            Fish_Reaction_Notes="Locked through below Old Hickory Dam all six times for smallmouth; turbine current was the key and shifted daily. Day 1 20-00, Day 3 20-02. Won $1.25M. UNVERIFIED: 32-07 two-day lead, FFS strolling vs 3/8 oz jigs/squarebills split.",
            Bait_ID=None, Finish="1st", Verified=True))
        # 002 — KKA El Dorado, as Ernesto gave it.
        e2 = c.execute(insert(env_t).values(Location_Name="El Dorado", Observation_Date="",
            Pool_Offset_Ft=1.0, Source="Ernesto. Summer heat transition, water 76-90F. Fill in the date and the temp on the day.")).inserted_primary_key[0]
        ev2 = c.execute(insert(event_t).values(Event_Name="KKA El Dorado", Circuit_Format="Kansas Kayak Anglers",
            Event_Date="", Season="Summer", Environment_ID=e2, Source="Ernesto")).inserted_primary_key[0]
        c.execute(insert(exec_t).values(Event_ID=ev2, Angler_Name="Ernesto Flores", Primary_Structure="Flooded Shoreline Timber",
            Substrate_Type="Rock", Depth_Strata_Feet="", Presentation_Category="Finesse Bottom-Contact", Sonar_Targeting_Type="",
            Fish_Reaction_Notes="Flooded shoreline willows and riprap plus secondary rock points, +1.0 ft above conservation pool.",
            Bait_ID=ned, Finish="2nd", Verified=False))


def is_persistent(eng) -> bool:
    return not eng.url.drivername.startswith("sqlite")


def add(eng, table: Table, row: dict) -> int:
    with eng.begin() as c:
        res = c.execute(insert(table).values(**row))
        return int(res.inserted_primary_key[0])


def set_fields(eng, table: Table, row_id: int, fields: dict) -> None:
    with eng.begin() as c:
        c.execute(update(table).where(table.c.id == row_id).values(**fields))


def frame(eng, table: Table) -> pd.DataFrame:
    pk = list(table.primary_key.columns)[0]
    with eng.connect() as c:
        return pd.read_sql(select(table).order_by(pk.desc()), c)


def patterns(eng) -> pd.DataFrame:
    """Every execution joined to its event, conditions and bait."""
    j = exec_t.outerjoin(event_t, exec_t.c.Event_ID == event_t.c.Event_ID) \
        .outerjoin(env_t, event_t.c.Environment_ID == env_t.c.Environment_ID) \
        .outerjoin(bait_t, exec_t.c.Bait_ID == bait_t.c.Bait_ID)
    q = select(exec_t, event_t.c.Event_Name, event_t.c.Circuit_Format, event_t.c.Event_Date, event_t.c.Season,
               env_t.c.Location_Name, env_t.c.Water_Temp_F, env_t.c.Secchi_Visibility_Inches, env_t.c.Pool_Offset_Ft,
               env_t.c.Water_Level_Trend, env_t.c.Barometric_Pressure_Trend, env_t.c.Wind_Speed_Mph,
               bait_t.c.Category, bait_t.c.Weight_Oz, bait_t.c.Color_Class).select_from(j)
    with eng.connect() as c:
        return pd.read_sql(q, c)


def save_edits(eng, table: Table, pk: str, before: pd.DataFrame, after: pd.DataFrame) -> int:
    """Apply a data_editor result: deletes, updates and new rows."""
    cols = [c.name for c in table.columns]
    n = 0
    with eng.begin() as c:
        old_ids = set(before[pk].dropna().astype(int))
        new_ids = set(after[pk].dropna().astype(int))
        for gone in old_ids - new_ids:
            c.execute(delete(table).where(table.c[pk] == gone)); n += 1
        for _, r in after.iterrows():
            vals = {k: (None if pd.isna(r[k]) else (r[k].item() if hasattr(r[k], "item") else r[k])) for k in cols if k in r and k != pk}
            if pd.isna(r.get(pk)):
                c.execute(insert(table).values(**vals)); n += 1
            else:
                prev = before[before[pk] == r[pk]]
                if prev.empty:
                    continue
                pv = prev.iloc[0]
                if any(not (pd.isna(pv[k]) and vals[k] is None) and pv[k] != vals[k] for k in vals):
                    c.execute(update(table).where(table.c[pk] == int(r[pk])).values(**vals)); n += 1
    return n
