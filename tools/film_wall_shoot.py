"""Shoots the app's own 3D for the hard-cut clip. One page, one lake after another.  python3 bang_shoot.py test|hero|four|tile"""
import sys,os,time,base64,math,numpy as np,cv2
from playwright.sync_api import sync_playwright
O='/home/claude/three/bang/';MODE=sys.argv[1]
INIT="""(()=>{let q=[],t=1000,real=performance.now.bind(performance),rr=window.requestAnimationFrame.bind(window);window.__hand=false;performance.now=()=>window.__hand?t:real();
window.requestAnimationFrame=f=>{if(window.__hand){q.push(f);return 1}return rr(x=>window.__hand?q.push(f):f(x))};window.__take=()=>{t=real();window.__hand=true};window.__free=()=>{window.__hand=false;const a=q;q=[];for(const f of a)rr(f)};window.__step=()=>{t+=1000/30;const a=q;q=[];for(const f of a)f(t)}})()"""
STEP="""([k,yaw,pitch,dist,grab])=>{const u=Lake3D._().st,d=.5-Math.sin(Math.asin(Math.max(-1,Math.min(1,1-2*k)))/3);u.drain=Math.max(0,d-(1/30)/3.6);u.L0=0;Lake3D.drain(k>0);if(k<=0)u.drain=0;Lake3D.spin(yaw,pitch,dist);__step();return grab?document.getElementById('c').toDataURL('image/jpeg',.95).slice(23):0}"""
HERO=['clinton','el-dorado','perry','milford'];FOUR=['tuttle-creek','hillsdale','melvern','lake-shawnee']
SKIP=['bone-creek','cedar-creek','lake-fort-scott','wilson','cheney','atchison-county-park','severy-city','herington-city','augusta-santa-fe','rock-creek']   # March lakes, the two he doubts, and five little ones
import json;LK=[l['s'] for l in json.load(open('/home/claude/three/bang/lakes.json'))]
TILE=[s for s in LK if s not in SKIP]
JOB={'test':(HERO,540,960,.6,(150,250)),'hero':(HERO,540,960,2,(150,250)),'four':(FOUR,540,960,1,(60,60)),'tile':(TILE,240,320,1.5,(14,14))}[MODE]
ids,vw,vh,dpr,free=JOB
if len(sys.argv)>2 and '/' not in sys.argv[2]:ids=sys.argv[2].split(',')
elif len(sys.argv)>2:n,k=map(int,sys.argv[2].split('/'));ids=ids[n::k]
DIST=.93 if MODE=='four' else .72
eo=lambda x:1-(1-max(0,min(1,x)))**3
def cam(i,N):q=i/(N-1);return -.42+.62*eo(q),.84-.10*q,DIST
with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"])
    g=b.new_context(viewport={"width":vw,"height":vh},device_scale_factor=dpr,service_workers="block").new_page();g.add_init_script(INIT);g.on("pageerror",lambda e:print("ERR",e))
    g.route("**/*",lambda r:r.continue_() if '127.0.0.1' in r.request.url or r.request.url.startswith(('data:','blob:')) else r.abort())
    first=True
    for s in ids:
        t=time.time()
        if first:g.goto(f"http://127.0.0.1:8766/app/?lake={s}")
        else:g.evaluate("s=>{lay=__o.lay;status=__o.status;tell=__o.tell;__free();pick(s)}",s)
        g.wait_for_function("s=>{try{return L.s===s&&Lake3D._().cur.l.s===s&&Lake3D.skinned()}catch(e){return false}}",arg=s,timeout=90000)
        if first:g.add_style_tag(content="body>*:not(#c){visibility:hidden!important}");first=False
        g.evaluate("([a,b])=>{window.__o=window.__o||{lay,status,tell};lay=()=>{};status=()=>{};tell=()=>{};Lake3D.free.top=a;Lake3D.free.bottom=b;Lake3D.refit();Lake3D.count(0);Lake3D.set({mix:false,glow:false,L:0,mph:4,wind:200,sun:[-.62,.62,-.48]});__take()}",list(free))
        for _ in range(4):g.evaluate(STEP,[0,-.42 if MODE!='tile' else 0,.86,.93,False])
        t1=time.time()
        if MODE=='test':L=[(0,)+cam(0,24),(.45,)+cam(8,24),(1,)+cam(20,24)]
        elif MODE=='tile':L=[(k/8,0,.92,.88) for k in range(9)]
        else:
            N,a0,a1=(48,4,36) if s=='clinton' else (24,1,17)      # the first lake gets two beats, the rest get one
            L=[(min(1,max(0,(i-a0)/(a1-a0)))**1.15,)+cam(i,N) for i in range(N)]
        for i,a in enumerate(L):
            x=g.evaluate(STEP,[*a,True]);open(f'{O}{MODE}-{s}-{i:02d}.jpg','wb').write(base64.b64decode(x))
        print(s,'ready',round(t1-t,1),'shot',round(time.time()-t1,1),flush=True)
    b.close()
