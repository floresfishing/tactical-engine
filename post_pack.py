"""Desktop Post Pack: one markdown brief per trip, ready to hand to Claude on the desktop.

`build_post_pack(trip)` takes a row from the `trips` table (or a live-read dict with the same keys) and returns
markdown: where the media lives in Drive, the hypothesis and telemetry, the LVS 34 + Ned rig breakdown, and three
drafts (short-form hook + pinned comment, YouTube description, Beehiiv debrief). Every number comes from the trip;
anything missing becomes a [bracketed] blank to fill, never a made-up value.
"""
from __future__ import annotations

import math

VAULT = "Fishing Footage Vault"
NEWSLETTER = "https://theattempt.beehiiv.com"
HANDLE = "@fishflores3"   # posts point here; they never mention an access code
COMPASS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]

OUTCOME_LINE = {
    "Held": "The hypothesis held.",
    "Pivoted": "The hypothesis didn't hold as written, so I pivoted.",
    "Blew Up": "The hypothesis blew up.",
}


def _has(v) -> bool:
    if v is None:
        return False
    if isinstance(v, float) and math.isnan(v):
        return False
    return str(v).strip() != ""


def _f(v, fmt: str, blank: str) -> str:
    return format(float(v), fmt) if _has(v) else blank


def _s(v, blank: str) -> str:
    return str(v).strip() if _has(v) else blank


def compass(deg) -> str:
    return COMPASS[int((float(deg) % 360) / 22.5 + 0.5) % 16] if _has(deg) else "[dir]"


def telemetry_lines(t: dict) -> list[str]:
    """Plain lines of the live read stored with the trip."""
    lines = []
    if _has(t.get("pool_elev_ft")):
        off = f" ({float(t['pool_offset_ft']):+.1f} ft vs normal pool)" if _has(t.get("pool_offset_ft")) else ""
        lines.append(f"Pool elevation: {float(t['pool_elev_ft']):,.2f} ft{off}")
    elif _has(t.get("pool_offset_ft")):
        lines.append(f"Pool: {float(t['pool_offset_ft']):+.1f} ft vs normal pool")
    if _has(t.get("level_change_48h")):
        lines.append(f"48 h trend: {_s(t.get('level_trend'), 'n/a')} ({float(t['level_change_48h']):+.2f} ft)")
    if _has(t.get("water_temp_f")):
        lines.append(f"Water temp: {float(t['water_temp_f']):.1f}°F")
    if _has(t.get("wind_mph")):
        g = f", gusts {float(t['gust_mph']):.0f}" if _has(t.get("gust_mph")) else ""
        d = _s(t.get("wind_dir"), "") or (compass(t.get("wind_from_deg")) if _has(t.get("wind_from_deg")) else "")
        lines.append(f"Wind: {float(t['wind_mph']):.0f} mph from the {d or '[dir]'}{g}")
    if _has(t.get("pressure_inhg")) or _has(t.get("pressure_trend")):
        p = f"{float(t['pressure_inhg']):.2f} inHg" if _has(t.get("pressure_inhg")) else "pressure"
        lines.append(f"Barometer: {p}, {_s(t.get('pressure_trend'), 'trend n/a')}")
    if _has(t.get("gage")):
        lines.append(f"USGS gage: {t['gage']}")
    return lines or ["[No live read saved with this trip]"]


def build_post_pack(t: dict, stewardship: str | None = None) -> str:
    lake = _s(t.get("lake"), "[Lake]")
    date = _s(t.get("fish_date"), "[date]")
    kind = _s(t.get("trip_type"), "Trip")
    folder = _s(t.get("drive_folder"), "[Event_Folder]")
    hyp = _s(t.get("hypothesis"), "[hypothesis]")
    struct = _s(t.get("structure"), "[structure]")
    depth = _s(t.get("depth_strata"), "[depth]")
    sonar = _s(t.get("sonar_behavior"), "[LVS 34 read]")
    sonar_notes = _s(t.get("sonar_notes"), "")
    head = _s(t.get("head_oz"), "[head]")
    plastic = _s(t.get("plastic_color"), "[plastic / color]")
    line = _s(t.get("line"), "[line]")
    outcome = _s(t.get("outcome"), "")
    keepers = _f(t.get("keepers"), ".0f", "[#]")
    weight = _f(t.get("total_lbs"), ".2f", "[lbs]")
    notes = _s(t.get("notes"), "")
    out_line = OUTCOME_LINE.get(outcome, "[Held / Pivoted / Blew Up]")
    tele = telemetry_lines(t)
    off = t.get("pool_offset_ft")
    water_hook = (f"{lake} is {abs(float(off)):.1f} ft {'above' if float(off) >= 0 else 'below'} normal pool"
                  if _has(off) else f"{lake}, {date}")
    rig = f"{head} oz Ned · {plastic} · {line}"
    catch = f"{keepers} keepers, {weight} lb"

    md = [
        f"# Desktop Post Pack · {lake} · {date} · {kind}",
        "",
        "## 1. Pull media from Google Drive",
        f"- Clips: `{VAULT}/{folder}/Ready_To_Post`",
        f"- Sonar: `{VAULT}/{folder}/Sonar_Logs`",
        "",
        "## 2. Hypothesis and live read",
        f"**Hypothesis tested:** {hyp}",
        "",
        *[f"- {x}" for x in tele],
        "",
        "## 3. Execution and result",
        f"- Structure: {struct} · Depth: {depth}",
        f"- LVS 34: {sonar}" + (f" ({sonar_notes})" if sonar_notes else ""),
        f"- Rig: {rig}",
        f"- Result: {catch} · {out_line}",
    ]
    if notes:
        md.append(f"- Notes: {notes}")
    md += [
        "",
        "## 4. Drafts (edit before posting)",
        "",
        "### a) 15-second short (TikTok / Reels)",
        f"- **0–3 s (on screen):** {water_hook}. Here's what I bet the bass would do.",
        f"- **3–10 s:** {hyp} LVS 34 showed {sonar.lower()} on {struct.lower()}, {depth}. {head} oz Ned, {plastic}.",
        f"- **10–15 s:** {out_line} {catch}. Follow {HANDLE} for the next one.",
        f"- **Pinned comment:** Follow {HANDLE} for every trip's read and grade. The full breakdown (water, wind, "
        f"what the sonar showed and why) is in this week's newsletter: {NEWSLETTER} · What would you have changed?",
        "",
        "### b) YouTube description",
        f"{kind} at {lake}, {date}. The hypothesis going in: {hyp}",
        "",
        "The water that day:",
        *[f"- {x}" for x in tele],
        "",
        f"What I fished: {struct}, {depth}, {rig}. LVS 34 read: {sonar}.",
        f"How it went: {out_line} {catch}.",
        "",
        f"Every trip's data, the hypothesis before it, and the honest grade after: {NEWSLETTER}",
        f"Follow along: {HANDLE} on TikTok, Instagram and YouTube.",
        "",
        "Chapters: 0:00 [The read] · [0:00] [The plan] · [0:00] [On the water] · [0:00] [The grade]",
        "",
        "### c) Beehiiv debrief",
        f"**Subject:** {lake}: {out_line.rstrip('.').lower()} ({catch})",
        "",
        "**The read.** " + " · ".join(tele),
        "",
        f"**The bet.** {hyp}",
        "",
        f"**What the sonar said.** {sonar}" + (f". {sonar_notes}" if sonar_notes else "") + f", on {struct.lower()} at {depth}.",
        "",
        f"**What I threw.** {rig}.",
        "",
        f"**The grade.** {out_line} {catch}. [One sentence: what you'd change next time.]",
        "",
    ]
    if stewardship:
        md += [f"**For the lake.** {stewardship}", ""]
    md += ["[Close: the next event and what you'll test there.]", "",
           f"Follow the season day to day at {HANDLE}.", ""]
    return "\n".join(md)
