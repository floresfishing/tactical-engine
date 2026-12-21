"""KS SHORELINE & WIND // PUBLIC WATER SCOUT

A free, anonymous Kansas public-water tool for bank anglers and kayak anglers. No accounts, no codes, no tracking:
the URL opens straight into the live read. Everything shown is public: USGS and Corps water data, the Open-Meteo
forecast, the USGS shoreline, OpenStreetMap public access (ramps, piers, dams, jetties, park shorelines) and KDWP's
lake-wide sampling. Nobody's waypoints are in it.

Owner tools (Trip & Sonar Log, the database, the Desktop Post Pack) exist only behind `?owner=1` plus the admin_pin
from Streamlit Secrets.
"""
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
    for name in ("config", "resilience", "access_pass", "share_kit", "lakes", "apis", "engine", "db", "shore_engine", "map_engine", "shoreline_intel", "lake_intel", "science_engine", "post_pack",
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

_reload_changed_modules()

import access_pass as PASS
import share_kit as SHARE
import streamlit.components.v1 as components
import apis
import config as C
import db
import engine as E
import lakes as LK
from lake_intel import calm_pockets, get_lake_intel, get_ramps_for_lake
from lakes import LAKES, lake_key_for, next_event
import science_engine as SCI
import shoreline_intel as SI
import post_pack as PP
import resilience as RES
import usace_engine as USACE
import kdwp_sampler as KD
import starting_point as SP
from html import escape as _esc
from map_engine import (shore_exposure, OUTLINE_COLORS, build_map, fetch_lake_polygons, lake_outline_png,
                        point_fetch_mi, search_kansas_lakes)

APP_TITLE = "KS SHORELINE & WIND // PUBLIC WATER SCOUT"
st.set_page_config(page_title="KS Shoreline & Wind // Public Water Scout", page_icon="🌊", layout="wide",
                   initial_sidebar_state="collapsed")

# Apple iOS dark (OLED) palette, matching .streamlit/config.toml
BLUE, GREEN, AMBER, RED = "#0A84FF", "#30D158", "#FF9F0A", "#FF453A"
CYAN, BG, CARD, CARD2, BORDER, INK, MUTED = "#64D2FF", "#000000", "#1C1C1E", "#2C2C2E", "#2C2C2E", "#F5F5F7", "#8E8E93"
SYS = '-apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Helvetica Neue", sans-serif'

st.markdown(f"""<style>
html, body, [class*="css"], .stMarkdown, p, label, input, textarea, button, h1, h2, h3, h4, [data-testid="stMetricValue"] {{
    font-family: {SYS} !important; -webkit-font-smoothing: antialiased; }}
h1, h2, h3, h4 {{ font-weight: 700 !important; letter-spacing: -0.02em; }}
html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{ overflow-x: hidden !important; max-width: 100vw !important; background:{BG}; }}
/* No Streamlit chrome: no header bar, hamburger, toolbar, sidebar toggle or footer. */
header[data-testid="stHeader"], #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] {{ display: none !important; }}
.block-container {{ padding-top: 1.1rem !important; padding-bottom: 2rem !important; max-width: 1100px; }}
@media (max-width: 640px) {{ .block-container {{ padding-left: .75rem !important; padding-right: .75rem !important; }} }}
.ios-card {{ background:{CARD}; border:1px solid {BORDER}; border-radius:16px; padding:14px 16px; margin-bottom:10px; }}
.ios-label {{ font-size:12px; font-weight:600; color:{MUTED}; text-transform:uppercase; letter-spacing:.04em; margin-bottom:4px; }}
.ios-title {{ font-size:clamp(24px,6vw,32px); font-weight:700; color:{INK}; line-height:1.1; letter-spacing:-.02em; }}
.ios-pill {{ display:inline-block; padding:7px 14px; border-radius:999px; font-weight:700; font-size:clamp(13px,3.6vw,16px);
    letter-spacing:.01em; color:#000; }}
.ios-link {{ display:inline-flex; align-items:center; gap:6px; min-height:44px; padding:0 16px; border-radius:12px;
    background:{BLUE}; color:#fff !important; font-weight:600; text-decoration:none !important; }}
.ios-row {{ display:flex; justify-content:space-between; align-items:center; gap:10px; padding:12px 0; border-top:1px solid {BORDER}; }}
.ios-row:first-child {{ border-top:0; }}
.ios-tag {{ display:inline-block; font-size:12px; font-weight:600; padding:3px 9px; border-radius:999px; border:1px solid {BORDER}; }}
.hud-card {{ background:{CARD}; border:1px solid {BORDER}; border-radius:16px; padding:14px 16px; margin-bottom:10px; }}
.hud-label {{ font-size:12px; font-weight:600; color:{MUTED}; margin-bottom:4px; }}
.hud-sub {{ font-size:12px; font-weight:600; color:{MUTED}; letter-spacing:.04em; }}
[data-testid="stMetric"] {{ background:{CARD}; border:1px solid {BORDER}; border-radius:16px; padding:12px 14px; }}
[data-testid="stMetricValue"] {{ font-weight:700; font-size:clamp(20px, 5.4vw, 30px) !important; }}
[data-testid="stMetricValue"] > div {{ overflow:visible !important; text-overflow:clip !important; }}
[data-testid="stButtonGroup"] button, .stButton button, [data-testid="stPills"] button {{ min-height:44px; font-weight:600 !important; }}
[data-testid="stExpander"] details {{ border:1px solid {BORDER} !important; border-radius:16px !important; background:{CARD}; }}
iframe[title*="streamlit_folium"] {{ width:100% !important; max-width:100% !important; border-radius:16px; }}
/* Touch screens: no table download/fullscreen toolbar (a download in a home-screen app has no way back). */
@media (pointer: coarse) {{ [data-testid="stElementToolbar"] {{ display:none !important; }} }}
.ff-tiles {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:6px; }}
@media (max-width: 640px) {{ .ff-tiles {{ grid-template-columns:repeat(2,minmax(0,1fr)); }}
  [data-testid="stElementContainer"]:has([data-testid="stButtonGroup"]) [data-testid="stButtonGroup"] button {{ padding:6px 4px !important; font-size:14px !important; }} }}
</style>""", unsafe_allow_html=True)

@st.cache_resource(ttl=300, show_spinner=False)
def _engine():
    """One database connection pool per server, rebuilt every 5 minutes (so a Supabase blip heals by itself)."""
    return db.get_engine()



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
    early = "" if late else f'<span style="color:{MUTED};font:600 12px -apple-system,BlinkMacSystemFont,sans-serif"> (before 7:00 PM)</span>'
    pk = "".join(f'<li style="margin:0 0 4px"><b>{p["sector"]} shoreline</b> · {p["dist_mi"]:.1f} mi @ {p["heading"]}'
                 f' <span style="color:{MUTED}">· max fetch {p["max_fetch"]:.2f} mi</span></li>' for p in c["pockets"])
    pk = pk or f'<li style="color:{MUTED}">Shoreline map didn\'t load, so no pockets ranked.</li>'
    rules = "".join(f'<li style="margin:0 0 3px"><b>{h}:</b> {t}</li>' for h, t in _rules_for(c))
    return f"""
    <div class="hud-card" style="border-top:4px solid {AMBER};padding:16px 18px;border-radius:16px">
      <div class="hud-label">7:00 PM CUTOFF CARD · {name.upper()}</div>
      <div style="font:700 18px -apple-system,BlinkMacSystemFont,sans-serif;color:{INK};margin:2px 0 8px">Frozen {stamp}{early}</div>
      <div style="font-size:15px;color:{INK};line-height:1.6">{facts}</div>
      <div class="hud-label" style="margin-top:10px">Top calm leeward pockets</div>
      <ol style="margin:4px 0 0;padding-left:20px;color:{INK};font-size:14.5px">{pk}</ol>
      <div class="hud-label" style="margin-top:10px">{C.SEASON} KKA rules</div>
      <ul style="margin:4px 0 0;padding-left:20px;color:{INK};font-size:14px">{rules}</ul>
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
        font=dict(color=INK, family=SYS, size=12),
        legend=dict(orientation="h", y=1.14, bgcolor="rgba(0,0,0,0)"),
        xaxis=dict(gridcolor=BORDER, showline=False),
        yaxis=dict(gridcolor=BORDER, showline=False),
    )
    return fig


def _secret(name: str, default: str | None = None) -> str | None:
    try:
        v = st.secrets.get(name, default)
    except Exception:
        v = default
    return str(v).strip() if v not in (None, "") else None


ADMIN_PIN = _secret("admin_pin")          # Streamlit Secrets ONLY. Never give it a default here: this repo is public and
                                          # anyone who reads the code could open Owner mode and edit your logs.
# "Remember this phone" for Owner mode: signed with the PIN plus a server-only secret, never the PIN alone (access_pass.py).
_DBU = _secret("db_url") or ""
OWNER_KEY = PASS.owner_key(ADMIN_PIN, _secret("remember_secret")
                           or (_DBU if re.match(r"^[a-z0-9+]+://[^:/@]+:[^@]+@", _DBU) else None))   # a db_url with a password


def _matches(entered: str, real: str | None) -> bool:
    return bool(real) and hmac.compare_digest((entered or "").strip().upper().encode(), real.strip().upper().encode())


def _ua() -> str:
    try:
        return st.context.headers.get("User-Agent", "") or ""
    except Exception:
        return ""


PHONE = SHARE.is_phone(_ua())


def _cookie(tier: str, value: str | None) -> None:
    """Owner "remember this phone" cookie only. Visitors get no cookies."""
    components.html(SHARE.cookie_html(PASS.COOKIES[tier], value, PASS.OWNER_DAYS * 86400), height=0)


def _ampm(h: int) -> str:
    return f"{h % 12 or 12}{'am' if h < 12 else 'pm'}"


def _section(title: str, sub: str) -> None:
    st.markdown(f'<div style="margin:18px 0 6px"><div class="ios-label">{sub}</div>'
                f'<div style="font-size:21px;font-weight:700;color:{INK};letter-spacing:-.01em">{title}</div></div>',
                unsafe_allow_html=True)


# ======================= INVISIBLE OWNER DRAWER: only with ?owner=1 in the link AND the PIN =======================
OWNER_LINK = st.query_params.get("owner") == "1"
FORGET = bool(st.session_state.pop("_forget", False))    # just pressed Lock: clear the remembered phone
if FORGET:
    _cookie("owner", None)
if st.session_state.pop("_forget_phone", False):          # "Forget this phone": Owner stays open for this visit only
    _cookie("owner", None)
if not OWNER_LINK:
    st.session_state.pop("role", None)                    # no ?owner=1, no owner tools, whatever the session held
elif st.session_state.get("role") != "owner":
    _own = None if FORGET else PASS.from_cookie("owner")
    if _own and OWNER_KEY and PASS.check(_own, "owner", OWNER_KEY):
        st.session_state["role"] = "owner"
        st.session_state["_owner_pass"] = _own
OWNER = OWNER_LINK and st.session_state.get("role") == "owner"
if OWNER and st.session_state.get("_owner_pass_new"):     # just signed in with "Remember this phone" ticked
    st.session_state["_owner_pass"] = st.session_state.pop("_owner_pass_new")
    _cookie("owner", st.session_state["_owner_pass"])

if OWNER_LINK and not OWNER:
    with st.expander("Owner sign-in", expanded=True):
        tries = st.session_state.get("gate_tries", 0)
        if not ADMIN_PIN:
            st.caption("Owner mode is off: add admin_pin to this app's Secrets.")
        elif tries >= 6:
            st.error("Too many tries. Reload the page to try again.")
        else:
            with st.form("gate"):
                code = st.text_input("Owner PIN", type="password")
                remember = st.checkbox(f"Remember this phone for Owner mode ({PASS.OWNER_DAYS} days)", value=False,
                                       key="remember_owner", disabled=OWNER_KEY is None,
                                       help="Keeps Owner mode open on this phone with a signed pass in a cookie (never the "
                                            "PIN). Lock or 'Forget this phone' clears it."
                                            + (" Needs remember_secret in Secrets first." if OWNER_KEY is None else ""))
                if st.form_submit_button("Open Owner mode", type="primary", width="stretch"):
                    if _matches(code, ADMIN_PIN):
                        st.session_state["role"] = "owner"
                        if remember and OWNER_KEY:
                            st.session_state["_owner_pass_new"] = PASS.make("owner", OWNER_KEY, days=PASS.OWNER_DAYS)
                        st.rerun()
                    else:
                        st.session_state["gate_tries"] = tries + 1
                        st.error("Too many tries. Reload the page to try again." if tries + 1 >= 6 else "That PIN didn't work.")

eng = _engine() if OWNER else None        # visitors never open the database

# ======================= TOP CONTROL STRIP: mode · lake · view, all in the link =======================
MODES = ["Bank Angler", "Kayak Launch"]
VIEWS = ["Scout", "Water & Biology", "KS Ranker"]
_ALIAS = {"bank": "Bank Angler", "kayak": "Kayak Launch"}
_qm = (st.query_params.get("mode") or "").strip().lower()
if "mode" not in st.session_state and _qm in _ALIAS:        # ?mode=Bank / ?mode=Kayak short links
    st.session_state["mode"] = _ALIAS[_qm]
LAKE_OPTS = LK.lake_options()
PRESETS = LK.preset_keys()
_DEFAULT_LAKE = C.FEATURED_LAKE if C.FEATURED_LAKE in PRESETS else lake_key_for(next_event()[0])
_go = st.session_state.pop("_go_lake", None)                 # "Open on the scout map" from the ranker
if _go in LAKE_OPTS:
    st.session_state["lake"] = _go
_cur = st.session_state.get("lake") or st.query_params.get("lake") or _DEFAULT_LAKE
st.session_state["lake_pill"] = _cur if _cur in PRESETS else None


def _pill_pick() -> None:
    if st.session_state.get("lake_pill"):
        st.session_state["lake"] = st.session_state["lake_pill"]


st.markdown(f'<div class="ios-label" style="margin:0 0 6px;color:{MUTED}">{APP_TITLE}</div>', unsafe_allow_html=True)
_iab = SHARE.in_app_browser(_ua())       # Instagram / TikTok / Facebook browsers: one line with the way out
if _iab:
    st.info(SHARE.in_app_note(_iab), icon="📱")
MODE = st.segmented_control("Angler mode", MODES, default=None if "mode" in st.session_state else MODES[0],
                            required=True, selection_mode="single", key="mode", bind="query-params",
                            label_visibility="collapsed", width="stretch") or MODES[0]
st.pills("KKA lakes", PRESETS, selection_mode="single", key="lake_pill", on_change=_pill_pick, label_visibility="collapsed")
LAKE_PICK = st.selectbox("Any Kansas lake", LAKE_OPTS, index=LAKE_OPTS.index(_DEFAULT_LAKE), key="lake",
                         bind="query-params", label_visibility="collapsed",
                         placeholder="Search any Kansas reservoir or State Fishing Lake")
VIEW = st.segmented_control("View", VIEWS, default=None if "view" in st.session_state else VIEWS[0], required=True,
                            selection_mode="single", key="view", bind="query-params", label_visibility="collapsed",
                            width="stretch") or VIEWS[0]
KAYAK = MODE == "Kayak Launch"
lake_name, lake, lake_key = LK.resolve(LAKE_PICK)

# Owner drawer: its own pages, never shown to visitors
TRIP, PACK, PUBLIC_PAGE = "Trip & Sonar Log", "Desktop Post Pack", "Public Scout"
OWNER_PAGES = ["The Call", "Pattern DB", "Data Explorer"]
page = PUBLIC_PAGE
if OWNER:
    with st.container(border=True):
        o1, o2 = st.columns([3, 1])
        page = o1.segmented_control("Owner drawer", [PUBLIC_PAGE, TRIP, PACK], default=PUBLIC_PAGE, required=True,
                                    selection_mode="single", key="nav", label_visibility="collapsed") or PUBLIC_PAGE
        if o2.button("Lock", width="stretch"):
            for k in ("role", "nav", "old_tool", "_owner_pass", "_owner_pass_new"):
                st.session_state.pop(k, None)
            st.session_state["_forget"] = True
            st.rerun()
        if db.is_persistent(eng):
            st.caption("🟢 Owner mode · database connected (permanent)")
        else:
            st.caption("⚠️ Owner mode · temp storage. Add `db_url` in Secrets to keep data.")
        _op = st.session_state.get("_owner_pass")
        if _op and PASS.expires_day(_op):
            _until = date.fromordinal(date(1970, 1, 1).toordinal() + PASS.expires_day(_op))
            st.caption(f"📱 This phone is remembered for Owner mode until {_until:%b %d, %Y}.")
            if st.button("Forget this phone", width="stretch"):
                st.session_state.pop("_owner_pass", None)
                st.session_state["_forget_phone"] = True
                st.rerun()
PUBLIC = page == PUBLIC_PAGE

# Kayak wind limits: the inputs sit at the bottom of the page; their values are read here (kept all session)
safe_s = st.session_state.get("lim_safe_s", C.WIND_SAFE[0])
safe_g = st.session_state.get("lim_safe_g", C.WIND_SAFE[1])
grind_s = st.session_state.get("lim_grind_s", C.WIND_GRIND[0])
grind_g = st.session_state.get("lim_grind_g", C.WIND_GRIND[1])

cond = st.session_state.setdefault("cond", {})
intel = get_lake_intel(lake_key)
_DAYBOX = st.expander("🕓 Fishing day & hours", expanded=False)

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


@st.cache_data(ttl=86400, show_spinner=False)
def c_access_live(bbox: tuple) -> list | None:
    """Public ramps, piers, dams and park shorelines from OpenStreetMap (Overpass), cached a day."""
    pts = SI.fetch_live(bbox)
    if pts is None:
        raise RuntimeError("overpass down")       # raising keeps a failure out of the cache
    return pts


# ---------- Shared data stage: every view reads the same conditions, fetched in parallel and cached 30 min ----------
NEED_DATA = (PUBLIC and VIEW != "KS Ranker") or (OWNER and page in (TRIP, PACK))
level = flow = None
sites = None
_IN_SER, _OUT_SER = [], []
lvl_code = site = None
offset = None
wx = None
w = None
_DAM: dict = {}
_SCI_FUT = None
if NEED_DATA:   # Scout, Water & Biology and the owner's trip log all read the same live conditions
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
        c_day, c_hr = _DAYBOX.columns([1, 1.4])
        day = c_day.selectbox("Fishing day", days, format_func=lambda d: d.strftime("%a %b %d"), key="day", label_visibility="collapsed")
        h1, h2 = c_hr.select_slider("On the water", options=list(range(4, 21)), value=(5, 11), key="hours",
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
    if PUBLIC and VIEW == "Water & Biology":
        _SCI_KEY, _sci_cond = SCI.science_query(cond, lake_key), dict(cond)
        _SCI_FUT = (_SCI_KEY, _bg_start(lambda: c_sci(_SCI_KEY, lake_key, _sci_cond)))


# ======================= SIMULATOR: what-if lake physics =======================
SIM = False
view = cond           # what the map and the science read: today's conditions, or the simulated ones
_PTS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
if PUBLIC and VIEW in ("Scout", "Water & Biology") and not lake.get("statewide"):
    with st.expander("🧪 What-if simulator", expanded=bool(st.session_state.get("sim_on"))):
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
            st.markdown(f'<div class="hud-card" style="padding:10px 14px;border-left:4px solid {CYAN};font-size:14.5px;color:{INK}">'
                        f'🧪 <b>Simulation on:</b> {sim_mph} mph from the {sim_dir}, pool {sim_off:+.1f} ft, water {sim_wt}°F. '
                        'The wave map and the lake science below show this, not today. The shoreline outline is the '
                        'mapped lake, so the pool slider changes the ecology read, not the map\'s edges.</div>',
                        unsafe_allow_html=True)


# ---------- Public access + shoreline physics for today's wind (shared by the hero, the map and the lists) ----------
def _polys() -> tuple[list, list]:
    if lake.get("statewide"):
        return [], []
    try:
        return fetch_lake_polygons(lake["lat"], lake["lon"], lake_key)
    except Exception:
        return [], []


def _access(outers: list, inners: list) -> tuple[list, str]:
    live = None
    bb = SI.bbox_of(outers)
    if bb:
        try:
            live = c_access_live(tuple(round(v, 4) for v in bb))
        except Exception:
            live = None
    _ik = re.sub(r"\s+(Lake|Reservoir)$", "", lake_key)
    return SI.access_points(lake_key, outers, inners, draft=get_ramps_for_lake(lake_key) or get_ramps_for_lake(_ik),
                            live=live, snap_key=LK.access_key(lake_key))


def _scout_read() -> dict:
    """Everything the Scout view needs for today's (or the simulated) wind."""
    out = {"outers": [], "inners": [], "res": {"n": 0}, "spots": [], "src": "none", "ramps": [], "banks": []}
    if not PUBLIC or VIEW != "Scout":
        return out
    outers, inners = _polys()
    out.update(outers=outers, inners=inners)
    spots, src = _access(outers, inners)
    out.update(spots=spots, src=src)
    wf, mph = view.get("wind_from_deg"), view.get("wind_mph")
    if outers and wf is not None and mph is not None:
        try:
            out["res"] = shore_exposure(outers, inners, float(wf), float(mph),
                                        (round(lake["lat"], 4), round(lake["lon"], 4), lake_key.lower(), round(float(wf)), round(float(mph))))
        except Exception:
            out["res"] = {"n": 0}
    season = SI.today_season(view.get("water_temp_f"), st.session_state.get("day") or date.today())
    ev = SI.evaluate(spots, out["res"], float(mph or 0), pool_offset=view.get("pool_offset_ft"),
                     outflow_cfs=(_DAM or {}).get("outflow_cfs"), season=season, fetch_fn=point_fetch_mi,
                     outers=outers, inners=inners, wind_from_deg=float(wf) if wf is not None else None)
    out["ramps"] = [s for s in ev if s["kind"] == "ramp"]
    out["banks"] = [s for s in ev if s["kind"] in SI.BANK_KINDS]
    out["season"] = season
    return out


SR = _scout_read()
_PILL = {"glassy": GREEN, "choppy": AMBER, "blown": RED, "push": AMBER, "calm": GREEN, "surge": RED, "none": MUTED}


def _maps_btn(url: str, text: str = "Open in Maps") -> str:
    return f'<a class="ios-link" href="{url}" target="_blank" rel="noopener">📍 {text}</a>'


def _hero() -> None:
    """The 3-second verdict: one status pill and the #1 public spot for this mode, with 1-tap directions."""
    wf, mph = view.get("wind_from_deg"), view.get("wind_mph")
    when = ("What-if" if SIM else (f'{st.session_state["day"].strftime("%a %b %d")} · '
                                    f'{_ampm(st.session_state.get("hours", (5, 11))[0])}–{_ampm(st.session_state.get("hours", (5, 11))[1])}'
                                    if st.session_state.get("day") else "Today"))
    if lake.get("statewide"):
        st.markdown(f'<div class="ios-card"><div class="ios-label">{when}</div><div class="ios-title">{_esc(lake_name)}</div>'
                    f'<div style="color:{INK};margin-top:8px">This stop can be any Kansas State Fishing Lake. Pick one in '
                    f'the lake search above to load its shoreline, access and wind.</div></div>', unsafe_allow_html=True)
        return
    if KAYAK:
        key, label = SI.basin_status(SR["res"], float(mph or 0), view.get("wind_rating") or cond.get("wind_rating"))
        best = SR["ramps"][0] if SR["ramps"] else None
        what = "#1 wind-sheltered public launch"
    else:
        best = SR["banks"][0] if SR["banks"] else None
        key, label = SI.bank_status(best)
        what = "#1 fishable public bank / pier / dam"
    if wf is None or mph is None:
        key, label = "none", "FORECAST NOT LOADING"
    col = _PILL.get(key, MUTED)
    if best:
        unver = "" if best.get("verified", True) else f' <span style="color:{AMBER}">· coordinates unverified</span>'
        why = best["notes"][0] if best.get("notes") else ""
        spot = (f'<div class="ios-label" style="margin-top:14px">{what}</div>'
                f'<div style="font-size:19px;font-weight:700;color:{INK}">{SI.KIND_ICON.get(best["kind"], "📍")} {_esc(best["name"])}</div>'
                f'<div style="color:{MUTED};font-size:14px;margin:2px 0 10px">{SI.KIND_LABEL[best["kind"]]} · {best["tag"]} · '
                f'waves ~{best["hs_ft"]:.1f} ft{unver}<br>{_esc(why)}</div>{_maps_btn(best["url"])}')
    else:
        spot = (f'<div style="color:{MUTED};margin-top:12px">No public {"launch ramps" if KAYAK else "bank access"} are mapped '
                f'on this lake yet.</div>' if SR["res"].get("n") else
                f'<div style="color:{AMBER};margin-top:12px">The shoreline data is not loading, so launches and banks cannot be rated '
                f'right now. Check the wind yourself before you go.</div>')
    wline = (f'{float(mph):.0f} mph from the {E.compass(float(wf))}, gusts {float(view.get("gust_mph") or mph):.0f}'
             if wf is not None and mph is not None else "")
    st.markdown(f'<div class="ios-card" style="padding:16px 18px"><div class="ios-label">{"Kayak launch" if KAYAK else "Bank angler"} · {when}</div>'
                f'<div class="ios-title">{_esc(lake_name)}</div>'
                f'<div style="margin:10px 0 2px"><span class="ios-pill" style="background:{col}">{label}</span></div>'
                f'<div style="color:{MUTED};font-size:14px">{wline}</div>{spot}</div>', unsafe_allow_html=True)


def _metric_grid() -> None:
    """2 x 2 on every screen: wind & gusts, pool offset, dam release, water temp."""
    wf, mph = view.get("wind_from_deg"), view.get("wind_mph")
    pool = view.get("pool_offset_ft") if SIM else offset
    out_cfs = (_DAM or {}).get("outflow_cfs")
    if out_cfs is None:
        out_cfs = cond.get("outflow_cfs")
    hci = USACE.current_index(out_cfs, (_DAM or {}).get("inflow_cfs"), (_DAM or {}).get("inflow_d48")) if out_cfs is not None else None
    t = view.get("water_temp_f") if (SIM or "water_temp_f" in cond) else None
    _mon = (st.session_state.get("day") or date.today()).month
    a, b = st.columns(2)
    a.metric("Wind & gusts", f"{float(mph):.0f} mph {E.compass(float(wf))}" if mph is not None and wf is not None else "—",
             f"gusts {float(view.get('gust_mph') or 0):.0f} mph" if mph is not None else None, delta_color="off", border=True)
    b.metric("Pool vs normal", f"{float(pool):+.1f} ft" if pool is not None else "—",
             (f"{cond['water_change_48h']:+.1f} ft / 48 h" if cond.get("water_change_48h") is not None and not SIM else None),
             delta_color="off", border=True)
    c, d = st.columns(2)
    c.metric("Dam release", f"{out_cfs:,.0f} cfs" if out_cfs is not None else "—", hci["label"] if hci else None,
             delta_color="off", border=True)
    d.metric("Water temp", f"{float(t):.0f}°F" if t is not None else f"~{SP.TYPICAL_TEMP_F[_mon]}°F",
             None if t is not None else "seasonal typical", delta_color="off", border=True)


def _access_rows(items: list[dict], limit: int = 12) -> str:
    tagcol = {SI.TAGS["push"]: AMBER, SI.TAGS["cross"]: AMBER, SI.TAGS["calm"]: GREEN, SI.TAGS["surge"]: RED,
              SI.RAMP_TAGS["calm"]: GREEN, SI.RAMP_TAGS["chop"]: AMBER, SI.RAMP_TAGS["blown"]: RED}
    rows = []
    for i, s in enumerate(items[:limit], 1):
        c = tagcol.get(s["tag"], MUTED)
        unv = "" if s.get("verified", True) else " · unverified"
        rows.append(f'<div class="ios-row"><div style="min-width:0"><div style="font-weight:600;color:{INK}">{i}. '
                    f'{SI.KIND_ICON.get(s["kind"], "📍")} {_esc(s["name"])}</div>'
                    f'<div style="font-size:13px;color:{MUTED}">{SI.KIND_LABEL[s["kind"]]} · ~{s["hs_ft"]:.1f} ft waves'
                    f'{unv}</div><span class="ios-tag" style="color:{c};border-color:{c};margin-top:4px">{s["tag"]}</span></div>'
                    f'<a href="{s["url"]}" target="_blank" rel="noopener" style="color:{BLUE};font-weight:600;white-space:nowrap;'
                    f'min-height:44px;display:flex;align-items:center">Maps ›</a></div>')
    return '<div class="ios-card" style="padding:4px 16px">' + "".join(rows) + "</div>"


def _chart48() -> None:
    if wx is None or wx.empty:
        return
    now = pd.Timestamp.now(tz="America/Chicago").floor("h")
    h = wx[(wx["time"] >= now) & (wx["time"] < now + pd.Timedelta(hours=48))].copy()
    if h.empty:
        return
    lim = ((safe_s, safe_g), (grind_s, grind_g))
    rc = {"Safe": GREEN, "Chop": AMBER, "Small-Craft Grind": RED}
    cols = [rc[E.wind_rating(float(a_), float(b_), *lim)] for a_, b_ in zip(h["wind_mph"], h["gust_mph"])]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=h["time"], y=h["wind_mph"], marker_color=cols, name="Wind", hovertemplate="%{x|%a %-I%p}: %{y:.0f} mph"))
    fig.add_trace(go.Scatter(x=h["time"], y=h["gust_mph"], name="Gusts", mode="lines",
                             line=dict(color=INK, width=1.5, dash="dot"), hovertemplate="gusts %{y:.0f} mph"))
    fig.add_hline(y=safe_s, line_color=GREEN, line_dash="dot")
    fig.add_hline(y=grind_s, line_color=RED, line_dash="dot")
    st.plotly_chart(style_chart(fig, 230), width="stretch", config={"displayModeBar": False})
    # Launch windows: 2+ daylight hours in a row inside the safe limits
    wins, run = [], []
    for r in h.itertuples():
        ok = E.wind_rating(float(r.wind_mph), float(r.gust_mph), *lim) == "Safe" and 5 <= r.time.hour <= 20
        if ok and run and (r.time - run[-1].time) == pd.Timedelta(hours=1):
            run.append(r)
        else:
            if len(run) >= 2:
                wins.append(run)
            run = [r] if ok else []
    if len(run) >= 2:
        wins.append(run)
    st.caption(("Calm launch windows: " + " · ".join(f"{w_[0].time.strftime('%a')} {_ampm(w_[0].time.hour)}–{_ampm(w_[-1].time.hour + 1)}"
                                                     for w_ in wins[:4])) if wins else
               "No 2-hour-plus calm daylight windows in the next 48 hours at your wind limits.")


# ======================= VIEW 1: SCOUT =======================
@st.fragment
def _view_scout() -> None:
    _hero()
    for _n in RES.notices(sources={"usgs", "meteo", "nhd", "osm"} | ({"usace"} if USACE.match_reservoir(lake_key, lake["lat"], lake["lon"]) else set())):
        st.caption("⚠️ " + _n)
    _metric_grid()
    if lake.get("statewide"):
        return
    wf, mph = view.get("wind_from_deg"), view.get("wind_mph")
    pan = st.toggle("Interactive Map Pan", value=False, key="map_pan",
                    help="Off: the map stays put and the page scrolls smoothly past it. On: drag and pinch to move and zoom.")
    wps, pinning, mode_ = None, False, None
    if OWNER:      # the owner's own waypoints and pin drop: never shown to anyone else
        wps = db.frame(eng, db.waypoints)
        wps = wps[wps["lake"] == lake_key] if not wps.empty else wps
        pinning = st.toggle("📍 Owner: tap the map to drop a waypoint", value=False, key="map_pin")
        mode_ = "Drop waypoint" if pinning else None
    focus = SR["ramps"] if KAYAK else SR["banks"]
    others = SR["banks"] if KAYAK else SR["ramps"]
    top = focus[0]["name"] if focus else None
    m = build_map((lake["lat"], lake["lon"]), lake["zoom"], None, 3.0, wf, mph, wps, lake_name=lake_key,
                  interactive=pan, access=focus + others, top_name=top)
    out = st_folium(m, height=380, use_container_width=True, returned_objects=["last_clicked"] if pinning else [],
                    key=f"map:{lake_key}:{'pan' if pan else 'still'}")
    click = (out or {}).get("last_clicked") if pinning else None
    if pinning and click and st.session_state.get("last_click") != click:
        st.session_state["last_click"] = click
        st.session_state["pending_wp"] = (click["lat"], click["lng"])
    _src = {"live": "OpenStreetMap (live)", "snapshot": "OpenStreetMap snapshot in this app",
            "draft": "a draft ramp list (unverified)", "none": "no mapped public access yet"}[SR["src"]]
    st.caption(f"Public access from {_src}. Only public ramps, piers, dams, jetties and park shorelines; nobody's spots.")
    if OWNER and mode_ and st.session_state.get("pending_wp"):
        _owner_waypoint_form()

    if KAYAK:
        _section("Public launch ramps, most sheltered first", "KAYAK LAUNCH · RANKED FOR TODAY'S WIND")
        st.markdown(_access_rows(SR["ramps"]) if SR["ramps"] else
                    f'<div class="ios-card" style="color:{MUTED}">No public ramps mapped on this lake yet.</div>', unsafe_allow_html=True)
        st.caption("KKA rule: no portaging. Launch from a legal public ramp.")
        zs = SP.zones(SR["res"], view.get("water_temp_f"), view.get("pool_offset_ft") if SIM else offset,
                      safe_only=(view.get("wind_rating") or cond.get("wind_rating")) == "Small-Craft Grind",
                      today=st.session_state.get("day") or date.today(),
                      ref=(SR["ramps"][0]["lat"], SR["ramps"][0]["lon"]) if SR["ramps"] else None)
        if zs:
            _section("Where to paddle first", "TOP SHORELINE ZONES · PUBLIC DATA ONLY")
            st.markdown('<div class="ios-card" style="padding:4px 16px">' + "".join(
                f'<div class="ios-row"><div style="min-width:0"><div style="font-weight:600;color:{INK}">{i}. {z["title"]}</div>'
                f'<div style="font-size:13px;color:{MUTED}">Waves {z["waves"]} · start {z["depth"][0]}–{z["depth"][1]} ft · '
                f'{z["length_mi"]:.1f} mi of bank' + (f' · {z["from_ramp_mi"]:.1f} mi {z["from_ramp_dir"]} of the ramp' if z.get("from_ramp_mi") is not None else "")
                + f'</div></div><a href="{z["url"]}" target="_blank" rel="noopener" style="color:{BLUE};font-weight:600;'
                f'white-space:nowrap;min-height:44px;display:flex;align-items:center">Maps ›</a></div>'
                for i, z in enumerate(zs, 1)) + "</div>", unsafe_allow_html=True)
            st.caption(zs[0]["why"])
    else:
        _section("Public bank access, best first", "BANK ANGLER · PIERS · DAM RIPRAP · JETTIES · PARK SHORELINES")
        st.markdown(_access_rows(SR["banks"]) if SR["banks"] else
                    f'<div class="ios-card" style="color:{MUTED}">No public bank access mapped on this lake yet. '
                    f'The emerald and amber shoreline on the map still shows the calm and bait-push banks.</div>', unsafe_allow_html=True)
        if (view.get("pool_offset_ft") if SIM else offset) is not None:
            _p = float(view.get("pool_offset_ft") if SIM else offset)
            st.caption(f"Pool {_p:+.1f} ft: " + ("low bank and trails may be flooded; riprap and piers stay fishable." if _p >= 2 else
                       "rock shelves on riprap and points are exposed and walkable." if _p <= -2 else "bank access is near normal."))
    _section("Next 48 hours", "WIND & LAUNCH WINDOWS")
    _chart48()
    if KAYAK and not SIM:
        with st.expander("🕖 Tournament eve: freeze the 7:00 PM cutoff card"):
            _cutoff_card()


def _owner_waypoint_form() -> None:
    pend = st.session_state.get("pending_wp")
    with st.form("wp", clear_on_submit=True):
        st.markdown(f"**New Waypoint (owner only)** · `{pend[0]:.5f}, {pend[1]:.5f}`")
        (a, b), (c, d) = st.columns(2), st.columns(2)
        nm = a.text_input("Spot Name", placeholder="North Point Ledge")
        stc = b.selectbox("Structure", E.STRUCTURES)
        sub = c.selectbox("Bottom", E.SUBSTRATES)
        dep = d.number_input("Depth (ft)", 0.0, 120.0, 8.0, 0.5)
        nt = st.text_input("Notes")
        if st.form_submit_button("Save Waypoint", type="primary"):
            db.add(eng, db.waypoints, dict(lake=lake_key, name=nm, lat=pend[0], lon=pend[1], structure=stc,
                                           substrate=sub, depth_ft=dep or None, notes=nt, created=db.now_iso()))
            st.session_state.pop("pending_wp", None)
            st.rerun()


def _cutoff_card() -> None:
    _ck = f"cutoff:{lake_key}"
    if st.button("🕖 Freeze 7:00 PM Cutoff Card", width="stretch",
                 help="2027 KKA pre-fishing ends at 7:00 PM the evening before the event. Freeze tonight's read."):
        _pk = calm_pockets((lake["lat"], lake["lon"]), lake_key, cond.get("wind_from_deg"), cond.get("wind_mph"))
        st.session_state[_ck] = dict(
            frozen=pd.Timestamp.now(tz="America/Chicago"), key=lake_key, offset=cond.get("pool_offset_ft"),
            level=cond.get("water_level_ft"), trend=cond.get("water_trend"), d48=cond.get("water_change_48h"),
            day=st.session_state.get("day"), hours=st.session_state.get("hours"), wind=cond.get("wind_mph"),
            gust=cond.get("gust_mph"), frm=cond.get("wind_from_deg"), rating=cond.get("wind_rating"),
            pockets=[dict(p_) for p_ in _pk], shift=_wind_shift(w))
    _cut = st.session_state.get(_ck)
    if _cut:
        st.markdown(cutoff_card_html(lake_name, _cut), unsafe_allow_html=True)
        _fn = f"cutoff_{re.sub(r'[^A-Za-z0-9]+', '_', lake_key).strip('_')}.md"
        if PHONE:   # a download in a home-screen app replaces the app with no way back
            components.html(SHARE.text_share_html(cutoff_card_md(lake_name, _cut), _fn, f"7:00 PM cutoff card · {lake_name}"), height=86)
        else:
            st.download_button("⬇️ Save cutoff card (.md)", cutoff_card_md(lake_name, _cut), _fn, "text/markdown", on_click="ignore")


# ======================= VIEW 2: WATER & BIOLOGY =======================
def _two_sentences(t: str) -> str:
    parts = re.split(r"(?<=[.!?])\s+", (t or "").strip())
    return " ".join(parts[:2])


def _food_web() -> None:
    """Plain-English trophic cascade for today's wind, temperature and clarity, plus tailrace notes for the bank."""
    wf, mph = view.get("wind_from_deg"), float(view.get("wind_mph") or 0)
    t = view.get("water_temp_f")
    t = float(t) if t is not None else float(SP.TYPICAL_TEMP_F[(st.session_state.get("day") or date.today()).month])
    sec = float(cond.get("secchi_in") or 24)
    side = E.compass((float(wf) + 180) % 360) if wf is not None else None
    lines = []
    if side and mph >= 8:
        lines.append(f"<b>Plankton and bugs:</b> a {mph:.0f} mph wind drifts plankton onto the <b>{side}</b>-side banks and points, "
                     "where aquatic insects and crayfish already live in the rock and wood.")
        lines.append(f"<b>Shad:</b> gizzard and threadfin shad follow that food onto the windward ({side}) banks. "
                     "That's the bait push the amber shoreline on the Scout map shows.")
    else:
        lines.append("<b>Plankton and bugs:</b> light wind, so plankton and baitfish spread out instead of piling up on one bank. "
                     "Insects and crayfish stay tight to rock, wood and weed edges.")
        lines.append("<b>Shad:</b> schools roam open water and creek mouths; bass pick them off along breaks and cover.")
    if t < 45:
        lines.append("<b>Cold shock:</b> below about 45°F threadfin shad slow down and can die off. Weak bait drifts near the dam and "
                     "deep channel, an easy meal for bass.")
    if sec < 12:
        lines.append("<b>How bass hunt today:</b> muddy water, so bass feel prey with their lateral line (vibration) more than they see it. "
                     "Thumping, rattling baits get found.")
    elif sec > 36:
        lines.append("<b>How bass hunt today:</b> clear water, so bass hunt by sight. Natural colors, lighter line and longer casts.")
    else:
        lines.append("<b>How bass hunt today:</b> stained water: bass use sight up close and their lateral line farther out. "
                     "A bait with some flash and some thump covers both.")
    lines.append("<b>Metabolism:</b> " + ("cold water slows digestion; bass feed rarely and briefly. Go slow." if t < 50 else
                 "prime temperatures: bass are active and feed through the day." if t < 78 else
                 "warm water: bass burn energy fast but feed hardest at dawn, dusk and in the wind."))
    st.markdown('<div class="ios-card"><div class="ios-label">Food web today · plain English</div>'
                + "".join(f'<p style="margin:6px 0;color:{INK};font-size:15px;line-height:1.5">{x}</p>' for x in lines)
                + "</div>", unsafe_allow_html=True)
    out_cfs = (_DAM or {}).get("outflow_cfs")
    if out_cfs is None:
        out_cfs = cond.get("outflow_cfs")
    if out_cfs is not None:
        if out_cfs >= USACE.HEAVY_CFS:
            tr = (f"Heavy release ({out_cfs:,.0f} cfs). Current is strong and the water can rise with no warning. "
                  "Fish the slack edges well back from the outlet, stay out of marked restricted zones and off wet riprap.")
        elif out_cfs >= USACE.SLACK_CFS:
            tr = (f"Dam releasing {out_cfs:,.0f} cfs. Current washes shad through the outlet; white bass, wipers, catfish and "
                  "bass hold in the eddies at the edge of the flow. Cast up-current and let the bait swing.")
        else:
            tr = (f"Little release ({out_cfs:,.0f} cfs). The tailrace is slack, so bank fish relate to the riprap and the "
                  "deepest outlet pool instead of the current.")
        st.markdown(f'<div class="ios-card"><div class="ios-label">Spillway & tailrace · for bank anglers</div>'
                    f'<div style="color:{INK};font-size:15px;line-height:1.5">{tr}</div></div>', unsafe_allow_html=True)


@st.fragment
def _view_water() -> None:
    """Live water, dam flow, lake science and studies. Its widgets rerun only this tab."""
    # ======================= LIVE WATER: USGS + CORPS =======================
    if True:
        with st.container(border=True):
            _section("Live water", "USGS + CORPS OF ENGINEERS · POOL · INFLOW · DAM RELEASE")
            _src = (_DAM or {}).get("source", {})
            _tag = lambda k: f" ({_src[k]})" if _src.get(k) else ""
            _out = cond.get("outflow_cfs") if cond.get("outflow_cfs") is not None else cond.get("flow_cfs")
            _t = lambda lab, big, sub: (f'<div style="background:{BG};border:1px solid {BORDER};border-radius:14px;padding:9px 11px;min-width:0">'
                            f'<div class="hud-label">{lab}</div><div style="font:700 22px/1.15 -apple-system,BlinkMacSystemFont,sans-serif;color:{INK}">{big}</div>'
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
    if _DAM:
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
              <div style="font:700 26px/1.1 -apple-system,BlinkMacSystemFont,sans-serif;color:{_cc};margin:4px 0 6px">{_ci['label'].upper()}</div>
              <div style="font-size:15px;color:{INK};margin-bottom:8px">{_nums}</div>
              <ul style="margin:0;padding-left:18px;color:{INK};font-size:14.5px;line-height:1.5">{_body}</ul>
              <div style="font-size:12px;color:{MUTED};margin-top:8px">Source: {_cred}{_asof}. Bands are rules of thumb
              (under {USACE.SLACK_CFS:,} cfs slack, over {USACE.HEAVY_CFS:,} cfs heavy), not measured water speed.</div>
            </div>""", unsafe_allow_html=True)



    _food_web()

    # ======================= C: LAKE SCIENCE & STEWARDSHIP =======================
    if True:
        with st.container(border=True):
            _section("What's going on?", "PLAIN-ENGLISH LAKE SCIENCE & STEWARDSHIP")
            i1, i2 = st.columns(2)
            if SIM:
                wtf = float(view["water_temp_f"])
                i1.markdown(f'<div class="hud-card" style="padding:10px 14px"><div class="hud-label">Water temp (simulated)</div>'
                            f'<div style="font:700 22px -apple-system,BlinkMacSystemFont,sans-serif;color:{INK}">{wtf:.0f}°F</div></div>', unsafe_allow_html=True)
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
              <div style="font:700 20px/1.25 -apple-system,BlinkMacSystemFont,sans-serif;color:{INK};margin:4px 0 2px">{eco['headline']}</div>
            </div>""", unsafe_allow_html=True)
            k1, k2, k3 = st.columns(3)
            for col, title, items, accent in (
                (k1, "What's happening in the lake right now", eco["whats_happening"], CYAN),
                (k2, "Why the fish are acting like this", eco["why_fish_behave"], AMBER),
                (k3, "How to help your fishery today", eco["stewardship_actions"], GREEN),
            ):
                body = "".join(f'<li style="margin:0 0 8px">{t}</li>' for t in items)
                col.markdown(f"""<div class="hud-card" style="height:100%"><div style="font:700 15px/1.3 -apple-system,BlinkMacSystemFont,sans-serif;color:{accent};margin-bottom:8px">{title}</div>
                <ol style="margin:0;padding-left:18px;color:{INK};font-size:14.5px;line-height:1.5">{body}</ol></div>""", unsafe_allow_html=True)

            # ---------- Public Water Ethos (always on) ----------
            _hot, _deep = wtf > SCI.HOT_F, (wtf > SCI.HOT_F or wtf < SCI.COLD_F)
            _alert = lambda on, icon, text: (f'<div style="margin:6px 0;padding:8px 10px;border-radius:8px;font-size:14px;line-height:1.45;'
                                             f'background:{"rgba(226,80,80,.14)" if on else "transparent"};border:1px solid {RED if on else BORDER};color:{INK}">'
                                             f'{icon} {"<b>Active now:</b> " if on else ""}{text}</div>')
            st.markdown(f"""<div class="hud-card" style="border-top:4px solid {GREEN}">
              <div class="hud-sub">PUBLIC WATER ETHOS</div>
              <div style="font:700 18px/1.3 -apple-system,BlinkMacSystemFont,sans-serif;color:{INK};margin:4px 0 8px">Public water, public data, no burned spots</div>
              <div style="font-size:14.5px;line-height:1.55;color:{INK}">
                <p style="margin:0 0 8px"><b>Why this app never burns spots.</b> Everything here is public data: Corps and USGS water
                readings, wind physics, OpenStreetMap's public ramps, piers and dams, and KDWP's lake-wide sampling. No one's
                waypoints are in it. No accounts and no tracking: nothing about you is saved.</p>
                <p style="margin:0 0 8px"><b>Who pays for your lake.</b> Kansas fisheries run mostly on anglers' money, not general
                taxes. Your license goes to KDWP. On top of that, the federal Sport Fish Restoration program (Dingell-Johnson,
                1950, expanded by Wallop-Breaux in 1984) puts an excise tax on rods, reels, lures and line, plus part of the
                motorboat fuel tax, and sends it back to the states. Part of each state's share is set by how many
                licensed anglers it has. That money pays for stocking, the biologist surveys in the ranker below, boat ramps
                and aquatic education. Every license sold raises Kansas's share.</p>
              </div>
              {_alert(_hot, "🌡️", f"Warm water ({wtf:.0f}°F). Above {SCI.HOT_F}°F, keep a bass out of the water under 15 seconds. Unhook it in the water when you can and skip the long photo session.")}
              {_alert(_deep, "⬇️", "Barotrauma care. A bass pulled up from deeper than about 18 ft can come up with a swollen swim bladder and can't swim back down. Send it back down with a descending device, or vent it the way KDWP shows, and release it right away.")}
              {_alert(False, "🧽", "Clean, Drain, Dry, every trip: zebra mussels and other invaders ride in live wells, bilges, bait buckets and on mud and weeds. Clean off plants and mud, drain all water before you leave the ramp, let gear dry, and never move live fish or bait between lakes.")}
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
                    st.markdown(f"> {_two_sentences(p_['takeaway'])}")
                    if p_.get("url"):
                        st.markdown(f"[Read the full paper (free)]({p_['url']})")
                if papers:
                    st.caption("Open-access papers from OpenAlex, most cited first. The summary lines are quoted from each paper's abstract."
                               + (" Showing saved results; the live search didn't answer." if papers[0].get("cached") else ""))


            if OWNER:
                st.caption(f"Draft lake notes (not from KDWP yet): {intel['species']} · forage: {intel['forage']}")



    if OWNER and w is not None:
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


# ======================= VIEW 3: KS RANKER =======================
def _ranker_target(kd_lake: str) -> str | None:
    """The picker value for a KDWP table lake (presets by id, the rest by catalog name)."""
    if kd_lake in PRESETS:
        return kd_lake
    core = lambda n: re.sub(r"\b(lake|reservoir|state fishing|sfl|city|the)\b", "", n.lower()).strip(" ()-#")
    hits = [o for o in LAKE_OPTS if core(o) == core(kd_lake)]
    return hits[0] if len(hits) == 1 else None


def _open_lake(name: str | None) -> None:
    if not name:
        return
    st.session_state["_go_lake"] = name
    st.session_state["view"] = "Scout"


@st.fragment
def _view_ranker() -> None:
    """KDWP ranker. Filters rerun only this tab; opening a lake reloads the page for that lake."""
    # ======================= D: WHERE TO GO: KS BIOLOGIST DATA RANKER =======================
    if True:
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
            _top = _ranked.head(3)
            if KD.has_data(_kd) and not _top.empty:
                _cols = st.columns(len(_top))
                for _c, (_i, _r) in zip(_cols, enumerate(_top.itertuples(), 1)):
                    _big = (f"{_r.density_rating:.1f}" if _kmode == KD.MODES[0] else f"{_r.lunker_rating:.2f}") \
                        if pd.notna(_r.density_rating if _kmode == KD.MODES[0] else _r.lunker_rating) else "—"
                    _c.markdown(f'<div class="ios-card"><div class="ios-label">#{_i} · {_esc(str(_r.kind))}</div>'
                                f'<div style="font-size:17px;font-weight:700;color:{INK}">{_esc(str(_r.lake))}</div>'
                                f'<div style="font-size:24px;font-weight:700;color:{GREEN}">{_big}</div>'
                                f'<div style="font-size:12px;color:{MUTED}">{"density rating" if _kmode == KD.MODES[0] else "lunker rating"}</div></div>',
                                unsafe_allow_html=True)
            st.dataframe(KD.display(_ranked), hide_index=True, width="stretch",
                         column_config={"Source": st.column_config.LinkColumn("Source", display_text="KDWP")})
            st.caption("Density = how many catchable bass biologists sampled (numbers). Preferred and Lunker = how many of "
                       "those were quality and big fish. KDWP rates reservoirs and small lakes in separate groups, so "
                       "compare a lake with its own type. Numbers: KDWP 2026 Kansas Fishing Forecast and its Black Bass "
                       "Combined table (largemouth, smallmouth and spotted together). A blank row means KDWP's table doesn't list that lake.")
            g1, g2 = st.columns([2, 1])
            _go = g1.selectbox("Scout one of these lakes", ["Pick a lake…"] + list(_ranked["lake"]), key="kd_go", label_visibility="collapsed")
            _tgt = _ranker_target(_go) if _go != "Pick a lake…" else None
            if _go != "Pick a lake…":
                if g2.button("Open on the scout map", width="stretch", key="kd_open", on_click=_open_lake, args=(_tgt,),
                             disabled=_tgt is None, help=None if _tgt else "This lake isn't on the map list yet."):
                    st.rerun()                                   # a fragment button: redraw the whole app on the new lake


if PUBLIC:
    if VIEW == "Scout":
        _view_scout()
    elif VIEW == "Water & Biology":
        _view_water()
    else:
        _view_ranker()
    with st.expander("⚙️ Your kayak wind limits"):
        l1, l2 = st.columns(2)
        l1.number_input("Safe sustained max (mph)", value=C.WIND_SAFE[0], step=1, key="lim_safe_s", persist_state="session")
        l2.number_input("Safe gusts max (mph)", value=C.WIND_SAFE[1], step=1, key="lim_safe_g", persist_state="session")
        l1.number_input("Rough sustained from (mph)", value=C.WIND_GRIND[0], step=1, key="lim_grind_s", persist_state="session")
        l2.number_input("Rough gusts from (mph)", value=C.WIND_GRIND[1], step=1, key="lim_grind_g", persist_state="session")
    if OWNER:
        with st.expander("Owner: transparent lake outline (CapCut / Instagram)"):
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
    # ---------- One quiet footer card ----------
    st.markdown(f"""<div class="ios-card" style="margin-top:22px;color:{MUTED};font-size:14px;line-height:1.6">
      Built for Kansas public-water anglers · Field notes at
      <a href="{C.BEEHIIV_URL}" target="_blank" rel="noopener" style="color:{INK}">Flores Fishing newsletter</a><br>
      <span style="font-size:12.5px">Public data only: USGS, U.S. Army Corps of Engineers, Open-Meteo, OpenStreetMap, KDWP.
      Wind and wave ratings are information, not a safety guarantee. Check conditions yourself and wear your PFD.</span>
    </div>""", unsafe_allow_html=True)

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

