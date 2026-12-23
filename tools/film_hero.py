"""Films the front page loop: 31 tagged blue catfish at Milford, July to November, from the app's own 3D. Needs docs/ served on 127.0.0.1:8766 and the month labels in /home/claude/film.
   python3 tools/film_hero.py 0,200,440   a few stills to look at (written to /tmp/hero_<n>.jpg)
   python3 tools/film_hero.py             films it and writes docs/hero.mp4 and docs/hero.webp"""
import sys,os,base64,subprocess,time
from playwright.sync_api import sync_playwright
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));F='/home/claude/film/';N=450
only=[int(x) for x in sys.argv[1].split(',')] if len(sys.argv)>1 else None
INIT="""(()=>{let q=[],t=1000,real=performance.now.bind(performance),rr=window.requestAnimationFrame.bind(window);window.__hand=false;performance.now=()=>window.__hand?t:real();
window.requestAnimationFrame=f=>{if(window.__hand){q.push(f);return 1}return rr(x=>window.__hand?q.push(f):f(x))};window.__take=()=>{t=real();window.__hand=true};window.__step=()=>{t+=1000/30;const a=q;q=[];for(const f of a)f(t)}})()"""
STEP="""([n,grab])=>{const E=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x)};
 const M=[[0,7,196],[105,8,227],[180,9,258],[255,10,288],[330,11,319]];for(const[a,m,d]of M)if(n===a){Lake3D.follow(TRACK[m],n===0);Lake3D.set({doy:d})}
 const k=n/690;Lake3D.spin(-.26+.40*k,1.10-.10*E(n/330),.86-.04*E(n/400));__step();
 return grab?document.getElementById('c').toDataURL('image/jpeg',.95).slice(23):0}"""
with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"])
    g=b.new_context(viewport={"width":540,"height":960},device_scale_factor=4/3,service_workers="block").new_page();g.on("pageerror",lambda e:print("ERR",e))
    g.add_init_script(INIT);g.goto("http://127.0.0.1:8766/app/?lake=milford");g.wait_for_function("()=>{try{return L.s==='milford'&&Lake3D._().cur.l.s==='milford'&&Lake3D.skinned()}catch(e){return false}}",timeout=90000)
    g.add_style_tag(content="body>*:not(#c){visibility:hidden!important}")
    g.evaluate("()=>{setF('blu');lay=()=>{};status=()=>{};tell=()=>{};Lake3D.free.top=215;Lake3D.free.bottom=190;Lake3D.refit();Lake3D.count(31);Lake3D.set({mix:false,glow:false,doy:196,mph:6,wind:200,L:0,sun:[.45,.70,.55]});__take()}")
    print(g.evaluate("[document.getElementById('c').width,document.getElementById('c').height]"),flush=True)
    for _ in range(40):g.evaluate("__step()")
    ff=None if only else subprocess.Popen("ffmpeg -y -loglevel error -f image2pipe -framerate 30 -c:v mjpeg -i - -vf scale=720:1280,format=yuv420p -c:v libx264 -crf 14 -preset veryfast /tmp/hero_plate.mp4".split(),stdin=subprocess.PIPE)
    t0=time.time()
    for n in range(N):
        want=only is None or n in only;d=g.evaluate(STEP,[n,want])
        if want:
            j=base64.b64decode(d)
            if ff:ff.stdin.write(j)
            else:open(f"/tmp/hero_{n}.jpg","wb").write(j)
        if n%60==0:print(n,round(time.time()-t0),flush=True)
        if only and n>=max(only):break
    b.close()
    if ff:
        ff.stdin.close();assert ff.wait()==0
if not only:
    T=[('July',-1,3.3),('August',3.6,5.8),('September',6.1,8.3),('October',8.6,10.8),('November',11.1,30)];cmd=['ffmpeg','-y','-loglevel','error','-t','15','-i','/tmp/hero_plate.mp4'];fc=[]
    for i,(m,a,z) in enumerate(T,1):
        cmd+=['-loop','1','-framerate','30','-t','15','-i',f'{F}{m}.png'];fc.append(f"[{i}:v]scale=720:1280,format=rgba{'' if a<0 else f',fade=in:st={a}:d=0.25:alpha=1'},fade=out:st={z}:d=0.25:alpha=1[l{i}]")
    # a soft navy patch behind the words so they read over the land
    import numpy as np
    from PIL import Image
    y,x=np.mgrid[0:1280,0:720].astype('f4');k=np.clip(1-np.maximum(np.maximum((x-200)/210,0),np.abs(y-655)/150-.25),0,1);k=k*k*(3-2*k)*.72;im=np.zeros((1280,720,4),np.uint8);im[...,:3]=(13,20,48);im[...,3]=(k*255).astype(np.uint8);Image.fromarray(im).save('/tmp/hero_shade.png')
    cmd+=['-loop','1','-framerate','30','-t','15','-i','/tmp/hero_shade.png'];fc.append('[0:v][6:v]overlay[z0]')
    fc.append('[z0][l1]overlay[b1]');fc+=[f'[b{i-1}][l{i}]overlay[b{i}]' for i in range(2,6)]
    fc.append("[b5]crop=720:960:0:100,fps=24,fade=in:st=0:d=0.4:color=0x0d1430,fade=out:st=14.6:d=0.4:color=0x0d1430,format=yuv420p[v]")
    subprocess.run(cmd+['-filter_complex',';'.join(fc),'-map','[v]','-an','-t','15','-c:v','libx264','-crf','28','-preset','slow','-movflags','+faststart','/tmp/hero_new.mp4'],check=True);os.replace('/tmp/hero_new.mp4',R+'/docs/hero.mp4')
    subprocess.run(['ffmpeg','-y','-loglevel','error','-ss','13','-i',R+'/docs/hero.mp4','-frames:v','1','/tmp/hero_p.png'],check=True)
    from PIL import Image
    Image.open('/tmp/hero_p.png').convert('RGB').save(R+'/docs/hero.webp',quality=82,method=6);print('hero',os.path.getsize(R+'/docs/hero.mp4')//1000,'KB')
