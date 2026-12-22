"""Smoke tests for FLORES FISHING // Kansas Lake Intel & Wind Scout.

Run from the repo root:   pip install -r requirements-dev.txt && pytest
Everything runs offline: conftest.py unplugs the network, and tests that need an answer hand one in.
No real codes or PINs live here; the gate tests make up their own.
"""
from __future__ import annotations

import io
import math
import re
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import requests
from sqlalchemy import create_engine, func, select
from streamlit.testing.v1 import AppTest

import apis
import config
import db
import kdwp_sampler as KD
import lakes
import map_engine
import resilience
import usace_engine as U

ROOT = Path(__file__).resolve().parents[1]
APP = str(ROOT / "app.py")
KS_BBOX = (36.99, 40.01, -102.06, -94.58)      # Kansas: lat min/max, lon min/max

FREE, PRO, PIN = "TEST-FREE-CODE", "TEST-OLD-PRO-CODE", "TEST-OWNER-PIN"   # made-up codes for these tests only
MILFORD = "Milford (Apr 24)"
BONE = "Bone Creek / Cedar Creek / Fort Scott (Mar 20)"


# ---------------------------------------------------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------------------------------------------------
class FakeResponse:
    def __init__(self, status=200, payload=None, text=""):
        self.status_code, self._payload, self.text = status, payload, text

    def json(self):
        if self._payload is None:
            raise ValueError("no JSON")
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code}")


class Script:
    """A stand-in for requests.get that plays back a list of answers (FakeResponse or an exception) and counts calls."""

    def __init__(self, *steps):
        self.steps, self.calls = list(steps), 0

    def __call__(self, *_a, **_k):
        self.calls += 1
        step = self.steps.pop(0) if len(self.steps) > 1 else self.steps[0]
        if isinstance(step, BaseException):
            raise step
        return step


def fake_weather(_lat=None, _lon=None) -> pd.DataFrame:
    now = pd.Timestamp.now(tz="America/Chicago").floor("h")
    t = pd.date_range(now - pd.Timedelta(hours=48), now + pd.Timedelta(hours=96), freq="h")
    h = np.arange(len(t))
    return pd.DataFrame({"time": t, "wind_mph": 6 + 4 * (np.sin(h / 7) + 1), "gust_mph": 10 + 5 * (np.sin(h / 7) + 1),
                         "wind_from_deg": (180 + h * 3) % 360, "pressure_hpa": 1013 + np.sin(h / 20) * 4,
                         "cloud_pct": 40.0, "air_f": 60.0})


def app(secrets: dict, tmp_path, role=None, pick=MILFORD, page=None, mode=None, view=None, owner_link=None) -> AppTest:
    """Open the app the way a link does: ?lake=…&mode=…&view=… (and ?owner=1 for the owner drawer)."""
    at = AppTest.from_file(APP, default_timeout=180)
    for k, v in secrets.items():
        at.secrets[k] = v
    at.secrets["db_url"] = f"sqlite:///{tmp_path / 'test.db'}"
    if pick:
        at.query_params["lake"] = lakes.lake_key_for(pick) if pick in lakes.LAKES else pick
    if mode:
        at.query_params["mode"] = mode
    if view:
        at.query_params["view"] = view
    if owner_link or (owner_link is None and role == "owner"):
        at.query_params["owner"] = "1"
    if role == "owner":
        at.session_state["role"] = "owner"
    if page:
        at.session_state["nav"] = page
    at.run()
    return at


def text(at: AppTest) -> str:
    parts = [m.value for m in at.markdown] + [c.value for c in at.caption] + [i.value for i in at.info] \
        + [w.value for w in at.warning] + [e.value for e in at.error] + [s.value for s in at.success]
    return re.sub(r"\s+", " ", " ".join(parts))


def errors(at: AppTest) -> list[str]:
    return [e.message[:400] for e in at.exception]


def role(at: AppTest):
    return at.session_state["role"] if "role" in at.session_state else None


def sign_in(at: AppTest, code: str) -> AppTest:
    next(ti for ti in at.text_input if ti.label == "Owner PIN").input(code)
    next(b for b in at.button if b.label == "Open Owner mode").click()
    at.run()
    return at


def waypoint_rows(tmp_path) -> int:
    eng = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    with eng.connect() as c:
        return c.execute(select(func.count()).select_from(db.waypoints)).scalar_one()


@pytest.fixture
def lake_ring(monkeypatch):
    """A made-up oval shoreline at Bone Creek so map and outline code have a polygon without the NHD service."""
    lk = lakes.LAKES[BONE]
    lat, lon = lk["lat"], lk["lon"]
    ring = [(lat + 0.012 * math.sin(t / 60 * 2 * math.pi), lon + 0.02 * math.cos(t / 60 * 2 * math.pi)) for t in range(61)]
    monkeypatch.setitem(map_engine._POLY_CACHE, (round(lat, 4), round(lon, 4), lk["key"].strip().lower()), ([ring], []))
    return ring


# ---------------------------------------------------------------------------------------------------------------------
# 1. The 2027 KKA schedule
# ---------------------------------------------------------------------------------------------------------------------
EXPECTED = [
    ("2027-03-20", "Bone Creek"), ("2027-04-24", "Milford"), ("2027-05-22", "Wilson"),
    ("2027-06-26", "State Lake Roadrunner"), ("2027-07-31", "Melvern"), ("2027-08-28", "Big Hill"), ("2027-09-25", "Perry"),
]


def test_seven_presets_in_schedule_order():
    assert config.SEASON == 2027
    assert len(config.KKA_SCHEDULE) == 7 and len(lakes.LAKES) == 7
    got = [(str(lakes.EVENT_DATES[n]), lakes.lake_key_for(n)) for n in lakes.LAKES]
    assert got == EXPECTED
    assert list(lakes.LAKES)[-1] == "Perry Championship (Sep 25–26)"


@pytest.mark.parametrize("preset", list(lakes.LAKES))
def test_preset_lookup_and_coordinates(preset):
    info = lakes.LAKES[preset]
    lat, lon = info["lat"], info["lon"]
    assert KS_BBOX[0] <= lat <= KS_BBOX[1] and KS_BBOX[2] <= lon <= KS_BBOX[3], f"{preset} is outside Kansas"
    key = lakes.lake_key_for(preset)
    assert lakes.preset_for_key(key) == preset
    assert info["note"].startswith("2027 KKA Event #")
    assert KD.scout_target(key) == {"kka": preset}


def test_next_event_walks_the_calendar():
    assert lakes.next_event(date(2027, 1, 1)) == ("Bone Creek / Cedar Creek / Fort Scott (Mar 20)", date(2027, 3, 20))
    assert lakes.next_event(date(2027, 4, 24))[0] == MILFORD                       # event day still counts
    assert lakes.next_event(date(2027, 4, 25))[0].startswith("Wilson")
    assert lakes.next_event(date(2027, 12, 1)) == ("Perry Championship (Sep 25–26)", None)   # season over


def test_unknown_lake_goes_to_search():
    assert lakes.preset_for_key("Lyon SFL") is None
    assert KD.scout_target("Lyon SFL") == {"search": "Lyon State Fishing Lake Kansas"}


# ---------------------------------------------------------------------------------------------------------------------
# 2. Anonymous entry, and the invisible owner drawer (?owner=1 + admin_pin)
# ---------------------------------------------------------------------------------------------------------------------
def test_url_opens_straight_into_the_live_tool(tmp_path):
    """No code, no login, no account: the bare link lands in the Scout view."""
    at = app({}, tmp_path, pick=None)
    assert errors(at) == []
    t = text(at)
    assert "KS SHORELINE &amp; WIND // PUBLIC WATER SCOUT" in t or "KS SHORELINE & WIND // PUBLIC WATER SCOUT" in t
    assert not any(ti.type == "password" for ti in at.text_input) if at.text_input else True
    assert "Owner sign-in" not in t and "Access code" not in t
    assert at.segmented_control(key="mode").value == "Bank Angler"
    assert at.segmented_control(key="view").value == "Scout"


def test_no_gate_code_left_in_the_app():
    src = (ROOT / "app.py").read_text() + (ROOT / "config.py").read_text()
    for gone in ("access_code", "ACCESS_CODE", "pro_code", "access_gate", "PRO_ONLY", "public_wps"):
        assert gone not in src, gone


def test_owner_drawer_needs_the_owner_link(tmp_path):
    """A session that says 'owner' still sees nothing private without ?owner=1 in the link."""
    at = app({"admin_pin": PIN}, tmp_path, pick=BONE, owner_link=False)
    at.session_state["role"] = "owner"
    at.run()
    assert errors(at) == [] and role(at) is None
    assert not any(getattr(s, "key", None) == "nav" for s in at.segmented_control)
    assert "Trip &amp; Sonar Log" not in text(at) and "Trip & Sonar Log" not in text(at)


def test_owner_pin_locks_after_six_misses(tmp_path):
    at = app({"admin_pin": PIN}, tmp_path, pick=None, owner_link=True)
    for _ in range(6):
        sign_in(at, "nope")
    assert "Too many tries" in text(at)
    at.run()
    assert not any(ti.label == "Owner PIN" for ti in at.text_input)
    assert role(at) is None


def test_owner_pin_opens_owner_drawer(tmp_path):
    at = app({"admin_pin": PIN}, tmp_path, pick=None, owner_link=True)
    assert any(ti.label == "Owner PIN" for ti in at.text_input)
    sign_in(at, PIN)
    assert role(at) == "owner" and not errors(at)
    nav = at.segmented_control(key="nav")
    assert {"Trip & Sonar Log", "Desktop Post Pack"} <= set(nav.options)


def test_owner_link_without_a_pin_secret_stays_closed(tmp_path):
    at = app({}, tmp_path, pick=None, owner_link=True)
    assert "Owner mode is off" in text(at)
    assert not any(ti.label == "Owner PIN" for ti in at.text_input)


def test_visitor_never_sees_owner_tools(tmp_path):
    at = app({"admin_pin": PIN}, tmp_path, page="Trip & Sonar Log")
    assert not errors(at)
    assert not any(getattr(s, "key", None) == "nav" for s in at.segmented_control)
    t = text(at)
    assert "Log Trip & Sonar Read" not in t and "Owner mode" not in t


def test_every_public_tool_is_open_to_everyone(tmp_path, lake_ring, monkeypatch):
    monkeypatch.setattr(apis, "get_weather", fake_weather)
    at = app({"admin_pin": PIN}, tmp_path, pick=BONE)
    assert errors(at) == []
    keys = {t.key for t in at.toggle}
    assert "map_pan" in keys and "sim_on" in keys
    assert "Pro Scout" not in text(at) and "Next 48 hours" in text(at)
    assert role(at) is None


def _drop_waypoint(at: AppTest, name: str) -> AppTest:
    at.toggle(key="map_pin").set_value(True)
    at.run()
    next(s for s in at.segmented_control if "Drop waypoint" in (s.options or [])).set_value("Drop waypoint")
    at.session_state["pending_wp"] = (37.62, -94.75)
    at.run()
    next(ti for ti in at.text_input if ti.label == "Spot Name").input(name)
    next(b for b in at.button if b.label == "Save Waypoint").click()
    at.run()
    return at


def test_visitors_cannot_drop_or_see_waypoints(tmp_path, lake_ring, monkeypatch):
    """Anti-spot-burning: no pin drop for visitors, and the owner's saved spots never reach them."""
    monkeypatch.setattr(apis, "get_weather", fake_weather)
    own = app({"admin_pin": PIN}, tmp_path, role="owner", pick=BONE)
    assert any(t.key == "map_pin" for t in own.toggle)
    db.add(db.get_engine(), db.waypoints, dict(lake="Bone Creek", name="Owner Secret Spot", lat=37.62, lon=-94.75,
                                               structure="Point", substrate="Rock", depth_ft=8, notes="", created=db.now_iso()))
    vis = app({"admin_pin": PIN}, tmp_path, pick=BONE)
    assert errors(vis) == []
    assert not any(t.key == "map_pin" for t in vis.toggle)
    assert "Owner Secret Spot" not in text(vis)
    src = (ROOT / "app.py").read_text()
    assert "eng = _engine() if OWNER else None" in src                  # visitors never open the database


def test_no_secret_values_in_the_repo():
    """The public repo carries no PIN: Owner mode reads Streamlit Secrets with no default."""
    src = (ROOT / "app.py").read_text()
    assert re.search(r'_secret\("admin_pin"\)', src)
    assert not re.search(r'_secret\("admin_pin",', src)


# ---------------------------------------------------------------------------------------------------------------------
# 3. KDWP sampling table
# ---------------------------------------------------------------------------------------------------------------------
def test_kdwp_csv_loads():
    df = KD.load()
    assert list(df.columns) == list(KD.LABELS)
    assert len(df) >= 20 and KD.has_data(df)
    assert set(df["species"]) <= {"Largemouth bass", "Black bass (combined)"}
    for c in KD.RATINGS:
        assert pd.api.types.is_numeric_dtype(df[c])
    assert (df[KD.RATINGS].dropna(how="all") >= 0).all().all()
    urls = df["source_url"][df["source_url"] != ""]
    assert urls.str.startswith("https://").all()


def test_kdwp_missing_file_is_empty_not_an_error(tmp_path):
    df = KD.load(tmp_path / "nope.csv")
    assert df.empty and not KD.has_data(df)


@pytest.mark.parametrize("mode", KD.MODES)
def test_kdwp_rank_puts_blanks_last(mode):
    d = KD.rank(KD.load(), mode, species="Largemouth bass")
    key = "density_rating" if mode == KD.MODES[0] else "lunker_rating"
    has = d[key].notna().tolist()
    assert has == sorted(has, reverse=True)                           # every blank sits below every number
    vals = d.loc[d[key].notna(), key].tolist()
    assert vals == sorted(vals, reverse=True)
    ranks = d["rank"].tolist()
    assert ranks[: sum(has)] == list(range(1, sum(has) + 1))
    assert all(r is None or pd.isna(r) for r in ranks[sum(has):])


def test_kdwp_filters():
    df = KD.load()
    kinds = sorted(set(df["kind"]))
    one = KD.rank(df, KD.MODES[0], kinds=[kinds[0]])
    assert set(one["kind"]) == {kinds[0]}
    sp = KD.rank(df, KD.MODES[1], species="Black bass (combined)")
    assert set(sp["species"]) == {"Black bass (combined)"}
    shown = KD.display(KD.rank(df, KD.MODES[0]))
    assert {"#", "Lake", "Survey"} <= set(shown.columns)
    assert all(re.fullmatch(r"\d{4}|", y) for y in shown["Survey"])


def test_kdwp_ranker_defaults_in_app(tmp_path):
    at = app({}, tmp_path, pick=BONE, view="KS Ranker")
    assert not errors(at)
    assert at.selectbox(key="kd_sp").value == "Largemouth bass"
    assert len(at.dataframe[-1].value) > 0


def test_ranker_opens_a_lake_on_the_scout_view(tmp_path):
    at = app({}, tmp_path, pick=BONE, view="KS Ranker")
    at.selectbox(key="kd_go").set_value("Melvern")
    at.run()
    at.button(key="kd_open").click()
    at.run()
    assert errors(at) == []
    assert at.selectbox(key="lake").value == "Melvern" and at.segmented_control(key="view").value == "Scout"


# ---------------------------------------------------------------------------------------------------------------------
# 4. Outside data going slow or down
# ---------------------------------------------------------------------------------------------------------------------
def test_fetch_returns_last_good_answer_when_the_source_times_out(monkeypatch):
    s = Script(FakeResponse(200, {"v": 1}), requests.Timeout("slow"))
    monkeypatch.setattr(requests, "get", s)
    assert resilience.fetch("usgs", "https://example.test/a", params={"x": 1}) == {"v": 1}
    assert resilience.status()["usgs"]["state"] == "live"
    assert resilience.fetch("usgs", "https://example.test/a", params={"x": 1}) == {"v": 1}
    assert s.calls == 2                                               # the timeout was not retried
    st_ = resilience.status()["usgs"]
    assert st_["state"] == "stale" and st_["saved_at"]
    note = resilience.notices(clock=lambda t: "2:14 PM")
    assert note == ["USGS water data didn't answer in 5 s, so you're seeing its last good reading from 2:14 PM."]


def test_fetch_falls_back_to_disk_after_a_restart(monkeypatch):
    monkeypatch.setattr(requests, "get", Script(FakeResponse(200, {"v": 2})))
    resilience.fetch("meteo", "https://example.test/b")
    resilience._MEM.clear()                                           # a fresh process: memory is empty
    monkeypatch.setattr(requests, "get", Script(requests.ConnectionError("down")))
    assert resilience.fetch("meteo", "https://example.test/b") == {"v": 2}


def test_fetch_raises_sourcedown_with_nothing_saved(monkeypatch):
    s = Script(requests.ConnectionError("down"))
    monkeypatch.setattr(requests, "get", s)
    with pytest.raises(resilience.SourceDown):
        resilience.fetch("usace", "https://example.test/c")
    assert s.calls == 2                                               # a dropped connection gets one retry
    assert resilience.status()["usace"]["state"] == "down"
    assert "Corps of Engineers isn't answering right now" in resilience.notices()[0]


def test_fetch_retries_one_5xx_then_succeeds(monkeypatch):
    s = Script(FakeResponse(503), FakeResponse(200, {"ok": True}))
    monkeypatch.setattr(requests, "get", s)
    assert resilience.fetch("usgs", "https://example.test/d") == {"ok": True} and s.calls == 2


def test_fetch_404_and_service_errors(monkeypatch):
    monkeypatch.setattr(requests, "get", Script(FakeResponse(404)))
    assert resilience.fetch("usgs", "https://example.test/e", allow_404=True) is None
    s = Script(FakeResponse(200, {"error": {"code": 500, "message": "busy"}}))
    monkeypatch.setattr(requests, "get", s)
    with pytest.raises(resilience.SourceDown):
        resilience.fetch("nhd", "https://example.test/f")
    assert s.calls == 1                                               # a service error isn't retried


def test_fetch_passes_the_5_second_timeout(monkeypatch):
    seen = {}

    def spy(*_a, **k):
        seen.update(k)
        return FakeResponse(200, {})
    monkeypatch.setattr(requests, "get", spy)
    resilience.fetch("usgs", "https://example.test/g")
    assert seen["timeout"] == resilience.TIMEOUT == 5.0


def test_notices_only_for_sources_on_screen():
    resilience.mark("usace", "down")
    resilience.mark("usgs", "live")
    assert resilience.notices(sources={"usgs", "meteo"}) == []
    assert len(resilience.notices(sources={"usace"})) == 1


def test_usgs_down_raises_sourcedown():
    with pytest.raises(resilience.SourceDown):
        apis.get_iv("06857100")
    with pytest.raises(resilience.SourceDown):
        apis.latest_flow("06857100")


def test_usgs_404_site_is_empty_not_down(monkeypatch):
    monkeypatch.setattr(requests, "get", Script(FakeResponse(404)))
    assert apis.find_sites(39.1, -96.9).empty


def test_open_meteo_down_raises_then_uses_last_forecast(monkeypatch):
    with pytest.raises(resilience.SourceDown):
        apis.get_weather(39.1, -96.9)
    hourly = {"time": ["2027-04-24T06:00", "2027-04-24T07:00"], "temperature_2m": [55, 57], "wind_speed_10m": [6, 8],
              "wind_gusts_10m": [10, 12], "wind_direction_10m": [180, 190], "surface_pressure": [1012, 1013],
              "cloud_cover": [20, 30]}
    monkeypatch.setattr(requests, "get", Script(FakeResponse(200, {"hourly": hourly}), requests.Timeout("slow")))
    first = apis.get_weather(39.1, -96.9)
    second = apis.get_weather(39.1, -96.9)
    pd.testing.assert_frame_equal(first, second)
    assert list(first["wind_mph"]) == [6, 8] and resilience.status()["meteo"]["state"] == "stale"


def test_corps_down_gives_empty_reading_and_usgs_fills_in():
    r = U.corps_reading("Milford")
    assert r["elev_ft"] is None and r["inflow_cfs"] is None and r["outflow_cfs"] is None
    out = U.dam_flow("Milford", 39.08, -96.90, {"water_level_ft": 1144.2, "pool_offset_ft": -0.6, "inflow_cfs": 900.0,
                                               "inflow_d48": -50.0, "outflow_cfs": 650.0})
    assert out["source"] == {"elev_ft": "USGS", "pool_offset_ft": "USGS", "inflow_cfs": "USGS", "inflow_d48": "USGS",
                             "outflow_cfs": "USGS"}
    assert out["outflow_cfs"] == 650.0 and out["elev_d48"] is None


def test_corps_stale_series_is_reused(monkeypatch):
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    js = {"values": [[now_ms - h * 3_600_000, 1145.0 + h * 0.01, 0] for h in range(60, -1, -1)]}
    monkeypatch.setattr(requests, "get", Script(FakeResponse(200, js), requests.Timeout("slow")))
    a = U._series("Milford.Elev.Inst.1Hour.0.Best", "NWK")
    b = U._series("Milford.Elev.Inst.1Hour.0.Best", "NWK")    # new time window, same series: falls back
    assert a == b and len(a) == 61


def test_shoreline_down_is_remembered_briefly():
    lk = lakes.LAKES[MILFORD]
    assert map_engine.fetch_lake_polygons(lk["lat"], lk["lon"], "Milford") == ([], [])
    assert resilience.status()["nhd"]["state"] == "down"
    resilience.reset()
    assert map_engine.fetch_lake_polygons(lk["lat"], lk["lon"], "Milford") == ([], [])
    assert "nhd" not in resilience.status()                    # second call didn't wait on the network again


def test_database_down_falls_back_to_temporary_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "FALLBACK_URL", f"sqlite:///{tmp_path / 'fallback.db'}")
    eng = db.get_engine("postgresql://nobody:nothing@127.0.0.1:9/none")
    assert not db.is_persistent(eng)
    assert resilience.status()["db"]["state"] == "down"


@pytest.mark.parametrize("who", ["visitor", "owner"])
def test_app_runs_with_every_source_down(tmp_path, who):
    """No traceback for anyone when USGS, the Corps, Open-Meteo, NHD, Overpass and OpenAlex are all offline."""
    at = app({"admin_pin": PIN}, tmp_path, role="owner" if who == "owner" else None)
    assert errors(at) == []
    t = text(at)
    assert "isn't answering right now" in t
    assert "Traceback" not in t


def test_app_with_live_weather_has_no_down_notice_for_it(tmp_path, lake_ring, monkeypatch):
    monkeypatch.setattr(apis, "get_weather", fake_weather)
    at = app({}, tmp_path, pick=BONE)
    assert errors(at) == []
    assert "Wind forecast isn't answering" not in text(at)
    assert "Bank angler ·" in text(at)


def test_error_details_hidden_from_visitors():
    cfg = (ROOT / ".streamlit" / "config.toml").read_text()
    assert re.search(r'^showErrorDetails\s*=\s*"none"', cfg, re.M)


# ---------------------------------------------------------------------------------------------------------------------
# 5. Map and lake outline
# ---------------------------------------------------------------------------------------------------------------------
def test_lake_outline_png_is_transparent_rgba(lake_ring):
    from PIL import Image
    png = map_engine.lake_outline_png([lake_ring], color="#F5A524", size=1080)
    img = Image.open(io.BytesIO(png))
    assert img.format == "PNG" and img.mode == "RGBA" and img.size == (1080, 1080)
    px = img.load()
    for xy in ((0, 0), (1079, 0), (0, 1079), (1079, 1079), (540, 540)):   # corners and the open water are clear
        assert px[xy][3] == 0
    alpha = np.asarray(img)[..., 3]
    assert alpha.max() == 255 and (alpha > 0).mean() < 0.2                 # a thin line, not a filled blob
    solid = np.asarray(img)[alpha == 255][:, :3]
    assert (solid == [0xF5, 0xA5, 0x24]).all()                             # every inked pixel is the exact color


def test_lake_outline_png_needs_a_shoreline():
    with pytest.raises(ValueError):
        map_engine.lake_outline_png([])


def _map_html(interactive: bool) -> str:
    lk = lakes.LAKES[BONE]
    wps = pd.DataFrame(columns=["lake", "name", "lat", "lon", "structure", "substrate", "depth_ft", "notes", "created"])
    m = map_engine.build_map((lk["lat"], lk["lon"]), 13, None, 1.0, 200.0, 12.0, wps, lake_name=lk["key"],
                             interactive=interactive)
    return m.get_root().render()


def test_map_starts_still_so_the_page_scrolls_past(lake_ring):
    html = _map_html(False)
    for opt in ("scrollWheelZoom", "dragging", "touchZoom", "doubleClickZoom"):
        assert re.search(rf"{opt}:\s*false", html), opt
    assert "box.style.touchAction = 'pan-x pan-y'" in html            # the browser keeps the swipe
    assert re.search(r"@media \(max-width:\s*520px\)", html) and "ff-legend" in html


def test_map_pan_mode_turns_on_drag_and_zoom(lake_ring):
    html = _map_html(True)
    for opt in ("scrollWheelZoom", "dragging", "touchZoom"):
        assert re.search(rf"{opt}:\s*true", html), opt
    assert "box.style.touchAction" not in html                         # no scroll-through lock in pan mode


def test_mobile_css_and_map_settings_in_app():
    src = (ROOT / "app.py").read_text()
    assert "overflow-x: hidden !important; max-width: 100vw !important" in src
    assert 'iframe[title*="streamlit_folium"] {{ width:100% !important; max-width:100% !important;' in src
    assert "height=380" in src and 'returned_objects=["last_clicked"] if pinning else []' in src
    assert 'header[data-testid="stHeader"], #MainMenu, footer' in src                      # no Streamlit chrome
    assert '-apple-system, BlinkMacSystemFont, "SF Pro Display"' in src
    assert "1px solid {BORDER}" in src and 'BORDER, INK, MUTED = "#64D2FF", "#000000", "#1C1C1E", "#2C2C2E", "#2C2C2E"' in src
    assert "min-height:44px" in src                                                        # thumb-size targets
    assert src.count("@st.fragment") >= 3


def test_map_controls_default_off(tmp_path, lake_ring, monkeypatch):
    monkeypatch.setattr(apis, "get_weather", fake_weather)
    at = app({}, tmp_path, pick=BONE)
    assert errors(at) == []
    assert at.toggle(key="map_pan").value is False
    at.toggle(key="map_pan").set_value(True)
    at.run()
    assert errors(at) == []


# ---------------------------------------------------------------------------------------------------------------------
# 6. Signed passes (owner only now) and links
# ---------------------------------------------------------------------------------------------------------------------
import access_pass as PASS  # noqa: E402


def test_pass_round_trip_and_tamper():
    tok = PASS.make("free", FREE, now=0)
    assert PASS.check(tok, "free", FREE, now=0)
    assert PASS.check(tok, "free", f" {FREE.lower()} ", now=0)               # same code, as typed
    assert FREE not in tok and FREE.lower() not in tok.lower()               # the code is never in the link
    assert not PASS.check(tok, "pro", FREE, now=0)                           # can't be reused for the other tier
    assert not PASS.check(tok, "free", "NEW-CODE", now=0)                    # a code change cancels old passes
    assert not PASS.check(tok, "free", None, now=0)
    exp, sig = tok.split(".")
    longer = f"{int(exp, 16) + 400:x}.{sig}"
    assert not PASS.check(longer, "free", FREE, now=0)                       # can't be stretched
    assert not PASS.check(f"{exp}.{'0' * len(sig)}", "free", FREE, now=0)
    for junk in ("", "ATTEMPT", "zz.zz", "1.2.3", None):
        assert not PASS.check(junk, "free", FREE, now=0)


def test_pass_expires():
    tok = PASS.make("pro", PRO, now=0)
    assert PASS.check(tok, "pro", PRO, now=86400 * PASS.PASS_DAYS)
    assert not PASS.check(tok, "pro", PRO, now=86400 * (PASS.PASS_DAYS + 1))


def test_old_links_with_passes_still_open_the_tool(tmp_path):
    at = AppTest.from_file(APP, default_timeout=180)
    at.query_params["access"] = PASS.make("free", FREE)
    at.query_params["pro"] = PASS.make("pro", PRO)
    at.query_params["lake"] = "Milford"
    at.run()
    assert errors(at) == [] and role(at) is None
    assert at.selectbox(key="lake").value == "Milford"


def test_owner_pin_never_goes_in_the_link(tmp_path):
    at = app({"admin_pin": PIN}, tmp_path, pick=None, owner_link=True)
    sign_in(at, PIN)
    assert role(at) == "owner"
    qp = {k: (v[0] if isinstance(v, list) else v) for k, v in at.query_params.items()}
    assert all(PIN not in str(v) and PIN.lower() not in str(v).lower() for v in qp.values())


# ---------------------------------------------------------------------------------------------------------------------
# 7. 2027 KKA rules on the presets and the 7:00 PM cutoff card
# ---------------------------------------------------------------------------------------------------------------------
def test_rules_live_in_config():
    heads = [h for h, _ in config.KKA_RULES]
    assert heads == ["Pre-fishing cutoff", "No portaging", "Team side-pot (optional)"]
    text_ = " ".join(t for _, t in config.KKA_RULES)
    assert "7:00 PM" in text_ and "public launch ramp" in text_ and "$20" in text_ and "3 fish per angler" in text_
    assert config.PREFISH_CUTOFF_HOUR == 19
    assert "best 10 fish combined across both days" in config.EVENT_RULES["Perry"]


@pytest.mark.parametrize("preset", list(lakes.LAKES))
def test_every_preset_note_carries_the_rules(preset):
    note = lakes.LAKES[preset]["note"]
    assert "7:00 PM pre-fish cutoff" in note and "no portaging" in note and "$20" in note
    assert ("best 10 fish" in note) == (lakes.lake_key_for(preset) == "Perry")


def _frozen(key):
    return dict(frozen=pd.Timestamp("2027-09-24 19:05", tz="America/Chicago"), key=key, offset=0.4, level=None,
                trend="rising", d48=0.2, day=date(2027, 9, 25), hours=(6, 14), wind=9.0, gust=14.0, frm=200.0,
                rating="Safe", pockets=[], shift=None)


def test_cutoff_card_shows_the_rules(tmp_path, monkeypatch):
    """Freeze the card at Perry in Kayak mode: the rules and the championship format are on it."""
    monkeypatch.setattr(apis, "get_weather", fake_weather)
    at = app({}, tmp_path, pick="Perry Championship (Sep 25–26)", mode="Kayak")
    next(b for b in at.button if "Freeze 7:00 PM Cutoff Card" in b.label).click()
    at.run()
    assert errors(at) == []
    card = next(m.value for m in at.markdown if "7:00 PM CUTOFF CARD" in m.value)
    for bit in ("2027 KKA rules", "Pre-fishing cutoff", "No portaging", "Team side-pot", "best 10 fish combined"):
        assert bit in card, bit


def test_cutoff_card_text_for_perry_and_milford():
    src = (ROOT / "app.py").read_text()
    start, end = src.index("def _cutoff_lines"), src.index("def c_ks_search")
    import engine as E
    ns = {"C": config, "E": E, "pd": pd, "MUTED": "#8B949E", "INK": "#E6EDF3", "AMBER": "#F5A524", "BAND": "",
          "_ampm": lambda h: f"{h}"}
    exec(compile("import streamlit as st\n" + src[start:end], "cutoff", "exec"), ns)
    perry_md = ns["cutoff_card_md"]("Perry Championship (Sep 25–26)", _frozen("Perry"))
    assert "## 2027 KKA rules" in perry_md and "No portaging" in perry_md and "$20" in perry_md
    assert "best 10 fish combined across both days" in perry_md
    milford_html = ns["cutoff_card_html"]("Milford (Apr 24)", _frozen("Milford"))
    assert "Pre-fishing cutoff" in milford_html and "best 10 fish" not in milford_html
    assert "(before 7:00 PM)" not in milford_html                     # frozen at 7:05 PM: no early warning


def test_kayak_mode_ranks_ramps_with_directions(tmp_path, lake_ring, monkeypatch):
    monkeypatch.setattr("lake_intel.get_ramps_for_lake", lambda k: {"Test ramp": (37.6226, -94.7442)})   # Bone Creek has no trusted pin
    monkeypatch.setattr(apis, "get_weather", fake_weather)
    at = app({}, tmp_path, pick=BONE, mode="Kayak")
    assert errors(at) == []
    t = text(at)
    assert "Public launch ramps, most sheltered first" in t and "no portaging" in t
    assert "#1 wind-sheltered public launch" in t
    assert "https://www.google.com/maps/dir/?api=1&destination=" in t
    assert any(x in t for x in ("GLASSY · GOOD TO LAUNCH", "CHOPPY · LEEWARD COVES ONLY", "BLOWN OUT · MAIN BASIN HAZARD"))


# ---------------------------------------------------------------------------------------------------------------------
# 8. Saving the outline on a phone without leaving the app (Instagram / TikTok in-app browsers)
# ---------------------------------------------------------------------------------------------------------------------
import share_kit as SHARE  # noqa: E402

IG_IPHONE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
             "Mobile/22B83 Instagram 357.0.0.25.101 (iPhone15,3; iOS 18_1; en_US; en; scale=3.00; 1290x2796)")
TT_ANDROID = ("Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 "
              "Chrome/126.0 Mobile Safari/537.36 trill_350102 BytedanceWebview/d8a21c6 musical_ly_35.1.2")
FB_IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 [FBAN/FBIOS;FBAV/470.0]"
SAFARI = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
          "Version/18.1 Mobile/15E148 Safari/604.1")
CHROME = "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36"


@pytest.mark.parametrize("ua,name", [(IG_IPHONE, "Instagram"), (TT_ANDROID, "TikTok"), (FB_IPHONE, "Facebook"),
                                     (SAFARI, None), (CHROME, None), ("", None), (None, None)])
def test_in_app_browser_detection(ua, name):
    assert SHARE.in_app_browser(ua) == name


def test_in_app_note_points_to_the_real_browser():
    note = SHARE.in_app_note("Instagram")
    assert "Instagram" in note and "Open in browser" in note


def test_outline_share_card_never_leaves_the_page(lake_ring):
    png = map_engine.lake_outline_png([lake_ring], color="#FFFFFF")
    page = SHARE.outline_share_html(png, 'Bone_Creek_outline_white.png', 'Bone Creek outline')
    assert "navigator.share" in page and "canShare" in page                 # phone share sheet when it can
    assert "Press and hold the picture" in page                              # fallback that stays on the page
    assert 'download="Bone_Creek_outline_white.png"' in page                 # computers still get a download
    assert "window.open" not in page and "location" not in page and "target=" not in page
    import base64 as b64
    src = re.search(r'src="data:image/png;base64,([^"]+)"', page).group(1)
    assert b64.b64decode(src) == png                                         # the exact PNG, untouched


def test_outline_has_no_page_download_button(tmp_path, lake_ring, monkeypatch):
    monkeypatch.setattr(apis, "get_weather", fake_weather)
    at = app({}, tmp_path, pick=BONE)
    assert errors(at) == []
    assert not any("Outline" in getattr(b, "label", "") for b in at.get("download_button"))
    assert "Owner: transparent lake outline" not in text(at)                 # a content tool, owner only
    src = (ROOT / "app.py").read_text()
    assert src.count("download_button(") == src.count('on_click="ignore"')  # no download reloads the page


# ---------------------------------------------------------------------------------------------------------------------
# 9. Home-screen app (full screen, no back button): nothing downloads in place of the app
# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("ua,phone", [(SAFARI, True), (CHROME, True), (IG_IPHONE, True),
                                      ("Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 Safari/605.1.15", False),
                                      ("", False)])
def test_phone_detection(ua, phone):
    assert SHARE.is_phone(ua) is phone


def test_cutoff_share_card_never_leaves_the_page():
    page = SHARE.text_share_html("# 7:00 PM Cutoff Card · Perry\n- Pool: +0.4 ft", "cutoff_Perry.md", "Cutoff · Perry")
    assert "navigator.share" in page and "clipboard.writeText" in page
    assert "download=" not in page and "window.open" not in page and "location" not in page


def test_cookie_snippet_is_safe():
    set_ = SHARE.cookie_html("ff_access", PASS.make("free", FREE), 86400)
    assert "ff_access=" in set_ and "Max-Age=86400" in set_ and "SameSite=Lax" in set_
    assert FREE not in set_                                                   # the code itself never goes in a cookie
    assert "Max-Age=0" in SHARE.cookie_html("ff_access", None, 86400)
    for bad in ("x'; alert(1); '", "a b", "<script>"):
        with pytest.raises(ValueError):
            SHARE.cookie_html("ff_access", bad, 60)


def _relaunch(tmp_path, monkeypatch, cookies: dict, sec=None, owner_link=True):
    monkeypatch.setattr(PASS, "from_cookie", lambda tier: cookies.get(tier))
    at = AppTest.from_file(APP, default_timeout=180)
    for k, v in (sec or {"admin_pin": PIN}).items():
        at.secrets[k] = v
    at.secrets["db_url"] = f"sqlite:///{tmp_path / 'test.db'}"
    if owner_link:
        at.query_params["owner"] = "1"
    at.run()
    return at


def test_visitors_get_no_cookies(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(SHARE, "cookie_html", lambda name, value, age: calls.append((name, value)) or "")
    at = app({"admin_pin": PIN}, tmp_path)
    assert errors(at) == [] and calls == []


def test_lock_closes_the_owner_drawer(tmp_path):
    at = app({"admin_pin": PIN}, tmp_path, role="owner")
    next(b for b in at.button if b.label == "Lock").click()
    at.run()
    assert role(at) is None
    assert not any(getattr(s, "key", None) == "nav" for s in at.segmented_control)


def test_owner_gets_no_cookie_unless_they_ask(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(SHARE, "cookie_html", lambda name, value, age: calls.append((name, value)) or "")
    at = app({"admin_pin": PIN}, tmp_path, pick=None, owner_link=True)
    sign_in(at, PIN)
    assert role(at) == "owner" and calls == []


def test_phone_cutoff_card_shares_instead_of_downloading(tmp_path, monkeypatch):
    monkeypatch.setattr(apis, "get_weather", fake_weather)
    monkeypatch.setattr(SHARE, "is_phone", lambda ua: True)
    at = app({}, tmp_path, pick="Perry Championship (Sep 25–26)", mode="Kayak")
    next(b for b in at.button if "Freeze 7:00 PM Cutoff Card" in b.label).click()
    at.run()
    assert errors(at) == []
    assert not any("cutoff" in getattr(b, "label", "").lower() for b in at.get("download_button"))


def test_touch_screens_hide_table_download_toolbar():
    assert '@media (pointer: coarse) {{ [data-testid="stElementToolbar"] {{ display:none !important; }} }}' \
        in (ROOT / "app.py").read_text()


# ---------------------------------------------------------------------------------------------------------------------
# 7b. "Remember this phone" for Owner mode
# ---------------------------------------------------------------------------------------------------------------------
PEPPER = "TEST-REMEMBER-SECRET"
OWN_SEC = {"admin_pin": PIN, "access_code": FREE, "remember_secret": PEPPER}


def test_owner_pass_never_holds_the_pin_and_dies_with_a_pin_change():
    key = PASS.owner_key(PIN, PEPPER)
    tok = PASS.make("owner", key, days=PASS.OWNER_DAYS, now=0)
    assert PIN not in tok and PIN.lower() not in tok.lower() and PEPPER not in tok
    assert PASS.check(tok, "owner", key, now=86400 * PASS.OWNER_DAYS)
    assert not PASS.check(tok, "owner", key, now=86400 * (PASS.OWNER_DAYS + 1))      # expires
    assert not PASS.check(tok, "owner", PASS.owner_key("NEW-PIN", PEPPER), now=0)      # new PIN: phone signed out
    assert not PASS.check(tok, "owner", PASS.owner_key(PIN, "NEW-SECRET"), now=0)
    assert not PASS.check(tok, "free", key, now=0)                                     # not a follower pass either
    assert not PASS.check(PASS.make("free", FREE, now=0), "owner", key, now=0)
    assert not PASS.check(PASS.make("owner", PIN, now=0), "owner", key, now=0)         # signed with the bare PIN: no
    assert PASS.owner_key(PIN, None) is None and PASS.owner_key(None, PEPPER) is None  # never from the PIN alone


def _sign_in_remember(at, code):
    at.checkbox(key="remember_owner").check()
    sign_in(at, code)


def test_remember_this_phone_sets_an_owner_cookie_but_no_link(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(SHARE, "cookie_html", lambda name, value, age: calls.append((name, value, age)) or "")
    at = app(OWN_SEC, tmp_path, pick=None, owner_link=True)
    _sign_in_remember(at, PIN)
    assert role(at) == "owner" and errors(at) == []
    own = [c for c in calls if c[0] == "ff_owner"]
    assert len(own) == 1 and own[0][2] == PASS.OWNER_DAYS * 86400
    assert PASS.check(own[0][1], "owner", PASS.owner_key(PIN, PEPPER))
    qp = {k: (v[0] if isinstance(v, list) else v) for k, v in at.query_params.items()}
    assert all(own[0][1] != v and PIN not in str(v) for v in qp.values())             # never in the link
    assert "remembered for Owner mode until" in text(at)


def test_remembered_phone_still_needs_the_owner_link(tmp_path, monkeypatch):
    tok = PASS.make("owner", PASS.owner_key(PIN, PEPPER), days=PASS.OWNER_DAYS)
    at = _relaunch(tmp_path, monkeypatch, {"owner": tok}, sec=OWN_SEC, owner_link=False)
    assert errors(at) == [] and role(at) is None


def test_remembered_phone_reopens_in_owner_mode(tmp_path, monkeypatch):
    tok = PASS.make("owner", PASS.owner_key(PIN, PEPPER), days=PASS.OWNER_DAYS)
    at = _relaunch(tmp_path, monkeypatch, {"owner": tok}, sec=OWN_SEC)
    assert errors(at) == [] and role(at) == "owner"


@pytest.mark.parametrize("tok", [PASS.make("owner", PIN), PASS.make("owner", PASS.owner_key("OLD-PIN", PEPPER)),
                                 PASS.make("free", FREE), "garbage"])
def test_bad_owner_cookie_does_not_open_owner_mode(tmp_path, monkeypatch, tok):
    at = _relaunch(tmp_path, monkeypatch, {"owner": tok}, sec=OWN_SEC)
    assert role(at) != "owner"


def test_no_remembering_without_a_server_secret(tmp_path, monkeypatch):
    tok = PASS.make("owner", PASS.owner_key(PIN, "anything"))
    at = _relaunch(tmp_path, monkeypatch, {"owner": tok}, sec={"admin_pin": PIN})
    assert role(at) is None
    assert at.checkbox(key="remember_owner").disabled                              # a sqlite db_url isn't a secret


def test_a_password_db_url_can_sign_remembered_phones():
    src = (ROOT / "app.py").read_text()
    assert 'remember_secret' in src and r'[^:/@]+:[^@]+@' in src


def test_forget_this_phone_and_lock_clear_the_owner_cookie(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(SHARE, "cookie_html", lambda name, value, age: calls.append((name, value)) or "")
    tok = PASS.make("owner", PASS.owner_key(PIN, PEPPER), days=PASS.OWNER_DAYS)
    at = _relaunch(tmp_path, monkeypatch, {"owner": tok}, sec=OWN_SEC)
    next(b for b in at.button if b.label == "Forget this phone").click()
    at.run()
    assert ("ff_owner", None) in calls and role(at) == "owner"                     # still Owner for this visit
    assert not any(b.label == "Forget this phone" for b in at.button)
    calls.clear()
    at2 = _relaunch(tmp_path, monkeypatch, {"owner": tok}, sec=OWN_SEC)
    next(b for b in at2.button if b.label == "Lock").click()
    at2.run()
    assert role(at2) is None and ("ff_owner", None) in calls                        # Lock forgets the phone too


# ---------------------------------------------------------------------------------------------------------------------
# 8. High-resolution shoreline engine, satellite map and the 5:00 AM Starting Point
# ---------------------------------------------------------------------------------------------------------------------
import shore_engine as SE  # noqa: E402
import starting_point as SP  # noqa: E402


def _box_lake(lat0=38.0, lon0=-97.0, w_m=5000.0, h_m=1200.0, island=True):
    """A made-up 5 km east-west lake (with a small island) in lat/lon, outer ring counter-clockwise."""
    fr = SE.Frame(lat0, lon0)
    outer = np.array([[-w_m / 2, -h_m / 2], [w_m / 2, -h_m / 2], [w_m / 2, h_m / 2], [-w_m / 2, h_m / 2], [-w_m / 2, -h_m / 2]])
    isl = np.array([[-150, -100], [-150, 100], [150, 100], [150, -100], [-150, -100]])
    to_ll = lambda xy: [tuple(map(float, p)) for p in fr.latlon(xy)]   # noqa: E731
    return [to_ll(outer)], ([to_ll(isl)] if island else [])


def test_wave_height_physics():
    assert SE.wave_height_m(0, 5000) == 0
    hs = SE.wave_height_m(15, 5000) * 3.281
    assert 0.7 < hs < 0.9                                   # ~0.8 ft: 15 mph over 5 km
    assert SE.wave_height_m(25, 8000) > SE.wave_height_m(15, 8000) > SE.wave_height_m(15, 500)
    assert [SE.wave_class(h) for h in (0.05, 0.2, 0.5)] == [0, 1, 2]


def test_shoreline_sampled_every_40m_and_windward_bank_is_rough():
    outers, inners = _box_lake()
    res = SE.exposure(outers, inners, 270.0, 15.0)          # west wind
    seg = np.hypot(*(res["p2"] - res["p1"]).T)
    assert res["n"] > 300 and seg.max() <= SE.SPACING_M + 1e-6
    face = res["facing_deg"]
    east = (np.abs(((face - 270) + 180) % 360 - 180) < 20)  # east bank faces west, into the wind
    west = (np.abs(((face - 90) + 180) % 360 - 180) < 20)
    assert east.any() and west.any()
    assert (res["cls"][east] >= 1).all()                     # windward east bank: chop or worse
    assert (res["cls"][west] == 0).all()                     # leeward west bank: calm
    assert res["fetch_m"][east].max() > 2000
    runs = SE.runs(res)
    assert runs and {r["cls"] for r in runs} >= {"calm", "chop"}
    assert all(len(r["latlon"]) >= 2 for r in runs)
    assert SE.wind_arrows(res, n=5)


def test_island_shore_is_part_of_the_shoreline():
    outers, inners = _box_lake()
    with_isl = SE.exposure(outers, inners, 270.0, 15.0)["n"]
    without = SE.exposure(outers, [], 270.0, 15.0)["n"]
    assert with_isl > without


def test_starting_point_season_and_depth():
    assert SP.season(45, date(2027, 2, 1)) == "cold"
    assert SP.season(54, date(2027, 3, 20)) == "prespawn"
    assert SP.season(64, date(2027, 4, 24)) == "spawn"
    assert SP.season(80, date(2027, 7, 31)) == "summer"
    assert SP.season(66, date(2027, 10, 10)) == "fall"
    assert SP.season(None, date(2027, 12, 15)) == "cold"     # no live reading: Kansas monthly typical
    lo, hi, _ = SP.depth_zone(64, 0, date(2027, 4, 24))
    hi_lo, hi_hi, why_hi = SP.depth_zone(64, 3.0, date(2027, 4, 24))
    lo_lo, lo_hi, why_lo = SP.depth_zone(64, -4.0, date(2027, 4, 24))
    assert hi_hi > hi and "flooded" in why_hi
    assert lo_lo > lo and "first drop" in why_lo
    assert SP.maps_url(38.123456, -97.5) == "https://www.google.com/maps/dir/?api=1&destination=38.12346,-97.50000"


def test_starting_point_ramps_and_zones_use_public_data_only():
    outers, inners = _box_lake(island=False)
    fr = SE.Frame(38.0, -97.0)
    west_ramp = tuple(map(float, fr.latlon(np.array([[-2490.0, 0.0]]))[0]))
    east_ramp = tuple(map(float, fr.latlon(np.array([[2490.0, 0.0]]))[0]))
    ramps = SP.best_ramps({"East Ramp": east_ramp, "West Ramp": west_ramp}, 270.0, 15.0, outers, inners, map_engine.point_fetch_mi)
    assert ramps[0]["name"] == "West Ramp" and ramps[0]["fetch_mi"] < ramps[1]["fetch_mi"]
    assert ramps[0]["url"].startswith("https://www.google.com/maps/dir/?api=1&destination=")
    res = SE.exposure(outers, inners, 270.0, 15.0)
    zs = SP.zones(res, 64, 0.5, today=date(2027, 4, 24), ref=(ramps[0]["lat"], ramps[0]["lon"]))
    assert 1 <= len(zs) <= 3
    assert all(z["cls"] != "blown" for z in zs)
    assert all(z["title"] and z["depth"][0] < z["depth"][1] and "from_ramp_mi" in z for z in zs)
    safe = SP.zones(res, 64, 0.5, safe_only=True, today=date(2027, 4, 24))
    assert all(z["cls"] == "calm" for z in safe)


def test_wind_at_reads_the_5am_forecast():
    wx = fake_weather()
    day = wx["time"].dt.date.iloc[-30]
    w = SP.wind_at(wx, day, 5)
    assert w and set(w) == {"mph", "gust", "from_deg"}
    assert SP.wind_at(None, day) is None and SP.wind_at(wx, None) is None


def test_map_is_satellite_with_esri_labels_and_glowing_shoreline(lake_ring):
    html = _map_html(False)
    assert "World_Imagery" in html and "Reference/World_Boundaries_and_Places" in html
    assert "cartocdn" not in html
    assert "#30D158" in html and ("#FF9F0A" in html or "#FF453A" in html)
    assert "KS Shoreline Scout · Public Data" in html and "FISHFLORES3" not in html
    assert re.search(r"dragging:\s*false", html)            # still by default: thumb scroll never trapped


@pytest.mark.parametrize("mode,headline", [("Bank", "#1 fishable public bank / pier / dam"),
                                           ("Kayak", "#1 wind-sheltered public launch")])
def test_scout_hero_adapts_to_the_mode(tmp_path, lake_ring, monkeypatch, mode, headline):
    monkeypatch.setattr("lake_intel.get_ramps_for_lake", lambda k: {"Test ramp": (37.6226, -94.7442)})   # Bone Creek has no trusted pin
    monkeypatch.setattr(apis, "get_weather", fake_weather)
    at = app({}, tmp_path, pick=BONE, mode=mode)
    assert errors(at) == []
    t = text(at)
    assert headline in t and "Open in Maps" in t
    assert "https://www.google.com/maps/dir/?api=1&destination=" in t
    assert [m.label for m in at.metric] == ["Wind & gusts", "Pool vs normal", "Dam release", "Water temp"]   # 2 x 2
    src = (ROOT / "app.py").read_text()
    body = src[src.index("def _hero"):src.index("def _metric_grid")]
    assert "waypoints" not in body and "db." not in body                       # zero private waypoints


def get_ramps(pick):
    from lake_intel import get_ramps_for_lake
    return get_ramps_for_lake(lakes.LAKES[pick]["key"])


# ---------------------------------------------------------------------------------------------------------------------
# 12. Public access spots: OSM Overpass, the offline snapshot, and the fair-play rule
# ---------------------------------------------------------------------------------------------------------------------
import shoreline_intel as SI  # noqa: E402


def _pt(kind, x, y, lat0=38.0, lon0=-97.0, **kw):
    la, lo = SE.Frame(lat0, lon0).latlon(np.array([[x, y]], dtype=float))[0]
    return {"name": f"{kind} {x:+.0f}", "kind": kind, "lat": float(la), "lon": float(lo), "verified": True, **kw}


def test_overpass_query_asks_only_for_public_access_features():
    q = SI.overpass_query(38.0, -97.1, 38.1, -97.0)
    for tag in ('"leisure"="slipway"', '"man_made"="pier"', '"waterway"="dam"', '"waterway"="spillway"',
                'breakwater|groyne', '"leisure"="fishing"', '"leisure"="park"]["name"]'):
        assert tag in q, tag
    assert q.startswith("[out:json]") and "out tags center" in q and "(38.00000,-97.10000,38.10000,-97.00000)" in q


@pytest.mark.parametrize("tags,kind", [({"leisure": "slipway"}, "ramp"), ({"man_made": "pier"}, "pier"),
                                       ({"waterway": "dam"}, "dam"), ({"waterway": "weir"}, "spillway"),
                                       ({"man_made": "groyne"}, "jetty"), ({"leisure": "fishing"}, "fishing"),
                                       ({"leisure": "park", "name": "Shore Park"}, "park"), ({"leisure": "park"}, None),
                                       ({"leisure": "slipway", "access": "private"}, None),
                                       ({"man_made": "pier", "access": "no"}, None),
                                       ({"leisure": "fishing", "fishing": "private"}, None), ({"amenity": "bench"}, None)])
def test_classify_keeps_public_access_and_drops_private(tags, kind):
    assert SI.classify(tags) == kind


def test_parse_overpass_reads_nodes_and_way_centres():
    data = {"elements": [
        {"type": "node", "id": 1, "lat": 38.01, "lon": -97.01, "tags": {"leisure": "slipway", "name": "North Ramp"}},
        {"type": "way", "id": 2, "center": {"lat": 38.02, "lon": -97.02}, "tags": {"man_made": "pier", "fee": "yes"}},
        {"type": "way", "id": 3, "center": {"lat": 38.03, "lon": -97.03}, "tags": {"man_made": "pier", "access": "private"}},
        {"type": "node", "id": 4, "tags": {"waterway": "dam"}}]}                       # no position: skipped
    pts = SI.parse_overpass(data)
    assert [(p["name"], p["kind"], p["osm"]) for p in pts] == [("North Ramp", "ramp", "node/1"), ("Fishing pier", "pier", "way/2")]
    assert pts[1]["fee"] is True and all(p["verified"] for p in pts)
    assert SI.parse_overpass({}) == [] and SI.parse_overpass(None) == []


def test_overpass_down_returns_none_and_the_snapshot_takes_over(monkeypatch):
    def boom(*a, **k):
        raise requests.Timeout("5 s")
    monkeypatch.setattr(resilience, "fetch", boom)
    monkeypatch.setattr(SI.RES, "fetch", boom)
    assert SI.fetch_live((38.0, -97.1, 38.1, -97.0)) is None
    pts, src = SI.access_points("Milford", [], [], live=None, snap_key="Milford Lake")
    assert src == "snapshot" and len(pts) >= 5
    assert all(p["source"].startswith("OpenStreetMap snapshot") and p["kind"] in SI.KIND_LABEL for p in pts)


def test_live_overpass_wins_over_the_snapshot():
    live = [{"name": "Live Ramp", "kind": "ramp", "lat": 39.1, "lon": -96.9, "source": "OpenStreetMap", "verified": True}]
    pts, src = SI.access_points("Milford", [], [], draft={"Draft": (39.2, -96.8)}, live=live, snap_key="Milford Lake")
    assert src == "live" and [p["name"] for p in pts] == ["Live Ramp"]                  # a real ramp: no draft fill-in


def test_draft_ramps_fill_in_marked_unverified():
    pts, src = SI.access_points("Nowhere", [], [], draft={"Main Ramp": (38.0, -97.0)}, live=None, snap_key="Not A Lake")
    assert src == "draft" and pts[0]["kind"] == "ramp" and pts[0]["verified"] is False
    assert "unverified" in pts[0]["source"]
    assert SI.access_points("Nowhere", [], [], live=None, snap_key="Not A Lake") == ([], "none")


def test_snapshot_is_public_infrastructure_only():
    snap = SI.load_snapshot()
    assert len(snap) >= 150
    bad = re.compile(r"yacht|resort|marina|golf|honey|brush|secret|my spot", re.I)
    for lake, rec in snap.items():
        for p in rec["points"]:
            assert p["kind"] in SI.KIND_LABEL and not bad.search(p["name"]), (lake, p)
            assert 36.9 < p["lat"] < 40.1 and -102.1 < p["lon"] < -94.5
    assert SI.load_snapshot("/no/such/file.json") == {}


def test_near_shore_drops_a_far_off_dam_and_dedupes():
    outers, inners = _box_lake(island=False)
    near = _pt("dam", 2560, 0)                              # 60 m off the east bank
    far = _pt("dam", 2500 + 1500, 0)                        # a farm-pond dam 1.5 km away
    park = _pt("park", 0, 600 + 220)                         # park lawn 220 m back from the north bank
    kept = SI.near_shore([near, far, park], outers, inners)
    assert near in kept and park in kept and far not in kept
    twin = dict(near, name="same dam, other tag")
    assert len(SI.dedupe([near, twin])) == 1


# ---------------------------------------------------------------------------------------------------------------------
# 13. Bank vs Kayak logic on a made-up 5 km lake with a 15 mph west wind
# ---------------------------------------------------------------------------------------------------------------------
def _scored(points, mph=15.0, wind_from=270.0, **kw):
    outers, inners = _box_lake(island=False)
    res = SE.exposure(outers, inners, wind_from, mph)
    return SI.evaluate(points, res, mph, **kw), res


def test_windward_bank_gets_bait_push_and_leeward_is_calm():
    east, west = _pt("park", 2500, 0), _pt("park", -2500, 0)            # west wind: the east bank takes the waves
    ev, _ = _scored([west, east])
    by = {p["name"]: p for p in ev}
    assert by[east["name"]]["tag"] == SI.TAGS["push"] and by[west["name"]]["tag"] == SI.TAGS["calm"]
    assert by[east["name"]]["hs_ft"] > 0.4 > by[west["name"]]["hs_ft"]
    assert ev[0]["name"] == east["name"]                                  # summer: bait push beats a dead bank
    assert all(p["url"].startswith("https://www.google.com/maps/dir/?api=1&destination=") for p in ev)
    cold, _ = _scored([west, east], season="cold")
    assert cold[0]["name"] == west["name"]                               # cold water: the calm bank wins


def test_heavy_wind_turns_the_windward_bank_to_surge():
    ev, _ = _scored([_pt("pier", 2500, 0)], mph=35.0)
    assert ev[0]["tag"] == SI.TAGS["surge"] and ev[0]["hs_ft"] > 1.1
    assert any("Heavy surge" in n for n in ev[0]["notes"])


@pytest.mark.parametrize("cfs,bit,bonus", [(None, None, 0), (100, "slack", 0), (1500, "pulls bait", 1.5),
                                           (8000, "stay well back", 0.8)])
def test_dam_release_changes_the_dam_read(cfs, bit, bonus):
    dam = _pt("dam", -2500, 0)
    base = _scored([dam])[0][0]["score"]
    ev = _scored([dam], outflow_cfs=cfs)[0][0] if cfs is not None else _scored([dam])[0][0]
    assert ev["score"] == pytest.approx(base + bonus)
    if bit:
        assert any(bit in n for n in ev["notes"])


def test_pool_offset_notes_for_high_and_low_water():
    hi = _scored([_pt("park", -2500, 0), _pt("dam", -2500, 300)], pool_offset=3.2)[0]
    assert any("underwater" in n for p in hi if p["kind"] == "park" for n in p["notes"])
    assert any("floods new rock" in n for p in hi if p["kind"] == "dam" for n in p["notes"])
    lo = _scored([_pt("pier", -2500, 0), _pt("jetty", -2500, 300)], pool_offset=-4.0)[0]
    assert any("skinny water" in n for p in lo if p["kind"] == "pier" for n in p["notes"])
    assert any("exposed and walkable" in n for p in lo if p["kind"] == "jetty" for n in p["notes"])


def test_kayak_ramps_rank_sheltered_first_and_unverified_last():
    outers, inners = _box_lake(island=False)
    lee, windy = _pt("ramp", -2500, 0), _pt("ramp", 2500, 0)
    twin = dict(lee, name="same spot, unverified", verified=False)
    res = SE.exposure(outers, inners, 270.0, 15.0)
    ev = SI.evaluate([windy, twin, lee], res, 15.0, fetch_fn=map_engine.point_fetch_mi, outers=outers, inners=inners,
                     wind_from_deg=270.0)
    names = [p["name"] for p in ev]
    assert names[0] == lee["name"] and names.index(twin["name"]) > 0          # same spot: the verified one wins
    by = {p["name"]: p for p in ev}
    assert by[lee["name"]]["tag"] == "Sheltered Launch" and by[lee["name"]]["fetch_mi"] == 0
    assert by[windy["name"]]["tag"] in ("Choppy Launch", "Exposed · Hazard") and by[windy["name"]]["fetch_mi"] > 3
    assert any("not verified" in n for n in by[twin["name"]]["notes"])


@pytest.mark.parametrize("mph,rating,key", [(3, None, "glassy"), (15, None, "choppy"), (35, None, "blown"),
                                            (3, "Chop", "choppy"), (3, "Small-Craft Grind", "blown")])
def test_basin_launch_status(mph, rating, key):
    outers, inners = _box_lake(island=False)
    res = SE.exposure(outers, inners, 270.0, float(mph))
    k, label = SI.basin_status(res, mph, rating)
    assert k == key and label in ("GLASSY · GOOD TO LAUNCH", "CHOPPY · LEEWARD COVES ONLY", "BLOWN OUT · MAIN BASIN HAZARD")
    assert SI.basin_status({"n": 0}, 30)[0] == "glassy"                 # no shoreline: no fetch to blow up


def test_bank_status_labels():
    assert SI.bank_status(None)[0] == "none"
    assert SI.bank_status({"tag": SI.TAGS["push"]})[1].startswith("BAIT PUSH")
    assert SI.bank_status({"tag": SI.TAGS["surge"]})[0] == "surge"


# ---------------------------------------------------------------------------------------------------------------------
# 14. Every Kansas lake, deep links, and the OLED theme
# ---------------------------------------------------------------------------------------------------------------------
def test_catalog_lists_presets_first_then_every_ks_lake():
    opts = lakes.lake_options()
    assert opts[:7] == lakes.preset_keys() and len(lakes.preset_keys()) == 7
    assert len(opts) >= 150 and len(set(opts)) == len(opts)
    cat = lakes.catalog()
    assert sum("State Fishing Lake" in c["name"] for c in cat) >= 20
    for c in cat:
        assert KS_BBOX[0] <= c["lat"] <= KS_BBOX[1] and KS_BBOX[2] <= c["lon"] <= KS_BBOX[3], c
    assert "Clinton Lake" in opts and "Milford Lake" not in opts            # presets aren't listed twice


def test_resolve_falls_back_to_the_next_kka_stop():
    nk = lakes.lake_key_for(lakes.next_event()[0])
    assert lakes.resolve("Totally Fake Lake")[2] == nk and lakes.resolve(None)[2] == nk
    name, lk, key = lakes.resolve("Clinton Lake")
    assert key == "Clinton Lake" and lk["verify"] is False and KS_BBOX[0] < lk["lat"] < KS_BBOX[1]
    assert lakes.access_key("Milford") == "Milford Lake"


def test_deep_link_opens_lake_mode_and_view(tmp_path):
    at = app({}, tmp_path, pick="Perry", mode="Kayak Launch", view="Water & Biology")
    assert errors(at) == []
    assert at.selectbox(key="lake").value == "Perry"
    assert at.segmented_control(key="mode").value == "Kayak Launch"
    assert at.segmented_control(key="view").value == "Water & Biology"


@pytest.mark.parametrize("q,want", [("Bank", "Bank Angler"), ("kayak", "Kayak Launch"), ("nonsense", "Bank Angler")])
def test_short_mode_links_work(tmp_path, q, want):
    at = app({}, tmp_path, pick="Perry", mode=q)
    assert errors(at) == [] and at.segmented_control(key="mode").value == want


def test_bad_lake_link_lands_on_the_next_kka_stop(tmp_path):
    at = app({}, tmp_path, pick="Atlantis Reservoir")
    assert errors(at) == []
    assert at.selectbox(key="lake").value == lakes.lake_key_for(lakes.next_event()[0])


def test_any_catalog_lake_opens_from_a_link(tmp_path):
    at = app({}, tmp_path, pick="Clinton Lake")
    assert errors(at) == [] and at.selectbox(key="lake").value == "Clinton Lake"
    assert at.session_state["lake_pill"] is None


def test_lake_pill_tap_switches_the_lake(tmp_path):
    at = app({}, tmp_path, pick="Perry")
    at.session_state["lake_pill"] = "Wilson"
    at.session_state["lake"] = "Wilson"                    # what the pill's on_change callback does
    at.run()
    assert errors(at) == [] and at.selectbox(key="lake").value == "Wilson"


def test_widgets_are_bound_to_the_url():
    src = (ROOT / "app.py").read_text()
    for key in ("mode", "lake", "view"):
        assert re.search(rf'key="{key}",[^)]*bind="query-params"', src, re.S), key


def test_oled_theme_tokens():
    cfg = (ROOT / ".streamlit" / "config.toml").read_text()
    for tok in ('primaryColor = "#0A84FF"', 'backgroundColor = "#000000"', 'secondaryBackgroundColor = "#1C1C1E"',
                'textColor = "#F5F5F7"', 'baseRadius = "1rem"', "showWidgetBorder = true"):
        assert tok in cfg, tok
    assert "gatherUsageStats = false" in cfg


def test_footer_and_map_pill_text(tmp_path):
    at = app({}, tmp_path, pick="Perry")
    t = text(at)
    assert "Built for Kansas public-water anglers" in t and "https://floresfishing.beehiiv.com" in t
    assert map_engine.PILL == "KS Shoreline Scout · Public Data"


# ---------------------------------------------------------------------------------------------------------------------
# Safety: missing data is never "calm", and ramp pins sit on a real shoreline
# ---------------------------------------------------------------------------------------------------------------------
def test_no_shoreline_means_no_sheltered_launch():
    ramp = {"name": "Any", "kind": "ramp", "lat": 39.1, "lon": -95.4, "verified": True}
    assert SI.evaluate([ramp], {"n": 0}, 25.0) == []


def test_no_launch_pins_anywhere():
    from lake_intel import KANSAS_INTEL, get_ramps_for_lake
    assert not any(get_ramps_for_lake(k) for k in KANSAS_INTEL)
    assert "maps.apple.com" not in (ROOT / "docs/app/app.js").read_text()


def _lakes_js():
    import json as _j
    t = (ROOT / "docs/app/lakes.js").read_text()
    a = t.index("const LAKES=") + 12
    b = t.index(";\nconst SAMPLE=")
    return _j.loads(t[a:b]), _j.loads(t[b + 15:].rstrip().rstrip(";"))


def test_depth_grids_match_the_survey():
    """Every lake's average depth sits near the published one, and nothing is deeper than its deepest."""
    import numpy as _np
    from PIL import Image as _I
    lk, _ = _lakes_js()
    assert len(lk) >= 50
    for x in lk:
        g = _np.asarray(_I.open(ROOT / f"docs/app/t-{x['s']}.png"))[..., 0].astype(float)
        ft = (g[g > 0] - 20) / 2
        assert abs(ft.mean() - x["d"][1]) <= max(3.2, x["d"][1] * .25), x["k"]
        assert ft.max() <= x["d"][0] + 6, x["k"]


def test_state_counts_are_ranked_and_point_at_real_lakes():
    lk, sm = _lakes_js()
    ids = {x["s"] for x in lk}
    for rows in sm.values():
        assert [r[1] for r in rows] == sorted((r[1] for r in rows), reverse=True)
        assert any(r[5] in ids for r in rows)
