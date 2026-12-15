"""Signed passes that keep an unlock alive when a phone reloads a sleeping tab or a home-screen app reopens.

The follower link carries `?access=<pass>`, never the code itself. A pass is an expiry day plus an
HMAC-SHA256 signature keyed by the current code, so:
  - reading a pass off a shared link or a screenshot doesn't reveal the code;
  - a pass can't be edited to last longer or to unlock the other tier;
  - changing access_code in Streamlit Secrets cancels every pass already handed out;
  - a pass stops working on its own after PASS_DAYS.

"Remember this phone" for Owner mode (opt-in at the PIN prompt) is a separate 'owner' pass, kept ONLY in a cookie,
never in a link, and good for OWNER_DAYS. It is signed with owner_key(): the PIN mixed with a server-only secret
(`remember_secret`, or a `db_url` that holds a password) and stretched with PBKDF2, so a copied cookie can't be used to guess the PIN
offline. Changing admin_pin or that secret signs every remembered phone out.
"""
from __future__ import annotations

import hashlib
import hmac
import time
from functools import lru_cache

PASS_DAYS = 14
OWNER_DAYS = 30          # how long "Remember this phone" keeps Owner mode open on one phone
_MAX_DAYS = {"owner": OWNER_DAYS}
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
    if exp < _day(now) or exp > _day(now) + _MAX_DAYS.get(tier, PASS_DAYS):
        return False
    return hmac.compare_digest(sig, _sig(tier, exp, code))


def expires_day(token: str | None) -> int | None:
    """The day number (days since 1970) a pass runs out, for showing "remembered until …"."""
    try:
        return int(str(token).split(".", 1)[0], 16)
    except (ValueError, AttributeError):
        return None


@lru_cache(maxsize=8)
def owner_key(pin: str | None, pepper: str | None) -> str | None:
    """The signing key for Owner passes. None (no remembering) unless both the PIN and a server-only secret exist:
    a key from the PIN alone could be brute-forced from a copied cookie if the PIN is short."""
    if not pin or not pepper:
        return None
    raw = hashlib.pbkdf2_hmac("sha256", pin.strip().encode(), b"ff-owner:" + pepper.encode(), 200_000)
    return raw.hex()


COOKIES = {"free": "ff_access", "pro": "ff_pro", "owner": "ff_owner"}


def from_cookie(tier: str) -> str | None:
    """The pass this browser saved for `tier`, if any (read from the request's cookies)."""
    try:
        import streamlit as st
        return st.context.cookies.get(COOKIES[tier])
    except Exception:
        return None
