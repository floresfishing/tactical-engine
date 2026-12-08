"""THE ATTEMPT // Kansas Reservoir Tactical Engine — Flores Fishing.
Run: streamlit run app.py"""
from __future__ import annotations

import json
from datetime import datetime, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from streamlit_folium import st_folium

import apis
import db
import engine as E
from lakes import LAKES
from map_engine import build_map, wind_note

st.set_page_config(page_title="Tactical Engine · Flores Fishing", page_icon="🌻", layout="wide")
ORANGE, BLUE, PETAL, INK, NIGHT, SURF, MUTED = "#e2802f", "#4c6a8f", "#e8b04b", "#f3f1f5", "#1c1a24", "#262331", "#b9b3c2"
STRIPES = ["#e9a43c", "#e2802f", "#e0603f", "#c8434a", "#a3466f", "#77558b", "#4c6a8f"]
st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@700;800&family=Archivo:wght@400;600&display=swap');
html, body, [class*="css"], .stMarkdown, p, label {{font-family: Archivo, sans-serif;}}
h1, h2, h3 {{font-family: Montserrat, sans-serif !important; font-weight: 800 !important; letter-spacing: -.01em;}}
.band {{display:grid;grid-template-columns:repeat(7,1fr);height:8px;border-radius:2px;overflow:hidden;margin:-6px 0 14px}}
.rate {{border-radius:10px;padding:16px 18px;color:#2e2a38}}
.rate b {{font:800 30px/1.1 Montserrat,sans-serif;display:block}}
[data-testid="stMetricValue"] {{font-family: Montserrat, sans-serif; font-weight: 800;}}
</style>""", unsafe_allow_html=True)
BAND = '<div class="band">' + "".join(f'<span style="background:{c}"></span>' for c in STRIPES) + "</div>"

eng = db.get_engine()


@st.cache_data(ttl=3600, show_spinner=False)
def c_sites(lat, lon):
    return apis.find_sites(lat, lon)


@st.cache_data(ttl=900, show_spinner=False)
def c_iv(site):
    return apis.get_iv(site)


@st.cache_data(ttl=900, show_spinner=False)
def c_wx(lat, lon):
    return apis.get_weather(lat, lon)


def layout(fig, h=280):
    fig.update_layout(height=h, margin=dict(l=10, r=10, t=30, b=10), paper_bgcolor=NIGHT, plot_bgcolor=NIGHT,
                      font=dict(color=INK, family="Archivo"), legend=dict(orientation="h", y=1.12),
                      xaxis=dict(gridcolor="#3a3646"), yaxis=dict(gridcolor="#3a3646"))
    return fig


# ---------- sidebar ----------
with st.sidebar:
    st.markdown("### 🌻 Flores Fishing")
    st.caption("THE ATTEMPT // Kansas Reservoir Tactical Engine")
    page = st.radio("Module", ["Pre-Launch", "Map", "The Call", "Pattern DB", "Data Explorer"], label_visibility="collapsed")
    names = list(LAKES) + ["Custom lake"]
    lake_name = st.selectbox("Lake", names, index=names.index(st.session_state.get("lake", names[0])) if st.session_state.get("lake") in names else 0)
    st.session_state["lake"] = lake_name
    if lake_name == "Custom lake":
        cl = st.text_input("Name", "Custom")
        lat = st.number_input("Latitude", value=38.5, format="%.4f")
        lon = st.number_input("Longitude", value=-96.0, format="%.4f")
        pool = st.number_input("Conservation pool (ft, 0 = unknown)", value=0.0)
        lake = {"lat": lat, "lon": lon, "zoom": 12, "pool_ft": pool or None, "verify": True, "note": ""}
        lake_key = cl
    else:
        lake = LAKES[lake_name]
        lake_key = lake_name.split(" (")[0]
    with st.expander("Wind limits (yours to set)"):
        safe_s = st.number_input("Safe under (mph sustained)", value=10, step=1)
        safe_g = st.number_input("Safe gusts under (mph)", value=15, step=1)
        grind_s = st.number_input("Grind at (mph sustained)", value=15, step=1)
        grind_g = st.number_input("Grind gusts at (mph)", value=22, step=1)
    if not db.is_persistent(eng):
        st.warning("Saving to a temporary file. On the free cloud it resets when the app sleeps. Add `db_url` in Secrets to make it permanent (see README).", icon="⚠️")

st.title(page)
st.markdown(BAND, unsafe_allow_html=True)
if lake.get("note"):
    st.caption(lake["note"])

# ---------- shared conditions snapshot ----------
cond = st.session_state.setdefault("cond", {})


# ======================= PRE-LAUNCH =======================
if page == "Pre-Launch":
    left, right = st.columns([1, 1])
    with left:
        st.subheader("Water")
        try:
            sites = c_sites(lake["lat"], lake["lon"])
        except Exception as e:
            sites = pd.DataFrame(columns=["site_no", "station_nm", "miles"])
            st.error(f"USGS site search failed: {e}")
        opts = [f"{r.site_no} · {r.station_nm} ({r.miles:.1f} mi)" for r in sites.itertuples()] if not sites.empty else []
        pick = st.selectbox("USGS gage", opts + ["Enter a site number"], help="Lake gages sort first. Pick the one named for the lake.")
        site = st.text_input("Site number", "") if pick == "Enter a site number" else pick.split(" · ")[0]
        series = {}
        if site:
            try:
                series = c_iv(site)
            except Exception as e:
                st.error(f"USGS data failed for {site}: {e}")
        lvl_code = next((c for c in apis.LEVEL_CODES if c in series), None)
        level = series.get(lvl_code) if lvl_code else None
        flow = series.get("00060")
        if level is not None and not level.empty:
            now_lvl = float(level["value"].iloc[-1])
            d48 = E.change_over(level, 48)
            trend = E.water_trend(d48)
            is_elev = lvl_code in ("62614", "62615", "00062")
            offset = now_lvl - lake["pool_ft"] if (is_elev and lake.get("pool_ft")) else None
            a, b, c = st.columns(3)
            a.metric(apis.PARAMS[lvl_code].split(" (")[0], f"{now_lvl:,.2f} ft", f"{d48:+.2f} ft / 48 h" if d48 is not None else None)
            b.metric("vs conservation pool", f"{offset:+.2f} ft" if offset is not None else "–",
                     help="Only shown for a lake-elevation gage with a known pool." + (" Pool value not yet verified." if lake.get("verify") else ""))
            c.metric("Dam release", f"{flow['value'].iloc[-1]:,.0f} cfs" if flow is not None and not flow.empty else "–")
            wtc = series.get("00010")
            if wtc is not None and not wtc.empty:
                cond["water_temp_f"] = round(float(wtc["value"].iloc[-1]) * 9 / 5 + 32, 1)
                st.caption(f"USGS water temp at this gage: {cond['water_temp_f']}°F")
            cond.update(water_level_ft=now_lvl, water_change_48h=d48, water_trend=trend, pool_offset_ft=offset, gage=site,
                        flow_cfs=float(flow["value"].iloc[-1]) if flow is not None and not flow.empty else None)
            fig = go.Figure(go.Scatter(x=level["time"], y=level["value"], line=dict(color=BLUE, width=3), name="Level"))
            if offset is not None:
                fig.add_hline(y=lake["pool_ft"], line_dash="dot", line_color=PETAL, annotation_text="Conservation pool")
            st.plotly_chart(layout(fig), use_container_width=True)
        elif site:
            st.info("No level data from this gage in the last 7 days. Try another gage.")
            if flow is not None and not flow.empty:
                st.metric("Discharge", f"{flow['value'].iloc[-1]:,.0f} cfs")
    with right:
        st.subheader("Wind and sky")
        try:
            wx = c_wx(lake["lat"], lake["lon"])
        except Exception as e:
            wx = None
            st.error(f"Open-Meteo failed: {e}")
        if wx is not None and not wx.empty:
            now = pd.Timestamp.now(tz="America/Chicago")
            days = sorted({d for d in wx["time"].dt.date if d >= now.date()})
            day = st.selectbox("Fishing day", days, format_func=lambda d: d.strftime("%a %b %d"))
            h1, h2 = st.slider("Hours on the water", 4, 20, (6, 14))
            w = E.wind_window(wx, day, h1, h2)
            sus, gst = float(w["wind_mph"].max()), float(w["gust_mph"].max())
            frm = float(w["wind_from_deg"].median())
            rating = E.wind_rating(sus, gst, (safe_s, safe_g), (grind_s, grind_g))
            bg = {"Safe": PETAL, "Chop": ORANGE, "Small-Craft Grind": "#c8434a"}[rating]
            fg = "#2e2a38" if rating != "Small-Craft Grind" else "#fff"
            st.markdown(f'<div class="rate" style="background:{bg};color:{fg}"><b>{rating}</b>Peak {sus:.0f} mph, gusts {gst:.0f}, from the {E.compass(frm)} · {h1}:00–{h2}:00</div>', unsafe_allow_html=True)
            dp, ptrend = E.pressure_trend(wx, now)
            a, b, c = st.columns(3)
            a.metric("Pressure, 48 h", f"{dp:+.1f} hPa" if dp is not None else "–", ptrend)
            cloud = float(w["cloud_pct"].mean())
            b.metric("Cloud cover", f"{cloud:.0f}%")
            c.metric("Air temp", f"{w['air_f'].min():.0f}–{w['air_f'].max():.0f}°F")
            cond.update(fish_date=str(day), wind_mph=sus, gust_mph=gst, wind_from_deg=frm, wind_rating=rating,
                        pressure_change_48h=dp, pressure_trend=ptrend, cloud_pct=cloud)
            fig = go.Figure()
            fig.add_scatter(x=wx["time"], y=wx["gust_mph"], name="Gusts", line=dict(color=ORANGE, width=1, dash="dot"))
            fig.add_scatter(x=wx["time"], y=wx["wind_mph"], name="Wind", line=dict(color=ORANGE, width=3))
            fig.add_hline(y=safe_s, line_color=PETAL, line_dash="dot")
            fig.add_hline(y=grind_s, line_color="#c8434a", line_dash="dot")
            fig.add_vline(x=now, line_color=MUTED)
            st.plotly_chart(layout(fig), use_container_width=True)
            fig2 = go.Figure(go.Scatter(x=wx["time"], y=wx["pressure_hpa"], line=dict(color=BLUE, width=3), name="Pressure (hPa)"))
            fig2.add_vline(x=now, line_color=MUTED)
            st.plotly_chart(layout(fig2, 220), use_container_width=True)
    if cond:
        st.success("Conditions saved for The Call: " + ", ".join(E.build_tags(cond)))
        with st.form("save_env"):
            st.markdown("**Save today's conditions to the pattern database**")
            a, b, c = st.columns(3)
            wtf = a.number_input("Water temp (°F)", 32.0, 95.0, float(cond.get("water_temp_f", 55.0)), 0.5)
            sec = b.number_input("Secchi (inches)", 0.0, 240.0, float(cond.get("secchi_in", 24.0)), 1.0)
            src = c.text_input("Source", "USGS + Open-Meteo, my reading")
            if st.form_submit_button("Save to Environmental_Conditions", type="primary"):
                cap = lambda t: t.capitalize() if t else None
                eid = db.add(eng, db.env_t, dict(Location_Name=lake_key, Observation_Date=cond.get("fish_date", str(datetime.now().date())),
                    Water_Temp_F=wtf, Secchi_Visibility_Inches=sec, Flow_Rate_CFS=cond.get("flow_cfs"),
                    Water_Level_Ft=cond.get("water_level_ft"), Pool_Offset_Ft=cond.get("pool_offset_ft"),
                    Water_Level_Trend=cap(cond.get("water_trend")), Barometric_Pressure_Trend=cap(cond.get("pressure_trend")),
                    Wind_Speed_Mph=cond.get("wind_mph"), Cloud_Cover=f"{cond.get('cloud_pct', 0):.0f}%", Source=src))
                cond.update(water_temp_f=wtf, secchi_in=sec)
                st.success(f"Saved as Environment #{eid}. Link it to an event in Pattern DB.")


# ======================= MAP =======================
elif page == "Map":
    wps = db.frame(eng, db.waypoints)
    wps = wps[wps["lake"] == lake_key] if not wps.empty else wps
    c1, c2, c3 = st.columns([1, 1, 2])
    mode = c1.radio("Click the map to", ["Set launch", "Drop waypoint"], horizontal=False)
    radius = c2.select_slider("Range (mi)", [1.0, 1.5, 2.0, 3.0, 4.0, 5.0], value=3.0)
    ramp = st.session_state.get(f"ramp:{lake_key}")
    if cond.get("wind_from_deg") is not None:
        c3.info(wind_note(cond["wind_from_deg"], cond["wind_mph"]))
    else:
        c3.caption("Open Pre-Launch first to draw the wind for your fishing day.")
    m = build_map((lake["lat"], lake["lon"]), lake["zoom"], ramp, radius, cond.get("wind_from_deg"), cond.get("wind_mph"), wps)
    out = st_folium(m, height=560, use_container_width=True, returned_objects=["last_clicked"], key=f"map:{lake_key}")
    click = (out or {}).get("last_clicked")
    if click and st.session_state.get("last_click") != click:
        st.session_state["last_click"] = click
        if mode == "Set launch":
            st.session_state[f"ramp:{lake_key}"] = (click["lat"], click["lng"])
            st.rerun()
        else:
            st.session_state["pending_wp"] = (click["lat"], click["lng"])
    pend = st.session_state.get("pending_wp")
    if mode == "Drop waypoint" and pend:
        with st.form("wp", clear_on_submit=True):
            st.markdown(f"**New waypoint** at {pend[0]:.5f}, {pend[1]:.5f}")
            a, b, c, d = st.columns(4)
            nm = a.text_input("Name")
            stc = b.selectbox("Structure", E.STRUCTURES)
            sub = c.selectbox("Substrate", E.SUBSTRATES)
            dep = d.number_input("Depth (ft)", 0.0, 120.0, 0.0, 0.5)
            nt = st.text_input("Notes")
            if st.form_submit_button("Save waypoint", type="primary"):
                db.add(eng, db.waypoints, dict(lake=lake_key, name=nm, lat=pend[0], lon=pend[1], structure=stc, substrate=sub,
                                               depth_ft=dep or None, notes=nt, created=db.now_iso()))
                st.session_state.pop("pending_wp", None)
                st.rerun()
    if not wps.empty:
        st.dataframe(wps[["name", "structure", "substrate", "depth_ft", "lat", "lon", "notes"]], hide_index=True, use_container_width=True)


# ======================= THE CALL =======================
elif page == "The Call":
    rules = db.frame(eng, db.rules)
    calls = db.frame(eng, db.calls)
    st.caption("The engine doesn't prescribe. It shows which of your own rules match today, you lock a call, and every call and rule gets graded.")
    a, b = st.columns(2)
    wt = a.number_input("Water temp (°F)", 32.0, 95.0, float(cond.get("water_temp_f", 55.0)), 0.5)
    sec = b.number_input("Secchi clarity (inches)", 0.0, 240.0, float(cond.get("secchi_in", 24.0)), 1.0)
    cond.update(water_temp_f=wt, secchi_in=sec, clarity=E.clarity_tag(sec), temp_band=E.temp_tag(wt))
    tags = E.build_tags(cond)
    if st.session_state.get("flash"):
        st.success(st.session_state.pop("flash"))
    st.markdown("**Today's conditions:** " + (" · ".join(f"`{t}`" for t in tags) or "run Pre-Launch first"))

    t0, t1, t2, t3, t4 = st.tabs(["Evidence", "Lock a call", "Grade", "Rulebook", "Scorecard"])
    with t0:
        pdb = db.patterns(eng)
        st.caption("What the logged tournaments say about conditions like these. It finds patterns; it doesn't decide. You write the call.")
        a, b, c, d = st.columns(4)
        locs = sorted(pdb["Location_Name"].dropna().unique()) if not pdb.empty else []
        fl = a.multiselect("Lakes (blank = all)", locs)
        tr = b.slider("Water temp range (°F)", 32, 95, (int(max(32, wt - 8)), int(min(95, wt + 8))))
        lt = c.multiselect("Water level trend", ["Rising", "Falling", "Stable"],
                           default=[cond["water_trend"].capitalize()] if cond.get("water_trend") else [])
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
        strict = v.dropna(subset=["Water_Temp_F", "Water_Level_Trend"], how="all") if not v.empty else v
        st.markdown(f"**{len(v)} executions match** ({len(strict)} with recorded conditions; the rest are missing data and kept in so you can see them).")
        if not v.empty:
            def top(col):
                s_ = v[col].replace("", pd.NA).dropna()
                return (s_.value_counts().index[0], int(s_.value_counts().iloc[0]), len(s_)) if len(s_) else (None, 0, 0)
            rows = [("Structure", "Primary_Structure"), ("Depth (ft)", "Depth_Strata_Feet"), ("Presentation", "Presentation_Category"),
                    ("Bait", "Category"), ("Weight (oz)", "Weight_Oz"), ("Color", "Color_Class")]
            summ = pd.DataFrame([{"What": n, "Most common": top(cn)[0] or "–", "Seen": f"{top(cn)[1]} of {top(cn)[2]}"} for n, cn in rows])
            st.dataframe(summ, hide_index=True, use_container_width=True)
            st_, dp_, pr_, bt_, wt_, co_ = (top(cn)[0] for _, cn in rows)
            n_ = len(v)
            hyp = (f"If {lake_key}'s water is {cond.get('water_trend') or '[level trend]'} at {wt:.0f}°F with {cond.get('clarity') or '[clarity]'} water, "
                   f"bass will hold on {(st_ or '[structure]').lower()}" + (f" at {dp_} ft" if dp_ else "") +
                   f" and the best response will come on {(pr_ or '[presentation]').lower()}" +
                   (f" with a {wt_} oz {co_ or ''} {bt_}" if bt_ else "") + f". Evidence: {n_} logged execution{'s' if n_ != 1 else ''}, {len(strict)} with recorded conditions."
                   + (" Thin evidence: treat this as a guess to test, not a pattern." if len(strict) < 3 else ""))
            st.text_area("Testable hypothesis (edit it, then lock it)", hyp, key="hyp_text", height=110)
            if st.button("Use this for my call"):
                st.session_state["prefill"] = dict(area=st_ or "", structure=st_, depth=dp_ or "", bait=" ".join(x for x in [wt_ and f"{wt_} oz", co_, bt_] if x),
                                                   why=st.session_state.get("hyp_text", hyp))
                st.success("Copied to Lock a call.")
            with st.expander("The matching executions"):
                st.dataframe(v[["Event_Name", "Location_Name", "Event_Date", "Angler_Name", "Finish", "Primary_Structure", "Depth_Strata_Feet",
                                "Presentation_Category", "Category", "Weight_Oz", "Color_Class", "Water_Temp_F", "Water_Level_Trend",
                                "Verified", "Fish_Reaction_Notes"]], hide_index=True, use_container_width=True)
    pf = st.session_state.get("prefill", {})
    with t1:
        match = E.matching_rules(rules[rules["active"].fillna(True).astype(bool)] if not rules.empty else rules, tags)
        recs = E.rule_records(match, calls) if not match.empty else match
        if recs.empty:
            st.info("None of your rules match today's conditions yet. Write them in the Rulebook as you learn.")
        else:
            st.markdown("**Your rules that fit today**")
            st.dataframe(recs[["id", "text", "tags", "cited", "held", "hit_rate"]], hide_index=True, use_container_width=True)
        with st.form("lock"):
            a, b = st.columns(2)
            area = a.text_input("Area", value=pf.get("area", ""), placeholder="North arm, second point past the bridge")
            stc = b.selectbox("Structure", E.STRUCTURES)
            a, b, c = st.columns(3)
            dep = a.text_input("Depth (ft)", value=pf.get("depth", ""), placeholder="8-12")
            bait = b.text_input("Bait", value=pf.get("bait", ""), placeholder="Ned, 1/8 oz mushroom, green pumpkin")
            exp = c.number_input("Keepers expected", 0, 20, 5)
            conf = st.slider("Confidence the call holds (%)", 5, 95, 60, 5)
            why = st.text_area("Why (your read)", value=pf.get("why", ""))
            used = st.multiselect("Rules this call rests on", [f"{r.id} · {r.text[:60]}" for r in rules.itertuples()] if not rules.empty else [])
            if st.form_submit_button("Lock the call", type="primary"):
                if not area or not bait:
                    st.error("Area and bait are required.")
                else:
                    cid = db.add(eng, db.calls, dict(lake=lake_key, fish_date=cond.get("fish_date", str(datetime.now().date())),
                                 locked_at=db.now_iso(), area=area, structure=stc, depth_ft=dep, bait=bait, expect_fish=int(exp),
                                 confidence=float(conf), why=why, conditions=json.dumps(cond, default=str), tags=",".join(tags),
                                 rule_ids=",".join(u.split(" · ")[0] for u in used)))
                    st.session_state.pop("prefill", None)
                    st.session_state["flash"] = f"Call #{cid} locked {datetime.now().strftime('%b %d, %I:%M %p')}. It can't be edited, only graded."
                    st.rerun()
    with t2:
        open_calls = calls[calls["held"].isna()] if not calls.empty else calls
        if open_calls.empty:
            st.info("No ungraded calls.")
        else:
            pick = st.selectbox("Call", [f"#{r.id} · {r.lake} · {r.fish_date} · {r.area}" for r in open_calls.itertuples()])
            cid = int(pick.split(" · ")[0][1:])
            row = calls[calls["id"] == cid].iloc[0]
            st.markdown(f"**Locked {row.locked_at[:16].replace('T', ' ')} UTC:** {row.area} · {row.structure} · {row.depth_ft} ft · {row.bait} · expected {row.expect_fish} · {row.confidence:.0f}% confident")
            with st.form("grade"):
                a, b, c, d = st.columns(4)
                gl = a.checkbox("Location right")
                gd = b.checkbox("Depth right")
                gb = c.checkbox("Bait right")
                fc = d.number_input("Keepers caught", 0, 30, 0)
                gn = st.text_area("What actually happened")
                if st.form_submit_button("Save grade", type="primary"):
                    held, quad, brier = E.score_call(gl, gd, gb, int(fc), int(row.expect_fish), float(row.confidence))
                    db.set_fields(eng, db.calls, cid, dict(graded_at=db.now_iso(), g_location=gl, g_depth=gd, g_bait=gb,
                                  fish_caught=int(fc), held=held, quadrant=quad, brier=brier, grade_notes=gn))
                    st.success(f"Graded: {quad}. Call {'held' if held else 'missed'}. Brier {brier:.3f} (0 is perfect).")
    with t3:
        with st.form("rule", clear_on_submit=True):
            txt = st.text_area("Rule, in your words", placeholder="Falling water after a front: fish slide to the first channel swing off the spawning flat.")
            rtags = st.multiselect("Applies when ALL of these are true", E.ALL_TAGS)
            if st.form_submit_button("Add rule", type="primary") and txt and rtags:
                db.add(eng, db.rules, dict(text=txt, tags=",".join(rtags), active=True, created=db.now_iso()))
                st.rerun()
        if not rules.empty:
            st.dataframe(E.rule_records(rules, calls)[["id", "text", "tags", "cited", "held", "hit_rate"]], hide_index=True, use_container_width=True)
    with t4:
        g = calls[calls["held"].notna()] if not calls.empty else calls
        if g.empty:
            st.info("Grade a call to start the scorecard.")
        else:
            a, b, c, d = st.columns(4)
            a.metric("Calls graded", len(g))
            b.metric("Held", f"{g['held'].astype(bool).mean():.0%}")
            c.metric("Avg Brier", f"{g['brier'].mean():.3f}", help="0 is perfect, 0.25 is coin-flip guessing.")
            d.metric("Executed", int((g["quadrant"] == "Executed").sum()))
            q = g["quadrant"].value_counts().reindex(["Executed", "Robbed", "Lucked", "Missed"]).fillna(0)
            fig = go.Figure(go.Bar(x=q.values, y=q.index, orientation="h", marker_color=[PETAL, BLUE, ORANGE, "#c8434a"]))
            st.plotly_chart(layout(fig, 220), use_container_width=True)
            st.dataframe(g[["id", "lake", "fish_date", "area", "bait", "confidence", "quadrant", "brier"]], hide_index=True, use_container_width=True)
        if not calls.empty:
            st.download_button("Download all calls (CSV)", calls.to_csv(index=False), "calls.csv", "text/csv")


# ======================= PATTERN DB =======================
elif page == "Pattern DB":
    STRUCT = ["Channel Ledge", "Current Seam", "Flooded Shoreline Timber", "Main-Lake Rock Point", "Roadbed", "Brush Pile", "Other"]
    SUBS = ["Rock", "Gravel", "Clay", "Silt", "Wood/Timber"]
    PRES = ["Vertical FFS Strolling", "Finesse Bottom-Contact", "Reaction Moving", "Flipping/Punching"]
    SONAR = ["Open-Water Roamer FFS", "Cover-Locked LVS 34", "Blind Structure Cast"]
    envs, evs, baits = db.frame(eng, db.env_t), db.frame(eng, db.event_t), db.frame(eng, db.bait_t)
    st.caption("Four linked tables: conditions → event → what each angler did → the bait. Every entry carries a source.")
    t1, t2, t3, t4 = st.tabs(["Execution", "Event", "Conditions", "Bait"])
    with t1:
        if evs.empty:
            st.info("Add an event first.")
        else:
            with st.form("ex", clear_on_submit=True):
                ev = st.selectbox("Event", [f"{r.Event_ID} · {r.Event_Name} · {r.Event_Date or 'no date'}" for r in evs.itertuples()])
                a, b, c = st.columns(3)
                ang = a.text_input("Angler", "Ernesto Flores")
                fin = b.text_input("Finish", placeholder="2nd")
                ver = c.checkbox("Verified from a source", value=False)
                a, b, c = st.columns(3)
                ps = a.selectbox("Primary structure", STRUCT)
                sb = b.selectbox("Substrate", SUBS)
                dp = c.text_input("Depth strata (ft)", placeholder="6-10")
                a, b = st.columns(2)
                pr = a.selectbox("Presentation", PRES, index=1)
                so = b.selectbox("Sonar targeting", SONAR, index=1)
                bopts = ["(none)"] + [f"{r.Bait_ID} · {r.Category} · {r.Weight_Oz} oz · {r.Color_Class}" for r in baits.sort_values("Bait_ID").itertuples()]
                bt = st.selectbox("Bait", bopts, index=2 if len(bopts) > 2 else 0)
                nt = st.text_area("Fish reaction notes", placeholder="LVS 34: fish rose off the bottom on the fall, ate on the dead-stick")
                if st.form_submit_button("Save execution", type="primary"):
                    db.add(eng, db.exec_t, dict(Event_ID=int(ev.split(" · ")[0]), Angler_Name=ang, Primary_Structure=ps, Substrate_Type=sb,
                           Depth_Strata_Feet=dp, Presentation_Category=pr, Sonar_Targeting_Type=so, Fish_Reaction_Notes=nt,
                           Bait_ID=None if bt == "(none)" else int(bt.split(" · ")[0]), Finish=fin, Verified=ver))
                    st.rerun()
    with t2:
        with st.form("evf", clear_on_submit=True):
            a, b = st.columns(2)
            nm = a.text_input("Event name", placeholder="KKA Dirty South")
            cf = b.text_input("Circuit / format", "Kansas Kayak Anglers")
            a, b, c = st.columns(3)
            dt = a.date_input("Date")
            se = b.selectbox("Season", ["Winter", "Pre-spawn", "Spawn", "Post-spawn", "Summer", "Early Fall", "Late Fall"])
            eopts = ["(none)"] + [f"{r.Environment_ID} · {r.Location_Name} · {r.Observation_Date or 'no date'}" for r in envs.itertuples()]
            en = c.selectbox("Conditions record", eopts, index=1 if len(eopts) > 1 else 0)
            src = st.text_input("Source (link, or 'me')")
            if st.form_submit_button("Save event", type="primary") and nm:
                db.add(eng, db.event_t, dict(Event_Name=nm, Circuit_Format=cf, Event_Date=str(dt), Season=se,
                       Environment_ID=None if en == "(none)" else int(en.split(" · ")[0]), Source=src))
                st.rerun()
    with t3:
        st.caption("Fastest way: Pre-Launch → Save to Environmental_Conditions. Use this for past events.")
        with st.form("envf", clear_on_submit=True):
            a, b, c = st.columns(3)
            ln = a.text_input("Location", lake_key)
            od = b.date_input("Date")
            src = c.text_input("Source")
            a, b, c, d = st.columns(4)
            wtf = a.number_input("Water temp (°F)", 0.0, 100.0, 0.0)
            sec = b.number_input("Secchi (in)", 0.0, 240.0, 0.0)
            cfs = c.number_input("Flow (cfs)", 0.0, 1e6, 0.0)
            po = d.number_input("Pool offset (ft)", -40.0, 40.0, 0.0, 0.1)
            a, b, c, d = st.columns(4)
            wl = a.selectbox("Level trend", ["Rising", "Falling", "Stable"])
            bp = b.selectbox("Pressure trend", ["Rising", "Falling", "Steady"])
            ws = c.number_input("Wind (mph)", 0.0, 60.0, 0.0)
            cc = d.text_input("Cloud cover", placeholder="overcast")
            if st.form_submit_button("Save conditions", type="primary"):
                db.add(eng, db.env_t, dict(Location_Name=ln, Observation_Date=str(od), Water_Temp_F=wtf or None, Secchi_Visibility_Inches=sec or None,
                       Flow_Rate_CFS=cfs or None, Pool_Offset_Ft=po, Water_Level_Trend=wl, Barometric_Pressure_Trend=bp,
                       Wind_Speed_Mph=ws or None, Cloud_Cover=cc, Source=src))
                st.rerun()
    with t4:
        with st.form("bf", clear_on_submit=True):
            a, b, c = st.columns(3)
            ca = a.selectbox("Category", ["Ned Rig", "Flipping Jig", "Squarebill", "Mid-Stroll Minnow", "Tokyo Rig", "Other"])
            ln = b.number_input("Profile length (in)", 0.0, 12.0, 2.75, 0.25)
            wo = c.selectbox("Weight (oz)", ["1/16", "1/10", "1/8", "3/16", "1/4", "5/16", "3/8", "1/2", "3/4"], index=2)
            a, b = st.columns(2)
            co = a.selectbox("Color class", ["Natural Green Pumpkin", "Shad/Translucent", "High-Contrast Black/Blue"])
            ac = b.text_input("Action", "Mushroom head, bottom contact")
            if st.form_submit_button("Add bait", type="primary"):
                db.add(eng, db.bait_t, dict(Category=ca, Profile_Length_Inches=ln, Weight_Oz=wo, Color_Class=co, Action_Type=ac))
                st.rerun()
    st.markdown("**Everything logged**")
    st.dataframe(db.patterns(eng).drop(columns=["Event_ID", "Bait_ID"]), hide_index=True, use_container_width=True)


# ======================= DATA EXPLORER =======================
elif page == "Data Explorer":
    tname = st.selectbox("Table", list(db.PATTERN_TABLES) + ["calls (read-only: locked)"])
    if tname.startswith("calls"):
        dfc = db.frame(eng, db.calls)
        st.dataframe(dfc, hide_index=True, use_container_width=True)
        st.download_button("Download calls.csv", dfc.to_csv(index=False), "calls.csv", "text/csv")
    else:
        table, pk = db.PATTERN_TABLES[tname]
        before = db.frame(eng, table)
        st.caption("Edit cells, add rows at the bottom, or select rows and delete. Then save.")
        after = st.data_editor(before, num_rows="dynamic", use_container_width=True, disabled=[pk], key=f"ed:{tname}")
        a, b = st.columns([1, 3])
        if a.button("Save changes", type="primary"):
            try:
                n = db.save_edits(eng, table, pk, before, after)
                st.success(f"Saved {n} change{'s' if n != 1 else ''}.")
                st.rerun()
            except Exception as e:
                st.error(f"Not saved: {e}. A row may still be linked to another table.")
        b.download_button(f"Download {tname}.csv", before.to_csv(index=False), f"{tname}.csv", "text/csv")
