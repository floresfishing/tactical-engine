"""Every lake with the water let out, north up, nothing on screen but the lake."""
import sys,os
from playwright.sync_api import sync_playwright
OUT=sys.argv[1];os.makedirs(OUT,exist_ok=True);IDS=[x for x in sys.argv[2].split(',') if x];W,H=(int(x) for x in sys.argv[3].split('x'));SUN=eval(sys.argv[4]) if len(sys.argv)>4 else [-.62,.6,-.5];PITCH=float(sys.argv[5]) if len(sys.argv)>5 else 1.08
with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"]);g=b.new_page(viewport={"width":W,"height":H},service_workers="block")
    g.route("**/*",lambda r:r.continue_() if 'localhost' in r.request.url or r.request.url.startswith(('data:','blob:')) else r.abort())
    g.goto(f"http://localhost:8766/app/?lake={IDS[0]}",wait_until='domcontentloaded');g.wait_for_function('typeof L!=="undefined"&&L&&document.querySelector("canvas")',timeout=60000);g.wait_for_timeout(1200)
    g.add_style_tag(content="body::before{display:none!important}body>*:not(canvas){visibility:hidden!important}dialog{display:none!important}")
    FAR=sys.argv[6] if len(sys.argv)>6 else "1.2"
    set_="""([sun,pitch])=>{const _=Lake3D._(),u=_.st;_.cur.l.ax=0;Lake3D.free.top=0;Lake3D.free.bottom=0;Lake3D.count(0);Lake3D.refit();Lake3D.set({glow:false,doy:238,mph:0,wind:200,L:0,sun});Lake3D.drain(true);u.drain=1;u.glow=0;u.L0=0;u.mph=0;u.land=[.185,.21,.075];Lake3D.spin(0,pitch,FAR)}""".replace("FAR",FAR)
    g.evaluate("()=>{const f=Lake3D.set;Lake3D.set=o=>f('doy' in o?{...o,doy:238}:o)}")
    for s in IDS:
        if os.path.exists(f"{OUT}/{s}.png"):continue
        g.evaluate("s=>pick(s)",s);g.wait_for_timeout(250);g.evaluate(set_,[SUN,PITCH]);g.wait_for_timeout(500);g.evaluate(set_,[SUN,PITCH]);g.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(r))))")
        g.screenshot(path=f"{OUT}/{s}.png");print(s,flush=True)
    b.close()
