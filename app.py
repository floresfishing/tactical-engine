"""THE ATTEMPT // Kansas Reservoir Tactical Engine — Flores Fishing."""
from __future__ import annotations

import hmac
import re
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from datetime import date, datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from streamlit_folium import st_folium


def _reload_changed_modules() -> None:
    """Streamlit Cloud pulls new code but can keep old helper modules in memory, so a new app.py
    meets an old map_engine.py and crashes. Reload any of our modules whose file changed."""
    import importlib
    import os
    import sys
    seen = getattr(sys, "_ff_mtimes", {})
    for name in ("config", "resilience", "access_pass", "share_kit", "lakes", "apis", "engine", "db", "shore_engine", "map_engine", "lake_intel", "science_engine", "post_pack",
                 "usace_engine", "kdwp_sampler", "starting_point"):
        mod = sys.modules.get(name)
        path = getattr(mod, "__file__", None) if mod else None
        if not path:
            continue
        mt = os.path.getmtime(path)
        if name not in seen or seen[name] != mt:   # first run after an update, or the file changed since
            importlib.reload(mod)
        seen[name] = mt
    sys._ff_mtimes = seen


_reload_changed_modules()

import access_pass as PASS
import share_kit as SHARE
import streamlit.components.v1 as components
import apis
import config as C
import db
import engine as E
from lake_intel import calm_pockets, get_lake_intel, get_ramps_for_lake
from lakes import LAKES, lake_key_for, next_event, preset_for_key
import science_engine as SCI
import post_pack as PP
import resilience as RES
import usace_engine as USACE
import kdwp_sampler as KD
import starting_point as SP
from html import escape as _esc
from map_engine import (shore_exposure, OUTLINE_COLORS, build_map, distance_mi, fetch_label, fetch_lake_polygons, lake_outline_png,
                        point_fetch_mi, search_kansas_lakes, wind_note)

st.set_page_config(page_title="The Attempt // Kansas Lake Intel & Wind Scout", page_icon="🌻", layout="wide")

# Dark tactical palette (matches .streamlit/config.toml): deep slate, layered card surface, off-white text,
# sonar emerald for calm/safe and amber for chop. The sunflower mark and sunset band keep the Flores Fishing colors.
AMBER, CYAN, GREEN, RED, BG, CARD, BORDER, INK, MUTED = (
    "#F5A524", "#58A6FF", "#2BD687", "#F85149", "#0E1117", "#161B22", "#30363D", "#E6EDF3", "#8B949E"
)
PETAL, PETAL_L, PETAL_D, INKDARK = "#e8b04b", "#f4d99c", "#c38a2f", "#2e2a38"
STRIPES = ["#e9a43c", "#e2802f", "#e0603f", "#c8434a", "#a3466f", "#77558b", "#4c6a8f"]


def _mark_svg(size=44):
    """Sunflower mark from the Flores Fishing logo, drawn inline."""
    import math as _m
    def petal(r0, r1, w, a):
        a = _m.radians(a); c, s_ = _m.cos(a), _m.sin(a)
        P = lambda r, t: (256 + r * c - t * s_, 256 + r * s_ + t * c)
        p0, tip, l, rr = P(r0, 0), P(r1, 0), P((r0 + r1) / 2, -w), P((r0 + r1) / 2, w)
        return f"M{p0[0]:.0f},{p0[1]:.0f}Q{l[0]:.0f},{l[1]:.0f} {tip[0]:.0f},{tip[1]:.0f}Q{rr[0]:.0f},{rr[1]:.0f} {p0[0]:.0f},{p0[1]:.0f}Z"
    back = "".join(petal(150, 252, 30, i * 15 + 7.5) for i in range(24))
    front = "".join(petal(150, 226, 24, i * 15) for i in range(24))
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 512 512" aria-hidden="true">'
            f'<path d="{back}" fill="{PETAL}" stroke="{PETAL_D}" stroke-width="6"/>'
            f'<path d="{front}" fill="{PETAL_L}" stroke="{PETAL_D}" stroke-width="6"/>'
            f'<circle cx="256" cy="256" r="168" fill="#fff" stroke="{INKDARK}" stroke-width="12"/>'
            f'<text x="256" y="300" text-anchor="middle" font-family="Montserrat,sans-serif" font-weight="800" font-size="140" fill="{INKDARK}">FF</text></svg>')


BAND = '<div class="ff-band">' + "".join(f'<span style="background:{c}"></span>' for c in STRIPES) + "</div>"

st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@600;700;800&family=Archivo:wght@400;500;600&display=swap');
html, body, [class*="css"], .stMarkdown, p, label, input, textarea, button {{ font-family: Archivo, "Helvetica Neue", Arial, sans-serif; }}
h1, h2, h3, h4 {{ font-family: Montserrat, sans-serif !important; font-weight: 800 !important; letter-spacing: -0.015em; }}
.block-container {{ padding-top: 2.4rem !important; padding-bottom: 2rem !important; max-width: 1280px; }}
.ff-band {{ display:grid; grid-template-columns:repeat(7,1fr); height:8px; border-radius:2px; overflow:hidden; margin:0 0 14px; }}
.hud-header {{ display:flex; justify-content:space-between; align-items:center; gap:14px; flex-wrap:wrap;
    background:{CARD}; border-radius:10px 10px 0 0; padding:14px 18px; margin-bottom:0; }}
.hud-brand {{ display:flex; align-items:center; gap:12px; }}
.hud-title {{ font-family:Montserrat,sans-serif; font-size:22px; font-weight:800; color:{INK}; margin:0; line-height:1.1; }}
.hud-sub {{ font-family:Montserrat,sans-serif; font-size:12px; font-weight:700; color:{AMBER}; letter-spacing:.06em; }}
.hud-right {{ text-align:right; font-size:13px; color:{MUTED}; line-height:1.4; }}
.hud-card {{ background:{CARD}; border-radius:10px; padding:14px 16px; margin-bottom:10px; }}
.hud-label {{ font-family:Montserrat,sans-serif; font-size:12px; font-weight:700; color:{MUTED}; margin-bottom:4px; }}
.hud-val {{ font-family:Montserrat,sans-serif; font-size:26px; font-weight:800; color:{INK}; line-height:1.1; font-variant-numeric:tabular-nums; }}
.hud-delta {{ font-size:13px; color:{CYAN}; margin-top:4px; }}
.tactical-box {{ background:{CARD}; border-radius:10px; padding:16px 18px; margin:10px 0 14px 0; }}
.tactical-grid {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(210px, 1fr)); gap:12px; margin-top:10px; }}
.tactical-cell {{ background:{BG}; border-radius:8px; padding:10px 12px; }}
.tag-pill {{ display:inline-block; font-size:12px; font-weight:600; background:{BG}; border:1px solid {BORDER};
    color:{CYAN}; padding:2px 9px; border-radius:999px; margin:2px 4px 2px 0; }}
.unproven {{ display:inline-block; font-family:Montserrat,sans-serif; font-size:11px; font-weight:700; color:{INKDARK};
    background:{PETAL}; padding:2px 8px; border-radius:999px; margin-left:6px; vertical-align:middle; }}
[data-testid="stMetric"] {{ background:{CARD}; border-radius:10px; padding:12px 14px; }}
[data-testid="stMetricValue"] {{ font-family:Montserrat,sans-serif; font-weight:800; font-size:clamp(20px, 1.9vw, 30px) !important; }}
[data-testid="stMetricValue"] > div {{ overflow:visible !important; text-overflow:clip !important; }}
.vs table {{ width:100%; border-collapse:collapse; font-size:14px; }}
.vs th, .vs td {{ text-align:left; padding:9px 8px; border-top:1px solid {BORDER}; vertical-align:top; }}
.vs th {{ color:{MUTED}; font-weight:600; border-top:0; }}
.vs td.us {{ background:rgba(226,128,47,.10); font-weight:600; }}
.vs .yes {{ color:{PETAL}; font-weight:700; }} .vs .no {{ color:{MUTED}; }}
.vs-wrap {{ overflow-x:auto; }}
[data-testid="stButtonGroup"] button {{ font-family:Montserrat,sans-serif !important; font-weight:700 !important; min-height:44px; }}
.st-key-ramp_box [data-testid="stElementContainer"], .st-key-ramp_box [data-testid="stButtonGroup"], .st-key-ramp_box [data-testid="stButtonGroup"] div:has(button) {{ display:flex !important; flex-wrap:wrap !important; }}
.st-key-ramp_box [data-testid="stElementContainer"] {{ display:block !important; }}
.st-key-ramp_box [data-testid="stButtonGroup"] button {{ flex:0 0 auto !important; white-space:nowrap !important; }}
html, body, [data-testid="stAppViewContainer"] {{ overflow-x:hidden !important; max-width:100vw !important; }}
iframe[title*="streamlit_folium"] {{ width:100% !important; max-width:100% !important; }}
/* Touch screens: no table download/fullscreen toolbar (a download in a home-screen app has no way back). */
@media (pointer: coarse) {{ [data-testid="stElementToolbar"] {{ display:none !important; }} }}
.ff-tiles {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:6px; }}
@media (max-width: 640px) {{ .ff-tiles {{ grid-template-columns:repeat(2,minmax(0,1fr)); }} }}
@media (max-width: 640px) {{ .hud-right {{ display:none; }} .hud-title {{ font-size:22px; }} .block-container {{ padding-top:3.6rem !important; padding-left:.8rem !important; padding-right:.8rem !important; }}
  [data-testid="stElementContainer"]:has([data-testid="stButtonGroup"]), [data-testid="stButtonGroup"], [data-testid="stButtonGroup"] div:has(button) {{ display:flex !important; flex-wrap:nowrap !important; width:100% !important; max-width:100% !important; }}
  [data-testid="stButtonGroup"] button {{ flex:1 1 0 !important; min-width:0 !important; padding:6px 4px !important; font-size:13px !important; white-space:normal !important; line-height:1.15 !important; }} }}
</style>""", unsafe_allow_html=True)

@st.cache_resource(ttl=300, show_spinner=False)
def _engine():
    """One database connection pool per server, rebuilt every 5 minutes (so a Supabase blip heals by itself)."""
    return db.get_engine()


eng = _engine()


@st.cache_data(ttl=3600, show_spinner=False)
def c_sites(lat, lon):
    return apis.find_sites(lat, lon)


@st.cache_data(ttl=900, show_spinner=False)
def c_iv(site):
    return apis.get_iv(site)


@st.cache_data(ttl=30 * 86400, show_spinner=False, persist="disk")
def c_gauges(lat, lon):
    """Inflow / lake / outflow gauges from the USGS river network. Slow (10-20 s) the first time, then cached."""
    g = apis.lake_gauges(lat, lon)
    return {k: [x["site_no"] for x in v] for k, v in g.items()}


@st.cache_data(ttl=900, show_spinner=False)
def c_flow(site):
    return apis.latest_flow(site)


@st.cache_data(ttl=900, show_spinner=False)
def c_wx(lat, lon):
    return apis.get_weather(lat, lon)


@st.cache_data(ttl=86400, show_spinner=False)
@st.cache_data(ttl=86400, show_spinner=False)
def c_outline(lat, lon, key, color):
    outers, inners = fetch_lake_polygons(lat, lon, key)
    return lake_outline_png(outers, inners, color=color) if outers else None


def _wind_shift(win) -> str | None:
    """How the wind turns across the fishing window: 'S → NW (swings 135°)' or None."""
    try:
        if win is None or len(win) < 2:
            return None
        a, b = float(win["wind_from_deg"].iloc[0]), float(win["wind_from_deg"].iloc[-1])
        turn = abs((b - a + 180) % 360 - 180)
        t0, t1 = win["time"].iloc[0], win["time"].iloc[-1]
        span = f"{_ampm(t0.hour)}–{_ampm(t1.hour)}"
        return (f"Holds from the {E.compass(a)} {span}" if turn < 30 else
                f"Shifts {E.compass(a)} → {E.compass(b)} ({turn:.0f}°) {span}")
    except Exception:
        return None


def _cutoff_lines(c: dict) -> list[str]:
    """The cutoff card's facts as plain lines (shared by the on-screen card and the .md download)."""
    out = []
    if c.get("offset") is not None:
        t = f", {c['trend']} {abs(c['d48']):.1f} ft in 48 h" if c.get("d48") is not None and c.get("trend") else ""
        out.append(f"Pool: {c['offset']:+.1f} ft vs normal pool{t}")
    elif c.get("level") is not None:
        out.append(f"Gage: {c['level']:,.1f} ft" + (f", {c['trend']}" if c.get("trend") else ""))
    else:
        out.append("Pool: no lake gage reading")
    if c.get("wind") is not None:
        day = c["day"].strftime("%a %b %d") if c.get("day") else "fishing day"
        hrs = f" {_ampm(c['hours'][0])}–{_ampm(c['hours'][1])}" if c.get("hours") else ""
        out.append(f"Wind window ({day}{hrs}): {c['wind']:.0f} mph from the {E.compass(c['frm'])}, "
                   f"gusts {c['gust']:.0f} · {c.get('rating') or ''}")
    else:
        out.append("Wind window: forecast didn't load")
    if c.get("shift"):
        out.append(f"Wind shift: {c['shift']}")
    return out


def _rules_for(c: dict) -> list[tuple[str, str]]:
    """The 2027 KKA rules from config.py, plus this stop's own rule (Perry's championship format)."""
    extra = C.EVENT_RULES.get(c.get("key") or "")
    return list(C.KKA_RULES) + ([("This stop", extra)] if extra else [])


def cutoff_card_md(name: str, c: dict) -> str:
    md = [f"# 7:00 PM Cutoff Card · {name}", f"Frozen {c['frozen'].strftime('%a %b %d, %I:%M %p').replace(' 0', ' ')}", ""]
    md += [f"- {x}" for x in _cutoff_lines(c)]
    md += ["", f"## {C.SEASON} KKA rules"] + [f"- **{h}:** {t}" for h, t in _rules_for(c)]
    md += ["", "## Top calm leeward pockets"]
    md += ([f"{i}. {p['sector']} shoreline · {p['dist_mi']:.1f} mi @ {p['heading']} · max fetch {p['max_fetch']:.2f} mi"
            for i, p in enumerate(c["pockets"], 1)] or ["(shoreline map didn't load)"])
    return "\n".join(md) + "\n"


def cutoff_card_html(name: str, c: dict) -> str:
    late = c["frozen"].hour >= C.PREFISH_CUTOFF_HOUR
    stamp = c["frozen"].strftime("%a %b %d · %I:%M %p").replace(" 0", " ")
    facts = "<br>".join(_cutoff_lines(c))
    early = "" if late else f'<span style="color:{MUTED};font:600 12px Montserrat,sans-serif"> (before 7:00 PM)</span>'
    pk = "".join(f'<li style="margin:0 0 4px"><b>{p["sector"]} shoreline</b> · {p["dist_mi"]:.1f} mi @ {p["heading"]}'
                 f' <span style="color:{MUTED}">· max fetch {p["max_fetch"]:.2f} mi</span></li>' for p in c["pockets"])
    pk = pk or f'<li style="color:{MUTED}">Shoreline map didn\'t load, so no pockets ranked.</li>'
    rules = "".join(f'<li style="margin:0 0 3px"><b>{h}:</b> {t}</li>' for h, t in _rules_for(c))
    return f"""
    <div class="hud-card" style="border-top:4px solid {AMBER};padding:16px 18px">
      <div class="hud-label">7:00 PM CUTOFF CARD · {name.upper()}</div>
      <div style="font:800 18px Montserrat,sans-serif;color:{INK};margin:2px 0 8px">Frozen {stamp}{early}</div>
      <div style="font-size:15px;color:{INK};line-height:1.6">{facts}</div>
      <div class="hud-label" style="margin-top:10px">Top calm leeward pockets</div>
      <ol style="margin:4px 0 0;padding-left:20px;color:{INK};font-size:14.5px">{pk}</ol>
      <div class="hud-label" style="margin-top:10px">{C.SEASON} KKA rules</div>
      <ul style="margin:4px 0 0;padding-left:20px;color:{INK};font-size:14px">{rules}</ul>
      <div style="margin-top:12px">{BAND}</div>
    </div>"""


def c_ks_search(q: str, state: str = "Kansas"):
    import map_engine as _ME
    res = _ME.find_lake(q, state) if hasattr(_ME, "find_lake") else None
    if not res:                           # name lookup down or empty: try the USGS lake map by name
        try:
            res = search_kansas_lakes(q, state)
        except TypeError:
            res = search_kansas_lakes(q)
    if res is None:
        raise RuntimeError("search failed")   # raising keeps a failure out of the cache
    return res


def style_chart(fig, h=250):
    fig.update_layout(
        height=h,
        margin=dict(l=8, r=8, t=26, b=8),
        paper_bgcolor=CARD,
        plot_bgcolor=CARD,
        font=dict(color=INK, family="Archivo", size=12),
        legend=dict(orientation="h", y=1.14, bgcolor="rgba(0,0,0,0)"),
        xaxis=dict(gridcolor=BORDER, showline=False),
        yaxis=dict(gridcolor=BORDER, showline=False),
    )
    return fig


TIKTOK_URL, BEEHIIV_URL = C.TIKTOK_URL, C.BEEHIIV_URL       # links live in config.py
OWNER_PAGES = ["The Call", "Pattern DB", "Data Explorer"]


def _secret(name: str, default: str | None = None) -> str | None:
    try:
        v = st.secrets.get(name, default)
    except Exception:
        v = default
    return str(v).strip() if v not in (None, "") else None


ACCESS_CODE = _secret("access_code")      # follower code: Streamlit Secrets ONLY, no default. Missing = only the owner gets in.
ADMIN_PIN = _secret("admin_pin")          # Streamlit Secrets ONLY. Never give it a default here: this repo is public and
                                          # anyone who reads the code could open Owner mode and edit your logs.
YOUTUBE_URL = _secret("youtube_url")
PUBLIC = (_secret("public") or "").lower() in ("true", "yes", "1", "on")   # launch switch: open to everyone, no code
# "Remember this phone" for Owner mode: signed with the PIN plus a server-only secret, never the PIN alone (access_pass.py).
_DBU = _secret("db_url") or ""
OWNER_KEY = PASS.owner_key(ADMIN_PIN, _secret("remember_secret")
                           or (_DBU if re.match(r"^[a-z0-9+]+://[^:/@]+:[^@]+@", _DBU) else None))   # a db_url with a password


def _matches(entered: str, real: str | None) -> bool:
    return bool(real) and hmac.compare_digest(entered.strip().upper().encode(), real.strip().upper().encode())


def _next_kka() -> tuple[str, str, date | None]:
    """Next KKA event from the schedule in config.py: (preset name, short name, date)."""
    name, d = next_event()
    return name, name.split(" (")[0], d


def can(feature: str) -> bool:
    """Every public tool is free for every visitor (no paid tier). Owner-only tools check OWNER directly."""
    return True


def _teaser() -> str:
    """One live line so the first screen shows the tool working, not a password box."""
    name, short, d = _next_kka()
    lk = LAKES[name]
    when = f"{(d - date.today()).days} days out" if d else ""
    try:
        wx = c_wx(lk["lat"], lk["lon"])
        now = pd.Timestamp.now(tz="America/Chicago")
        w = wx[(wx["time"] >= now.floor("h")) & (wx["time"] <= now + pd.Timedelta(hours=6))]
        sus, gst, frm = float(w["wind_mph"].max()), float(w["gust_mph"].max()), float(w["wind_from_deg"].median())
        rating = E.wind_rating(sus, gst, C.WIND_SAFE, C.WIND_GRIND)
        col = {"Safe": GREEN, "Chop": AMBER, "Small-Craft Grind": RED}[rating]
        live = (f'<span style="color:{col};font-weight:800">{rating}</span> for kayaks right now: '
                f'{sus:.0f} mph from the {E.compass(frm)}, gusts {gst:.0f}.')
    except Exception:
        live = "Live wind and lake level load as soon as you're in."
    return (f'<div style="font:700 12px Montserrat,sans-serif;color:{MUTED}">NEXT KKA SATURDAY · {short.upper()} · {when}</div>'
            f'<div style="font-size:16px;color:{INK};margin-top:4px">{live}</div>')


def _drop_param(name: str) -> None:
    try:
        if name in st.query_params:
            del st.query_params[name]
    except Exception:
        pass


def access_gate() -> None:
    if st.session_state.get("role") in ("follower", "owner"):
        return
    # A phone the owner chose to remember: its cookie holds a signed Owner pass (never the PIN, never in the link).
    _own = None if FORGET else PASS.from_cookie("owner")
    if _own and OWNER_KEY and PASS.check(_own, "owner", OWNER_KEY):
        st.session_state["role"] = "owner"
        st.session_state["_owner_pass"] = _own
        return
    if PUBLIC and not st.query_params.get("owner"):
        st.session_state["role"] = "follower"     # launched: straight to the lake, nothing to unlock
        return
    # A phone that froze and reloaded this tab comes back with ?access=<signed pass>: let the follower straight back in.
    # The link holds a pass, never the code (see access_pass.py). The Owner PIN is never kept in the link.
    _pass = st.query_params.get("access")
    if _pass:
        if PASS.check(_pass, "free", ACCESS_CODE):
            st.session_state["role"] = "follower"
            return
        _drop_param("access")                     # expired, or the code has changed since
    # A home-screen app can reopen at the address it was saved with (no ?access=): the cookie saved at unlock covers it.
    _ck = None if FORGET else PASS.from_cookie("free")
    if _ck and PASS.check(_ck, "free", ACCESS_CODE):
        st.session_state["role"] = "follower"
        st.query_params["access"] = _ck
        return
    prelaunch = ACCESS_CODE is None or PUBLIC
    links = [(f"TikTok {C.HANDLE}", TIKTOK_URL), (C.NEWSLETTER_NAME, BEEHIIV_URL)]
    if YOUTUBE_URL:
        links.insert(1, ("YouTube", YOUTUBE_URL))
    link_html = "".join(f'<a href="{u}" target="_blank" style="display:inline-block;margin:4px 8px 4px 0;padding:9px 15px;'
                        f'border-radius:999px;background:{BG};color:{INK};text-decoration:none;font-weight:600;font-size:14px">{t} ↗</a>'
                        for t, u in links)
    tiles = "".join(
        f'<div style="background:{BG};border-radius:10px;padding:12px 14px"><div style="font:800 15px/1.25 Montserrat,sans-serif;color:{c}">{h}</div>'
        f'<div style="color:{MUTED};font-size:14px;margin-top:4px">{b}</div></div>'
        for h, b, c in (
            ("Is the lake up or down?", "Live USGS level vs normal pool, the 48-hour trend and dam release.", CYAN),
            ("Can I paddle it today?", "A kayak wind rating and a map of which banks are getting hammered.", AMBER),
            ("What are the fish doing?", "Plain-English lake science, plus what you can do to protect the fishery.", GREEN),
        ))
    ask = ("Not open to followers yet: the follower code isn't set up. Get on the newsletter and you'll have it the day it opens."
           if prelaunch else "Free for followers of @fishflores3 and subscribers at theattempt.beehiiv.com. The code is in my TikTok bio and every newsletter.")
    st.markdown(f"""
    <div style="max-width:720px;margin:4vh auto 0;background:{CARD};border-radius:12px;overflow:hidden">
      {BAND}
      <div style="padding:26px 26px 20px">
        <div style="display:flex;align-items:center;gap:12px">{_mark_svg(48)}
          <div class="hud-sub">THE ATTEMPT // KANSAS LAKE INTEL &amp; WIND SCOUT</div></div>
        <div style="font:800 clamp(30px,6vw,44px)/1.05 Montserrat,sans-serif;color:{INK};letter-spacing:-.02em;margin:14px 0 8px">
          Know the lake before you launch.</div>
        <p style="color:{MUTED};font-size:16px;margin:0 0 16px">Built in Kansas by a fisheries biologist who fishes the KKA out of a kayak.</p>
        <div style="background:{BG};border-radius:10px;padding:14px 16px;margin-bottom:12px">{_teaser()}</div>
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px;margin-bottom:16px">{tiles}</div>
        <p style="color:{INK};font-size:15px;margin:0 0 8px">{ask}</p>
        {link_html}
      </div>
    </div>""", unsafe_allow_html=True)
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        tries = st.session_state.get("gate_tries", 0)
        if tries >= 6:
            st.error("Too many tries. Reload the page to try again.")
            st.stop()
        label = "Owner sign-in" if prelaunch else "Access code"
        with st.form("gate"):
            code = st.text_input(label, type="password",
                                 placeholder="Owner PIN" if prelaunch else "Code from the bio or newsletter")
            remember = st.checkbox(f"Remember this phone for Owner mode ({PASS.OWNER_DAYS} days)", value=False,
                                   key="remember_owner", disabled=OWNER_KEY is None,
                                   help="Owner PIN only. Keeps Owner mode open on this phone with a signed pass in a cookie "
                                        "(never the PIN). Lock or 'Forget this phone' clears it."
                                        + (" Needs remember_secret in Secrets first." if OWNER_KEY is None and ADMIN_PIN else ""))
            if st.form_submit_button("Open the Scout", type="primary", width="stretch"):
                if _matches(code, ADMIN_PIN):
                    st.session_state["role"] = "owner"
                    if remember and OWNER_KEY:
                        st.session_state["_owner_pass_new"] = PASS.make("owner", OWNER_KEY, days=PASS.OWNER_DAYS)
                    st.rerun()
                elif not prelaunch and _matches(code, ACCESS_CODE):
                    st.session_state["role"] = "follower"
                    st.query_params["access"] = PASS.make("free", ACCESS_CODE)   # survives a tab reload, for 14 days
                    st.rerun()
                else:
                    st.session_state["gate_tries"] = tries + 1
                    if tries + 1 >= 6:
                        st.error("Too many tries. Reload the page to try again.")
                    else:
                        st.error("That code didn't work." if prelaunch else
                                 "That code didn't work. Check the TikTok bio or the latest newsletter.")
        if ACCESS_CODE is None and not PUBLIC:
            st.caption("Setup note: add access_code to this app's Secrets to open it to followers. "
                       "Until then only the Owner PIN works here.")
    st.caption("Wind ratings and lake data are information, not a safety guarantee. Check conditions yourself and wear your PFD.")
    st.stop()


def _ua() -> str:
    try:
        return st.context.headers.get("User-Agent", "") or ""
    except Exception:
        return ""


PHONE = SHARE.is_phone(_ua())


def _in_app_note() -> None:
    """Instagram / TikTok / Facebook open links in their own browser, where saving pictures fails and leaving the app
    reloads the page. Say so once, at the top, with the one-tap way out."""
    app_name = SHARE.in_app_browser(_ua())
    if app_name:
        st.info(SHARE.in_app_note(app_name), icon="📱")


def _cookie(tier: str, value: str | None) -> None:
    """Save (or with None, remove) this browser's signed pass, so a home-screen app that reopens without the link's
    ?access= still comes back unlocked. Never used for the Owner PIN."""
    days = PASS.OWNER_DAYS if tier == "owner" else PASS.PASS_DAYS
    components.html(SHARE.cookie_html(PASS.COOKIES[tier], value, days * 86400), height=0)


FORGET = bool(st.session_state.pop("_forget", False))    # just pressed Lock: ignore and clear saved passes
if FORGET:
    _cookie("free", None)
    _cookie("owner", None)
if st.session_state.pop("_forget_phone", False):         # "Forget this phone": Owner stays open for this visit only
    _cookie("owner", None)
_in_app_note()
access_gate()
OWNER = st.session_state.get("role") == "owner"
if OWNER and st.session_state.get("_owner_pass_new"):    # just signed in with "Remember this phone" ticked
    st.session_state["_owner_pass"] = st.session_state.pop("_owner_pass_new")
    _cookie("owner", st.session_state["_owner_pass"])
_drop_param("pro")                    # old Pro links from before everything went free
# Keep the current passes in a cookie too (once per session each), for home-screen apps.
if not OWNER:
    for _tier, _param in (("free", "access"),):
        _tok = st.query_params.get(_param)
        if _tok and st.session_state.get(f"_ck_{_tier}") != _tok:
            _cookie(_tier, _tok)
            st.session_state[f"_ck_{_tier}"] = _tok


# ---------- Sidebar (KKA Presets + Statewide Kansas Lake Search) ----------
with st.sidebar:
    st.markdown(f'<div style="display:flex;align-items:center;gap:10px">{_mark_svg(40)}<div><div style="font:800 17px/1.1 Montserrat,sans-serif;color:{INK}">FLORES FISHING</div><div style="font-size:12px;color:{MUTED}">Lake Scout · Kansas</div></div></div>', unsafe_allow_html=True)
    st.markdown(BAND, unsafe_allow_html=True)

    with st.expander("Kayak Wind Thresholds"):
        safe_s = st.number_input("Safe sustained max (mph)", value=C.WIND_SAFE[0], step=1)
        safe_g = st.number_input("Safe gusts max (mph)", value=C.WIND_SAFE[1], step=1)
        grind_s = st.number_input("Grind sustained min (mph)", value=C.WIND_GRIND[0], step=1)
        grind_g = st.number_input("Grind gusts min (mph)", value=C.WIND_GRIND[1], step=1)

    st.divider()
    if OWNER:
        if db.is_persistent(eng):
            st.success("Owner mode · database connected (permanent)", icon="🟢")
        else:
            st.warning("Owner mode · temp storage. Add `db_url` in Secrets to keep data.", icon="⚠️")
        _op = st.session_state.get("_owner_pass")
        if _op and PASS.expires_day(_op):
            _until = date.fromordinal(date(1970, 1, 1).toordinal() + PASS.expires_day(_op))
            st.caption(f"📱 This phone is remembered for Owner mode until {_until:%b %d, %Y}.")
            if st.button("Forget this phone", width="stretch"):
                st.session_state.pop("_owner_pass", None)
                st.session_state["_forget_phone"] = True
                st.rerun()
    else:
        st.caption("Public Scout: your pins and waypoints stay on this device for this visit only.")
    if (OWNER or not PUBLIC) and st.button("Lock", width="stretch"):
        for k in ("role", "page", "nav", "old_tool", "_ck_free", "_owner_pass", "_owner_pass_new"):
            st.session_state.pop(k, None)
        _drop_param("access")
        st.session_state["_forget"] = True
        st.rerun()


# ---------- Lake picker: one box, right on the screen ----------
def _resolve_lake() -> tuple[str, dict, str]:
    """Returns (display name, lake dict, short key). Priority: what was just picked, the link's ?lake=, the last
    lake, then the next KKA lake."""
    qp = st.query_params
    pick = st.session_state.get("lake_pick")
    if not pick and qp.get("lat") and qp.get("lon"):
        try:
            pick = {"name": qp.get("lake", "Shared lake"), "lat": float(qp["lat"]), "lon": float(qp["lon"]), "zoom": 12}
        except ValueError:
            pick = None
    if not pick and qp.get("lake"):
        from map_engine import core_name as _c
        want = _c(qp["lake"])
        k = next((k for k in LAKES if want in (_c(k.split(" (")[0]), _c(lake_key_for(k)))), None)
        if k:
            pick = {"kka": k}
        else:
            try:
                h = c_ks_search(qp["lake"], "")
                pick = h[0] if h else None
            except Exception:
                pick = None
        if pick:
            st.session_state["lake_pick"] = pick
    if not pick:
        nm = preset_for_key(C.FEATURED_LAKE) or _next_kka()[0]     # config.FEATURED_LAKE, else the next KKA stop
        pick = {"kka": nm}
    if pick.get("kka"):
        k = pick["kka"]
        return k.split(" (")[0], LAKES[k], lake_key_for(k)
    from map_engine import core_name as _core
    known = next((k for k in LAKES if _core(pick["name"]) in (_core(k.split(" (")[0]), _core(lake_key_for(k)))
                  and abs(LAKES[k]["lat"] - pick["lat"]) < 0.3 and abs(LAKES[k]["lon"] - pick["lon"]) < 0.3), None)
    if known:
        return known.split(" (")[0], LAKES[known], lake_key_for(known)
    return pick["name"], {"lat": pick["lat"], "lon": pick["lon"], "zoom": pick.get("zoom", 12), "pool_ft": None,
                          "verify": False, "note": ""}, pick["name"]


def _ampm(h: int) -> str:
    return f"{h % 12 or 12}{'am' if h < 12 else 'pm'}"


_HDR = st.container()          # header sits above the search box; filled in once the lake is known
_COORD = re.compile(r"^\s*(-?\d{1,2}\.\d+)\s*[, ]\s*(-?\d{1,3}\.\d+)\s*$")
pc1, pc2 = st.columns([3, 2])
_rg = st.session_state.pop("_ranker_go", None)   # "Open on the scout map" from the KDWP ranker
if _rg and _rg.get("kka"):
    st.session_state["lake_pick"], st.session_state["lake_hits"] = {"kka": _rg["kka"]}, []
elif _rg:
    st.session_state["lake_q"] = _rg["search"]
q = pc1.text_input("Lake", placeholder="Search a lake (Melvern, Lake Murray SC) or paste GPS",
                   label_visibility="collapsed", key="lake_q")
kka_names = list(LAKES)
kka_pick = pc2.selectbox("KKA lakes", ["2027 KKA lakes…"] + kka_names, label_visibility="collapsed", key="kka_q")
if kka_pick != "2027 KKA lakes…" and st.session_state.get("_kka_last") != kka_pick:
    st.session_state["_kka_last"] = kka_pick
    st.session_state["lake_pick"] = {"kka": kka_pick}
if q and st.session_state.get("_q_last") != q:
    st.session_state["_q_last"] = q
    m_ = _COORD.match(q)
    if m_:
        st.session_state["lake_pick"] = {"name": f"{float(m_.group(1)):.4f}, {float(m_.group(2)):.4f}",
                                         "lat": float(m_.group(1)), "lon": float(m_.group(2)), "zoom": 12}
    else:
        # "Lake Russell SC" / "Murray, South Carolina": let the lookup read the state from the text
        try:
            hits = c_ks_search(q, "")
        except RuntimeError:
            hits = None
        if hits:
            st.session_state["lake_hits"] = hits
            st.session_state["lake_pick"] = hits[0]
        else:
            st.session_state["lake_hits"] = []
            st.warning("Couldn't reach the lake lookup. Try again in a moment." if hits is None else
                       f"No lake called '{q}'. Add the state, like '{q} Kansas', or paste coordinates.")
hits = st.session_state.get("lake_hits") or []
if len(hits) > 1 and st.session_state.get("lake_pick") in hits:
    labels = [h["label"] for h in hits]
    cur = labels.index(st.session_state["lake_pick"]["label"])
    sel = st.selectbox("Not the right one?", labels, index=cur, key="hit_sel")
    if sel != labels[cur]:
        st.session_state["lake_pick"] = hits[labels.index(sel)]
        st.rerun()
lake_name, lake, lake_key = _resolve_lake()
try:   # the link always carries the lake, so a shared link opens on it
    st.query_params.update({"lake": lake_name, "lat": f"{lake['lat']:.5f}", "lon": f"{lake['lon']:.5f}"})
except Exception:
    pass

# ---------- Header: sunflower mark, lake, sunset band ----------
_HDR.markdown(f"""
<div class="hud-header">
    <div class="hud-brand">{_mark_svg(46)}
        <div><div class="hud-sub">THE ATTEMPT // KANSAS LAKE INTEL &amp; WIND SCOUT</div><div class="hud-title">{lake_name}</div></div>
    </div>
    <div class="hud-right">Kansas reservoirs, built for kayaks<br><span style="color:{CYAN};">Live water · wind · {"your graded calls" if OWNER else "what the fish are doing"}</span></div>
</div>{BAND}
""", unsafe_allow_html=True)

def render_about() -> None:
    st.markdown("#### Built for Kansas kayaks, not borrowed from tour coverage")
    st.markdown(
        "The big bass apps are built on pro tournament coverage and work best on famous lakes. "
        "Kansas reservoirs and kayak anglers sit at the edge of that data. Lake Scout starts from Kansas water and your launch.")
    Y, N = '<span class="yes">Yes</span>', '<span class="no">No</span>'
    rows = [
        ("Price", '<b>Free</b> · every tool, no paywall', "Plus $4.99/mo or $39.99/yr; Pro $9.99–19.99/mo or $79.99/yr", "Tiers from $6.99 to $12.99/mo; $12.99–69.99/yr"),
        ("Where its picks come from", "Live government water and weather data, scored for kayaks on the real shoreline",
         "Pro tournament results and satellite clarity; strongest on well-known tournament lakes", "Pro anglers' picks plus AI"),
        ("Live lake level vs conservation pool (USGS)", Y, "Lake hydro and flow", "Not listed"),
        ("Kayak wind rating with your own limits", Y, "Wind effects, not kayak-specific", "Wind overlay on saved spots"),
        ("Wind exposure scored on the real Kansas shoreline", Y, "Wave impacts", N),
        ("Save your own pins, with distance and fetch", "Free (stays on your device)", "Reviewers say no pins or notes", "Saved locations"),
        ("Plain-English lake science and how to protect the fishery", Y, N, N),
        ("Says where every number came from", Y, "Pro intel, not community reports", "Not explained"),
    ]
    html = '<div class="vs-wrap vs"><table><thead><tr><th></th><th>Lake Scout</th><th>Deep Dive</th><th>BassForce</th></tr></thead><tbody>'
    html += "".join(f'<tr><td>{a}</td><td class="us">{b}</td><td>{c}</td><td>{d}</td></tr>' for a, b, c, d in rows)
    html += "</tbody></table></div>"
    st.markdown(html, unsafe_allow_html=True)
    st.caption("Competitor details from their App Store and Google Play listings and Wired2Fish's June 2025 Deep Dive review, checked December 2026. "
               "Prices vary by store and change; check the listing before you quote them.")
    c1, c2, c3 = st.columns(3)
    c1.markdown(f'<div class="hud-card"><div class="hud-label">Made by</div><div style="color:{INK}">A former fisheries biologist who fishes the KKA in a kayak.</div></div>', unsafe_allow_html=True)
    c2.markdown(f'<div class="hud-card"><div class="hud-label">The promise</div><div style="color:{INK}">No pick without its source. No call without a grade.</div></div>', unsafe_allow_html=True)
    c3.markdown(f'<div class="hud-card"><div class="hud-label">Coming</div><div style="color:{INK}">KDWP survey data for every 2027 KKA lake.</div></div>', unsafe_allow_html=True)


SCOUT = "Lake Scout & Ecology"
CARDS = [SCOUT]          # one mobile screen: water + wind, shoreline map, lake science
TRIP, PACK = "Trip & Sonar Log", "Desktop Post Pack"
PAGES = CARDS + ([TRIP, PACK] if OWNER else [])   # owner tabs; the older tools live under Trip & Sonar Log
cur_page = st.session_state.get("page", CARDS[0])
if cur_page not in PAGES:
    cur_page = CARDS[0]
if "_goto" in st.session_state:          # a button asked to jump pages on this run
    _g = st.session_state.pop("_goto")
    st.session_state["nav"], st.session_state["old_tool"] = _g
if st.session_state.get("nav") not in PAGES:
    st.session_state["nav"] = cur_page
nav = (st.segmented_control("Navigation", PAGES, selection_mode="single", label_visibility="collapsed", key="nav")
       if OWNER else SCOUT)   # visitors have one page, so no tab bar
if nav:
    st.session_state["page"] = nav
page = st.session_state.get("page", CARDS[0])
if page not in PAGES:          # owner tabs never render for visitors, even with a stale session value
    page = CARDS[0]

if lake.get("note"):
    st.caption(f"ℹ️ {lake['note']}")

cond = st.session_state.setdefault("cond", {})
intel = get_lake_intel(lake_key)

_HERO = st.container()          # the 3-second verdict sits on top; it's filled once the data is in


def _bg(jobs: dict) -> dict:
    """Run independent fetches at the same time (USGS, Corps, wind, shoreline). Each comes back as its result, or
    None if that source failed. One slow agency never holds up the others, and nothing here throws."""
    if not jobs:
        return {}
    from streamlit.runtime.scriptrunner import add_script_run_ctx, get_script_run_ctx
    ctx = get_script_run_ctx()

    def wrap(fn):
        def run():
            if ctx is not None:
                add_script_run_ctx(threading.current_thread(), ctx)
            try:
                return fn()
            except Exception:
                return None
        return run

    with ThreadPoolExecutor(max_workers=min(8, len(jobs))) as ex:
        futs = {k: ex.submit(wrap(fn)) for k, fn in jobs.items()}
        return {k: f.result() for k, f in futs.items()}


def _bg_start(fn):
    """Start one fetch in the background and return its future (result None on failure)."""
    from streamlit.runtime.scriptrunner import add_script_run_ctx, get_script_run_ctx
    ctx = get_script_run_ctx()

    def run():
        if ctx is not None:
            add_script_run_ctx(threading.current_thread(), ctx)
        try:
            return fn()
        except Exception:
            return None
    ex = ThreadPoolExecutor(max_workers=1)
    fut = ex.submit(run)
    ex.shutdown(wait=False)       # the thread finishes its one job, then exits
    return fut


@st.cache_data(ttl=1800, show_spinner=False)
def c_sci(query_key: tuple, lk: str, _cond: dict):
    """Open-access studies for today's conditions. Cached by the search itself, so the same water reads instantly."""
    return SCI.fetch_open_science(_cond, lk)


# ---------- Shared data stage: every card reads the same conditions, fetched in parallel and cached 30 min ----------
level = flow = None
_IN_SER, _OUT_SER = [], []
lvl_code = site = None
offset = None
wx = None
w = None
_DAM: dict = {}
_SCI_FUT = None
if page in CARDS or (OWNER and page in (TRIP, PACK)):   # the trip log auto-fills from the same live read
    for _k in ("water_level_ft", "water_change_48h", "water_trend", "pool_offset_ft", "gage", "flow_cfs",
               "inflow_cfs", "inflow_d48", "outflow_cfs"):
        cond.pop(_k, None)          # never let the last lake's water numbers show on this one
    _lat, _lon = lake["lat"], lake["lon"]
    _res = USACE.match_reservoir(lake_key, _lat, _lon)
    gauges = lake.get("gauges")
    # Round 1, all at once: nearby USGS gages, the river-network trace (first visit only), wind, Corps, shoreline
    _jobs = {"sites": lambda: c_sites(_lat, _lon), "wx": lambda: c_wx(_lat, _lon)}
    if gauges is None:
        _jobs["gauges"] = lambda: c_gauges(round(_lat, 4), round(_lon, 4))
    if _res:
        _jobs["corps"] = lambda: USACE.corps_reading(_res)
    if not lake.get("statewide"):
        _jobs["shore"] = lambda: fetch_lake_polygons(_lat, _lon, lake_key)   # warms the map's shoreline
    with (st.spinner("Finding this lake's river gauges (first visit only)…") if gauges is None else nullcontext()):
        _got = _bg(_jobs)
    sites = _got.get("sites")
    if sites is None:
        sites = pd.DataFrame(columns=["site_no", "station_nm", "miles"])
    if gauges is None:
        gauges = _got.get("gauges") or {"inflow": [], "lake": [], "outflow": []}
    wx = _got.get("wx")
    # Only a gauge named for a lake/reservoir counts as the lake level; a random creek stage is worse than nothing
    _lakeish = sites[sites["station_nm"].str.contains(r"\bL(?:K|AKE)\b|\bRES", case=False, regex=True)] if not sites.empty else sites
    auto_site = (gauges.get("lake") or [None])[0] or (str(_lakeish.iloc[0]["site_no"]) if not _lakeish.empty else None)
    _chosen = st.session_state.get(f"gage:{lake_key}")
    site = auto_site if _chosen is None else (_chosen or None)
    # Trust the river trace only when it ran through the lake's own gauge; otherwise the lake's
    # center sat in a side arm and the "inflow" is just a creek
    _trusted = bool(gauges.get("lake"))
    _ins = gauges.get("inflow", [])[:2] if _trusted else []
    _outs = gauges.get("outflow", [])[:1] if _trusted else []
    # Round 2, all at once: the lake gauge and the river gauges in and out
    _jobs2 = {f"in{i}": (lambda x=x: c_flow(x)) for i, x in enumerate(_ins)}
    _jobs2.update({f"out{i}": (lambda x=x: c_flow(x)) for i, x in enumerate(_outs)})
    if site:
        _jobs2["iv"] = lambda: c_iv(site)
    _got2 = _bg(_jobs2)
    _ok = lambda f: f is not None and f[0] is not None
    infl = [f for f in (_got2.get(f"in{i}") for i in range(len(_ins))) if _ok(f)]
    outf = [f for f in (_got2.get(f"out{i}") for i in range(len(_outs))) if _ok(f)]
    cond["inflow_cfs"] = sum(f[0] for f in infl) if infl else None
    cond["inflow_d48"] = sum((f[1] or 0) for f in infl) if infl else None
    cond["outflow_cfs"] = outf[0][0] if outf else None
    _IN_SER, _OUT_SER = [f[2] for f in infl], [f[2] for f in outf]   # kept out of cond so locked calls stay small
    series = _got2.get("iv") or {}
    lvl_code = next((c for c in apis.LEVEL_CODES if c in series), None)
    level = series.get(lvl_code) if lvl_code else None
    flow = series.get("00060")
    if level is not None and not level.empty:
        now_lvl = float(level["value"].iloc[-1])
        d48 = E.change_over(level, 48)
        trend = E.water_trend(d48)
        is_elev = lvl_code in ("62614", "62615", "00062")
        offset = now_lvl - lake["pool_ft"] if (is_elev and lake.get("pool_ft")) else None
        if offset is not None and abs(offset) > 30:   # gage isn't on this lake
            offset = None
        wtc = series.get("00010")
        if wtc is not None and not wtc.empty and "water_temp_user" not in st.session_state:
            cond["water_temp_f"] = round(float(wtc["value"].iloc[-1]) * 9 / 5 + 32, 1)
        cond.update(water_level_ft=now_lvl, water_change_48h=d48, water_trend=trend, pool_offset_ft=offset, gage=site,
                    flow_cfs=float(flow["value"].iloc[-1]) if flow is not None and not flow.empty else None)
    if wx is not None and not wx.empty:
        now = pd.Timestamp.now(tz="America/Chicago")
        days = sorted({d for d in wx["time"].dt.date if d >= now.date()})
        c_day, c_hr = st.columns([1, 1.4])
        day = c_day.selectbox("Fishing day", days, format_func=lambda d: d.strftime("%a %b %d"), key="day", label_visibility="collapsed")
        h1, h2 = c_hr.select_slider("On the water", options=list(range(4, 21)), value=(6, 14), key="hours",
                                     format_func=_ampm)
        w = E.wind_window(wx, day, h1, h2)
        sus, gst = float(w["wind_mph"].max()), float(w["gust_mph"].max())
        frm = float(w["wind_from_deg"].median())
        rating = E.wind_rating(sus, gst, (safe_s, safe_g), (grind_s, grind_g))
        dp, ptrend = E.pressure_trend(wx, now)
        _pn = wx[wx["time"] <= now]["pressure_hpa"].dropna()
        cond["pressure_inhg"] = round(float(_pn.iloc[-1]) * 0.02953, 2) if not _pn.empty else None
        cloud = float(w["cloud_pct"].mean())
        cond.update(fish_date=str(day), wind_mph=sus, gust_mph=gst, wind_from_deg=frm, wind_rating=rating,
                    pressure_change_48h=dp, pressure_trend=ptrend, cloud_pct=cloud)
    wtf = float(cond.get("water_temp_f", 58.0))
    sec = float(cond.get("secchi_in", 24.0))
    cond.update(clarity=E.clarity_tag(sec), temp_band=E.temp_tag(wtf))
    st.session_state["_wtf"], st.session_state["_sec"] = wtf, sec
    # Corps of Engineers pool, inflow and dam release (already fetched above; USGS fills any gap)
    try:
        _DAM = USACE.dam_flow(lake_key, _lat, _lon, {k: cond.get(k) for k in (
            "water_level_ft", "pool_offset_ft", "inflow_cfs", "inflow_d48", "outflow_cfs")})
    except Exception:
        _DAM = {}
    for _k in ("pool_offset_ft", "inflow_cfs", "inflow_d48", "outflow_cfs"):
        if _DAM.get(_k) is not None:
            cond[_k] = _DAM[_k]
    if offset is None and _DAM.get("pool_offset_ft") is not None:
        offset = _DAM["pool_offset_ft"]
    if cond.get("water_change_48h") is None and _DAM.get("elev_d48") is not None:   # Corps-only lakes get a trend too
        cond["water_change_48h"] = _DAM["elev_d48"]
        cond["water_trend"] = E.water_trend(_DAM["elev_d48"])
    # Start the open-research search now, in the background, so the Water Physics tab has it ready
    if page in CARDS:
        _SCI_KEY, _sci_cond = SCI.science_query(cond, lake_key), dict(cond)
        _SCI_FUT = (_SCI_KEY, _bg_start(lambda: c_sci(_SCI_KEY, lake_key, _sci_cond)))

def _section(title: str, sub: str) -> None:
    st.markdown(f'<div style="margin:18px 0 6px"><div class="hud-sub">{sub}</div>'
                f'<div style="font:800 20px/1.2 Montserrat,sans-serif;color:{INK}">{title}</div></div>', unsafe_allow_html=True)


# ======================= 3-SECOND LAKE VERDICT (top of Lake Scout) =======================
_RCOL = {"Safe": GREEN, "Chop": AMBER, "Small-Craft Grind": RED}
if page == SCOUT:
    with _HERO.container(border=True):
        if w is not None:
            _rt = cond["wind_rating"]
            _wc = _RCOL[_rt]
            _hh = st.session_state.get("hours", (6, 14))
            _wline = f'{cond["wind_mph"]:.0f} mph from the {E.compass(cond["wind_from_deg"])}, gusts {cond["gust_mph"]:.0f}'
            _when = f'{st.session_state["day"].strftime("%a %b %d")} · {_ampm(_hh[0])}–{_ampm(_hh[1])}'
            _verdict = {"Safe": "Good kayak day.", "Chop": "Fishable. Pick protected water.",
                        "Small-Craft Grind": "Rough for a kayak. Think hard before you launch."}[_rt]
        else:
            _rt, _wc, _wline, _when, _verdict = "—", MUTED, "Forecast not loading. Try again in a minute.", "", ""
        if offset is not None:
            _pool = f"{offset:+.1f} ft"
            _psub = "vs normal pool"
            if cond.get("water_change_48h") is not None and cond.get("water_trend"):
                _psub += f" · {cond['water_trend']} {abs(cond['water_change_48h']):.1f} ft in 48 h"
        elif level is not None and not level.empty:
            _pool, _psub = f"{cond['water_level_ft']:,.1f} ft", "gauge reading (no normal-pool value)"
        elif lake.get("statewide"):
            _pool, _psub = "—", "search a State Fishing Lake above"
        else:
            _pool, _psub = "—", "no lake-level gauge here"
        if _DAM.get("outflow_cfs") is not None:
            _hci = USACE.current_index(_DAM.get("outflow_cfs"), _DAM.get("inflow_cfs"), _DAM.get("inflow_d48"))
            _dam, _dsub = _hci["label"], f"{_DAM['outflow_cfs']:,.0f} cfs leaving the dam"
            _dc = {"Dead Slack": CYAN, "Moderate Pull": AMBER, "Heavy Release": RED}.get(_dam, MUTED)
        else:
            _dam, _dsub, _dc = "—", "no dam release reading", MUTED
        _tile = lambda lab, big, sub, col: (
            f'<div style="background:{BG};border-radius:10px;padding:9px 10px;min-width:0">'
            f'<div class="hud-label">{lab}</div><div style="font:800 clamp(15px,4.4vw,26px)/1.1 Montserrat,sans-serif;color:{col};overflow-wrap:normal;hyphens:none">{big}</div>'
            f'<div style="font-size:13px;color:{MUTED};margin-top:3px">{sub}</div></div>')
        _extra = ""
        if w is not None:
            _cc = cond.get("cloud_pct") or 0
            _sky = "☀️ Sunny" if _cc < 25 else "🌤️ Mostly sunny" if _cc < 50 else "⛅ Partly cloudy" if _cc < 75 else "☁️ Overcast"
            _press = {"falling": "pressure falling (weather coming)", "rising": "pressure rising (after a front)",
                      "steady": "pressure steady"}.get(cond.get("pressure_trend") or "", "")
            _extra = f"{_sky} · air {w['air_f'].min():.0f}–{w['air_f'].max():.0f}°F" + (f" · {_press}" if _press else "")
        st.markdown(f"""
        <div class="hud-label">3-SECOND LAKE VERDICT{(" · " + _when) if _when else ""}</div>
        <div style="font:800 clamp(22px,5.5vw,30px)/1.1 Montserrat,sans-serif;color:{INK};margin:2px 0 10px">{lake_name}</div>
        <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px">
          <div style="background:{_wc};border-radius:10px;padding:9px 10px;color:#0E1117;min-width:0">
            <div style="font:700 12px Montserrat,sans-serif;opacity:.8">KAYAK WIND</div>
            <div style="font:800 clamp(15px,4.4vw,26px)/1.1 Montserrat,sans-serif;overflow-wrap:normal;hyphens:none">{_rt.upper()}</div>
            <div style="font-size:13px;font-weight:600;margin-top:3px">{_wline}</div></div>
          {_tile("POOL", _pool, _psub, INK if offset is None else (CYAN if offset >= 0 else AMBER))}
          {_tile("DAM CURRENT", _dam, _dsub, _dc)}
        </div>
        <div style="font-size:15px;color:{INK};margin-top:10px">{_verdict} <span style="color:{MUTED};font-size:13px">{_extra}</span></div>
        """, unsafe_allow_html=True)
        if w is not None:
            _hrs = "".join(
                f'<div style="flex:1;min-width:0;text-align:center"><div style="height:34px;border-radius:6px;background:'
                f'{_RCOL[E.wind_rating(float(r.wind_mph), float(r.gust_mph), (safe_s, safe_g), (grind_s, grind_g))]};'
                f'display:flex;align-items:center;justify-content:center;font:800 12px Montserrat,sans-serif;color:#0E1117">{r.wind_mph:.0f}</div>'
                f'<div style="font-size:10.5px;color:{MUTED};margin-top:2px">{r.time.strftime("%-I%p").lower()}</div></div>'
                for r in w.itertuples())
            st.markdown(f'<div class="hud-label" style="margin-top:10px">Hour by hour: wind (mph)</div>'
                        f'<div style="display:flex;gap:3px">{_hrs}</div>', unsafe_allow_html=True)


# ======================= SIMULATOR: what-if lake physics =======================
SIM = False
view = cond           # what the map and the science read: today's conditions, or the simulated ones
_PTS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
if page == SCOUT:      # free for everyone
    with st.container(border=True):
        SIM = st.toggle("🧪 Simulate conditions (what-if)", key="sim_on",
                        help="Move the water level, wind and temperature and watch the wave map and the lake science change. "
                             "Nothing you simulate is saved or logged.")
        if SIM:
            _clamp = lambda v, lo, hi: max(lo, min(hi, v))
            _o0 = round(_clamp(float(cond.get("pool_offset_ft") or 0.0), -4.0, 4.0) * 2) / 2
            _w0 = int(_clamp(round(float(cond.get("wind_mph") or 10)), 0, 30))
            _d0 = _PTS[int(((float(cond.get("wind_from_deg") or 180) + 11.25) % 360) // 22.5)]
            _t0 = int(_clamp(round(float(cond.get("water_temp_f") or 65)), 40, 90))
            s1, s2 = st.columns(2)
            sim_off = s1.slider("Pool offset (ft vs normal)", -4.0, 4.0, _o0, 0.5, key="sim_off")
            sim_wt = s1.slider("Water temp (°F)", 40, 90, _t0, 1, key="sim_wt")
            sim_mph = s2.slider("Wind speed (mph)", 0, 30, _w0, 1, key="sim_mph")
            sim_dir = s2.select_slider("Wind from", _PTS, value=_d0, key="sim_dir")
            sim_deg = _PTS.index(sim_dir) * 22.5
            view = {**cond, "pool_offset_ft": sim_off, "water_temp_f": float(sim_wt), "wind_mph": float(sim_mph),
                    "gust_mph": float(sim_mph) * 1.4, "wind_from_deg": sim_deg, "water_trend": None,
                    "water_change_48h": None, "temp_band": E.temp_tag(float(sim_wt))}
            st.markdown(f'<div class="hud-card" style="padding:10px 14px;border-left:4px solid {PETAL};font-size:14.5px;color:{INK}">'
                        f'🧪 <b>Simulation on:</b> {sim_mph} mph from the {sim_dir}, pool {sim_off:+.1f} ft, water {sim_wt}°F. '
                        'The wave map and the lake science below show this, not today. The shoreline outline is the '
                        'mapped lake, so the pool slider changes the ecology read, not the map\'s edges.</div>',
                        unsafe_allow_html=True)

# ---------- Source status: one calm line per slow or offline source, never a traceback ----------
if page == SCOUT:
    _watch = {"usgs", "meteo"} | ({"usace"} if USACE.match_reservoir(lake_key, lake["lat"], lake["lon"]) else set()) \
        | (set() if lake.get("statewide") else {"nhd"}) | ({"db"} if OWNER else set())
    for _n in RES.notices(sources=_watch):
        _HERO.caption("⚠️ " + _n)

# ======================= THE THREE TABS (progressive disclosure: one thing per screen) =======================
T1 = T2 = T3 = None
if page == SCOUT:
    T1, T2, T3 = st.tabs(["🌊 Shoreline Wind & Launches", "🔬 Water Physics & Ecology", "📊 KS Biologist Ranker"])

# ----- The 5:00 AM Starting Point: public wind, shoreline, ramps, pool and water temp only. No waypoints. -----
def _starting_point_card(lake: dict, lake_key: str, view: dict, ramps_dict: dict) -> None:
    _section("5:00 AM Starting Point", "PUBLIC DATA ONLY · WIND · POOL · WATER TEMP")
    w = None
    if not SIM:
        w = SP.wind_at(wx, st.session_state.get("day"), 5)
    if w is None and view.get("wind_from_deg") is not None and view.get("wind_mph") is not None:
        w = {"mph": float(view["wind_mph"]), "gust": float(view.get("gust_mph") or view["wind_mph"]),
             "from_deg": float(view["wind_from_deg"])}
    if w is None:
        st.caption("No wind forecast right now, so there is no starting point to call. Check back when the forecast loads.")
        return
    try:
        outers, inners = fetch_lake_polygons(lake["lat"], lake["lon"], lake_key)
    except Exception:
        outers, inners = [], []
    temp = view.get("water_temp_f")
    pool = view.get("pool_offset_ft") if SIM else offset
    rating = E.wind_rating(w["mph"], w["gust"], (safe_s, safe_g), (grind_s, grind_g))
    when = "What-if wind" if SIM else (st.session_state["day"].strftime("%a %b %d") + " · 5:00 AM"
                                       if st.session_state.get("day") else "5:00 AM")
    rcol = {"Safe": GREEN, "Chop": AMBER}.get(rating, RED)
    _mon = (st.session_state.get("day") or date.today()).month
    temp_txt = f"~{SP.TYPICAL_TEMP_F[_mon]}°F (seasonal typical)" if temp is None else f"{float(temp):.0f}°F"
    lo_ft, hi_ft, why = SP.depth_zone(temp, pool, st.session_state.get("day") or date.today())
    st.markdown(f'<div class="hud-card" style="border-left:4px solid {rcol};font-size:14.5px;color:{INK}">'
                f'<b>{when}</b>: {w["mph"]:.0f} mph from the {E.compass(w["from_deg"])} (gusts {w["gust"]:.0f}) · '
                f'<b style="color:{rcol}">{rating}</b> · pool {"n/a" if pool is None else f"{float(pool):+.1f} ft"} · '
                f'water {temp_txt} · start <b>{lo_ft}–{hi_ft} ft</b></div>',
                unsafe_allow_html=True)
    if rating == "Small-Craft Grind":
        st.warning("Small-craft wind at 5 AM. Only calm (emerald) banks are listed. Staying home is a legitimate call.")
    if not outers:
        st.caption("The lake's mapped shoreline isn't loaded (statewide view, or the USGS map service is down), "
                   "so ramps and zones can't be ranked yet.")
        return
    ramps = SP.best_ramps(ramps_dict, w["from_deg"], w["mph"], outers, inners, point_fetch_mi) if ramps_dict else []
    best = ramps[0] if ramps else None
    if best:
        _bl = fetch_label(best["fetch_mi"], w["mph"])
        _bc = {"Sheltered": GREEN, "Light ripple": GREEN, "Chop": AMBER}.get(_bl, RED)
        st.markdown(f'<div class="hud-card" style="border-left:4px solid {_bc};color:{INK}">'
                    f'<div class="hud-label" style="color:{_bc}">BEST SAFE LAUNCH</div>'
                    f'<div style="font-weight:700;font-size:16px">🚩 {_esc(best["name"])} · <span style="color:{_bc}">{_bl}</span></div>'
                    f'<div style="font-size:13.5px;color:{MUTED}">{w["mph"]:.0f} mph {E.compass(w["from_deg"])} wind crosses '
                    f'{best["fetch_mi"]:.2f} mi of water to reach the ramp · est. waves {best["wave_ft"]:.1f} ft at the ramp. '
                    f'Public ramp; KKA allows no portaging.</div>'
                    f'<a href="{best["url"]}" target="_blank" rel="noopener" style="color:{CYAN};font-weight:700">📍 Directions in Google Maps</a></div>',
                    unsafe_allow_html=True)
        if len(ramps) > 1:
            st.caption("Next most sheltered: " + " · ".join(f"{_esc(r['name'])} ({r['fetch_mi']:.2f} mi fetch)" for r in ramps[1:3]))
    else:
        st.caption("No public ramps saved for this lake yet, so no launch to rank.")
    try:
        res = shore_exposure(outers, inners, w["from_deg"], w["mph"], ("sp", lake_key, round(w["from_deg"]), round(w["mph"], 1)))
    except Exception:
        res = {"n": 0}
    zs = SP.zones(res, temp, pool, safe_only=(rating == "Small-Craft Grind"),
                  today=st.session_state.get("day") or date.today(), ref=(best["lat"], best["lon"]) if best else None)
    if not zs:
        st.caption("No shoreline zone is safe enough to call at this wind.")
        return
    cols = st.columns(len(zs))
    for i, (col, z) in enumerate(zip(cols, zs), 1):
        zc = GREEN if z["cls"] == "calm" else AMBER
        far = (f' · {z["from_ramp_mi"]:.1f} mi {z["from_ramp_dir"]} of the ramp' if z.get("from_ramp_mi") is not None else "")
        col.markdown(f'<div class="hud-card" style="border-left:4px solid {zc};padding:10px 12px;color:{INK}">'
                     f'<div class="hud-label" style="color:{zc}">ZONE {i}</div>'
                     f'<div style="font-weight:700;font-size:14px">{z["title"]}</div>'
                     f'<div style="font-size:12px;color:{CYAN};margin:2px 0">Waves {z["waves"]} · {z["depth"][0]}–{z["depth"][1]} ft'
                     f' · {z["length_mi"]:.1f} mi of bank{far}</div>'
                     f'<a href="{z["url"]}" target="_blank" rel="noopener" style="color:{CYAN};font-size:12px">📍 Map it</a></div>',
                     unsafe_allow_html=True)
    st.caption(why + " Built from the public forecast, the USGS shoreline, USGS/Corps pool level and general seasonal bass "
               "behaviour: a starting hypothesis, not a guarantee. Wind at the ramp is the lake forecast plus that ramp's fetch.")


# ----- Tab 1: Shoreline Wind & Launches -----
@st.fragment
def _tab_shoreline() -> None:
    """Map, ramps, pins, outline and the 72-hour planner. A ramp tap, pin or slider here reruns only this tab."""
    # ======================= B: SHORELINE WAVE EXPOSURE MAP =======================
    if page == SCOUT and lake.get("statewide"):
        with st.container(border=True):
            _section("Where do I go?", "SHORELINE WAVE EXPOSURE")
            st.info("This event can be on any Kansas State Fishing Lake. Search the lake by name in the box at the top "
                    "(for example, 'Butler State Fishing Lake') to load its wind map, ramps and water.")
    elif page == SCOUT:
        with st.container(border=True):
            _section("Where do I go?", "SHORELINE WAVE EXPOSURE · GREEN = CALM · RED = BLOWN OUT")
            if OWNER:
                wps = db.frame(eng, db.waypoints)
                wps = wps[wps["lake"] == lake_key] if not wps.empty else wps
            else:
                _mine = [w for w in st.session_state.get("public_wps", []) if w["lake"] == lake_key]
                wps = pd.DataFrame(_mine, columns=["lake", "name", "lat", "lon", "structure", "substrate", "depth_ft", "notes", "created"])

            ramps_dict = get_ramps_for_lake(lake_key)

            if view.get("wind_from_deg") is not None and view.get("wind_mph"):
                st.markdown(f'<div class="hud-card" style="padding:12px 16px;font-size:15px;color:{INK}">{wind_note(view["wind_from_deg"], view["wind_mph"]).split(" Green bank")[0]}</div>', unsafe_allow_html=True)
            elif SIM:
                st.caption("Flat calm: no wind, no wave exposure to map.")
            c1, c2 = st.columns([1, 1.3])
            # Phones: the map starts still, so a thumb scrolls straight past it. Pan mode turns on drag and pinch zoom.
            pan = c2.toggle("Interactive Map Pan", value=False, key="map_pan",
                            help="Off: the map stays put and the page scrolls smoothly past it. On: drag and pinch to move and zoom.")
            # Pins are free: visitors' pins live in this browser session only; the owner's go to the database
            pinning = c1.toggle("📍 Tap the map to pin", value=False, key="map_pin",
                                help="On: a tap on the map drops your launch pin or a waypoint. Off: taps do nothing, "
                                     "so moving around the map never reloads the page.")
            mode = (c1.segmented_control("Tap the map to", ["Pin launch", "Drop waypoint"], default="Pin launch",
                                         selection_mode="single", label_visibility="collapsed") or "Pin launch") if pinning else None
            # 1-click public ramps: tap one and see how exposed it is to today's wind
            if ramps_dict:
                with st.container(key="ramp_box"):     # the CSS lets these wrap onto lines on a phone
                    picked_ramp = st.pills("Public launch ramps: tap one to check its wind", list(ramps_dict), selection_mode="single",
                                           key=f"ramp_pick:{lake_key}")
                if picked_ramp and st.session_state.get(f"_ramp_last:{lake_key}") != picked_ramp:
                    st.session_state[f"_ramp_last:{lake_key}"] = picked_ramp
                    st.session_state[f"ramp:{lake_key}"] = ramps_dict[picked_ramp]
                st.caption("KKA rule: no portaging. Launch from a legal public ramp like these.")
            else:
                st.caption("No public ramps saved for this lake yet." + (" Tap the map to pin your launch." if can("pins") else ""))

            show_ring = c2.checkbox("Show range ring", value=False)
            radius = c2.select_slider("Range (mi)", [1.0, 1.5, 2.0, 3.0, 4.0, 5.0], value=3.0, label_visibility="collapsed") if show_ring else 3.0
            ramp = st.session_state.get(f"ramp:{lake_key}")
            if ramp and view.get("wind_from_deg") is not None:
                _rname = next((k for k, v in ramps_dict.items() if tuple(v) == tuple(ramp)), "Your launch pin")
                try:
                    _ro, _ri = fetch_lake_polygons(lake["lat"], lake["lon"], lake_key)
                except Exception:
                    _ro, _ri = [], []
                if _ro:
                    _rmph = float(view.get("wind_mph") or 0)
                    _rf = point_fetch_mi(ramp[0], ramp[1], view["wind_from_deg"], _ro, _ri)
                    _rl = fetch_label(_rf, _rmph)
                    _rcol = {"Sheltered": GREEN, "Light ripple": GREEN, "Chop": AMBER}.get(_rl, RED)
                    st.markdown(f'<div class="hud-card" style="border-left:4px solid {_rcol};font-size:15px;color:{INK}">'
                                f'🚩 <b>{_rname}</b>: <b style="color:{_rcol}">{_rl}</b> · a {view["wind_mph"]:.0f} mph '
                                f'{E.compass(view["wind_from_deg"])} wind crosses {_rf:.2f} mi of open water before it reaches this ramp.'
                                + (" <span style=\"color:" + MUTED + "\">On tournament day it has to be a legal public ramp: KKA allows no portaging.</span>"
                                   if _rname == "Your launch pin" else "") + '</div>',
                                unsafe_allow_html=True)


            m = build_map(
                (lake["lat"], lake["lon"]),
                lake["zoom"],
                ramp,
                radius,
                view.get("wind_from_deg"),
                view.get("wind_mph"),
                wps,
                show_range=show_ring,
                lake_name=lake_key,
                interactive=pan,
            )
            # The map only talks back to Python while pinning is on: otherwise a tap, pan or zoom never reruns the page.
            out = st_folium(m, height=360, use_container_width=True, returned_objects=["last_clicked"] if pinning else [],
                            key=f"map:{lake_key}:{'pan' if pan else 'still'}")
            click = (out or {}).get("last_clicked") if pinning else None

            if pinning and click and st.session_state.get("last_click") != click:
                st.session_state["last_click"] = click
                if mode == "Pin launch":
                    st.session_state[f"ramp:{lake_key}"] = (click["lat"], click["lng"])
                    st.rerun()
                else:
                    st.session_state["pending_wp"] = (click["lat"], click["lng"])

            _starting_point_card(lake, lake_key, view, ramps_dict)

            pend = st.session_state.get("pending_wp")
            if mode == "Drop waypoint" and pend:
                with st.form("wp", clear_on_submit=True):
                    st.markdown(f"**New Waypoint** · `{pend[0]:.5f}, {pend[1]:.5f}`")
                    (a, b), (c, d) = st.columns(2), st.columns(2)   # 2 x 2: nothing truncates on a phone
                    nm = a.text_input("Spot Name", placeholder="North Point Ledge")
                    stc = b.selectbox("Structure", E.STRUCTURES)
                    sub = c.selectbox("Bottom", E.SUBSTRATES)
                    dep = d.number_input("Depth (ft)", 0.0, 120.0, 8.0, 0.5)
                    nt = st.text_input("Notes")
                    if st.form_submit_button("Save Waypoint", type="primary"):
                        row = dict(lake=lake_key, name=nm, lat=pend[0], lon=pend[1], structure=stc,
                                   substrate=sub, depth_ft=dep or None, notes=nt, created=db.now_iso())
                        if OWNER:
                            db.add(eng, db.waypoints, row)
                        else:  # visitors never write to the database
                            st.session_state.setdefault("public_wps", []).append(row)
                        st.session_state.pop("pending_wp", None)
                        st.rerun()

            if can("pins") and not wps.empty:
                st.markdown("#### Your pins: distance and fetch")
                st.caption("Fetch = open water the wind crosses before it reaches the pin. Longer fetch, bigger waves. "
                           + ("" if OWNER else "These pins stay in this browser tab only; nothing is saved on the server."))
                try:
                    _po, _pi = fetch_lake_polygons(lake["lat"], lake["lon"], lake_key)
                except Exception:
                    _po, _pi = [], []
                _frm, _mph = view.get("wind_from_deg"), float(view.get("wind_mph") or 0)
                _ref = ramp or (lake["lat"], lake["lon"])
                _rows = []
                for r_ in wps.itertuples():
                    d_, b_ = distance_mi(_ref, (r_.lat, r_.lon))
                    f_ = point_fetch_mi(r_.lat, r_.lon, _frm, _po, _pi) if (_frm is not None and _po) else None
                    _rows.append({"Pin": r_.name or "(unnamed)",
                                  f"From {'launch' if ramp else 'lake center'} (mi)": round(d_, 2),
                                  "Heading": f"{b_:.0f}° {E.compass(b_)}",
                                  "Fetch now (mi)": f_,
                                  "Waves now": fetch_label(f_, _mph) if f_ is not None else "—",
                                  "Structure": r_.structure, "Depth (ft)": r_.depth_ft, "Notes": r_.notes})
                st.dataframe(pd.DataFrame(_rows), hide_index=True, width="stretch")

            # ---------- Transparent lake outline for CapCut / Instagram ----------
            # Shown right here with a Share / Save button (the phone's share sheet) instead of a download that, inside
            # Instagram's or TikTok's browser, opens the picture in place of the app and loses the page.
            st.markdown('<div class="hud-label" style="margin-top:6px">Transparent lake outline</div>', unsafe_allow_html=True)
            o_col = st.radio("Outline color", list(OUTLINE_COLORS), horizontal=True, key="outline_col")
            try:
                _png = c_outline(lake["lat"], lake["lon"], lake_key, OUTLINE_COLORS[o_col])
            except Exception:
                _png = None
            if _png:
                _fn = f"{re.sub(r'[^A-Za-z0-9]+', '_', lake_key).strip('_')}_outline_{o_col.split()[-1].lower()}.png"
                components.html(SHARE.outline_share_html(_png, _fn, f"{lake_key} outline"), height=170)
            else:
                st.caption("Lake outline isn't available right now (the shoreline map didn't load).")

            # ---------- 7:00 PM tournament-eve cutoff card ----------
            _ck = f"cutoff:{lake_key}"
            if can("cutoff_card") and not SIM and st.button("🕖 Freeze 7:00 PM Cutoff Card", width="stretch",
                         help="2027 KKA pre-fishing ends at 7:00 PM the evening before the event. Freeze tonight's read."):
                _pk = calm_pockets((lake["lat"], lake["lon"]), lake_key, cond.get("wind_from_deg"), cond.get("wind_mph"), ramp=ramp)
                st.session_state[_ck] = dict(
                    frozen=pd.Timestamp.now(tz="America/Chicago"), key=lake_key, offset=cond.get("pool_offset_ft"),
                    level=cond.get("water_level_ft"), trend=cond.get("water_trend"), d48=cond.get("water_change_48h"),
                    day=st.session_state.get("day"), hours=st.session_state.get("hours"), wind=cond.get("wind_mph"),
                    gust=cond.get("gust_mph"), frm=cond.get("wind_from_deg"), rating=cond.get("wind_rating"),
                    pockets=[dict(p_) for p_ in _pk], shift=_wind_shift(w))
            _cut = st.session_state.get(_ck) if can("cutoff_card") else None
            if _cut:
                st.markdown(cutoff_card_html(lake_name, _cut), unsafe_allow_html=True)
                if PHONE:   # a download in a home-screen app replaces the app with no way back
                    components.html(SHARE.text_share_html(cutoff_card_md(lake_name, _cut),
                                                          f"cutoff_{re.sub(r'[^A-Za-z0-9]+', '_', lake_key).strip('_')}.md",
                                                          f"7:00 PM cutoff card · {lake_name}"), height=86)
                else:
                    st.download_button("⬇️ Save cutoff card (.md)", cutoff_card_md(lake_name, _cut),
                                       f"cutoff_{re.sub(r'[^A-Za-z0-9]+', '_', lake_key).strip('_')}.md", "text/markdown",
                                       on_click="ignore")



    # ======================= A2: 72-HOUR LAUNCH PLANNER =======================
    if page == SCOUT and can("launch_planner") and wx is not None and not wx.empty:
        with st.container(border=True):
            _section("72-hour launch planner", "WIND WINDOWS · RAMP EXPOSURE")
            _now = pd.Timestamp.now(tz="America/Chicago").floor("h")
            h72 = wx[(wx["time"] >= _now) & (wx["time"] < _now + pd.Timedelta(hours=72))].copy()
            _lim = ((safe_s, safe_g), (grind_s, grind_g))
            h72["rating"] = [E.wind_rating(float(a_), float(b_), *_lim) for a_, b_ in zip(h72["wind_mph"], h72["gust_mph"])]
            _RC = {"Safe": GREEN, "Chop": AMBER, "Small-Craft Grind": RED}
            _day_rows = []
            for d_, g_ in h72[(h72["time"].dt.hour >= 5) & (h72["time"].dt.hour <= 20)].groupby(h72["time"].dt.date):
                cells = "".join(f'<div title="{r.time.strftime("%-I%p").lower()} · {r.wind_mph:.0f} mph, gusts {r.gust_mph:.0f}" '
                                f'style="flex:1;min-width:0;height:26px;border-radius:4px;background:{_RC[r.rating]};font:700 10px Montserrat,sans-serif;'
                                f'color:#2e2a38;display:flex;align-items:center;justify-content:center">{r.wind_mph:.0f}</div>'
                                for r in g_.itertuples())
                _day_rows.append(f'<div style="display:flex;gap:6px;align-items:center;margin:4px 0"><div style="width:64px;font-size:12px;color:{MUTED}">'
                                 f'{pd.Timestamp(d_).strftime("%a %d")}</div><div style="display:flex;gap:3px;flex:1">{cells}</div></div>')
            st.markdown(f'<div class="hud-card" style="padding:12px 14px"><div class="hud-label">Daylight wind by hour (mph) · '
                        f'green safe · amber chop · red grind (your limits)</div>{"".join(_day_rows)}</div>', unsafe_allow_html=True)
            # Safe launch windows: 2+ daylight hours in a row inside your limits
            _wins, _run = [], []
            for r in h72.itertuples():
                ok = r.rating == "Safe" and 5 <= r.time.hour <= 20
                if ok and _run and (r.time - _run[-1].time) == pd.Timedelta(hours=1):
                    _run.append(r)
                else:
                    if len(_run) >= 2:
                        _wins.append(_run)
                    _run = [r] if ok else []
            if len(_run) >= 2:
                _wins.append(_run)
            _launches = dict(get_ramps_for_lake(lake_key))
            _pin = st.session_state.get(f"ramp:{lake_key}")
            if _pin and tuple(_pin) not in [tuple(v) for v in _launches.values()]:
                _launches["Your launch pin"] = tuple(_pin)
            try:
                _po, _pi = fetch_lake_polygons(lake["lat"], lake["lon"], lake_key) if not lake.get("statewide") else ([], [])
            except Exception:
                _po, _pi = [], []
            if not _wins:
                st.caption("No 2-hour-plus safe daylight windows in the next 72 hours with your wind limits.")
            else:
                _rows = []
                for run in _wins[:8]:
                    mph = sum(r.wind_mph for r in run) / len(run)
                    frm = run[len(run) // 2].wind_from_deg
                    row = {"Window": f"{run[0].time.strftime('%a %b %d')} · {_ampm(run[0].time.hour)}–{_ampm(run[-1].time.hour + 1)}",
                           "Wind": f"{mph:.0f} mph {E.compass(frm)}, gusts {max(r.gust_mph for r in run):.0f}"}
                    for nm, (la, lo) in list(_launches.items())[:4]:
                        f_ = point_fetch_mi(la, lo, frm, _po, _pi) if _po else None
                        row[nm] = f"{fetch_label(f_, mph)} · {f_:.2f} mi fetch" if f_ is not None else "—"
                    _rows.append(row)
                st.dataframe(pd.DataFrame(_rows), hide_index=True, width="stretch")
                st.caption("Ramp columns: how much open water the wind crosses before it reaches that ramp. "
                           "Short fetch = calmer launch and landing." if _launches else
                           "Pick a ramp or pin your launch on the map to see how exposed it is in each window.")


if page == SCOUT:
    with T1:
        _tab_shoreline()


# ----- Tab 2: Water Physics & Ecology -----
@st.fragment
def _tab_water() -> None:
    """Live water, dam flow, lake science and studies. Its widgets rerun only this tab."""
    # ======================= LIVE WATER: USGS + CORPS =======================
    if page == SCOUT:
        with st.container(border=True):
            _section("Live water", "USGS + CORPS OF ENGINEERS · POOL · INFLOW · DAM RELEASE")
            _src = (_DAM or {}).get("source", {})
            _tag = lambda k: f" ({_src[k]})" if _src.get(k) else ""
            _out = cond.get("outflow_cfs") if cond.get("outflow_cfs") is not None else cond.get("flow_cfs")
            _t = lambda lab, big, sub: (f'<div style="background:{BG};border:1px solid {BORDER};border-radius:10px;padding:9px 11px;min-width:0">'
                            f'<div class="hud-label">{lab}</div><div style="font:800 22px/1.15 Montserrat,sans-serif;color:{INK}">{big}</div>'
                            f'<div style="font-size:12.5px;color:{MUTED};margin-top:2px">{sub}</div></div>')
            st.markdown('<div class="ff-tiles">' + "".join([
                _t("POOL VS NORMAL" + _tag("pool_offset_ft"), f"{offset:+.1f} ft" if offset is not None else "—",
                   f"{cond['water_change_48h']:+.1f} ft in 48 h" if cond.get("water_change_48h") is not None else "&nbsp;"),
                _t("INFLOW" + _tag("inflow_cfs"), f"{cond['inflow_cfs']:,.0f} cfs" if cond.get("inflow_cfs") is not None else "—",
                   f"{cond['inflow_d48']:+,.0f} cfs in 48 h" if cond.get("inflow_d48") is not None else "&nbsp;"),
                _t("DAM RELEASE" + _tag("outflow_cfs"), f"{_out:,.0f} cfs" if _out is not None else "—", "&nbsp;"),
                _t("WATER TEMP", f"{float(cond.get('water_temp_f', 58.0)):.0f}°F",
                   "USGS gauge" if (cond.get("water_temp_f") is not None and "water_temp_user" not in st.session_state and cond.get("gage")) else "set it under the lake science"),
            ]) + "</div>", unsafe_allow_html=True)
            if not _src and cond.get("water_level_ft") is None and _out is None:
                st.caption("No live water readings for this lake right now. Wind and the shoreline map still work.")
            # The log earns its keep here: your own record in conditions like today's (owner only)
            if OWNER and w is not None:
                try:
                    _calls = db.frame(eng, db.calls)
                    _g = _calls[_calls["held"].notna()] if not _calls.empty else _calls
                    _today = set(E.build_tags(cond))
                    _like = _g[_g["tags"].fillna("").apply(lambda t: len(_today & set(t.split(","))) >= 2)] if not _g.empty else _g
                    if len(_like):
                        st.markdown(f'<div class="hud-card" style="font-size:15px;color:{INK}">📓 <b>Your record in days like this:</b> '
                                    f'{int(_like["held"].astype(bool).sum())} of {len(_like)} calls held · best bait: {_like.iloc[0]["bait"]}</div>',
                                    unsafe_allow_html=True)
                    else:
                        st.caption("📓 Your record in days like this shows up here once you've graded a few calls.")
                except Exception:
                    pass
            if wx is not None and not wx.empty and st.toggle("Show the charts (wind, river in/out, lake level)"):
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=wx["time"], y=wx["gust_mph"], name="Gusts", line=dict(color=RED, width=1.2, dash="dot")))
                fig.add_trace(go.Scatter(x=wx["time"], y=wx["wind_mph"], name="Wind", fill="tozeroy",
                                         fillcolor="rgba(245, 165, 36, 0.14)", line=dict(color=AMBER, width=2.5)))
                fig.add_hline(y=safe_s, line_color=GREEN, line_dash="dot")
                fig.add_hline(y=grind_s, line_color=RED, line_dash="dot")
                fig.add_vline(x=pd.Timestamp.now(tz="America/Chicago"), line_color=MUTED)
                st.plotly_chart(style_chart(fig, 220), width="stretch")
                if _IN_SER or _OUT_SER:
                    fig3 = go.Figure()
                    for i_, ser in enumerate(_IN_SER):
                        fig3.add_trace(go.Scatter(x=ser["time"], y=ser["value"], name="Inflow" if i_ == 0 else f"Inflow {i_ + 1}", line=dict(color=GREEN, width=2.5)))
                    for ser in _OUT_SER:
                        fig3.add_trace(go.Scatter(x=ser["time"], y=ser["value"], name="Outflow (dam)", line=dict(color=AMBER, width=2.5)))
                    fig3.update_layout(title=dict(text="River in vs dam out (cfs, USGS)", font=dict(size=13)))
                    st.plotly_chart(style_chart(fig3, 220), width="stretch")
                if level is not None and not level.empty:
                    fig2 = go.Figure(go.Scatter(x=level["time"], y=level["value"], line=dict(color=CYAN, width=2.5), name="Lake level (ft)"))
                    if offset is not None and lake.get("pool_ft"):
                        fig2.add_hline(y=lake["pool_ft"], line_dash="dot", line_color=AMBER, annotation_text="Normal pool")
                    st.plotly_chart(style_chart(fig2, 200), width="stretch")
            if not lake.get("statewide"):
                with st.expander("Change the USGS gage"):
                    if sites is None or sites.empty:
                        st.caption("No USGS gages found near this lake.")
                    else:
                        NONE = "No lake gauge (don't show a level)"
                        opts = [NONE] + [f"{r.site_no} · {r.station_nm} ({r.miles:.1f} mi)" for r in sites.itertuples()]
                        cur = next((i_ for i_, o in enumerate(opts) if site and o.startswith(str(site))), 0)
                        pick = st.selectbox("Gage", opts, index=cur, label_visibility="collapsed", key=f"gsel:{lake_key}")
                        new = None if pick == NONE else pick.split(" · ")[0]
                        if new != (str(site) if site else None):
                            st.session_state[f"gage:{lake_key}"] = new or ""
                            st.rerun()


    # ======================= A1: DAM FLOW & CURRENT INDEX =======================
    if page == SCOUT and _DAM:
        with st.container(border=True):
            _ci = USACE.current_index(_DAM.get("outflow_cfs"), _DAM.get("inflow_cfs"), _DAM.get("inflow_d48"))
            _cc = {"Dead Slack": CYAN, "Moderate Pull": AMBER, "Heavy Release": RED}.get(_ci["label"], MUTED)
            _src = _DAM.get("source", {})
            _who = sorted(set(_src.values()))
            _office = USACE.RESERVOIRS.get(_DAM.get("reservoir") or "", {}).get("office")
            _cred = " + ".join({"USACE": f"Corps of Engineers ({'Kansas City' if _office == 'NWK' else 'Tulsa'} District)",
                                "USGS": "USGS gauges"}[x] for x in _who)
            _asof = (f" · Corps reading {pd.Timestamp(_DAM['as_of']).tz_convert('America/Chicago').strftime('%a %-I:%M %p')}"
                     if _DAM.get("as_of") is not None else "")
            _nums = " · ".join(x for x in (
                f"Out <b>{_DAM['outflow_cfs']:,.0f} cfs</b>" if _DAM.get("outflow_cfs") is not None else "",
                f"In <b>{_DAM['inflow_cfs']:,.0f} cfs</b>" if _DAM.get("inflow_cfs") is not None else "",
                (f"Pool <b>{_DAM['pool_offset_ft']:+.1f} ft</b>" + (" (normal-pool value not yet checked)" if _DAM.get("pool_verify") and _src.get("pool_offset_ft") == "USACE" else ""))
                if _DAM.get("pool_offset_ft") is not None else "") if x)
            _body = "".join(f'<li style="margin:0 0 6px">{t}</li>' for t in _ci["lines"])
            st.markdown(f"""<div class="hud-card" style="border-left:4px solid {_cc}">
              <div class="hud-label">Dam Flow &amp; Current Index</div>
              <div style="font:800 26px/1.1 Montserrat,sans-serif;color:{_cc};margin:4px 0 6px">{_ci['label'].upper()}</div>
              <div style="font-size:15px;color:{INK};margin-bottom:8px">{_nums}</div>
              <ul style="margin:0;padding-left:18px;color:{INK};font-size:14.5px;line-height:1.5">{_body}</ul>
              <div style="font-size:12px;color:{MUTED};margin-top:8px">Source: {_cred}{_asof}. Bands are rules of thumb
              (under {USACE.SLACK_CFS:,} cfs slack, over {USACE.HEAVY_CFS:,} cfs heavy), not measured water speed.</div>
            </div>""", unsafe_allow_html=True)



    # ======================= C: LAKE SCIENCE & STEWARDSHIP =======================
    if page == SCOUT:
        with st.container(border=True):
            _section("What's going on?", "PLAIN-ENGLISH LAKE SCIENCE & STEWARDSHIP")
            i1, i2 = st.columns(2)
            if SIM:
                wtf = float(view["water_temp_f"])
                i1.markdown(f'<div class="hud-card" style="padding:10px 14px"><div class="hud-label">Water temp (simulated)</div>'
                            f'<div style="font:800 22px Montserrat,sans-serif;color:{INK}">{wtf:.0f}°F</div></div>', unsafe_allow_html=True)
            else:
                wtf = i1.number_input("Water temp (°F)", 32.0, 95.0, float(cond.get("water_temp_f", 58.0)), 0.5, format="%.1f",
                                      help="Filled from USGS when the gage reports it. Change it to what your graph says.")
            sec = i2.number_input("How far down you can see (in)", 0.0, 240.0, float(cond.get("secchi_in", 24.0)), 1.0, format="%.0f",
                                  help="Water clarity. Lower a white lure until it disappears.")
            if not SIM:
                if wtf != cond.get("water_temp_f"):
                    st.session_state["water_temp_user"] = True
                cond.update(water_temp_f=wtf, temp_band=E.temp_tag(wtf))
            cond.update(secchi_in=sec, clarity=E.clarity_tag(sec))
            if SIM:
                view.update(secchi_in=sec, clarity=E.clarity_tag(sec))
            eco = SCI.explain_lake_ecology(view, lake_key, intel)
            st.markdown(f"""
            <div class="hud-card" style="margin-top:14px">
              <div class="hud-sub">PLAIN-ENGLISH LAKE SCIENCE &amp; STEWARDSHIP</div>
              <div style="font:800 20px/1.25 Montserrat,sans-serif;color:{INK};margin:4px 0 2px">{eco['headline']}</div>
            </div>""", unsafe_allow_html=True)
            k1, k2, k3 = st.columns(3)
            for col, title, items, accent in (
                (k1, "What's happening in the lake right now", eco["whats_happening"], CYAN),
                (k2, "Why the fish are acting like this", eco["why_fish_behave"], AMBER),
                (k3, "How to help your fishery today", eco["stewardship_actions"], GREEN),
            ):
                body = "".join(f'<li style="margin:0 0 8px">{t}</li>' for t in items)
                col.markdown(f"""<div class="hud-card" style="height:100%"><div style="font:800 15px/1.3 Montserrat,sans-serif;color:{accent};margin-bottom:8px">{title}</div>
                <ol style="margin:0;padding-left:18px;color:{INK};font-size:14.5px;line-height:1.5">{body}</ol></div>""", unsafe_allow_html=True)

            # ---------- Public Water Ethos (always on) ----------
            _hot, _deep = wtf > SCI.HOT_F, (wtf > SCI.HOT_F or wtf < SCI.COLD_F)
            _alert = lambda on, icon, text: (f'<div style="margin:6px 0;padding:8px 10px;border-radius:8px;font-size:14px;line-height:1.45;'
                                             f'background:{"rgba(226,80,80,.14)" if on else "transparent"};border:1px solid {RED if on else BORDER};color:{INK}">'
                                             f'{icon} {"<b>Active now:</b> " if on else ""}{text}</div>')
            st.markdown(f"""<div class="hud-card" style="border-top:4px solid {GREEN}">
              <div class="hud-sub">PUBLIC WATER ETHOS</div>
              <div style="font:800 18px/1.3 Montserrat,sans-serif;color:{INK};margin:4px 0 8px">Public water, public data, no burned spots</div>
              <div style="font-size:14.5px;line-height:1.55;color:{INK}">
                <p style="margin:0 0 8px"><b>Why this app never burns spots.</b> Everything here is whole-lake public data: Corps and
                USGS water readings, wind physics, and KDWP's lake-wide sampling. No one's waypoints are in it, mine included.
                Pins you drop stay in your browser and leave when you close the tab.</p>
                <p style="margin:0 0 8px"><b>Who pays for your lake.</b> Kansas fisheries run mostly on anglers' money, not general
                taxes. Your license goes to KDWP. On top of that, the federal Sport Fish Restoration program (Dingell-Johnson,
                1950, expanded by Wallop-Breaux in 1984) puts an excise tax on rods, reels, lures and line, plus part of the
                motorboat fuel tax, and sends it back to the states. Part of each state's share is set by how many
                licensed anglers it has. That money pays for stocking, the biologist surveys in the ranker below, boat ramps
                and aquatic education. Every license sold raises Kansas's share.</p>
              </div>
              {_alert(_hot, "🌡️", f"Warm water ({wtf:.0f}°F). Above {SCI.HOT_F}°F, keep a bass out of the water under 15 seconds. Unhook it in the water when you can and skip the long photo session.")}
              {_alert(_deep, "⬇️", "Barotrauma care. A bass pulled up from deeper than about 18 ft can come up with a swollen swim bladder and can't swim back down. Send it back down with a descending device, or vent it the way KDWP shows, and release it right away.")}
            </div>""", unsafe_allow_html=True)

            _qk = SCI.science_query(view, lake_key)
            papers = None
            if _SCI_FUT and _SCI_FUT[0] == _qk:          # started in the background while the page loaded
                try:
                    papers = _SCI_FUT[1].result(timeout=8)
                except Exception:
                    papers = None
            if papers is None:
                try:
                    papers = c_sci(_qk, lake_key, dict(view))
                except Exception:
                    papers = []
            papers = papers or []
            topic = _qk[1]
            with st.expander(f"📚 The research behind it: {topic}"):
                if not papers:
                    st.caption("Couldn't reach the open research library right now. Try again in a minute.")
                for p_ in papers:
                    meta = " · ".join(x for x in [str(p_.get("year") or ""), p_.get("journal") or "", f"cited {p_.get('cited_by', 0)} times"] if x)
                    st.markdown(f"**{p_['title']}**  \n<span style='color:{MUTED};font-size:13px'>{meta}</span>", unsafe_allow_html=True)
                    st.markdown(f"> {p_['takeaway']}")
                    if p_.get("url"):
                        st.markdown(f"[Read the full paper (free)]({p_['url']})")
                if papers:
                    st.caption("Open-access papers from OpenAlex, most cited first. The summary lines are quoted from each paper's abstract."
                               + (" Showing saved results; the live search didn't answer." if papers[0].get("cached") else ""))


            if OWNER:
                st.caption(f"Draft lake notes (not from KDWP yet): {intel['species']} · forage: {intel['forage']}")



    if page == SCOUT and OWNER and w is not None:
        with st.container(border=True):
            wtf, sec = st.session_state["_wtf"], st.session_state["_sec"]
            # ---------- Hypothesis check (owner only): your own rules that fit today, and how they've graded ----------
            st.markdown("#### Hypothesis check (owner only)")
            try:
                _rules = db.frame(eng, db.rules)
                _calls = db.frame(eng, db.calls)
                _g = _calls[_calls["held"].notna()] if not _calls.empty else _calls
                cites = lambda rid: _g[_g["rule_ids"].fillna("").apply(lambda x: rid in x.split(","))] if (rid and not _g.empty) else _g.iloc[0:0]
                _active = _rules[_rules["text"] != "Default playbook (starting rules, unproven)"] if not _rules.empty else _rules
                _mine = E.matching_rules(_active, E.build_tags(cond)) if not _active.empty else _active
                mine_rec = []
                for r_ in (_mine.itertuples() if not _mine.empty else []):
                    rc = cites(str(r_.id))
                    mine_rec.append(f"<li>{r_.text[:90]} <span style='color:{MUTED}'>({int(rc['held'].astype(bool).sum())}/{len(rc)} held)</span></li>")
                st.markdown(f"""<div class="hud-card"><div class="hud-label">Your hypotheses that fit today's water</div>
                    {"<ul style='margin:4px 0 0;padding-left:18px;color:" + INK + ";font-size:14px'>" + "".join(mine_rec) + "</ul>" if mine_rec
                     else f"<div style='color:{MUTED};font-size:14px'>None yet. Write one in Trip &amp; Sonar Log → Older tools → The Call → My Rulebook.</div>"}</div>""",
                            unsafe_allow_html=True)
            except Exception:
                st.caption("Your rules and their records show here once you've written and graded a few.")

            with st.expander("💾 Log Today's Conditions to Pattern DB"):
                src = st.text_input("Source", "USGS + Open-Meteo", key="quick_src")
                if st.button("Save to Environmental_Conditions", width="stretch"):
                    cap = lambda t: t.capitalize() if t else None
                    eid = db.add(eng, db.env_t, dict(
                        Location_Name=lake_key,
                        Observation_Date=cond.get("fish_date", str(datetime.now().date())),
                        Water_Temp_F=wtf,
                        Secchi_Visibility_Inches=sec,
                        Flow_Rate_CFS=cond.get("flow_cfs"),
                        Water_Level_Ft=cond.get("water_level_ft"),
                        Pool_Offset_Ft=cond.get("pool_offset_ft"),
                        Water_Level_Trend=cap(cond.get("water_trend")),
                        Barometric_Pressure_Trend=cap(cond.get("pressure_trend")),
                        Wind_Speed_Mph=cond.get("wind_mph"),
                        Cloud_Cover=f"{cond.get('cloud_pct', 0):.0f}%",
                        Source=src,
                    ))
                    st.success(f"Saved as Environment #{eid}.")


if page == SCOUT:
    with T2:
        _tab_water()


# ----- Tab 3: KS Biologist Ranker -----
@st.fragment
def _tab_ranker() -> None:
    """KDWP ranker. Filters rerun only this tab; opening a lake reloads the page for that lake."""
    # ======================= D: WHERE TO GO: KS BIOLOGIST DATA RANKER =======================
    if page == SCOUT:
        with st.container(border=True):
            _section("Where to go", "KS BIOLOGIST DATA RANKER · KDWP SAMPLING · WHOLE-LAKE, NO SPOTS")
            _kd = KD.load()
            _kmode = st.segmented_control("Rank by", KD.MODES, default=KD.MODES[0], selection_mode="single", key="kd_mode") or KD.MODES[0]
            f1, f2 = st.columns(2)
            _kinds_all = sorted(x for x in _kd["kind"].unique() if x)
            _kdef = ["State Fishing Lake"] if (lake.get("statewide") and "State Fishing Lake" in _kinds_all) else _kinds_all
            _kinds = f1.multiselect("Lake type", _kinds_all, default=_kdef, key="kd_kinds")
            _sp_all = sorted(x for x in _kd["species"].unique() if x)
            _sp = (f2.selectbox("Species", _sp_all, key="kd_sp",
                                index=_sp_all.index("Largemouth bass") if "Largemouth bass" in _sp_all else 0) if _sp_all else None)
            if lake.get("statewide"):
                st.caption("Scouting the June 26 State Lake Roadrunner? Rank the State Fishing Lakes, then open one on the map.")
            _ranked = KD.rank(_kd, _kmode, _kinds or None, _sp)
            if not KD.has_data(_kd):
                st.info("The KDWP sampling numbers aren't entered yet. The lakes are listed; Density, Preferred, Lunker and "
                        "Biggest Fish fill in from the Kansas Fishing Forecast, with the survey year and a link to the source.")
                if OWNER:
                    st.caption("Owner: copy each lake's bass row from the KDWP Fishing Forecast into data/kdwp_bass_sampling.csv "
                               "(survey year and source link included) and push. Blank cells stay blank; they're never ranked as zero.")
            st.dataframe(KD.display(_ranked), hide_index=True, width="stretch",
                         column_config={"Source": st.column_config.LinkColumn("Source", display_text="KDWP")})
            st.caption("Density = how many catchable bass biologists sampled (numbers). Preferred and Lunker = how many of "
                       "those were quality and big fish. KDWP rates reservoirs and small lakes in separate groups, so "
                       "compare a lake with its own type. Numbers: KDWP 2026 Kansas Fishing Forecast and its Black Bass "
                       "Combined table (largemouth, smallmouth and spotted together). A blank row means KDWP's table doesn't list that lake.")
            g1, g2 = st.columns([2, 1])
            _go = g1.selectbox("Scout one of these lakes", ["Pick a lake…"] + list(_ranked["lake"]), key="kd_go", label_visibility="collapsed")
            if _go != "Pick a lake…" and g2.button("Open on the scout map", width="stretch", key="kd_open"):
                st.session_state["_ranker_go"] = KD.scout_target(_go)
                st.rerun()


if page == SCOUT:
    with T3:
        _tab_ranker()


if page in CARDS:
    # ---------- Quiet credit line: no wall, no pitch ----------
    st.markdown(f"""
    <div style="margin:22px 0 6px;padding-top:14px;border-top:1px solid {BORDER};color:{MUTED};font-size:14px;line-height:1.6">
      {C.STORY_LINE}<br>
      <a href="{BEEHIIV_URL}" target="_blank" style="color:{INK}">Follow the 2027 Season Log &amp; Pro Wind Scout Access</a><br>
      Wind ratings and lake data are information, not a safety guarantee. Check conditions yourself and wear your PFD.
    </div>""", unsafe_allow_html=True)
    with st.expander("About Lake Scout"):
        render_about()


# ======================= OLDER OWNER TOOLS (rendered from Trip & Sonar Log) =======================
def _tool_the_call() -> None:
    rules = db.frame(eng, db.rules)
    calls = db.frame(eng, db.calls)

    a, b = st.columns(2)
    wt = a.number_input("Water Temp (°F)", 32.0, 95.0, float(cond.get("water_temp_f", 58.0)), 0.5, key="call_wt")
    sec = b.number_input("Secchi Clarity (in)", 0.0, 240.0, float(cond.get("secchi_in", 24.0)), 1.0, key="call_sec")
    cond.update(water_temp_f=wt, secchi_in=sec, clarity=E.clarity_tag(sec), temp_band=E.temp_tag(wt))
    tags = E.build_tags(cond)

    if st.session_state.get("flash"):
        st.success(st.session_state.pop("flash"))

    st.markdown("".join(f'<span class="tag-pill">{t}</span>' for t in tags), unsafe_allow_html=True)

    t1, t0, t2, t3, t4 = st.tabs(["🔒 Lock a Call", "📊 Evidence", "✅ Grade Call", "📘 My Rulebook", "🏆 Scorecard"])
    pf = st.session_state.get("prefill", {})

    with t1:
        match = E.matching_rules(rules[rules["active"].fillna(True).astype(bool)] if not rules.empty else rules, tags)
        recs = E.rule_records(match, calls) if not match.empty else match
        if not recs.empty:
            st.markdown("**Your Personal Rules Matching Today**")
            st.dataframe(recs[["id", "text", "cited", "held", "hit_rate"]], hide_index=True, width="stretch")

        with st.form("lock"):
            a, b = st.columns(2)
            area = a.text_input("Target Area", value=pf.get("area", ""), placeholder="North arm, second rock point past bridge")
            stc = b.selectbox("Primary Structure", E.STRUCTURES)
            a, b, c = st.columns(3)
            dep = a.text_input("Depth (ft)", value=pf.get("depth", ""), placeholder="8-12")
            bait = b.text_input("Bait & Weight", value=pf.get("bait", ""), placeholder="1/8 oz mushroom Ned, green pumpkin")
            exp = c.number_input("Keepers Expected", 0, 20, 5)
            conf = st.slider("Confidence Call Holds (%)", 5, 95, 65, 5)
            why = st.text_area("The Read / Hypothesis", value=pf.get("why", ""), height=90)
            _opts = [f"{r.id} · {r.text[:60]}" for r in rules.itertuples()] if not rules.empty else []
            _def = [o for o in _opts if pf.get("rule_id") is not None and o.split(" · ")[0] == str(pf.get("rule_id"))]
            used = st.multiselect("Rules Backing This Call", _opts, default=_def)
            if st.form_submit_button("🔒 Lock Pre-Launch Call (Permanent)", type="primary"):
                if not area or not bait:
                    st.error("Area and bait are required.")
                else:
                    cid = db.add(eng, db.calls, dict(
                        lake=lake_key, fish_date=cond.get("fish_date", str(datetime.now().date())),
                        locked_at=db.now_iso(), area=area, structure=stc, depth_ft=dep, bait=bait,
                        expect_fish=int(exp), confidence=float(conf), why=why,
                        conditions=json.dumps(cond, default=str), tags=",".join(tags),
                        rule_ids=",".join(u.split(" · ")[0] for u in used),
                    ))
                    st.session_state.pop("prefill", None)
                    st.session_state["flash"] = f"Call #{cid} locked {datetime.now().strftime('%b %d, %I:%M %p')}. Ready for weigh-in grade."
                    st.rerun()

    with t0:
        pdb = db.patterns(eng)
        (a, b), (c, d) = st.columns(2), st.columns(2)   # 2 x 2: nothing truncates on a phone
        locs = sorted(pdb["Location_Name"].dropna().unique()) if not pdb.empty else []
        fl = a.multiselect("Lakes", locs)
        tr = b.slider("Temp Range (°F)", 32, 95, (int(max(32, wt - 8)), int(min(95, wt + 8))))
        lt = c.multiselect("Level Trend", ["Rising", "Falling", "Stable"], default=[cond["water_trend"].capitalize()] if cond.get("water_trend") else [])
        cl = d.multiselect("Clarity", ["clear", "stained", "muddy"], default=[cond["clarity"]] if cond.get("clarity") else [])

        v = pdb.copy()
        if not v.empty:
            if fl:
                v = v[v["Location_Name"].isin(fl)]
            v = v[v["Water_Temp_F"].isna() | v["Water_Temp_F"].between(*tr)]
            if lt:
                v = v[v["Water_Level_Trend"].isna() | v["Water_Level_Trend"].isin(lt)]
            if cl:
                v = v[v["Secchi_Visibility_Inches"].isna() | v["Secchi_Visibility_Inches"].apply(E.clarity_tag).isin(cl)]

        st.markdown(f"**{len(v)} matching tournament executions**")
        if not v.empty:
            st.dataframe(v[["Event_Name", "Location_Name", "Angler_Name", "Finish", "Primary_Structure", "Depth_Strata_Feet", "Category", "Weight_Oz", "Color_Class", "Fish_Reaction_Notes"]], hide_index=True, width="stretch")

    with t2:
        open_calls = calls[calls["held"].isna()] if not calls.empty else calls
        if open_calls.empty:
            st.info("No open calls waiting to be graded.")
        else:
            pick = st.selectbox("Select Locked Call", [f"#{r.id} · {r.lake} · {r.fish_date} · {r.area}" for r in open_calls.itertuples()])
            cid = int(pick.split(" · ")[0][1:])
            row = calls[calls["id"] == cid].iloc[0]
            st.markdown(f"**Locked:** {row.area} · {row.structure} · {row.depth_ft} ft · {row.bait} (Expected {row.expect_fish} @ {row.confidence:.0f}%)")
            with st.form("grade"):
                (a, b), (c, d) = st.columns(2), st.columns(2)   # 2 x 2: nothing truncates on a phone
                gl = a.checkbox("Location right")
                gd = b.checkbox("Depth right")
                gb = c.checkbox("Bait right")
                fc = d.number_input("Keepers caught", 0, 30, 0)
                gn = st.text_area("Post-Tournament Debrief Notes")
                if st.form_submit_button("Save Grade", type="primary"):
                    held, quad, brier = E.score_call(gl, gd, gb, int(fc), int(row.expect_fish), float(row.confidence))
                    db.set_fields(eng, db.calls, cid, dict(
                        graded_at=db.now_iso(), g_location=gl, g_depth=gd, g_bait=gb,
                        fish_caught=int(fc), held=held, quadrant=quad, brier=brier, grade_notes=gn
                    ))
                    st.success(f"Graded: {quad} · Brier Score {brier:.3f}")

    with t3:
        with st.form("rule", clear_on_submit=True):
            txt = st.text_area("Write a Personal Rule", placeholder="High water +1 ft at El Dorado: skip offshore roadbeds and pitch 1/8 oz Ned to flooded shoreline willows.")
            rtags = st.multiselect("Trigger Conditions (ALL must match)", E.ALL_TAGS)
            if st.form_submit_button("Add Rule", type="primary") and txt and rtags:
                db.add(eng, db.rules, dict(text=txt, tags=",".join(rtags), active=True, created=db.now_iso()))
                st.rerun()
        if not rules.empty:
            st.dataframe(E.rule_records(rules, calls)[["id", "text", "tags", "cited", "held", "hit_rate"]], hide_index=True, width="stretch")

    with t4:
        g = calls[calls["held"].notna()] if not calls.empty else calls
        if g.empty:
            st.info("Grade your first call to unlock your accuracy scorecard.")
        else:
            (a, b), (c, d) = st.columns(2), st.columns(2)   # 2 x 2: nothing truncates on a phone
            a.metric("Calls Graded", len(g))
            b.metric("Held %", f"{g['held'].astype(bool).mean():.0%}")
            c.metric("Brier Score", f"{g['brier'].mean():.3f}")
            d.metric("Executed", int((g["quadrant"] == "Executed").sum()))
            q = g["quadrant"].value_counts().reindex(["Executed", "Robbed", "Lucked", "Missed"]).fillna(0)
            fig = go.Figure(go.Bar(x=q.values, y=q.index, orientation="h", marker_color=[GREEN, CYAN, AMBER, RED]))
            st.plotly_chart(style_chart(fig, 210), width="stretch")
            st.dataframe(g[["id", "lake", "fish_date", "area", "bait", "confidence", "quadrant", "brier"]], hide_index=True, width="stretch")


# ======================= 4. PATTERN DB =======================
def _tool_pattern_db() -> None:
    STRUCT = ["Channel Ledge", "Current Seam", "Flooded Shoreline Timber", "Main-Lake Rock Point", "Roadbed", "Brush Pile", "Other"]
    SUBS = ["Rock", "Gravel", "Clay", "Silt", "Wood/Timber"]
    PRES = ["Vertical FFS Strolling", "Finesse Bottom-Contact", "Reaction Moving", "Flipping/Punching"]
    SONAR = ["Open-Water Roamer FFS", "Cover-Locked LVS 34", "Blind Structure Cast"]
    envs, evs, baits = db.frame(eng, db.env_t), db.frame(eng, db.event_t), db.frame(eng, db.bait_t)

    t1, t2, t3, t4 = st.tabs(["Log Execution", "Log Event", "Log Conditions", "Add Bait"])
    with t1:
        if evs.empty:
            st.info("Add an event first.")
        else:
            with st.form("ex", clear_on_submit=True):
                ev = st.selectbox("Event", [f"{r.Event_ID} · {r.Event_Name} · {r.Event_Date or 'no date'}" for r in evs.itertuples()])
                a, b, c = st.columns(3)
                ang = a.text_input("Angler", "Ernesto Flores")
                fin = b.text_input("Finish", placeholder="1st / 2nd")
                ver = c.checkbox("Verified source", value=True)
                a, b, c = st.columns(3)
                ps = a.selectbox("Structure", STRUCT)
                sb = b.selectbox("Substrate", SUBS)
                dp = c.text_input("Depth (ft)", placeholder="6-10")
                a, b = st.columns(2)
                pr = a.selectbox("Presentation", PRES, index=1)
                so = b.selectbox("Sonar Mode", SONAR, index=1)
                bopts = ["(none)"] + [f"{r.Bait_ID} · {r.Category} · {r.Weight_Oz} oz · {r.Color_Class}" for r in baits.sort_values("Bait_ID").itertuples()]
                bt = st.selectbox("Bait", bopts, index=2 if len(bopts) > 2 else 0)
                nt = st.text_area("Sonar / Fish Reaction Notes")
                if st.form_submit_button("Save Execution", type="primary"):
                    db.add(eng, db.exec_t, dict(
                        Event_ID=int(ev.split(" · ")[0]), Angler_Name=ang, Primary_Structure=ps, Substrate_Type=sb,
                        Depth_Strata_Feet=dp, Presentation_Category=pr, Sonar_Targeting_Type=so, Fish_Reaction_Notes=nt,
                        Bait_ID=None if bt == "(none)" else int(bt.split(" · ")[0]), Finish=fin, Verified=ver
                    ))
                    st.rerun()
    with t2:
        with st.form("evf", clear_on_submit=True):
            a, b = st.columns(2)
            nm = a.text_input("Event Name", placeholder="KKA Milford")
            cf = b.text_input("Circuit", "Kansas Kayak Anglers")
            a, b, c = st.columns(3)
            dt = a.date_input("Date")
            se = b.selectbox("Season", ["Winter", "Pre-spawn", "Spawn", "Post-spawn", "Summer", "Early Fall", "Late Fall"])
            eopts = ["(none)"] + [f"{r.Environment_ID} · {r.Location_Name} · {r.Observation_Date or 'no date'}" for r in envs.itertuples()]
            en = c.selectbox("Linked Conditions", eopts, index=1 if len(eopts) > 1 else 0)
            src = st.text_input("Source", "Ernesto")
            if st.form_submit_button("Save Event", type="primary") and nm:
                db.add(eng, db.event_t, dict(
                    Event_Name=nm, Circuit_Format=cf, Event_Date=str(dt), Season=se,
                    Environment_ID=None if en == "(none)" else int(en.split(" · ")[0]), Source=src
                ))
                st.rerun()
    with t3:
        with st.form("envf", clear_on_submit=True):
            a, b, c = st.columns(3)
            ln = a.text_input("Location", lake_key)
            od = b.date_input("Date")
            src = c.text_input("Source", "USGS + Open-Meteo")
            (a, b), (c, d) = st.columns(2), st.columns(2)   # 2 x 2: nothing truncates on a phone
            wtf = a.number_input("Water Temp (°F)", 0.0, 100.0, 0.0)
            sec = b.number_input("Secchi (in)", 0.0, 240.0, 0.0)
            cfs = c.number_input("Flow (cfs)", 0.0, 1e6, 0.0)
            po = d.number_input("Pool Offset (ft)", -40.0, 40.0, 0.0, 0.1)
            (a, b), (c, d) = st.columns(2), st.columns(2)   # 2 x 2: nothing truncates on a phone
            wl = a.selectbox("Level Trend", ["Rising", "Falling", "Stable"])
            bp = b.selectbox("Pressure Trend", ["Rising", "Falling", "Steady"])
            ws = c.number_input("Wind (mph)", 0.0, 60.0, 0.0)
            cc = d.text_input("Sky", placeholder="overcast")
            if st.form_submit_button("Save Conditions", type="primary"):
                db.add(eng, db.env_t, dict(
                    Location_Name=ln, Observation_Date=str(od), Water_Temp_F=wtf or None, Secchi_Visibility_Inches=sec or None,
                    Flow_Rate_CFS=cfs or None, Pool_Offset_Ft=po, Water_Level_Trend=wl, Barometric_Pressure_Trend=bp,
                    Wind_Speed_Mph=ws or None, Cloud_Cover=cc, Source=src
                ))
                st.rerun()
    with t4:
        with st.form("bf", clear_on_submit=True):
            a, b, c = st.columns(3)
            ca = a.selectbox("Category", ["Ned Rig", "Flipping Jig", "Squarebill", "Mid-Stroll Minnow", "Tokyo Rig", "Other"])
            ln = b.number_input("Length (in)", 0.0, 12.0, 2.75, 0.25)
            wo = c.selectbox("Weight (oz)", ["1/16", "1/10", "1/8", "3/16", "1/4", "5/16", "3/8", "1/2", "3/4"], index=2)
            a, b = st.columns(2)
            co = a.selectbox("Color Class", ["Natural Green Pumpkin", "Shad/Translucent", "High-Contrast Black/Blue"])
            ac = b.text_input("Action", "Mushroom head, bottom contact")
            if st.form_submit_button("Add Bait", type="primary"):
                db.add(eng, db.bait_t, dict(Category=ca, Profile_Length_Inches=ln, Weight_Oz=wo, Color_Class=co, Action_Type=ac))
                st.rerun()

    st.markdown("#### Logged Pattern Matrix")
    st.dataframe(db.patterns(eng).drop(columns=["Event_ID", "Bait_ID"]), hide_index=True, width="stretch")


# ======================= 5. DATA EXPLORER =======================
def _tool_data_explorer() -> None:
    tname = st.selectbox("Select Table", list(db.PATTERN_TABLES) + ["calls (read-only: locked)"])
    if tname.startswith("calls"):
        dfc = db.frame(eng, db.calls)
        st.dataframe(dfc, hide_index=True, width="stretch")
        st.download_button("Download calls.csv", dfc.to_csv(index=False), "calls.csv", "text/csv", on_click="ignore")
    else:
        table, pk = db.PATTERN_TABLES[tname]
        before = db.frame(eng, table)
        after = st.data_editor(before, num_rows="dynamic", width="stretch", disabled=[pk], key=f"ed:{tname}")
        a, b = st.columns([1, 3])
        if a.button("Save Table Changes", type="primary"):
            try:
                n = db.save_edits(eng, table, pk, before, after)
                st.success(f"Saved {n} change{'s' if n != 1 else ''}.")
                st.rerun()
            except Exception as e:
                st.error(f"Not saved: {e}")
        b.download_button(f"Download {tname}.csv", before.to_csv(index=False), f"{tname}.csv", "text/csv", on_click="ignore")


# ======================= OWNER: TRIP & SONAR LOG + DESKTOP POST PACK =======================
DEPTHS = ["0–5 ft", "5–10 ft", "10–15 ft", "15–20 ft", "20–30 ft", "30+ ft"]
SONAR_READS = ["Cover-Locked", "Open-Water Roamers", "Mixed"]
HEADS = ["1/10", "1/8", "3/16", "1/4"]
OUTCOMES = ["Held", "Pivoted", "Blew Up"]


def _live_read() -> dict:
    """Today's read for the lake on screen, in trips-table column names."""
    frm = cond.get("wind_from_deg")
    return dict(
        pool_elev_ft=cond.get("water_level_ft"), pool_offset_ft=cond.get("pool_offset_ft"),
        level_change_48h=cond.get("water_change_48h"), level_trend=cond.get("water_trend"),
        water_temp_f=cond.get("water_temp_f"), wind_mph=cond.get("wind_mph"), gust_mph=cond.get("gust_mph"),
        wind_dir=E.compass(frm) if frm is not None else None, pressure_inhg=cond.get("pressure_inhg"),
        pressure_trend=cond.get("pressure_trend"), gage=str(cond["gage"]) if cond.get("gage") else None)


def _default_folder(d: date) -> str:
    """01_Bone_Creek_Mar20 for a KKA preset, else Lake_Name_Mon00."""
    for i, k in enumerate(LAKES, 1):
        if lake_key_for(k) == lake_key:
            m_ = re.search(r"\(([A-Z][a-z]{2}) (\d{1,2})", k)
            tag = f"{m_.group(1)}{m_.group(2)}" if m_ else d.strftime("%b%d")
            return f"{i:02d}_{lake_key.replace(' ', '_')}_{tag}"
    return f"{re.sub(r'[^A-Za-z0-9]+', '_', lake_key).strip('_')}_{d.strftime('%b%d')}"


def _show_pack(row: dict) -> None:
    eco = SCI.explain_lake_ecology({"water_temp_f": row.get("water_temp_f"), "pool_offset_ft": row.get("pool_offset_ft"),
                                    "water_trend": row.get("level_trend"), "wind_mph": row.get("wind_mph"),
                                    "pressure_trend": row.get("pressure_trend"), "fish_date": row.get("fish_date")},
                                   row.get("lake") or lake_key, intel)
    md = PP.build_post_pack(row, stewardship=(eco.get("stewardship_actions") or [None])[0], ecology=eco)
    fname = f"post_pack_{re.sub(r'[^A-Za-z0-9]+', '_', str(row.get('drive_folder') or row.get('lake') or 'trip')).strip('_')}.md"
    st.download_button("⬇️ Download Post Pack (.md)", md, fname, "text/markdown", type="primary", width="stretch",
                       on_click="ignore")
    st.caption("Tap the copy icon on the box to copy it all, then paste it to Claude on your desktop.")
    st.code(md, language="markdown")


def _trips() -> pd.DataFrame:
    return db.frame(eng, db.trips)


if page == TRIP and OWNER:
    live = _live_read()
    st.markdown(f'<div class="hud-card" style="font-size:14.5px;color:{INK};line-height:1.6">'
                f'<div class="hud-label">Live read · {lake_key} · auto-filled into the log</div>'
                + "<br>".join(PP.telemetry_lines(live)) + "</div>", unsafe_allow_html=True)
    with st.form("trip_log", clear_on_submit=True):
        st.markdown("#### Log Trip & Sonar Read")
        a, b = st.columns(2)
        t_date = a.date_input("Date", date.today())
        t_type = b.radio("Trip", ["Pre-Fish", "Tournament Day"], horizontal=True)
        t_folder = st.text_input("Google Drive folder", _default_folder(t_date),
                                 help="Folder name inside Fishing Footage Vault, e.g. 01_Bone_Creek_Mar20")
        a, b = st.columns(2)
        t_struct = a.selectbox("Primary structure", E.STRUCTURES)
        t_depth = b.selectbox("Depth", DEPTHS, index=1)
        a, b = st.columns([1, 1.4])
        t_sonar = a.radio("Sonar read", SONAR_READS, horizontal=False)
        t_sonar_n = b.text_input("Gain / range notes", placeholder="Gain 62%, 60 ft forward, fish 2 ft off timber")
        a, b, c = st.columns([1, 1.4, 1])
        t_head = a.select_slider("Ned head (oz)", HEADS, value="1/8")
        t_plastic = b.text_input("Plastic / color", placeholder="TRD, green pumpkin")
        t_line = c.text_input("Line", placeholder="8 lb fluoro")
        t_hyp = st.text_area("Hypothesis tested", height=70,
                             placeholder="Rising water pushes bass into the newest flooded willows on wind-blown banks")
        a, b, c = st.columns(3)
        t_keep = a.number_input("Keepers", 0, 50, 0)
        t_lbs = b.number_input("Total weight (lb)", 0.0, 100.0, 0.0, 0.25)
        t_wt = c.number_input("Water temp (°F)", 32.0, 95.0, float(live["water_temp_f"] or 58.0), 0.5)
        t_out = st.radio("Honest outcome", OUTCOMES, horizontal=True)
        t_notes = st.text_input("Anything else", "")
        if st.form_submit_button("Save trip", type="primary", width="stretch"):
            tid = db.add(eng, db.trips, dict(
                created=db.now_iso(), lake=lake_key, fish_date=str(t_date), trip_type=t_type,
                drive_folder=t_folder.strip(), structure=t_struct, depth_strata=t_depth, sonar_behavior=t_sonar,
                sonar_notes=t_sonar_n, head_oz=t_head, plastic_color=t_plastic, line=t_line, hypothesis=t_hyp,
                keepers=int(t_keep), total_lbs=float(t_lbs) or None, outcome=t_out, notes=t_notes,
                **{**live, "water_temp_f": t_wt}))
            st.session_state["flash_trip"] = tid
            st.rerun()
    if st.session_state.get("flash_trip"):
        st.success(f"Trip #{st.session_state.pop('flash_trip')} saved.")

    st.markdown("#### Past trips")
    trips = _trips()
    q_ = st.text_input("Search trips", placeholder="lake, folder, structure, bait, outcome…", label_visibility="collapsed")
    if q_ and not trips.empty:
        hay = trips.astype(str).apply(lambda r: " ".join(r).lower(), axis=1)
        trips = trips[hay.str.contains(re.escape(q_.lower()))]
    if trips.empty:
        st.caption("No trips yet." if not q_ else "No trips match that search.")
    else:
        st.dataframe(trips[["id", "fish_date", "lake", "trip_type", "structure", "depth_strata", "sonar_behavior",
                            "head_oz", "plastic_color", "keepers", "total_lbs", "outcome", "drive_folder", "hypothesis"]],
                     hide_index=True, width="stretch")
        a, b = st.columns([2, 1])
        pick = a.selectbox("Trip", trips["id"].tolist(), label_visibility="collapsed",
                           format_func=lambda i: " · ".join(str(x) for x in trips.loc[trips["id"] == i, ["id", "fish_date", "lake", "trip_type"]].iloc[0]))
        if b.button("Build Desktop Post Pack", width="stretch"):
            st.session_state["pack_trip"] = int(pick)
        if st.session_state.get("pack_trip") in trips["id"].tolist():
            _show_pack(trips[trips["id"] == st.session_state["pack_trip"]].iloc[0].to_dict())

    st.divider()
    old = st.segmented_control("Older tools", OWNER_PAGES, selection_mode="single", key="old_tool")
    if old == "The Call":
        _tool_the_call()
    elif old == "Pattern DB":
        _tool_pattern_db()
    elif old == "Data Explorer":
        _tool_data_explorer()

elif page == PACK and OWNER:
    st.markdown("#### Build Desktop Post Pack")
    trips = _trips()
    src = st.radio("From", ["A logged trip", "Current live lake read"], horizontal=True,
                   index=0 if not trips.empty else 1)
    if src == "A logged trip":
        if trips.empty:
            st.caption("No trips logged yet. Log one in Trip & Sonar Log, or use the current live lake read.")
        else:
            pick = st.selectbox("Trip", trips["id"].tolist(),
                                format_func=lambda i: " · ".join(str(x) for x in trips.loc[trips["id"] == i, ["id", "fish_date", "lake", "trip_type", "outcome"]].iloc[0]))
            _show_pack(trips[trips["id"] == pick].iloc[0].to_dict())
    else:
        a, b = st.columns(2)
        p_type = a.radio("Trip", ["Pre-Fish", "Tournament Day"], horizontal=True)
        p_folder = b.text_input("Google Drive folder", _default_folder(date.today()))
        p_hyp = st.text_area("Hypothesis", height=70, placeholder="What you expect the bass to do, and why")
        _show_pack({**_live_read(), "lake": lake_key, "fish_date": str(cond.get("fish_date") or date.today()),
                    "trip_type": p_type, "drive_folder": p_folder, "hypothesis": p_hyp})
