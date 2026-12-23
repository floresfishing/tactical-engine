"""One lake, one true line, and the water going out. A 10 second upright clip with no sound, filmed from the app's own 3D.
   The water stops where about half the lake is dry, then goes all the way. Needs docs/ served on 127.0.0.1:8766.
   python3 tools/film_drop.py <out folder> clinton,perry          films them (out/<slug>.mp4)
   python3 tools/film_drop.py <out folder> clinton 0,110,290       only those frames, to look at (out/<slug>-<n>.jpg)"""
import sys,os,json,base64,subprocess,time,math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from mapcards import *
from playwright.sync_api import sync_playwright
OUT=os.path.abspath(sys.argv[1]);IDS=sys.argv[2].split(',');ONLY=[int(x) for x in sys.argv[3].split(',')] if len(sys.argv)>3 else None;os.makedirs(OUT,exist_ok=True)
HALF=json.load(open(D+'app/half.json'));W,H=1080,1920;FPS=30;T0,T1,T2,T3,T4=.9,3.4,5.0,7.3,9.4;N=round(T4*FPS)
INIT="""(()=>{let q=[],t=1000,real=performance.now.bind(performance),rr=window.requestAnimationFrame.bind(window);window.__hand=false;performance.now=()=>window.__hand?t:real();
window.requestAnimationFrame=f=>{if(window.__hand){q.push(f);return 1}return rr(x=>window.__hand?q.push(f):f(x))};window.__take=()=>{t=real();window.__hand=true};window.__step=()=>{t+=1000/30;const a=q;q=[];for(const f of a)f(t)}})()"""
STEP="""([k,yaw,pitch,dist,grab])=>{const u=Lake3D._().st,d=.5-Math.sin(Math.asin(Math.max(-1,Math.min(1,1-2*k)))/3);u.drain=Math.max(0,d-(1/30)/3.6);u.L0=0;Lake3D.drain(k>0);if(k<=0)u.drain=0;Lake3D.spin(yaw,pitch,dist);__step();return grab?document.getElementById('c').toDataURL('image/jpeg',.96).slice(23):0}"""
ez=lambda x:(lambda x:x*x*(3-2*x))(max(0,min(1,x)))
def drop(t,h,mx):return 0 if t<T0 else h*ez((t-T0)/(T1-T0)) if t<T1 else h if t<T2 else h+(mx+2-h)*ez((t-T2)/(T3-T2)) if t<T3 else mx+2

# ---------- the words ----------
def layer():return Image.new('RGBA',(W,H),(0,0,0,0))
def txt(d,xy,t,f,c,sw=5):d.text(xy,t,font=f,fill=c+(255,),anchor='ls',stroke_width=sw,stroke_fill=NAVY+(255,))
def base(s,h):
    y=np.arange(H,dtype='f4');a=np.clip(1-(y-300)/330,0,1);b=np.clip((y-1205)/260,0,1);a=np.maximum(a*a*(3-2*a)*.80,b*b*(3-2*b)*.80);im=np.zeros((H,W,4),np.uint8);im[...,:3]=NAVY;im[...,3]=(a*255).astype(np.uint8)[:,None];im=Image.fromarray(im);d=ImageDraw.Draw(im)
    n=name(s);z=150
    while BC(z).getlength(n)>920:z-=3
    txt(d,(60,292),n,BC(z),CREAM,6);txt(d,(62,386),f'Drop it {h} feet and about',BC(76),SUN);txt(d,(62,464),'half the lake is dry ground.',BC(76),SUN);return im
def count(n,hit):
    im=layer();d=ImageDraw.Draw(im);c=SUN if hit else CREAM;txt(d,(60,1494),str(n),BC(210),c,6);txt(d,(60+BC(210).getlength(str(n))+24,1494),'foot down' if n==1 else 'feet down',BC(70),c);return im
def end(s):
    im=layer();d=ImageDraw.Draw(im);lg=Image.open(D+'logo.png').convert('RGBA');lg=lg.resize((168,round(168*lg.height/lg.width)),Image.LANCZOS);im.alpha_composite(lg,(58,1336));txt(d,(250,1414),'Now drain yours.',BC(92),CREAM,6);txt(d,(252,1486),'58 Kansas lakes in 3D. Free.',BC(58),SUN);return im
def src(s):
    im=layer();ImageDraw.Draw(im).text((62,1541),f'University of Kansas sonar, {LK[s]["d"][3]}. Heights are stretched.',font=IN(25),fill=SOFT+(255,),anchor='ls',stroke_width=3,stroke_fill=NAVY+(255,));return im
def ready(im):
    a=np.asarray(im).astype('f4');ys,xs=np.where(a[...,3]>0);y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1;a=a[y0:y1,x0:x1];al=a[...,3:]/255;return y0,y1,x0,x1,(a[...,2::-1]*al),(1-al)
def lay(f,L,op=1.):
    y0,y1,x0,x1,p,q=L;r=f[y0:y1,x0:x1].astype('f4');f[y0:y1,x0:x1]=(r*q+p if op>=1 else r*(1-op)+(r*q+p)*op).clip(0,255).astype(np.uint8)

with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"])
    for s in IDS:
        h=HALF[s];mx=LK[s]['d'][0];g=b.new_context(viewport={"width":540,"height":960},device_scale_factor=2,service_workers="block").new_page();g.on("pageerror",lambda e:print("ERR",e));g.add_init_script(INIT)
        g.route("**/*",lambda r:r.continue_() if '127.0.0.1' in r.request.url or r.request.url.startswith(('data:','blob:')) else r.abort())
        g.goto(f"http://127.0.0.1:8766/app/?lake={s}");g.wait_for_function("s=>{try{return L.s===s&&Lake3D._().cur.l.s===s&&Lake3D.skinned()}catch(e){return false}}",arg=s,timeout=90000);g.add_style_tag(content="body>*:not(#c){visibility:hidden!important}")
        mx=g.evaluate("()=>{lay=()=>{};status=()=>{};tell=()=>{};Lake3D.free.top=236;Lake3D.free.bottom=300;Lake3D.refit();Lake3D.count(0);Lake3D.set({mix:false,glow:false,L:0,mph:4,wind:200,sun:[-.62,.62,-.48]});__take();return Lake3D._().cur.mx}")
        for _ in range(12):g.evaluate(STEP,[0,0,1,1,False])
        BASE,END,SRC=ready(base(s,h)),ready(end(s)),ready(src(s));CN={}
        ff=None if ONLY else subprocess.Popen(f"ffmpeg -y -loglevel error -f rawvideo -pix_fmt bgr24 -s {W}x{H} -r {FPS} -i - -f lavfi -i anullsrc=r=44100:cl=stereo -shortest -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p -c:a aac -b:a 96k -movflags +faststart {OUT}/{s}.part.mp4".split(),stdin=subprocess.PIPE)
        t0=time.time()
        for n in range(N):
            if ONLY and n not in ONLY:continue
            t=n/FPS;x=drop(t,h,mx);q=t/T4
            f=g.evaluate(STEP,[x/(mx+2),-.20+.40*q,.98-.10*ez(q),.90,True]);f=cv2.imdecode(np.frombuffer(base64.b64decode(f),np.uint8),1);lay(f,BASE);lay(f,SRC)
            c=max(0,min(1,(t-T2)/.3));k=min(h,math.floor(x+.5));hit=T1-.05<=t
            if c<1:
                if (k,hit) not in CN:CN[(k,hit)]=ready(count(k,hit))
                lay(f,CN[(k,hit)],1-c)
            if c>0:lay(f,END,c)
            if ONLY:cv2.imwrite(f'{OUT}/{s}-{n}.jpg',f,[1,92])
            else:ff.stdin.write(f.tobytes())
        if ff:ff.stdin.close();assert ff.wait()==0;os.replace(f'{OUT}/{s}.part.mp4',f'{OUT}/{s}.mp4')
        print(s,h,round(mx,1),round(time.time()-t0),'s',flush=True);g.context.close()
    b.close()
