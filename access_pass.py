"""Signed passes that keep a Free or Pro unlock alive when a phone reloads a sleeping tab.

The link carries `?access=<pass>` (Free) or `?pro=<pass>` (Pro), never the code itself. A pass is an expiry day plus an
HMAC-SHA256 signature keyed by the current code, so:
  - reading a pass off a shared link or a screenshot doesn't reveal the code;
  - a pass can't be edited to last longer or to unlock the other tier;
  - changing access_code or pro_code in Streamlit Secrets cancels every pass already handed out;
  - a pass stops working on its own after PASS_DAYS.
The Owner PIN never gets a pass: Owner mode lives in the session only and a reload always asks for the PIN again.
"""
from __future__ import annotations

import hashlib
import hmac
import time

PASS_DAYS = 14
_SIG_CHARS = 24          # 96 bits of the signature: plenty against guessing, short enough for a tidy link


def _day(now: float | None = None) -> int:
    return int((time.time() if now is None else now) // 86400)


def _sig(tier: str, exp: int, code: str) -> str:
    key = code.strip().upper().encode()
    return hmac.new(key, f"ff-pass:{tier}:{exp}".encode(), hashlib.sha256).hexdigest()[:_SIG_CHARS]


def make(tier: str, code: str, days: int = PASS_DAYS, now: float | None = None) -> str:
    """A pass for `tier` ('free' or 'pro'), good for `days` days, signed with the tier's code."""
    exp = _day(now) + days
    return f"{exp:x}.{_sig(tier, exp, code)}"


def check(token: str | None, tier: str, code: str | None, now: float | None = None) -> bool:
    """True when `token` is an unexpired pass for `tier`, signed with today's `code`."""
    if not token or not code:
        return False
    try:
        exp_hex, sig = str(token).split(".", 1)
        exp = int(exp_hex, 16)
    except ValueError:
        return False
    if exp < _day(now) or exp > _day(now) + PASS_DAYS:
        return False
    return hmac.compare_digest(sig, _sig(tier, exp, code))


COOKIES = {"free": "ff_access", "pro": "ff_pro"}


def from_cookie(tier: str) -> str | None:
    """The pass this browser saved for `tier`, if any (read from the request's cookies)."""
    try:
        import streamlit as st
        return st.context.cookies.get(COOKIES[tier])
    except Exception:
        return None
