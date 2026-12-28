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
    for f in ('geo.js', 'log.js', 'map.js', 'ways.js'): assert f'"{f}"' in sw
    assert 'caches.open("photo-1")' in sw
    h = rd('index.html'); assert h.index('geo.js') < h.index('map.js') < h.index('ways.js') < h.index('"log.js"') < h.index('"app.js"')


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
            g.click('#spot [data-a=spot]'); g.wait_for_selector('#qm [data-w=rock]'); g.click('#qm [data-q=note]'); g.wait_for_selector('#f-n'); g.fill('#f-n', 'Test <b>rock</b>'); g.select_option('#f-what', 'rock'); g.click('[data-a=keepspot]'); g.wait_for_selector('#spot [data-a=open]'); assert 'Test <b>rock</b>' in g.inner_text('#spot')
            assert g.evaluate("()=>Log._().A.map(x=>[x.what,x.n])") == [['rock', 'Test <b>rock</b>']]        # one tap, one mark, not two
            g.click('#spot [data-a=boat]'); g.wait_for_function("()=>/feet|miles/.test(document.getElementById('gd1').textContent)"); assert 'south' in g.inner_text('#gd1')
            g.goto(B + '?map&lake=bone-creek'); g.wait_for_function("()=>LakeMap._().L&&LakeMap._().L.k==='bone-creek'"); g.wait_for_timeout(500); w = g.evaluate("()=>{const q=LakeMap._(),m=q.L;for(let y=0;y<m.h;y+=9)for(let x=0;x<m.w;x+=9)if(q.depth(x,y)>25)return q.toS(x,y)}"); g.touchscreen.tap(*w); g.wait_for_timeout(500)
            assert g.is_visible('#pin') and not g.is_visible('#spot') and not g.is_visible('#fo'); assert not bad, bad; b.close()
    finally: srv.shutdown()


def test_the_walk_in_files_are_there_and_the_derby_lakes_have_none():
    """Roads, parking and public land for every placed lake. Credit stays on, and nothing about the March 20 lakes."""
    for s in GEO:
        j = json.load(open(R + f'm/{s}-w.json')); assert set(j) == {'q', 'known', 'p', 'k', 'w', 'l', 'e', 'who'}, s
    for s in HOLD: assert not os.path.exists(R + f'm/{s}-w.json')
    assert sum(len(json.load(open(R + f'm/{s}-w.json'))['k']) for s in GEO) > 700
    # no trail or track runs through a lake: two old roads the water covered up were on the map (Tuttle Creek, El Dorado)
    from shapely.geometry import LineString, Polygon
    for s in ('tuttle-creek', 'el-dorado', 'melvern', 'cheney'):
        j, d = json.load(open(R + f'm/{s}-w.json')), json.load(open(R + f'm/{s}.json')); P = sorted((Polygon(list(zip(a[::2], a[1::2]))).buffer(0) for a in d['shore'] if len(a) > 7), key=lambda p: -p.area); L = P[0]
        for p in P[1:]: L = L.symmetric_difference(p)
        L = L.buffer(-60 / (d['ft'] / 2))
        for w in j['p']:
            if w[0] != 2: continue
            x = y = 0; c = []
            for i in range(1, len(w), 2): x += w[i]; y += w[i + 1]; c.append((x / j['q'], y / j['q']))
            if len(c) > 1: assert LineString(c).intersection(L).length * d['ft'] / 2 < 1100, (s, c[0])
    assert 'OpenStreetMap contributors' in rd('log.js') and 'OpenStreetMap contributors' in rd('app.js')
    for w in ('fetch(', 'XMLHttpRequest', 'sendBeacon'): assert rd('ways.js').count(w) == (1 if w == 'fetch(' else 0)


def test_walk_me_in():
    """From the bank at Melvern: a walk comes up, it never crosses the lake, the GPS follows it, and marking something on the way works."""
    import functools, http.server, threading, pytest
    pw = pytest.importorskip('playwright.sync_api')
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=R + '..')); threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with pw.sync_playwright() as p:
            b = p.chromium.launch(); c = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, service_workers='block', geolocation={'latitude': 38.72, 'longitude': -95.70, 'accuracy': 5}, permissions=['geolocation'])
            g = c.new_page(); bad = []; g.on('pageerror', lambda e: bad.append(str(e)))
            g.route('**/*', lambda r: r.continue_() if '127.0.0.1' in r.request.url or r.request.url.startswith(('data:', 'blob:')) else r.abort())
            g.goto(f'http://127.0.0.1:{srv.server_port}/app/?map&lake=melvern'); g.wait_for_function('()=>LakeMap.lit', timeout=60000)
            xy = g.evaluate("()=>{LakeMap.see(38.51138,-95.76587);return new Promise(r=>setTimeout(()=>r(LakeMap._().toS(...LakeMap.toM(38.51138,-95.76587))),700))}")
            g.touchscreen.tap(*xy); g.click('#spot [data-a=walk]'); g.wait_for_selector('#spot [data-a=walkin]'); t = g.inner_text('#spot'); assert 'minute walk' in t and 'off the bank' in t and 'OpenStreetMap' in t
            line = g.evaluate("()=>Log._().PL.q.line.map(q=>LakeMap.toG(...q))")
            wet = g.evaluate("()=>{const L=LakeMap._().L,c=document.createElement('canvas').getContext('2d'),a=Log._().PL.q.line;let n=0;for(let i=1;i<a.length;i++)for(let u=.05;u<1;u+=.05)if(c.isPointInPath(L.shore,a[i-1][0]+(a[i][0]-a[i-1][0])*u,a[i-1][1]+(a[i][1]-a[i-1][1])*u,'evenodd'))n++;return n}"); assert wet < 3
            g.click('#spot [data-a=walkin]'); g.wait_for_function("()=>/miles/.test(document.getElementById('gd1').textContent)"); assert 'where you park' in g.inner_text('#gd2')
            c.set_geolocation({'latitude': line[0][0], 'longitude': line[0][1], 'accuracy': 5}); g.wait_for_function("()=>/to go/.test(document.getElementById('gd1').textContent)")
            g.click('#mi'); g.click('#qm [data-w=wood]'); g.wait_for_function("()=>document.getElementById('qm').hidden"); assert g.evaluate("()=>Log._().A[0].what") == 'wood' and g.evaluate("()=>!!Log._().G")
            c.set_geolocation({'latitude': line[-1][0], 'longitude': line[-1][1], 'accuracy': 5}); g.wait_for_function("()=>/at the bank/.test(document.getElementById('gd1').textContent)"); assert g.is_visible('#spot [data-a=back]'); assert not bad, bad; b.close()
    finally: srv.shutdown()


def test_nobody_gets_walked_across_a_yard():
    """Every foot of a walk is on public ground or a regular public road, by the same files the phone gets. No public ground on record, no walk."""
    import functools, http.server, random, threading, pytest
    pw = pytest.importorskip('playwright.sync_api')
    from shapely.geometry import LineString, Point, Polygon
    from shapely.ops import unary_union
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=R + '..')); threading.Thread(target=srv.serve_forever, daemon=True).start()
    def walk(a, i, q):
        x = y = 0; c = []
        for k in range(i, len(a), 2): x += a[k]; y += a[k + 1]; c.append((x / q, y / q))
        return c
    random.seed(3); got = 0
    try:
        with pw.sync_playwright() as p:
            b = p.chromium.launch(); g = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block').new_page()
            g.route('**/*', lambda r: r.continue_() if '127.0.0.1' in r.request.url or r.request.url.startswith(('data:', 'blob:')) else r.abort())
            g.goto(f'http://127.0.0.1:{srv.server_port}/app/?map&lake=milford'); g.wait_for_function('()=>LakeMap._().L', timeout=60000)
            for s in ('milford', 'lone-star', 'big-hill', 'lake-shawnee', 'council-grove-city', 'eureka', 'lake-kahola'):
                j = json.load(open(R + f'm/{s}-w.json')); pts = [[random.random(), random.random()] for _ in range(30)]
                o = g.evaluate("""async([s,P])=>{pick(s);await flatMap(true);const W=await Ways.load(s);for(let i=0;i<100&&!(LakeMap._().L&&LakeMap._().L.k===s);i++)await new Promise(r=>setTimeout(r,50));const m=LakeMap._().L;return{ft:m.ft,o:P.map(([u,v])=>{const q=Ways.plan(W,m,{x:u*m.w,y:v*m.h},null,LakeMap._().depth(u*m.w,v*m.h)!==null);return q&&q.line})}}""", [s, pts])
                L = [x for x in o['o'] if x and len(x) > 1]; got += len(L)
                if not j['known']: assert not L, s; continue
                land = [Polygon(walk(r[0], 0, j['q']), [walk(h, 0, j['q']) for h in r[1:]]).buffer(0) for r in j['l']]; road = [LineString(walk(w, 1, j['q'])) for w in j['p'] if w[0] in (0, 4) and len(w) > 4]
                ok = unary_union(land + road).buffer(70 / o['ft'])
                for x in L: assert LineString(x).difference(ok).length * o['ft'] < 40, (s, x[0])
            b.close()
    finally: srv.shutdown()
    assert got > 40


def test_the_states_list_is_in_and_ours_line_up():
    a = json.load(open(R + '../../data/atlas.json')); t = rd('places.js')
    P = json.JSONDecoder().raw_decode(t, t.index('['))[0]; off = json.JSONDecoder().raw_decode(t, t.index('OFFLIST=') + 8)[0]
    assert len(P) == len(a['places']) > 450 and off == a['not_listed']
    assert {x[7] for x in P if x[7]} == {l['s'] for l in LK} - set(off) - {'idle-hour-west'}  # the state lists Idle Hour East and West as one place
           # every lake of ours is on the list, or the app says it isn't
    assert all(36.9 < x[4] < 40.1 and -102.2 < x[5] < -94.5 and not re.search(r'[<>"&]', x[0] + x[1] + x[6]) for x in P)
    assert '"places.js"' in rd('sw.js') and 'the leases change' in rd('app.js')


def test_the_lake_is_a_depth_map_with_a_little_shape():
    j = rd('lake3d.js'); assert 'RELIEF=.25' in j and 'ex=xs*(l.vx?1:RELIEF)' in j
    # the March 20 lakes don't get their lines drawn on the bare bottom
    assert 'u.bare,opt.gold===false?0:1' in j and 'Lake3D.set({gold:!HOLD.includes(L.s)})' in rd('app.js')


def test_every_lake_has_its_dam():
    """A wall at the deep end of every lake, on the water's edge, so it doesn't look like it falls off. No GPS in the file."""
    import numpy as np; from PIL import Image; from scipy.ndimage import distance_transform_edt as edt
    D = json.loads(re.search(r'const DAMS=(\{.*\});', rd('dams.js'))[1]); from_dug = {'atwood','chanute-city','tanko','leclere','melvern-river-pond','miami-sfl','milford-hatchery','sterling-city','stone-park','vets-park'}      # dug ponds and river cutoffs: no wall beats a wrong one
    assert set(D) == {l['s'] for l in LK} - from_dug
    for s, L in D.items():
        t = np.array(Image.open(R + f't-{s}.png').convert('RGB')); lake = t[..., 0] > 0; H, W = lake.shape; inn, out = edt(lake), edt(~lake); k = max(1, max(W, H) / 640)
        for a in L:
            assert all(0 <= v <= 1000 for v in a), s
            P = [(a[i] / 1000 * W, a[i + 1] / 1000 * H) for i in range(0, len(a), 2)]
            Q = [(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u) for (x0, y0), (x1, y1) in zip(P, P[1:]) for u in np.linspace(0, 1, 9)]
            g = lambda M: [M[min(H - 1, int(y)), min(W - 1, int(x))] / k for x, y in Q]
            assert max(g(inn)) < 5 and np.median(g(out)) < 6, (s, max(g(inn)), np.median(g(out)))
    assert rd('index.html').index('dams.js') < rd('index.html').index('"lake3d.js"') and '"dams.js"' in rd('sw.js')


def test_zoom_works_like_a_map():
    """Pinch zooms where your fingers are, one finger slides, a small wobble doesn't turn it, + and - work, and Whole lake brings it back. A layout change never throws the zoom away."""
    import functools, http.server, math, threading, pytest
    pw = pytest.importorskip('playwright.sync_api')
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=R + '..')); threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with pw.sync_playwright() as p:
            b = p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']); c = b.new_context(viewport={'width': 390, 'height': 760}, has_touch=True, is_mobile=True, service_workers='block'); g = c.new_page(); cd = c.new_cdp_session(g); bad = []; g.on('pageerror', lambda e: bad.append(str(e)))
            g.route('**/*', lambda r: r.continue_() if '127.0.0.1' in r.request.url or r.request.url.startswith(('data:', 'blob:')) else r.abort())
            g.goto(f'http://127.0.0.1:{srv.server_port}/app/?lake=milford'); g.wait_for_function("()=>{try{return Lake3D._().cur.l.s==='milford'}catch(e){return false}}", timeout=60000)
            still = lambda: (g.wait_for_timeout(150), g.wait_for_function('()=>Lake3D._().still', timeout=60000)); still(); T = lambda k, P: cd.send('Input.dispatchTouchEvent', {'type': k, 'touchPoints': [{'x': x, 'y': y, 'id': i} for i, (x, y) in enumerate(P)]})
            D = lambda: g.evaluate('()=>{const a=Lake3D._();return[a.cam.dist/a.home.dist,a.cam.yaw-a.home.yaw]}'); G = lambda x, y: g.evaluate('([x,y])=>Lake3D._().gnd(x,y)', [x, y]); off = lambda a, z: math.hypot(a[0] - z[0], a[1] - z[1]) * 760 / (2 * .3426 * g.evaluate('()=>Lake3D._().cam.dist'))
            q = G(215, 380); P = lambda u: [(215 + s * math.cos(.15 * u) * (25 + 50 * u), 380 + s * math.sin(.15 * u) * (25 + 50 * u)) for s in (-1, 1)]; T('touchStart', P(0)[:1]); T('touchStart', P(0))
            for i in range(1, 11): T('touchMove', P(i / 10)); g.wait_for_timeout(16)
            assert off(q, G(215, 380)) < 4; T('touchEnd', []); still(); d, y = D(); assert .25 < d < .42 and abs(y) < .01
            q = G(150, 250); T('touchStart', [(150, 250)])
            for i in range(1, 9): T('touchMove', [(150 + 5 * i, 250 + 5 * i)]); g.wait_for_timeout(16)
            assert off(q, G(190, 290)) < 12; g.wait_for_timeout(200); T('touchEnd', []); still(); d0 = D()[0]
            g.evaluate("()=>dispatchEvent(new Event('resize'))"); g.wait_for_timeout(200); assert abs(D()[0] - d0) < .02
            g.click('#zi'); still(); assert D()[0] < d0 * .7; assert g.is_visible('#zw'); g.click('#zw'); still(); assert abs(D()[0] - 1) < .02 and not g.is_visible('#zw')
            g.evaluate("()=>{Element.prototype.setPointerCapture=()=>{};for(let i=0;i<2;i++)for(const k of['pointerdown','pointerup'])document.elementFromPoint(230,430).dispatchEvent(new PointerEvent(k,{pointerId:9,clientX:230,clientY:430,bubbles:true,cancelable:true}))}"); still(); assert D()[0] < .6, 'double tap'; assert g.evaluate('()=>visualViewport.scale') == 1; assert not bad, bad; b.close()
    finally: srv.shutdown()


def test_it_opens_on_one_question_and_shows_what_it_does():
    """Ernesto: 'when we open it, cant feel its main purpose.' First time in, one question. Pick a lake and the water drops 12 feet by itself, counted from today's level. Four things on the bar, and the maps, the walks and the journal are still one or two taps away."""
    import functools, http.server, threading, pytest
    h = rd('index.html'); bar = h[h.index('<nav id="tabs"'):h.index('</nav>')]
    assert re.findall(r'data-t="(\w+)"', bar) == ['lake', 'info', 'catch'] and bar.count('<a ') == 1 and 'id="hint"' not in h
    pw = pytest.importorskip('playwright.sync_api')
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=R + '..')); threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with pw.sync_playwright() as p:
            b = p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']); c = b.new_context(viewport={'width': 390, 'height': 760}, has_touch=True, is_mobile=True, service_workers='block'); g = c.new_page(); g.set_default_timeout(90000); bad = []; g.on('pageerror', lambda e: bad.append(str(e)))
            g.route('**/*', lambda r: r.continue_() if '127.0.0.1' in r.request.url or r.request.url.startswith(('data:', 'blob:')) else r.abort())
            g.goto(f'http://127.0.0.1:{srv.server_port}/app/'); g.wait_for_selector('#hey[open]'); assert "What's under your lake?" in g.inner_text('#hey') and not g.is_visible('#tabs')
            g.wait_for_function('()=>!!Lake3D._().cur'); g.click('#hc [data-s=clinton]'); g.wait_for_function("()=>document.getElementById('half').textContent==='12 feet down'"); assert '12 feet deep' in g.inner_text('#why') and g.is_visible('#tabs')
            assert g.evaluate("()=>getComputedStyle(document.getElementById('zb')).opacity") == '0'                 # nothing extra on the lake until you touch it
            g.click('#tabs [data-t=info]'); t = g.inner_text('#pre'); assert all(x in t for x in ('Wind', 'What you can keep', 'Where to park and walk in', 'Tap the water for depth and GPS', 'How this lake stacks up'))
            g.click('#pre [data-m="1"]'); g.wait_for_function('()=>LakeMap.lit'); g.click('#tabs [data-t=info]'); g.click('#pre [data-m="0"]'); g.wait_for_function('()=>flatOn&&!LakeMap.lit')
            g.click('#tabs [data-t=catch]'); g.wait_for_selector('#catch [data-jr]'); g.evaluate("()=>document.querySelector('#catch [data-jr]').click()"); g.wait_for_selector('#log[open]'); g.click('#tabs [data-t=lake]'); g.wait_for_function('()=>!flatOn&&!document.querySelector("dialog[open]")')
            g.reload(); g.wait_for_function("()=>{try{return L.s==='clinton'&&!!Lake3D._().cur}catch(e){return false}}"); assert not g.is_visible('#hey') and not bad, bad; b.close()      # back again: straight to their lake
    finally: srv.shutdown()
