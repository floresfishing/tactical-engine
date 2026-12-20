"""Desktop Post Pack: one markdown brief per trip, ready to hand to Claude on the desktop.

`build_post_pack(trip)` takes a row from the `trips` table (or a live-read dict with the same keys) and returns
markdown in two parts:
  - PRIVATE (owner only): the trip log, i.e. hypothesis, structure, depth, sonar read, rig and result.
  - PUBLIC drafts (15 s short + pinned comment, YouTube description, Beehiiv debrief): built only from public
    USGS water levels, wind-fetch physics, general seasonal bass biology and the Year 3 kayak rebuild story.
    They never use the private part, never claim LiveScope expertise, and never mention an access code.
Anything missing becomes a [bracketed] blank to fill, never a made-up value.
"""
from __future__ import annotations

import math

from config import BEEHIIV_URL as NEWSLETTER
from config import HANDLE   # posts point here; they never mention an access code (change it in config.py)

VAULT = "Fishing Footage Vault"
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


def _downwind(t: dict) -> str | None:
    """Compass point the wind blows toward (the banks taking the waves)."""
    d = _s(t.get("wind_dir"), "")
    if d in COMPASS:
        return COMPASS[(COMPASS.index(d) + 8) % 16]
    if _has(t.get("wind_from_deg")):
        return compass(float(t["wind_from_deg"]) + 180)
    return None


def wind_physics_line(t: dict) -> str:
    """Public wind-fetch physics for the day: where the waves pile up and why."""
    if not _has(t.get("wind_mph")):
        return "[Wind: no forecast saved]"
    mph = float(t["wind_mph"])
    frm = _s(t.get("wind_dir"), "") or (compass(t.get("wind_from_deg")) if _has(t.get("wind_from_deg")) else "")
    to = _downwind(t)
    base = f"A {mph:.0f} mph wind from the {frm or '[dir]'}"
    if mph < 5:
        return f"{base} barely moves the surface; the whole lake is paddleable."
    return (f"{base} pushes waves onto the {to or '[downwind]'}-facing banks. The farther it runs over open water "
            f"(the fetch), the bigger the waves get, so the banks it blows away from stay calm.")


def build_post_pack(t: dict, stewardship: str | None = None, ecology: dict | None = None) -> str:
    """Two parts. PRIVATE: the trip log (hypothesis, structure, depth, sonar, rig, result) for the owner only.
    PUBLIC drafts: built only from public water/wind data, general seasonal bass biology and the Year 3 rebuild
    story. Nothing from the private part is used in the drafts."""
    lake = _s(t.get("lake"), "[Lake]")
    date = _s(t.get("fish_date"), "[date]")
    kind = _s(t.get("trip_type"), "Trip")
    folder = _s(t.get("drive_folder"), "[Event_Folder]")
    tele = telemetry_lines(t)
    wind = wind_physics_line(t)
    eco = ecology or {}
    happening = (eco.get("whats_happening") or ["[What the water is doing, in general terms]"])[0]
    behave = (eco.get("why_fish_behave") or ["[General seasonal bass biology for these conditions]"])[0]
    steward = stewardship or "[One way to look after the lake today]"
    off = t.get("pool_offset_ft")
    water_hook = (f"{lake} is {abs(float(off)):.1f} ft {'above' if float(off) >= 0 else 'below'} normal pool"
                  if _has(off) else f"Here's what {lake} looks like on paper today")

    priv = [
        f"- Trip: {kind}",
        f"- Hypothesis: {_s(t.get('hypothesis'), '[none logged]')}",
        f"- Structure: {_s(t.get('structure'), '—')} · Depth: {_s(t.get('depth_strata'), '—')}",
        f"- Sonar read: {_s(t.get('sonar_behavior'), '—')}" + (f" ({t['sonar_notes']})" if _has(t.get("sonar_notes")) else ""),
        f"- Rig: {_s(t.get('head_oz'), '—')} oz · {_s(t.get('plastic_color'), '—')} · {_s(t.get('line'), '—')}",
        f"- Result: {_f(t.get('keepers'), '.0f', '—')} keepers, {_f(t.get('total_lbs'), '.2f', '—')} lb · "
        f"{OUTCOME_LINE.get(_s(t.get('outcome'), ''), '—')}",
    ]
    if _has(t.get("notes")):
        priv.append(f"- Notes: {t['notes']}")

    md = [
        f"# Desktop Post Pack · {lake} · {date}",
        "",
        "## 1. Pull media from Google Drive",
        f"- Clips: `{VAULT}/{folder}/Ready_To_Post`",
        f"- Sonar: `{VAULT}/{folder}/Sonar_Logs` (private: don't post sonar screens that show where fish were)",
        "",
        "## 2. PRIVATE · owner only · never paste into a post",
        "Everything in this section stays between me and my notes: no waypoints, pre-fish reads or gameplans in public.",
        "",
        *priv,
        "",
        "## 3. Public read (safe to share)",
        *[f"- {x}" for x in tele],
        f"- Waves: {wind}",
        f"- The lake: {happening}",
        f"- The bass, in general: {behave}",
        "",
        "## 4. Public drafts (built only from section 3 and the rebuild story; edit before posting)",
        "",
        "### a) 15-second short (TikTok / Reels)",
        f"- **0–3 s (on screen):** {water_hook}. Here's what that does to a lake.",
        f"- **3–10 s:** {wind}",
        f"- **10–15 s:** [Rebuild clip: PDL 120 circuit / dual batteries / GoPro + DJI Mic Mini power.] "
        f"Year 3 of Flores Fishing: rebuilding my Old Town PDL 120 and testing it on Kansas water. Follow {HANDLE}.",
        f"- **Pinned comment:** Follow {HANDLE} for the live water and wind read before every trip. The full "
        f"breakdown is in this week's newsletter: {NEWSLETTER} · What does your lake look like today?",
        "",
        "### b) YouTube description",
        f"Flores Fishing, Year 3: rebuilding my Old Town PDL 120 and testing hypotheses on Kansas water in real time. "
        f"Today: {lake}, {date}.",
        "",
        "The public read:",
        *[f"- {x}" for x in tele],
        "",
        f"Wind and waves: {wind}",
        f"What it means for bass, in general: {behave}",
        "",
        "In the garage: [PDL 120 trolling motor circuit fix · dual-battery layout · continuous GoPro / DJI Mic Mini power]",
        "",
        f"Free live water and wind read for Kansas lakes, plus the 2027 Season Log: {NEWSLETTER}",
        f"Follow along: {HANDLE} on TikTok, Instagram and YouTube.",
        "",
        "Chapters: 0:00 [The water] · [0:00] [The wind] · [0:00] [The rebuild] · [0:00] [What I'm testing next]",
        "",
        "### c) Beehiiv debrief",
        f"**Subject:** {lake}: what the water is saying ({date})",
        "",
        "**The read.** " + " · ".join(tele),
        "",
        f"**The wind.** {wind}",
        "",
        f"**The lake and the bass.** {happening} {behave}",
        "",
        "**The rebuild.** [This week on the Old Town PDL 120: trolling motor circuit, dual-battery layout, "
        "continuous GoPro / DJI Mic Mini power. What broke, what worked.]",
        "",
        "**The hypothesis habit.** [What you're testing in general terms, without lakes, spots or baits.]",
        "",
        f"**For the lake.** {steward}",
        "",
        f"Follow the season day to day at {HANDLE}.",
        "",
    ]
    return "\n".join(md)
