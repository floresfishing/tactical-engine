"""The app itself, doing the one thing it's for: slide it to 12 feet, the gold line is everywhere that deep.  python3 why_shoot.py test | A-B"""
import sys,re,time
from playwright.sync_api import sync_playwright
O='/home/claude/three/why/';INIT=re.search(r'INIT="""(.*?)"""',open('/home/claude/three/bang_shoot.py').read(),re.S).group(1)
SEED="(()=>{let s=20261223;Math.random=()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}})();"
FPS=30;LEV={'clinton':2.06,'perry':2.11,'melvern':1.82,'tuttle-creek':1.59,'hillsdale':1.22,'milford':.05,'pomona':3.41}   # the gauges this evening, feet above normal
ez=lambda x:(lambda q:q*q*(3-2*q))(max(0,min(1,x)))
def ft(t):return 12*ez((t-2.1)/1.8) if N==186 else 12
def cam(t):q=t/6.2;return (-.36+.42*q,.86-.08*q,.90) if N==186 else (-.16+.42*q,.80,.92)
mode=sys.argv[1];lake=sys.argv[2] if len(sys.argv)>2 else 'clinton';N=186 if lake=='clinton' else 40;OFF=LEV[lake]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"])
    g=b.new_context(viewport={"width":360,"height":640},device_scale_factor=3,has_touch=True,is_mobile=True,service_workers="block").new_page();g.add_init_script(SEED+INIT);g.on("pageerror",lambda e:print("ERR",e))
    g.route("**/*",lambda r:r.continue_() if '127.0.0.1' in r.request.url or r.request.url.startswith(('data:','blob:')) else r.abort())
    g.goto(f"http://127.0.0.1:8766/app/?lake={lake}");g.wait_for_function("s=>{try{return L.s===s&&Lake3D._().cur.l.s===s&&Lake3D.skinned()}catch(e){return false}}",arg=lake,timeout=90000)
    g.add_style_tag(content="#c~*{}body.quiet #panel>.bar,body #tabs,#lv,#hint,#derby{display:none!important}body::before{display:none!important}body #panel{bottom:98px!important;padding-bottom:0!important;background:none!important}")
    g.evaluate("""o=>{LV={off:o,week:0,t:Date.now()};status();Lake3D.set({L:o,mph:4});lay();Lake3D.refit();const c=document.getElementById('c'),x=c.getContext('webgl2');window.__ff=false;for(const k of['drawElements','drawElementsInstanced','drawArraysInstanced']){const f=x[k].bind(x);x[k]=(...a)=>{if(!window.__ff)f(...a)}}
      lay=()=>{};status=()=>{};if(typeof tell!=='undefined')tell=()=>{};const hd=document.getElementById('nm').closest('header')||document.getElementById('nm').parentElement;hd.style.transform='translateY(34px)';Lake3D.free.top=105;Lake3D.free.bottom=236;Lake3D.refit();Lake3D._().st.L0=o;Lake3D._().st.L=o;__take()}""",OFF)
    STEP="([a,y,p,d,ff])=>{window.__ff=ff;if(a>0.01)slide(a/(Lake3D._().cur.mx+Lake3D._().st.L0+2));Lake3D.spin(y,p,d);const w=Lake3D._().cam.yaw,S=Math.sin(w),C=Math.cos(w);Lake3D.set({sun:[-.45*S-.80*C,.34,.45*C-.80*S]});__step()}"
    want=set([20,95,170] if N==186 else [34]) if mode=='test' else set(range(*map(int,mode.split('-'))));t0=time.time();k=0
    if N!=186:
        for _ in range(45):g.evaluate(STEP,[12,*cam(0),True])
    for i in range(N):
        if i>max(want):break
        g.evaluate(STEP,[ft(i/FPS),*cam(i/FPS),i not in want])
        if i in want:g.screenshot(path=f'{O}{lake}-{i:03d}.jpg',type='jpeg',quality=95);k+=1
    print(k,'frames',round(time.time()-t0,1),'s',flush=True);b.close()
