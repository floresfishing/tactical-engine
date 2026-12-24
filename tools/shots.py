"""Every lake in the app's 3D, full (long way across) and with the water let out (north up). Writes <out>/<slug>-full.png and <slug>-dry.png. Needs docs/ served on 127.0.0.1:8766.
   python3 tools/shots.py <out> <slug> 12  writes <slug>-12.png instead: 12 feet let out, with the gold line around everywhere that deep."""
import sys,os,json
from playwright.sync_api import sync_playwright
OUT=sys.argv[1];os.makedirs(OUT,exist_ok=True);A=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/docs/app/';raw=open(A+'lakes.js').read();ALL=[x['s'] for x in json.JSONDecoder().raw_decode(raw,raw.index('['))[0]];IDS=sys.argv[2].split(',') if len(sys.argv)>2 and sys.argv[2] else ALL
SET="""([dry])=>{const _=Lake3D._(),u=_.st,l=_.cur.l;l.a0??=l.ax;l.ax=dry?(innerWidth>innerHeight*1.1?-90:0):l.a0;Lake3D.free.top=6;Lake3D.free.bottom=6;Lake3D.count(0);Lake3D.refit();Lake3D.set({glow:false,mph:3,wind:200,L:0,mix:false,sun:[-.62,.62,-.48]});Lake3D.drain(!!dry);u.drain=dry;u.glow=0;u.L0=0;u.mph=3;const c=_.cam;c.pitch=1.12;c.dist*=1.07}"""
with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"]);g=b.new_context(viewport={"width":1500,"height":1000},reduced_motion="reduce",service_workers="block").new_page()
    g.route("**/*",lambda r:r.continue_() if '127.0.0.1' in r.request.url or r.request.url.startswith(('data:','blob:')) else r.abort())
    g.goto(f"http://127.0.0.1:8766/app/?lake={IDS[0]}",wait_until='domcontentloaded');g.wait_for_function('typeof L!=="undefined"&&L&&Lake3D._().cur',timeout=60000)
    g.add_style_tag(content="body::before{display:none!important}body>*:not(#c){visibility:hidden!important}dialog,#tabs{display:none!important}")
    if len(sys.argv)>3:
        n=int(sys.argv[3]);g.set_viewport_size({'width':1500,'height':900})
        for s in IDS:
            g.evaluate("s=>{pick(s)}",s);g.wait_for_function("s=>Lake3D._().cur.l.s===s&&Lake3D.skinned()",arg=s,timeout=60000)
            g.evaluate(SET,[0]);g.evaluate("n=>{Lake3D.set({gold:true});Lake3D.level(Lake3D.share(n));Lake3D._().cam.pitch=1.0}",n);g.wait_for_function("n=>Math.abs(Lake3D._().st.L+n)<.03",arg=n,timeout=60000);g.wait_for_timeout(400)
            print(s,g.evaluate("Lake3D._().st.L"));g.screenshot(path=f"{OUT}/{s}-{n}.png")
        b.close();sys.exit()
    for s in IDS:
        if os.path.exists(f"{OUT}/{s}-dry.png"):continue
        g.evaluate("s=>{pick(s)}",s);g.wait_for_function("s=>Lake3D._().cur.l.s===s&&Lake3D.skinned()",arg=s,timeout=60000)
        for n,d in(('full',0),('dry',1)):
            g.set_viewport_size({'width':1500 if n=='full' else 1200,'height':1000 if n=='full' else 1200});g.wait_for_timeout(120);g.evaluate(SET,[d]);g.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(r))))");g.evaluate(SET,[d]);g.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))");g.screenshot(path=f"{OUT}/{s}-{n}.png")
        print(s,flush=True)
    b.close()
