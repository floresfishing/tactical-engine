# map_engine.py
from __future__ import annotations

import math
import time
import folium
from branca.element import MacroElement
from folium.plugins import AntPath
from jinja2 import Template
import pandas as pd

from resilience import SourceDown, fetch

from engine import compass

MI_TO_M = 1609.34
NHD_WATERBODY_URL = "https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer/12/query"
OVERPASS_URL = "https://overpass-api.de/api/interpreter"
KS_BBOX = "-102.05,36.99,-94.58,40.01"

STRUCT_COLORS = {
    "Channel ledge": "#38bdf8",
    "Channel swing": "#38bdf8",
    "Flooded timber": "#4ade80",
    "Riprap": "#f59e0b",
    "Roadbed": "#c084fc",
    "Rock-to-mud transition": "#fb7185",
}

_POLY_FAIL: dict[tuple[float, float, str], float] = {}   # when the shoreline last failed to load, per lake
POLY_RETRY_S = 120
_POLY_CACHE: dict[tuple[float, float, str], tuple[list[list[tuple[float, float]]], list[list[tuple[float, float]]]]] = {}
_SHORE_CACHE: dict[tuple, list[tuple[tuple[float, float], tuple[float, float], float, float, str]]] = {}


def offset(lat: float, lon: float, miles: float, bearing_deg: float) -> tuple[float, float]:
    b = math.radians(bearing_deg)
    dlat = miles * math.cos(b) / 69.0
    dlon = miles * math.sin(b) / (69.0 * math.cos(math.radians(lat)))
    return lat + dlat, lon + dlon


def ring_area_sq_mi(ring: list[tuple[float, float]]) -> float:
    """Compute approximate area in square miles using planar shoelace projection."""
    if len(ring) < 3:
        return 0.0
    avg_lat = sum(p[0] for p in ring) / len(ring)
    cos_lat = math.cos(math.radians(avg_lat))
    area = 0.0
    n = len(ring)
    for i in range(n):
        lat1, lon1 = ring[i]
        lat2, lon2 = ring[(i + 1) % n]
        x1, y1 = lon1 * 69.0 * cos_lat, lat1 * 69.0
        x2, y2 = lon2 * 69.0 * cos_lat, lat2 * 69.0
        area += x1 * y2 - x2 * y1
    return abs(area) * 0.5


def simplify_ring(ring: list[tuple[float, float]], max_pts: int = 260) -> list[tuple[float, float]]:
    if len(ring) <= max_pts:
        return ring
    step = max(1, len(ring) // max_pts)
    reduced = ring[::step]
    if reduced[-1] != ring[-1]:
        reduced.append(ring[-1])
    return reduced


def resample_ring(ring: list[tuple[float, float]], max_seg_mi: float = 0.20) -> list[tuple[float, float]]:
    """Subdivide long straight shoreline edges so color gradients transition smoothly along banks."""
    if len(ring) < 3:
        return ring
    out: list[tuple[float, float]] = [ring[0]]
    for i in range(len(ring) - 1):
        lat1, lon1 = ring[i]
        lat2, lon2 = ring[i + 1]
        dlat_mi = (lat2 - lat1) * 69.0
        dlon_mi = (lon2 - lon1) * 69.0 * math.cos(math.radians((lat1 + lat2) * 0.5))
        dist = math.hypot(dlat_mi, dlon_mi)
        if dist > max_seg_mi:
            steps = min(12, int(math.ceil(dist / max_seg_mi)))
            for s in range(1, steps):
                f = s / steps
                out.append((lat1 + (lat2 - lat1) * f, lon1 + (lon2 - lon1) * f))
        out.append((lat2, lon2))
    return out


def point_in_ring(lat: float, lon: float, ring: list[tuple[float, float]]) -> bool:
    inside = False
    n = len(ring)
    if n < 3:
        return False
    j = n - 1
    for i in range(n):
        yi, xi = ring[i]
        yj, xj = ring[j]
        if ((yi > lat) != (yj > lat)) and (lon < (xj - xi) * (lat - yi) / ((yj - yi) or 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def is_water(lat: float, lon: float, outers: list[list[tuple[float, float]]], inners: list[list[tuple[float, float]]]) -> bool:
    if not any(point_in_ring(lat, lon, r) for r in outers):
        return False
    if any(point_in_ring(lat, lon, r) for r in inners):
        return False
    return True


def extract_geojson_rings(geom: dict) -> tuple[list[list[tuple[float, float]]], list[list[tuple[float, float]]]]:
    outers: list[list[tuple[float, float]]] = []
    inners: list[list[tuple[float, float]]] = []
    gtype = geom.get("type")
    coords = geom.get("coordinates", [])

    if gtype == "Polygon" and coords:
        outers.append(resample_ring(simplify_ring([(pt[1], pt[0]) for pt in coords[0]])))
        for hole in coords[1:]:
            inners.append(resample_ring(simplify_ring([(pt[1], pt[0]) for pt in hole], 120)))
    elif gtype == "MultiPolygon":
        for poly in coords:
            if not poly:
                continue
            outers.append(resample_ring(simplify_ring([(pt[1], pt[0]) for pt in poly[0]])))
            for hole in poly[1:]:
                inners.append(resample_ring(simplify_ring([(pt[1], pt[0]) for pt in hole], 120)))
    return outers, inners


# Approximate state bounding boxes (west,south,east,north) for the lake search. Kansas first.
STATE_BBOX: dict[str, str] = {
    "Kansas": KS_BBOX,
    "Arkansas": "-94.62,33.0,-89.64,36.5",
    "Colorado": "-109.06,36.99,-102.04,41.0",
    "Georgia": "-85.61,30.36,-80.84,35.0",
    "Missouri": "-95.77,35.99,-89.10,40.61",
    "Nebraska": "-104.05,40.0,-95.31,43.0",
    "North Carolina": "-84.33,33.84,-75.46,36.59",
    "Oklahoma": "-103.0,33.62,-94.43,37.0",
    "South Carolina": "-83.36,32.03,-78.54,35.22",
    "Tennessee": "-90.31,34.98,-81.65,36.68",
    "Texas": "-106.65,25.84,-93.51,36.5",
}


NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
_WATER_TYPES = {"water", "reservoir", "lake", "pond", "lagoon", "dam", "bay"}


def _nominatim(q: str) -> list[dict]:
    return fetch("nominatim", NOMINATIM_URL, params={"q": q, "format": "jsonv2", "limit": 15, "countrycodes": "us"},
                 headers={"User-Agent": "FloresFishing-LakeScout/1.0 (theattempt@floresfishing.com)"}) or []


def find_lake(query_text: str, state: str = "") -> list[dict] | None:
    """Name lookup through OpenStreetMap (free, any US lake). Returns points; the map draws the shoreline later.
    A bare name often matches only the town ('Melvern'), so it retries as '<name> Lake', 'Lake <name>',
    '<name> Reservoir'. None means the lookup itself failed; [] means no lake by that name."""
    import time
    clean = "".join(c for c in query_text.strip() if c.isalnum() or c in " -'.").strip()
    if len(clean) < 2:
        return []
    low = clean.lower()
    variants = [clean]
    if "lake" not in low and "reservoir" not in low:
        variants += [f"{clean} Lake", f"Lake {clean}", f"{clean} Reservoir"]
    out, seen, any_ok = [], set(), False
    for n, v in enumerate(variants):
        q = f"{v}, {state}, USA" if state else f"{v}, USA"
        try:
            if n:
                time.sleep(1.0)          # OpenStreetMap's free service allows about one request a second
            rows = _nominatim(q)
            any_ok = True
        except Exception:
            continue
        for row in rows:
            kind = f"{row.get('category', row.get('class', ''))}/{row.get('type', '')}"
            if not any(t in kind for t in _WATER_TYPES) and "natural/water" not in kind:
                continue
            name = (row.get("name") or row.get("display_name", "").split(",")[0]).strip()
            lat, lon = float(row["lat"]), float(row["lon"])
            key = (name.lower(), round(lat, 1), round(lon, 1))
            if not name or key in seen:
                continue
            seen.add(key)
            bb = [float(x) for x in row.get("boundingbox", [lat, lat, lon, lon])]
            span_mi = max(bb[1] - bb[0], (bb[3] - bb[2]) * 0.8) * 69.0
            zoom = 10 if span_mi > 25 else 11 if span_mi > 10 else 12 if span_mi > 4 else 13 if span_mi > 1.5 else 14
            place = ", ".join(p.strip() for p in row.get("display_name", "").split(",")[1:3])
            out.append({"label": f"{name} · {place}" if place else name, "name": name, "lat": round(lat, 5),
                        "lon": round(lon, 5), "acres": 0, "zoom": zoom, "span": span_mi})
        if out:
            break
    if not any_ok:
        return None
    out.sort(key=lambda x: -x["span"])          # the big reservoir before the dam or a cove
    return out

def search_kansas_lakes(query_text: str, state: str = "Kansas") -> list[dict]:
    """Search named lakes and reservoirs in a state (Kansas by default) via USGS NHD."""
    clean = "".join(c for c in query_text.strip() if c.isalnum() or c in " -'").strip()
    if len(clean) < 2:
        return []
    params = {
        "where": f"UPPER(gnis_name) LIKE '%{clean.upper()}%' AND (areasqkm >= 0.03 OR areasqkm IS NULL)",
        "geometry": STATE_BBOX.get(state, KS_BBOX),
        "geometryType": "esriGeometryEnvelope",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": "gnis_name,areasqkm",
        "returnGeometry": "true",
        "maxAllowableOffset": "0.01" if state != "Kansas" else "0.0004",  # coarse outline for big-state search; the map fetches full detail later
        "orderByFields": "areasqkm DESC",
        "resultRecordCount": "40",
        "outSR": "4326",
        "f": "geojson",
    }
    try:
        js = fetch("nhd", NHD_WATERBODY_URL, params=params) or {}
        feats = js.get("features", [])
    except Exception:
        return None   # the search failed (timeout or service error), not "no lake by that name"

    parsed: list[dict] = []
    seen = set()

    for f in feats:
        props = f.get("properties") or {}
        name = (_prop(props, "gnis_name") or "").strip()
        geom = f.get("geometry") or {}
        outers, inners = extract_geojson_rings(geom)
        if not name or not outers:
            continue
        all_pts = [pt for ring in outers for pt in ring]
        clat = sum(p[0] for p in all_pts) / len(all_pts)
        clon = sum(p[1] for p in all_pts) / len(all_pts)

        raw_sqkm = _prop(props, "areasqkm")
        if raw_sqkm is not None and float(raw_sqkm) > 0:
            acres = round(float(raw_sqkm) * 247.105)
        else:
            acres = round(sum(ring_area_sq_mi(r_out) for r_out in outers) * 640.0)

        if acres < 8:
            continue

        dedup_key = (name.lower(), round(clat, 2), round(clon, 2))
        if dedup_key in seen:
            continue
        seen.add(dedup_key)

        zoom = 11 if acres > 6000 else 12 if acres > 1200 else 13 if acres > 250 else 14
        if state == "Kansas":   # only cache full-detail outlines; coarse ones would blur the map
            _POLY_CACHE[(round(clat, 4), round(clon, 4), name.lower())] = (outers, inners)
        parsed.append({
            "label": f"{name} ({acres:,} acres)",
            "name": name,
            "lat": round(clat, 5),
            "lon": round(clon, 5),
            "acres": acres,
            "zoom": zoom,
        })

    parsed.sort(key=lambda item: item["acres"], reverse=True)
    return parsed[:25]


def _prop(props: dict, key: str):
    """NHD returns GNIS_NAME / AREASQKM in caps in GeoJSON; read either case."""
    return props.get(key, props.get(key.upper(), props.get(key.lower())))


_SKIP_WORDS = {"lake", "reservoir", "res", "the", "of", "lk", "pond"}


def core_name(lake_name: str) -> str:
    """'Lake Hartwell' and 'Hartwell Lake' both -> 'hartwell'."""
    words = ["".join(c for c in w if c.isalnum() or c in "-'") for w in lake_name.lower().replace("(", " ").split()]
    words = [w for w in words if w and w not in _SKIP_WORDS]
    return max(words, key=len) if words else lake_name.strip().lower()


def _pick_best_feature(feats: list[dict], lat: float, lon: float, lake_name: str):
    best_outers: list[list[tuple[float, float]]] = []
    best_inners: list[list[tuple[float, float]]] = []
    best_score = -1.0
    target = "".join(c for c in lake_name.lower() if c.isalnum() or c == " ").strip()

    for f in feats:
        props = f.get("properties") or {}
        gname = (_prop(props, "gnis_name") or "").lower()
        outers, inners = extract_geojson_rings(f.get("geometry") or {})
        if not outers:
            continue

        poly_sq_mi = sum(ring_area_sq_mi(r) for r in outers)
        contains_pt = any(point_in_ring(lat, lon, r) for r in outers)
        name_match = bool(target and target in gname)

        # Strongly favor the actual named reservoir and large basin area over tiny hatchery/tailwater ponds
        score = poly_sq_mi * 100.0
        if name_match:
            score += 5000.0
        if contains_pt:
            score += 500.0

        if score > best_score:
            best_score = score
            best_outers = outers
            best_inners = inners

    return best_outers, best_inners


def _stitch_named(feats: list[dict], core: str):
    """Big reservoirs come back from NHD in pieces that share one name. Group by name and keep the
    biggest group whose name holds the core word, with every piece of it."""
    groups: dict[str, list[dict]] = {}
    for f in feats:
        nm = (_prop(f.get("properties") or {}, "gnis_name") or "").strip()
        if core and core.lower() in nm.lower():
            groups.setdefault(nm.lower(), []).append(f)
    if not groups:
        return [], []
    def area(fs):
        return sum(float(_prop(f.get("properties") or {}, "areasqkm") or 0) for f in fs)
    best = max(groups.values(), key=area)
    outers, inners = [], []
    for f in best:
        o, i = extract_geojson_rings(f.get("geometry") or {})
        outers += o
        inners += i
    return outers, inners


def fetch_lake_polygons(lat: float, lon: float, lake_name: str = "") -> tuple[list[list[tuple[float, float]]], list[list[tuple[float, float]]]]:
    """Fetch exact shoreline polygon from USGS NHD Waterbody REST service (covers all KS lakes)."""
    ckey = (round(lat, 4), round(lon, 4), lake_name.strip().lower())
    if ckey in _POLY_CACHE:
        return _POLY_CACHE[ckey]
    if time.time() - _POLY_FAIL.get(ckey, 0) < POLY_RETRY_S:   # failed a moment ago: don't make every rerun wait again
        return [], []

    pad = 0.045  # ~3 mile search envelope around target coordinate
    clean_name = "".join(c for c in lake_name.strip() if c.isalnum() or c in " -'").strip()

    core = "".join(c for c in core_name(clean_name) if c.isalnum() or c in " -").strip()
    queries = []
    if len(core) >= 3:
        queries.append({
            "where": f"UPPER(gnis_name) LIKE '%{core.upper()}%'",
            "geometry": f"{lon - 0.35},{lat - 0.35},{lon + 0.35},{lat + 0.35}",
            "geometryType": "esriGeometryEnvelope",
            "inSR": "4326",
            "spatialRel": "esriSpatialRelIntersects",
            "outFields": "gnis_name,areasqkm",
            "returnGeometry": "true",
            "maxAllowableOffset": "0.0004",
            "outSR": "4326",
            "f": "geojson",
        })

    queries.append({
        "where": "1=1",
        "geometry": f"{lon - pad},{lat - pad},{lon + pad},{lat + pad}",
        "geometryType": "esriGeometryEnvelope",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": "gnis_name,areasqkm",
        "returnGeometry": "true",
        "maxAllowableOffset": "0.0004",
        "outSR": "4326",
        "f": "geojson",
    })

    for params in queries:
        try:
            feats = (fetch("nhd", NHD_WATERBODY_URL, params=params) or {}).get("features", [])
            if feats and params["where"] != "1=1":
                outers, inners = _stitch_named(feats, core)
                if outers:
                    _POLY_CACHE[ckey] = (outers, inners)
                    return outers, inners
            if feats:
                outers, inners = _pick_best_feature(feats, lat, lon, lake_name)
                if outers:
                    _POLY_CACHE[ckey] = (outers, inners)
                    return outers, inners
        except SourceDown:
            break               # the service is down: don't spend another 5 s per query finding that out again
        except Exception:
            continue

    _POLY_FAIL[ckey] = time.time()
    return [], []


def wind_note(wind_from_deg: float, mph: float) -> str:
    to = (wind_from_deg + 180) % 360
    return (
        f"Wind FROM {compass(wind_from_deg)} at {mph:.0f} mph → slamming {compass(to)}-facing shorelines hardest. "
        f"Green bank = sheltered leeward pocket · Cyan = light ripple · Amber = heavy chop · Red bank = max wave impact."
    )


def score_shoreline_segments(
    outers: list[list[tuple[float, float]]],
    inners: list[list[tuple[float, float]]],
    wind_from_deg: float,
    wind_mph: float,
    cache_key: tuple | None = None,
) -> list[tuple[tuple[float, float], tuple[float, float], float, float, str]]:
    """Compute wave exposure severity along every shoreline segment around the entire lake."""
    if cache_key and cache_key in _SHORE_CACHE:
        return _SHORE_CACHE[cache_key]

    all_pts = [pt for ring in outers for pt in ring]
    span_lat_mi = (max(p[0] for p in all_pts) - min(p[0] for p in all_pts)) * 69.0
    step_mi = max(0.05, min(0.28, span_lat_mi / 26.0))
    probe_mi = max(0.03, step_mi * 0.45)

    wind_rad = math.radians(wind_from_deg)
    w_dx = math.sin(wind_rad)
    w_dy = math.cos(wind_rad)

    raw_segs = []
    max_score = 0.01

    for ring in outers + inners:
        for i in range(len(ring) - 1):
            p1 = ring[i]
            p2 = ring[i + 1]
            mid_lat = (p1[0] + p2[0]) * 0.5
            mid_lon = (p1[1] + p2[1]) * 0.5
            cos_lat = math.cos(math.radians(mid_lat))

            dx = (p2[1] - p1[1]) * cos_lat
            dy = p2[0] - p1[0]
            seg_len = math.hypot(dx, dy)
            if seg_len < 1e-8:
                continue

            n1_deg = math.degrees(math.atan2(-dy, dx)) % 360
            n2_deg = (n1_deg + 180) % 360

            t1_lat, t1_lon = offset(mid_lat, mid_lon, probe_mi, n1_deg)
            t2_lat, t2_lon = offset(mid_lat, mid_lon, probe_mi, n2_deg)

            if is_water(t1_lat, t1_lon, outers, inners):
                water_normal_deg = n1_deg
                start_lat, start_lon = t1_lat, t1_lon
            elif is_water(t2_lat, t2_lon, outers, inners):
                water_normal_deg = n2_deg
                start_lat, start_lon = t2_lat, t2_lon
            else:
                water_normal_deg = n1_deg
                start_lat, start_lon = mid_lat, mid_lon

            n_rad = math.radians(water_normal_deg)
            alignment = w_dx * math.sin(n_rad) + w_dy * math.cos(n_rad)

            if alignment <= -0.15:
                fetch_mi = 0.0
                score = 0.0
            else:
                fetch_mi = probe_mi
                for s in range(1, 28):
                    plat, plon = offset(start_lat, start_lon, s * step_mi, wind_from_deg)
                    if is_water(plat, plon, outers, inners):
                        fetch_mi += step_mi
                    else:
                        break
                angle_factor = max(0.15, (alignment + 0.15) / 1.15)
                score = fetch_mi * angle_factor

            if score > max_score:
                max_score = score
            raw_segs.append((p1, p2, fetch_mi, score))

    scored = []
    wind_scale = min(1.25, max(0.55, wind_mph / 12.0))
    for p1, p2, fetch_mi, score in raw_segs:
        norm = min(1.0, (score / max_score) * wind_scale)
        scored.append((p1, p2, fetch_mi, norm, compass((wind_from_deg + 180) % 360)))

    if cache_key and scored:
        if len(_SHORE_CACHE) > 300:      # the what-if simulator can ask for hundreds of wind cases; keep memory flat
            _SHORE_CACHE.clear()
        _SHORE_CACHE[cache_key] = scored
    return scored


class _TouchFriendly(MacroElement):
    """On touch screens one finger scrolls the page; two fingers move and zoom the map."""
    _template = Template("""
        {% macro script(this, kwargs) %}
        (function(map) {
            if (!L.Browser.touch) { return; }
            var box = map.getContainer();
            var hint = document.createElement('div');
            hint.className = 'ff-hint';
            hint.textContent = 'Use two fingers to move the map';
            box.appendChild(hint);
            var timer = null;
            map.dragging.disable();
            box.addEventListener('touchstart', function(e) {
                if (e.touches.length > 1) {
                    map.dragging.enable();
                    hint.style.display = 'none';
                } else {
                    map.dragging.disable();
                }
            }, {capture: true, passive: true});
            box.addEventListener('touchmove', function(e) {
                if (e.touches.length === 1 && !map.dragging.enabled()) {
                    hint.style.display = 'flex';
                    clearTimeout(timer);
                    timer = setTimeout(function() { hint.style.display = 'none'; }, 1100);
                }
            }, {passive: true});
            box.addEventListener('touchend', function(e) {
                if (e.touches.length === 0) { map.dragging.disable(); }
            }, {passive: true});
        })({{ this._parent.get_name() }});
        {% endmacro %}
    """)


def build_map(
    center: tuple[float, float],
    zoom: int,
    ramp: tuple[float, float] | None,
    radius_mi: float,
    wind_from_deg: float | None,
    wind_mph: float | None,
    waypoints: pd.DataFrame,
    show_range: bool = False,
    lake_name: str = "",
    watermark: str | None = "SCOUTED ON THE ATTEMPT · @FISHFLORES3",
) -> folium.Map:
    # Phones: the mouse wheel never zooms, and one finger scrolls the page instead of getting trapped in the map.
    # Two fingers pan and pinch-zoom the map; a hint says so on the first one-finger touch.
    m = folium.Map(location=center, zoom_start=zoom, tiles=None, control_scale=True, scrollWheelZoom=False)
    m.add_child(_TouchFriendly())

    folium.TileLayer(
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Topo",
        name="Topo / Creeks",
    ).add_to(m)
    folium.TileLayer(
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Imagery",
        name="Satellite",
    ).add_to(m)

    outers, inners = fetch_lake_polygons(center[0], center[1], lake_name)

    if outers and wind_from_deg is not None and wind_mph:
        to_deg = (wind_from_deg + 180) % 360
        anim_delay = max(180, min(1100, int(1300 - wind_mph * 45)))

        for ring in outers:
            folium.Polygon(ring, stroke=False, fill=True, fill_color="#0f172a", fill_opacity=0.20).add_to(m)

        skey = (round(center[0], 4), round(center[1], 4), lake_name.lower(), round(wind_from_deg, 0), round(wind_mph, 0))
        scored_segs = score_shoreline_segments(outers, inners, wind_from_deg, wind_mph, cache_key=skey)
        for p1, p2, fetch_mi, norm, hit_dir in scored_segs:
            if norm < 0.22:
                col, wt, status = "#22c55e", 4.5, "CALM / PROTECTED LEEWARD BANK"
            elif norm < 0.48:
                col, wt, status = "#38bdf8", 5.0, "LIGHT RIPPLE / CROSS-WIND BANK"
            elif norm < 0.74:
                col, wt, status = "#f59e0b", 6.0, "HEAVY CHOP / WIND-BLOWN POINT"
            else:
                col, wt, status = "#ef4444", 7.5, f"HARDEST HIT WAVE BANK ({hit_dir}-facing)"

            folium.PolyLine(
                [p1, p2],
                color=col,
                weight=wt,
                opacity=0.92,
                tooltip=f"{status} · Open Fetch: {fetch_mi:.2f} mi @ {wind_mph:.0f} mph",
            ).add_to(m)

        all_pts = [pt for ring in outers for pt in ring]
        min_lat = min(p[0] for p in all_pts)
        max_lat = max(p[0] for p in all_pts)
        min_lon = min(p[1] for p in all_pts)
        max_lon = max(p[1] for p in all_pts)
        step_mi = max(0.06, ((max_lat - min_lat) * 69.0) / 22.0)

        ray_n = 11
        for r_idx in range(1, ray_n):
            frac = r_idx / ray_n
            starts = [
                (min_lat + frac * (max_lat - min_lat), min_lon),
                (min_lat + frac * (max_lat - min_lat), max_lon),
                (min_lat, min_lon + frac * (max_lon - min_lon)),
                (max_lat, min_lon + frac * (max_lon - min_lon)),
            ]
            for s_lat, s_lon in starts:
                seg: list[tuple[float, float]] = []
                for step in range(44):
                    plat, plon = offset(s_lat, s_lon, step * step_mi * 1.25, to_deg)
                    if not (min_lat <= plat <= max_lat and min_lon <= plon <= max_lon):
                        break
                    if is_water(plat, plon, outers, inners):
                        seg.append((plat, plon))
                    else:
                        if len(seg) >= 3:
                            mid = len(seg) // 2
                            AntPath(
                                locations=seg[: mid + 1],
                                color="#38bdf8",
                                pulse_color="#e0f2fe",
                                delay=anim_delay,
                                dash_array=[10, 20],
                                weight=2.2,
                                opacity=0.75,
                            ).add_to(m)
                            AntPath(
                                locations=seg[mid:],
                                color="#ef4444",
                                pulse_color="#fef08a",
                                delay=anim_delay,
                                dash_array=[10, 20],
                                weight=3.2,
                                opacity=0.88,
                            ).add_to(m)
                            folium.RegularPolygonMarker(
                                seg[-1],
                                number_of_sides=3,
                                radius=5,
                                rotation=to_deg - 90,
                                color="#ef4444",
                                fill_color="#fef08a",
                                fill_opacity=0.95,
                            ).add_to(m)
                        seg = []
    elif outers:
        for ring in outers:
            folium.PolyLine(ring, color="#38bdf8", weight=2.5, opacity=0.85).add_to(m)

    if ramp:
        if show_range:
            folium.Circle(
                ramp,
                radius=radius_mi * MI_TO_M,
                color="#f8fafc",
                weight=1.5,
                dash_array="6, 6",
                fill=False,
                tooltip=f"{radius_mi} mi kayak range",
            ).add_to(m)
        folium.Marker(
            ramp,
            tooltip="Launch Ramp",
            icon=folium.Icon(color="orange", icon="play"),
        ).add_to(m)

    for _, w in waypoints.iterrows():
        col = STRUCT_COLORS.get(w["structure"], "#f59e0b")
        tip = f"{w['name'] or w['structure']} · {w['structure']} · {w['substrate']}" + (
            f" · {w['depth_ft']:.0f} ft" if pd.notna(w["depth_ft"]) else ""
        )
        folium.CircleMarker(
            (w["lat"], w["lon"]),
            radius=7,
            color="#0b0e14",
            weight=2,
            fill=True,
            fill_color=col,
            fill_opacity=0.95,
            tooltip=tip,
        ).add_to(m)

    legend_html = """
    <style>
      .ff-legend { position: fixed; bottom: 22px; left: 10px; z-index: 9999; background: rgba(14, 17, 23, 0.92);
                   border-radius: 8px; padding: 8px 11px; color: #E6EDF3; font-family: Archivo, Arial, sans-serif;
                   font-size: 12px; line-height: 1.5; max-width: 46%; }
      .ff-legend b { font-family: Montserrat, Arial, sans-serif; font-weight: 800; color: #F5A524; display: block; margin-bottom: 2px; }
      .ff-stamp { position: fixed; bottom: 22px; right: 10px; z-index: 9999; pointer-events: none; max-width: 50%;
                  background: rgba(14, 17, 23, 0.88); border-radius: 8px; overflow: hidden; color: #E6EDF3; }
      .ff-stamp div:first-child { padding: 6px 10px 5px; font-family: Montserrat, Arial, sans-serif; font-weight: 800;
                  font-size: 11.5px; letter-spacing: .04em; }
      @media (max-width: 520px) {
        .ff-legend { top: 10px; bottom: auto; font-size: 10.5px; padding: 6px 8px; line-height: 1.35; }
        .ff-legend b { font-size: 10.5px; }
        .ff-stamp div:first-child { font-size: 9.5px; padding: 5px 8px 4px; }
      }
      .ff-hint { position: absolute; inset: 0; z-index: 9998; display: none; align-items: center; justify-content: center;
                 background: rgba(14, 17, 23, 0.55); color: #fff; font: 700 15px Archivo, Arial, sans-serif; pointer-events: none; }
    </style>
    <div class="ff-legend">
        <b>Shoreline wave exposure</b>
        <div><span style="color:#22c55e;">▬</span> Calm pocket &nbsp; <span style="color:#38bdf8;">▬</span> Light ripple</div>
        <div><span style="color:#f59e0b;">▬</span> Heavy chop &nbsp; <span style="color:#ef4444;">▬</span> Blown-out bank</div>
    </div>
    """
    if watermark:
        stripes = "".join(f'<span style="flex:1;background:{c}"></span>' for c in
                          ["#e9a43c", "#e2802f", "#e0603f", "#c8434a", "#a3466f", "#77558b", "#4c6a8f"])
        m.get_root().html.add_child(folium.Element(f"""
    <div class="ff-stamp">
        <div>🌻 {watermark}</div>
        <div style="display:flex; height:4px;">{stripes}</div>
    </div>"""))
    m.get_root().html.add_child(folium.Element(legend_html))
    folium.LayerControl(collapsed=True).add_to(m)
    return m


# ---------------- Transparent lake outline (CapCut overlay) ----------------
OUTLINE_COLORS = {"Crisp White": "#FFFFFF", "K-State Lavender": "#8B72BE"}


def lake_outline_png(
    outers: list[list[tuple[float, float]]],
    inners: list[list[tuple[float, float]]] | None = None,
    color: str = "#FFFFFF",
    size: int = 1080,
    stroke_px: int = 6,
    pad_frac: float = 0.08,
) -> bytes:
    """Shoreline (and island) outline on a fully transparent RGBA square, centered, north up.
    Drawn at 3x and scaled down so the line edges stay smooth."""
    import io
    from PIL import Image, ImageDraw

    rings = [r for r in (outers or []) + (inners or []) if len(r) >= 3]
    if not rings:
        raise ValueError("no shoreline to draw")
    lat0 = sum(p[0] for r in rings for p in r) / sum(len(r) for r in rings)
    kx = math.cos(math.radians(lat0))
    xs = [p[1] * kx for r in rings for p in r]
    ys = [p[0] for r in rings for p in r]
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    ss = 3
    big = size * ss
    span = max(w, h) or 1e-9
    scale = big * (1 - 2 * pad_frac) / span
    ox = (big - w * scale) / 2 - min(xs) * scale
    oy = (big - h * scale) / 2 + max(ys) * scale

    rgb = tuple(int(color.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    mask = Image.new("L", (big, big), 0)        # draw the line as alpha only, so every pixel is the exact color
    draw = ImageDraw.Draw(mask)
    for r in rings:
        pts = [(p[1] * kx * scale + ox, oy - p[0] * scale) for p in r]
        if pts[0] != pts[-1]:
            pts.append(pts[0])
        draw.line(pts, fill=255, width=stroke_px * ss, joint="curve")
    img = Image.new("RGBA", (size, size), rgb + (0,))
    img.putalpha(mask.resize((size, size), Image.LANCZOS))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


# ---------------- Point tools (Pro Scout): distance and fetch for one spot ----------------
def distance_mi(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    """Great-circle miles and initial bearing (degrees) from a to b."""
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    d = 2 * math.asin(math.sqrt(math.sin((la2 - la1) / 2) ** 2 +
                                math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)) * 3958.8
    brg = math.degrees(math.atan2(math.sin(lo2 - lo1) * math.cos(la2),
                                  math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(lo2 - lo1)))
    return d, (brg + 360) % 360


def point_fetch_mi(
    lat: float, lon: float, wind_from_deg: float,
    outers: list[list[tuple[float, float]]], inners: list[list[tuple[float, float]]],
    step_mi: float = 0.04, max_mi: float = 8.0, shore_slack_mi: float = 0.15,
) -> float:
    """Open water the wind crosses before it reaches this spot (the fetch), in miles. A spot on the bank, like a
    ramp, is allowed a short walk out to the water first. 0 means the wind arrives over land."""
    if not outers:
        return 0.0
    start = 0.0
    while start <= shore_slack_mi and not is_water(*offset(lat, lon, start, wind_from_deg), outers, inners):
        start += step_mi
    if start > shore_slack_mi:
        return 0.0
    d = start
    while d < max_mi and is_water(*offset(lat, lon, d + step_mi, wind_from_deg), outers, inners):
        d += step_mi
    return round(d - start + step_mi / 2, 2)


def fetch_label(fetch_mi: float, mph: float) -> str:
    """Rough wave feel from fetch and wind, for a kayak."""
    if mph < 5 or fetch_mi < 0.1:
        return "Sheltered"
    load = mph * math.sqrt(max(fetch_mi, 0.0))
    return "Light ripple" if load < 8 else "Chop" if load < 16 else "Rough"
