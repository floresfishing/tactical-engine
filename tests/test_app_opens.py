"""Open the app the way a first-time visitor does, in a real browser at phone size, and make sure a lake comes up.
Twice now a small slip has left new visitors with no lake while saved copies kept working, so this checks the fresh open."""
import functools
import http.server
import os
import pathlib
import threading

import pytest

CHROME = "/usr/bin/google-chrome"
DOCS = pathlib.Path(__file__).resolve().parent.parent / "docs"
playwright = pytest.importorskip("playwright.sync_api")
pytestmark = pytest.mark.skipif(not os.path.exists(CHROME), reason="no Chrome here")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def test_a_first_time_visitor_gets_a_lake():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(DOCS)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}/app/"
    gl = ["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
    want = {
        "": "L.s==='milford'&&!!Lake3D._().cur",
        "?lake=clinton": "L.s==='clinton'&&Lake3D._().cur.l.s==='clinton'",
        "?map": "L.s==='milford'&&!!LakeMap._().L&&!!document.querySelector('dialog[open]')",
        "?map&lake=wilson": "LakeMap._().L&&LakeMap._().L.k==='wilson'&&!document.getElementById('sav').hidden",
        "?map&lake=bone-creek": "LakeMap._().L&&LakeMap._().L.k==='milford'",      # locked until March 20 is over, so an old link lands on Milford
        "?catch": "!!document.querySelector('dialog[open]')",
    }
    try:
        with playwright.sync_playwright() as p:
            b = p.chromium.launch(executable_path=CHROME, args=gl)
            for q, ok in want.items():
                c = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, service_workers="block")
                pg = c.new_page()
                bad = []
                pg.on("pageerror", lambda e: bad.append(str(e)))
                pg.route("**/*", lambda r: r.continue_() if "127.0.0.1" in r.request.url or r.request.url.startswith(("data:", "blob:")) else r.abort())
                pg.goto(base + q, wait_until="domcontentloaded")
                try:
                    pg.wait_for_function("()=>{try{return " + ok + "}catch(e){return false}}", timeout=45000)
                except playwright.TimeoutError:
                    raise AssertionError(f"app/{q} never got there. Errors: {bad}")
                assert not bad, (q, bad)
                c.close()
            b.close()
    finally:
        srv.shutdown()
