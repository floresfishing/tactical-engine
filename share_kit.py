"""Save or share a picture on a phone without leaving the app.

Why this exists: Instagram, TikTok and Facebook open links in their own in-app browser. Inside it, a normal
download button doesn't download; it opens the image in place of the app, and going back reloads the page.
Here the lake outline is shown on the page itself, with a Share / Save button that opens the phone's share sheet
(Save Image, Instagram, Messages...) and a press-and-hold fallback. Nothing navigates the app away.
"""
from __future__ import annotations

import base64
import html
import re

# Words each app puts in its in-app browser's user agent, and the name a person knows it by.
_IN_APP = [
    (r"Instagram", "Instagram"),
    (r"FBAN|FBAV|FB_IAB|FBIOS", "Facebook"),
    (r"musical_ly|BytedanceWebview|TikTok|Bytedance", "TikTok"),
    (r"Snapchat", "Snapchat"),
    (r"Twitter", "X"),
    (r"Threads|Barcelona", "Threads"),
    (r"LinkedInApp", "LinkedIn"),
]


def in_app_browser(user_agent: str | None) -> str | None:
    """The app's name when the page is open inside a social app's built-in browser, else None."""
    ua = user_agent or ""
    for pat, name in _IN_APP:
        if re.search(pat, ua):
            return name
    return None


def in_app_note(app_name: str) -> str:
    return (f"You're in {app_name}'s built-in browser. Saving pictures and switching apps work better in Safari or "
            f"Chrome: tap ⋯ (top right) and choose Open in browser. Your lake and unlock come with the link.")


def outline_share_html(png: bytes, filename: str, title: str, checker: bool = True) -> str:
    """A self-contained card: the outline on a checkerboard (so a white line shows), a Share / Save button that
    uses the phone's share sheet when it can, a plain download link on computers, and a press-and-hold hint."""
    b64 = base64.b64encode(png).decode()
    fn = html.escape(filename, quote=True)
    ttl = html.escape(title, quote=True)
    bg = ("background-color:#1b2027;background-image:linear-gradient(45deg,#262c35 25%,transparent 25%),"
          "linear-gradient(-45deg,#262c35 25%,transparent 25%),linear-gradient(45deg,transparent 75%,#262c35 75%),"
          "linear-gradient(-45deg,transparent 75%,#262c35 75%);background-size:16px 16px;"
          "background-position:0 0,0 8px,8px -8px,-8px 0;") if checker else "background:#1b2027;"
    return f"""<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
<style>
body{{margin:0;font:14px/1.4 Archivo,-apple-system,"Helvetica Neue",Arial,sans-serif;color:#E6EDF3;background:transparent}}
.wrap{{display:flex;gap:12px;align-items:center;flex-wrap:wrap}}
.pic{{{bg}border:1px solid #30363D;border-radius:10px;width:150px;height:150px;flex:0 0 auto}}
.pic img{{width:100%;height:100%;display:block;-webkit-touch-callout:default}}
.side{{flex:1 1 180px;min-width:0}}
button,a.btn{{display:block;width:100%;box-sizing:border-box;text-align:center;font:700 15px Montserrat,-apple-system,Arial,sans-serif;
  padding:12px 10px;border-radius:10px;border:0;background:#2BD687;color:#0E1117;cursor:pointer;text-decoration:none;min-height:44px}}
a.btn{{background:#161B22;color:#E6EDF3;border:1px solid #30363D;margin-top:8px}}
.hint{{color:#8B949E;font-size:12.5px;margin-top:8px}}
</style></head><body>
<div class="wrap">
  <div class="pic"><img id="ff-img" alt="{ttl}" src="data:image/png;base64,{b64}"></div>
  <div class="side">
    <button id="ff-share" type="button">Share / Save outline</button>
    <a class="btn" id="ff-dl" href="data:image/png;base64,{b64}" download="{fn}">Download PNG</a>
    <div class="hint" id="ff-hint">1080×1080 PNG, transparent, north up. On a phone you can also press and hold the picture
      and choose Save to Photos.</div>
  </div>
</div>
<script>
(function() {{
  var btn = document.getElementById('ff-share'), dl = document.getElementById('ff-dl'), hint = document.getElementById('ff-hint');
  var touch = ('ontouchstart' in window) || navigator.maxTouchPoints > 0;
  function file() {{
    var bin = atob(document.getElementById('ff-img').src.split(',')[1]), arr = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
    return new File([arr], "{fn}", {{type: 'image/png'}});
  }}
  var canShare = false;
  try {{ canShare = !!(navigator.canShare && navigator.canShare({{files: [file()]}})); }} catch (e) {{ canShare = false; }}
  if (!canShare) {{
    btn.style.display = 'none';
    dl.style.marginTop = '0';
    if (touch) {{ dl.style.display = 'none';
      hint.innerHTML = '<b>Press and hold the picture</b>, then Save to Photos (iPhone) or Download image (Android). '
        + 'You stay right here in the app.'; }}
  }} else if (touch) {{
    dl.style.display = 'none';      // on phones the share sheet covers saving; a download link could leave the page
  }}
  btn.addEventListener('click', function() {{
    navigator.share({{files: [file()], title: "{ttl}"}}).catch(function() {{}});
  }});
}})();
</script></body></html>"""
