"""Tap for GPS, go there, save it. The spots stay on the phone, and the March 20 lakes stay quiet."""
import json, os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/docs/app/'
rd = lambda p: open(R + p, encoding='utf8').read()
GEO = json.loads(re.search(r'const GEO=(\{.*\});', rd('geo.js'))[1])
raw = rd('lakes.js'); LK = json.JSONDecoder().raw_decode(raw, raw.index('['))[0]
HOLD = {'bone-creek', 'cedar-creek', 'lake-fort-scott'}


def test_every_lake_is_placed_but_the_derby_lakes():
    assert set(GEO) == {l['s'] for l in LK} - HOLD
    for l in LK:
        if l['s'] in HOLD: continue
        w, s, e, n = GEO[l['s']]
        assert w < l['c'][1] < e and s < l['c'][0] < n, l['s']


def test_the_map_is_as_wide_as_the_ground():
    import math
    for s, (w, so, e, n) in GEO.items():
        d = json.load(open(R + f'm/{s}.json'))
        ft = (e - w) * 111320 * math.cos(math.radians((so + n) / 2)) * 3.281 / d['w']
        assert abs(ft / d['ft'] - 1) < .01, (s, ft, d['ft'])


def test_nobodys_spots_leave_the_phone():
    j = rd('log.js')
    for w in ('fetch(', 'XMLHttpRequest', 'sendBeacon', 'WebSocket', 'localStorage'): assert w not in j, w
    assert 'indexedDB.open("ff-log"' in j and 'here' in j
    # what a person types is always escaped, and a loaded copy only keeps fields we know
    assert 'const esc=' in j or ',esc=' in j
    assert 'function clean(x)' in j and 'j.items.map(clean)' in j
    assert not re.search(r'\$\{x\.(n|note|bait|lake|fish)\}', j)


def test_it_opens_with_no_signal():
    sw = rd('sw.js')
    for f in ('geo.js', 'log.js', 'map.js'): assert f'"{f}"' in sw
    assert 'caches.open("photo-1")' in sw
    h = rd('index.html'); assert h.index('geo.js') < h.index('map.js') < h.index('"log.js"') < h.index('"app.js"')


def test_phone_run():
    """A phone at Milford: tap the water, save it, have it point the way. A held lake gives a depth and no GPS."""
    import functools, http.server, threading, pytest
    pw = pytest.importorskip('playwright.sync_api')
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=R + '..')); threading.Thread(target=srv.serve_forever, daemon=True).start()
    B = f'http://127.0.0.1:{srv.server_port}/app/'
    try:
        with pw.sync_playwright() as p:
            b = p.chromium.launch(); c = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, service_workers='block', geolocation={'latitude': 39.0950, 'longitude': -96.9010, 'accuracy': 6}, permissions=['geolocation'])
            g = c.new_page(); bad = []; g.on('pageerror', lambda e: bad.append(str(e)))
            g.route('**/*', lambda r: r.continue_() if '127.0.0.1' in r.request.url or r.request.url.startswith(('data:', 'blob:')) else r.abort())
            g.goto(B + '?map&lake=milford'); g.wait_for_function("()=>LakeMap._().L&&!document.getElementById('fo').hidden", timeout=60000); g.wait_for_timeout(500)
            xy = g.evaluate("()=>{const q=LakeMap._(),m=q.L,e=m.geo;return q.toS((-96.9050-e[0])/(e[2]-e[0])*m.w,(e[3]-39.0905)/(e[3]-e[1])*m.h)}")
            g.touchscreen.tap(*xy); g.wait_for_selector('#spot [data-a=spot]'); t = g.inner_text('#spot')
            la, lo = map(float, re.search(r'(3\d\.\d+), (-9\d\.\d+)', t).groups()); assert abs(la - 39.0905) < .0006 and abs(lo + 96.9050) < .0006 and 'feet deep' in t
            g.click('#spot [data-a=spot]'); g.fill('#f-n', 'Test <b>rock</b>'); g.click('[data-a=keepspot]'); g.wait_for_selector('#spot [data-a=open]'); assert 'Test <b>rock</b>' in g.inner_text('#spot')
            g.click('#spot [data-a=boat]'); g.wait_for_function("()=>/feet|miles/.test(document.getElementById('gd1').textContent)"); assert 'south' in g.inner_text('#gd1')
            g.goto(B + '?map&lake=bone-creek'); g.wait_for_function("()=>LakeMap._().L&&LakeMap._().L.k==='bone-creek'"); g.wait_for_timeout(500); w = g.evaluate("()=>{const q=LakeMap._(),m=q.L;for(let y=0;y<m.h;y+=9)for(let x=0;x<m.w;x+=9)if(q.depth(x,y)>25)return q.toS(x,y)}"); g.touchscreen.tap(*w); g.wait_for_timeout(500)
            assert g.is_visible('#pin') and not g.is_visible('#spot') and not g.is_visible('#fo'); assert not bad, bad; b.close()
    finally: srv.shutdown()
