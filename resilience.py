"""One door for every outside call: strict timeout, one quick retry, last-good fallback, plain-English status.

Every government and public data source the app reads (USGS, the Corps CWMS API, Open-Meteo, the USGS National Map
shoreline service, OpenStreetMap lake search, OpenAlex) goes through `fetch()`. It:
  - waits at most TIMEOUT seconds for an answer (a slow server is treated as down, never waited on);
  - retries once, after a short pause, when the connection drops or the server answers with a 5xx error
    (a timeout is not retried: a server that took 5 s will usually take 5 s again);
  - remembers the last good answer for each request (in memory and in a small disk cache) and hands that back,
    marked stale, when the source is down;
  - records each source's state so the app can show one calm line ("Corps of Engineers didn't answer: showing its
    last reading from 2:14 PM") instead of an error.
`fetch()` either returns data or raises SourceDown. Callers already treat SourceDown like "no data".
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
from pathlib import Path
from typing import Any

import requests

TIMEOUT = 5.0                  # seconds, for every outside call
RETRY_PAUSE = 0.6              # seconds before the one retry
MEM_MAX = 400                  # last-good answers kept in memory
DISK_MAX_BYTES = 4_000_000     # bigger answers are kept in memory only
CACHE_DIR = Path(__file__).with_name(".resilience_cache")
HEAD = {"User-Agent": "KS-Shoreline-Scout/1.0 (public-water app)"}

SOURCES = {
    "usgs": "USGS water data",
    "usace": "Corps of Engineers",
    "meteo": "Wind forecast",
    "nhd": "Shoreline map",
    "nominatim": "Lake search",
    "openalex": "Research library",
    "osm": "OpenStreetMap access points",
    "db": "Database",
}


class SourceDown(Exception):
    """The source didn't answer in time (or errored) and there is no saved answer to fall back on."""


_LOCK = threading.Lock()
_MEM: dict[str, tuple[float, Any]] = {}
_STATUS: dict[str, dict] = {}      # source -> {"state": live|stale|down, "at": t, "saved_at": t|None}


def _key(url: str, params: dict | None, kind: str) -> str:
    raw = url + "?" + json.dumps(params or {}, sort_keys=True, default=str) + "#" + kind
    return hashlib.sha1(raw.encode()).hexdigest()


def _remember(key: str, payload: Any) -> None:
    now = time.time()
    with _LOCK:
        _MEM[key] = (now, payload)
        if len(_MEM) > MEM_MAX:                      # drop the oldest quarter
            for k, _ in sorted(_MEM.items(), key=lambda kv: kv[1][0])[: MEM_MAX // 4]:
                _MEM.pop(k, None)
    try:
        blob = json.dumps({"t": now, "p": payload})
        if len(blob) <= DISK_MAX_BYTES:
            CACHE_DIR.mkdir(exist_ok=True)
            tmp = CACHE_DIR / f"{key}.tmp"
            tmp.write_text(blob)
            tmp.replace(CACHE_DIR / f"{key}.json")
    except (OSError, TypeError, ValueError):
        pass                                         # a read-only disk just means memory-only fallback


def _recall(key: str) -> tuple[float, Any] | None:
    with _LOCK:
        hit = _MEM.get(key)
    if hit:
        return hit
    try:
        d = json.loads((CACHE_DIR / f"{key}.json").read_text())
        return d["t"], d["p"]
    except (OSError, ValueError, KeyError):
        return None


def mark(source: str, state: str, saved_at: float | None = None) -> None:
    with _LOCK:
        _STATUS[source] = {"state": state, "at": time.time(), "saved_at": saved_at}


def status() -> dict[str, dict]:
    with _LOCK:
        return {k: dict(v) for k, v in _STATUS.items()}


def _kansas_clock(t: float) -> str:
    from datetime import datetime
    from zoneinfo import ZoneInfo
    return datetime.fromtimestamp(t, ZoneInfo("America/Chicago")).strftime("%-I:%M %p")


def notices(max_age_s: float = 600, clock=None, sources: set[str] | None = None) -> list[str]:
    """Plain-English lines for sources that were down or stale in the last `max_age_s` seconds."""
    now = time.time()
    out = []
    for src, s in sorted(status().items()):
        if s["state"] == "live" or now - s["at"] > max_age_s or (sources is not None and src not in sources):
            continue
        name = SOURCES.get(src, src)
        if s["state"] == "stale" and s.get("saved_at"):
            when = (clock or _kansas_clock)(s["saved_at"])
            out.append(f"{name} didn't answer in {TIMEOUT:.0f} s, so you're seeing its last good reading from {when}.")
        elif s["state"] == "stale":
            out.append(f"{name} didn't answer in {TIMEOUT:.0f} s, so you're seeing saved results.")
        else:
            out.append(f"{name} isn't answering right now. Those numbers are hidden until it's back; everything else works.")
    return out


def fetch(source: str, url: str, params: dict | None = None, headers: dict | None = None, kind: str = "json",
          timeout: float = TIMEOUT, allow_404: bool = False, stale_ok: bool = True, stale_key: str | None = None) -> Any:
    """GET `url` and return parsed JSON (kind='json') or text (kind='text').

    allow_404: a 404 is a real answer ("nothing here") and returns None.
    stale_ok:  on failure, return the last good answer for the same request if there is one.
    stale_key: name the request for the fallback when its parameters change every call (a moving time window).
    Raises SourceDown when the source failed and nothing is saved."""
    key = _key(url, {"_": stale_key} if stale_key else params, kind)
    last_err: Exception | None = None
    for attempt in (0, 1):
        try:
            r = requests.get(url, params=params, headers=headers or HEAD, timeout=timeout)
            if r.status_code == 404 and allow_404:
                mark(source, "live")
                return None
            if r.status_code >= 500 and attempt == 0:
                time.sleep(RETRY_PAUSE)
                continue
            r.raise_for_status()
            payload = r.json() if kind == "json" else r.text
            if kind == "json" and isinstance(payload, dict) and payload.get("error") and not payload.get("features"):
                raise ValueError(f"service error: {str(payload['error'])[:120]}")
            _remember(key, payload)
            mark(source, "live")
            return payload
        except requests.Timeout as e:                     # slow = down; don't wait a second time
            last_err = e
            break
        except (requests.ConnectionError, requests.exceptions.ChunkedEncodingError) as e:
            last_err = e
            if attempt == 0:
                time.sleep(RETRY_PAUSE)
                continue
            break
        except (requests.RequestException, ValueError) as e:   # 4xx, bad JSON, service error: retrying won't help
            last_err = e
            break
    saved = _recall(key) if stale_ok else None
    if saved is not None:
        mark(source, "stale", saved[0])
        return saved[1]
    mark(source, "down")
    raise SourceDown(f"{SOURCES.get(source, source)}: {type(last_err).__name__ if last_err else 'no answer'}")


def reset() -> None:
    """Forget saved answers and statuses (tests use this)."""
    with _LOCK:
        _MEM.clear()
        _STATUS.clear()
