"""Shared test setup: the repo on sys.path, no real network, clean caches for every test."""
import importlib
import os
import sys
from pathlib import Path

import pytest
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

MODS = ("config", "resilience", "access_pass", "share_kit", "lakes", "apis", "engine", "db", "shore_engine", "map_engine", "shoreline_intel", "lake_intel", "science_engine",
        "post_pack", "usace_engine", "kdwp_sampler", "starting_point")


def _offline(*_a, **_k):
    raise requests.ConnectionError("tests run offline")


@pytest.fixture(autouse=True)
def offline(monkeypatch, tmp_path):
    """Every test starts with the network unplugged and empty caches. Tests that need answers patch requests.get."""
    for n in MODS:
        importlib.import_module(n)
    # Tell app.py the modules are current, so it doesn't reload them and undo the patches below.
    sys._ff_mtimes = {n: os.path.getmtime(sys.modules[n].__file__) for n in MODS}
    import resilience
    import streamlit as st
    monkeypatch.setattr(requests, "get", _offline)
    monkeypatch.setattr(resilience, "CACHE_DIR", tmp_path / "res_cache")
    monkeypatch.setattr(resilience, "RETRY_PAUSE", 0)
    import map_engine
    resilience.reset()
    map_engine._POLY_FAIL.clear()
    st.cache_data.clear()
    st.cache_resource.clear()
    yield
    resilience.reset()
