"""Elk City Lake, the one people asked for. One page: the lake empty, on a normal day and in the summer 2007 flood, and what that does to the fish.
READ is Ernesto's. It stays empty until he says it, and the page shows nothing there while it's empty.
LIVE stays False (search engines told to skip it, nothing links to it) until he says post it."""
import html,json,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import boxes
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B='https://floresfishing.github.io/tactical-engine/';READ='';LIVE=False
# Every spring on the Corps gauge. Words are only what the gauge shows, plus what the crappie study found for the two hatches it checked.
SPR={2015:('Up 25 feet. Stayed up from May 11 into July.',''),2016:('Close to normal, with one 7 foot bump in May.',''),2017:('Up 22 feet. Stayed up from April 30 to June 12.',''),
2018:('Close to normal, with one bump in May. The study found hardly any crappie from this hatch.','hardly any'),2019:('Up 33 feet. Stayed up from May 1 through July. The study found a strong hatch.','strong hatch'),2020:('Up 21 feet in May, and back down in about three weeks.',''),
2021:('A flood in March. Close to normal by the second week of April.',''),2022:('Up 17 feet in early May, back down, then up 18 in June.',''),2023:('Three feet low all spring, and still dropping.',''),
2024:('Up 19 feet in May, after a year and a half of low water.',''),2025:('Up and down a few feet all spring. Never more than 6 or 7.',''),2026:('A couple of 5 foot bumps in April, then up 14 at the end of June.','')}
def springs():
    o={}
    for ln in open(ROOT+'/data/elk_springs.txt'):
        if ':' not in ln:continue
        y,r=ln.split(':');r,c=r.split('#');a=[]
        for t in r.split():v,_,n=t.partition('x');a+=[int(v)]*int(n or 1)
        k=7
        for i,v in enumerate(a):k=(k*31+v+100+i)%1000003
        assert len(a)==184 and k==int(c),y
        o[int(y)]=a[:153]
    return o
def GRID():
    '''One small picture per spring, March through July. Blue is over normal, brown is under. All on the same scale.'''
    W,H,Z=153,60,51.;k=Z/34;out=[]
    for y,a in springs().items():
        f=[v/2 for v in a];pt=lambda q:' '.join(f'{i},{Z-x*k:.1f}' for i,x in enumerate(q))
        up=[max(0,x) for x in f];dn=[min(0,x) for x in f];w,t=SPR[y];lab=f'up {round(max(f)+.01)} ft' if max(f)>1 else '3 ft low'
        out.append(f'<button data-y="{y}" aria-label="Play spring {y}. {html.escape(w)}"{" class=k"+("1" if "strong" in t else "0") if t else ""}><b>{y}</b><svg viewBox="0 0 {W} {H}" preserveAspectRatio="none" aria-hidden="true"><path class="u" d="M0,{Z} L{pt(up)} L{W-1},{Z}Z"/><path class="d" d="M0,{Z} L{pt(dn)} L{W-1},{Z}Z"/><path class="n" d="M0,{Z}H{W}"/></svg><i>{lab}</i>{f"<em>{t}</em>" if t else ""}</button>')
    return '<div class="gr">'+''.join(out)+'</div>'
def RLE():
    d={}
    for y,a in springs().items():
        o=[]
        for v in a:
            if o and o[-1][0]==v:o[-1][1]+=1
            else:o.append([v,1])
        d[y]=[' '.join(f'{v}x{n}' if n>1 else str(v) for v,n in o),SPR[y][0]]
    return json.dumps(d,separators=(',',':'))
T='You said Elk City';D='Elk City Lake, Kansas, with no water, on a normal day and in the 2007 flood. Why the crappie get big there, and the record flathead too.'
CSS='''<style>#bx{position:relative}#lk{touch-action:none;cursor:grab;height:calc(100svh - 250px);min-height:330px;max-height:720px}#lk:active{cursor:grabbing}
.lv{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:12px 0 0;max-width:700px}.lv button{font:700 clamp(18px,4.8vw,22px)/1.05 BC,sans-serif;min-height:56px;padding:8px 6px;border-radius:12px;border:2px solid #41546d;background:transparent;color:inherit;cursor:pointer}.lv button[aria-pressed=true]{background:var(--sun);border-color:var(--sun);color:#0e1826}.lv button:focus-visible{outline:3px solid #fff;outline-offset:2px}
#cap{font-size:clamp(18px,4.6vw,21px);line-height:1.4;min-height:5.2em;margin:14px 0 0;max-width:700px}#cap b{font:700 clamp(26px,6.8vw,34px)/1.1 BC,sans-serif;display:block;margin:0 0 4px}
.read{border-left:5px solid var(--sun);padding:4px 0 4px 18px;margin:30px 0 0;max-width:700px}.read p{font:700 clamp(25px,4.4vw,32px)/1.18 BC,sans-serif;margin:0}
figure.pic{margin:22px 0 0;max-width:700px}figure.pic img{width:100%;height:auto;display:block;border-radius:12px}figure.pic figcaption{font-size:16px;line-height:1.45;margin:8px 0 0;color:var(--mid)}
.gr{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:18px 0 10px}.gr button{display:flex;flex-direction:column;justify-content:flex-start;background:#131d38;border:2px solid transparent;border-radius:12px;padding:8px 8px 6px;color:inherit;cursor:pointer;text-align:left;font:inherit;min-width:0}.gr b{font:700 21px/1 BC,sans-serif;display:flex;justify-content:space-between;align-items:center}.gr b::after{content:"";border:6px solid transparent;border-left:10px solid var(--mid);margin-right:-5px}.gr svg{display:block;width:100%;height:58px;margin:5px 0 4px}.gr .u{fill:#4aa3df}.gr .d{fill:#b98a5a}.gr .n{stroke:#8fa0bb;stroke-width:1;vector-effect:non-scaling-stroke;fill:none}.gr i,.gr em{font:500 14.5px/1.2 Inter,sans-serif;display:block;color:var(--mid)}.gr em{font-weight:700;color:inherit}.gr .k1{border-color:var(--sun)}.gr .k1 em{color:var(--sun)}.gr .k0{border-color:#5a6a86}.gr button:focus-visible,#bk:focus-visible{outline:3px solid #fff;outline-offset:2px}.gn{color:var(--mid);font-size:16px}#bk{background:none;border:0;padding:8px 0;margin:4px 0 0;color:#9cc8ff;font:inherit;text-decoration:underline;text-underline-offset:3px;cursor:pointer;display:block}
@media(min-width:760px){.gr{grid-template-columns:repeat(4,1fr)}}
.big{font:700 clamp(24px,5.8vw,30px)/1.2 BC,sans-serif;margin:20px 0}</style>'''
JS='''<script>const SP=__SP__;
(()=>{const $=i=>document.getElementById(i),C={dry:["No water","This is the valley the dam closed off in the 1960s. The Elk River ran through it."],day:["A normal day","35 feet at the deepest, 11 on average. About 3,500 acres."],up:["Summer 2007","It came up 34 feet. About 90 percent of the state park was under water."]};
let id=0,at="";const MO=["March","April","May","June","July"],ML=[31,30,31,30,31],B=[...document.querySelectorAll(".lv button")],still=()=>{const i=new Image;i.src="elk-city-lake.jpg";i.alt="Elk City Lake with no water, on a normal day, and in the 2007 flood";i.style.cssText="width:100%;height:auto;display:block";$("lk").replaceWith(i);document.querySelector(".lv").hidden=true;$("cap").hidden=true};
const go=k=>{if(k===at)return;at=k;for(const b of B)b.setAttribute("aria-pressed",b.dataset.k===k);$("cap").innerHTML="<b>"+C[k][0]+"</b>"+C[k][1];cancelAnimationFrame(id);clearTimeout(id);
 Lake3D.drain(k==="dry");if(k==="dry")return;const s=Lake3D._().st.L0,e=k==="up"?0:-34,t0=performance.now(),d=matchMedia("(prefers-reduced-motion:reduce)").matches?1:Math.max(400,Math.abs(e-s)*95);const f=n=>{const u=Math.max(0,Math.min(1,(n-t0)/d));Lake3D.set({L:s+(e-s)*(u*u*(3-2*u))});if(u<1)id=requestAnimationFrame(f)};id=requestAnimationFrame(f)};
/* play one spring, March 1 to July 31, off the Corps gauge */
const day=i=>{let m=0;while(i>=ML[m]){i-=ML[m];m++}return MO[m]+" "+(i+1)},ft=v=>{const f=Math.round(Math.abs(v)),w=f===1?" foot":" feet";return f?(v>0?"Up ":"Down ")+f+w:"About normal"};
const play=y=>{const a=[];for(const t of SP[y][0].split(" ")){const[v,n]=t.split("x");for(let i=0;i<(+n||1);i++)a.push(v/2)}cancelAnimationFrame(id);clearTimeout(id);at="y"+y;for(const b of B)b.setAttribute("aria-pressed",false);Lake3D.drain(false);Lake3D.set({L:a[0]-34});const c=$("cap");c.setAttribute("aria-live","off");c.innerHTML="<b>"+y+'</b><span id="pd"></span>';$("bx").scrollIntoView({behavior:matchMedia("(prefers-reduced-motion:reduce)").matches?"auto":"smooth"});
 const t0=performance.now()+1300,end=()=>{c.setAttribute("aria-live","polite");c.innerHTML="<b>Spring "+y+"</b>"+SP[y][1]+'<button id="bk">Pick another spring</button>';$("bk").onclick=()=>$("spr").scrollIntoView({behavior:"smooth"})};
 const f=n=>{const u=Math.max(0,Math.min(1,(n-t0)/9000)),x=u*(a.length-1),i=Math.floor(x),v=a[i]+((a[i+1]??a[i])-a[i])*(x-i);Lake3D.set({L:v-34});$("pd").textContent=day(i)+". "+ft(v)+".";if(u<1)id=requestAnimationFrame(f);else id=setTimeout(end,500)};id=requestAnimationFrame(f)};
try{if(!Lake3D.init($("lk")))throw 0;Object.assign(Lake3D.free,{top:10,bottom:10});Lake3D.count(0);
Lake3D.show({s:"elk-flood",src:"t-elk-flood.png",q:3,bl:1,st:10,vx:.2,ax:105.1,nrm:-34},{a:10,z:20,glow:false,L:-34,doy:140,wind:180,mph:9,sun:[-.62,.6,-.5]}).then(()=>{Lake3D.count(0);go("day");let tk=0;for(const b of B)b.onclick=()=>{tk=1;go(b.dataset.k)};for(const b of document.querySelectorAll(".gr button"))b.onclick=()=>{tk=1;play(b.dataset.y)};setTimeout(()=>tk||go("up"),2600)}).catch(still)}catch(e){still()}})();
</script>'''
def body():
    r=f'<div class="read"><p>{html.escape(READ)}</p></div>' if READ else ''
    return f'''{CSS}<div id="bx"><canvas id="lk" aria-label="Elk City Lake in 3D. Drag to turn it."></canvas></div>
<main><div class="lv" role="group" aria-label="How much water"><button data-k="dry" aria-pressed="false">No water</button><button data-k="day" aria-pressed="true">Normal day</button><button data-k="up" aria-pressed="false">Summer 2007</button></div><p id="cap" aria-live="polite"></p>
<h1 class="t">You said Elk City</h1><p class="lead">In October I ranked the Kansas lakes off the state's count. Five of you told me I was missing something at Elk City. I went back and looked. You were right, and the picture up there is why.</p>{r}
<div class="col"><h2>You were right about the crappie</h2><p>The state's count has Elk City 11th out of 27 lakes for crappie. But a count only tells you how many they found that week.</p><p>From October 2020 to May 2021, 1,000 crappie got tagged at each of three lakes down there. At Elk City, half of them were about a foot long or better. At Big Hill it was 6 out of 100. At Parsons City Lake, 14. Elk City was the only one with any over 15 inches.</p>
<h2>It goes up as far as it goes down</h2><p>On a normal day the deepest water in Elk City is 35 feet. In the summer of 2007 it came up 34 feet on top of that. In May 2019 it came up 33.</p><p>That's its job. The dam is there to catch floods on the Elk River. Full to the spillway it covers about 13,200 acres, close to four times its normal size.</p><p class="big">So the fish here don't live in one lake. They live in a small one that turns into a big one when it rains.</p>
<h2 id="spr">High water makes crappie</h2><p>When they tagged those fish, there was hardly anything from the 2018 hatch. They blame the weather that spring. The 2019 hatch was strong, and they think it's because the water came up and stayed up.</p><p>So here's every spring since 2015, off the Army Corps gauge. Blue is how far it came up. Tap one and watch the lake do it.</p>{GRID()}<p class="gn">Each box runs March through July. The line is normal. The study only checked 2018 and 2019. The rest you can read yourself.</p>
<p>The state says Elk City gets a good hatch about one year in three. They grow quick: a little over 8 inches by the end of their second year, and almost 12 by the end of their third. They go quick, too. About 9 out of 10 are gone a year later.</p><p class="big">So when it comes up in the spring and stays up, write the year down. Come back in two or three.</p>
<h2>Now look at 2024</h2><p>The lake had been low for a year and a half. By December 2023 it was 6 feet under, with a lot of dry bank for weeds to grow on. It filled back up in February, then came up 19 more feet by May 9, right when crappie spawn.</p><p>The state used to do something like that on purpose. They lowered and raised the lake to flood the weeds for crappie, and a state biologist named James Beam wrote up how it went in 1983. The hatches beat the five years before it. But he also found that turning floodwater loose hurts a hatch, and by the end of May all that water was gone.</p><p class="big">So I don't know. If that hatch took, those fish are about a foot long right now. You'd know before I would. Are you catching them?</p>
<h2>You were right about the flathead</h2><p>In May 1998 Ken Paulie was fishing for crappie and caught a flathead that weighed 123 pounds. It's still the world record.</p><p>Years later two biologists went back and studied that fish. It was at least 22 years old, it grew fast, and it was most likely a male. It had just eaten a bigmouth buffalo. That means it hatched by 1976, when the lake was only ten years old.</p>
<figure class="pic"><img src="catfish.jpg" width="1400" height="788" alt="A catfish held up to the camera with its mouth wide open" loading="lazy"><figcaption>One of mine, August 2026. It isn't a flathead. See how the top lip hangs out past the bottom one? On a flathead it's the bottom jaw that sticks out. <a href="../fish/">Tell the rest apart</a>.</figcaption></figure>
<h2>A third of it is mud now</h2><p>By the state's numbers Elk City had room for 52,261 acre-feet of water in 1966. In 2024 it had room for 34,399. About 307 acre-feet of mud comes in every year. Pile that on a football field and it'd stand 230 feet tall.</p><p><a href="../water/mud.html">What mud does to the fish</a>. &nbsp;<a href="../lakes/elk-city.html">Limits, today's level and the depth map</a>.</p></div>
{boxes.ASK('What did I get wrong this time?',"You fish it more than I do. If something here looks off to you, tell me and I'll fix it.",'Email or name, only if you want','../')}
<div class="col"><h2>Where it comes from</h2><ul class="k s"><li>Lakebed: Kansas Biological Survey, 2010. Land: U.S. Geological Survey elevation maps. Heights are stretched so you can see the shape. The mud has moved since 2010, so don't steer by it.</li><li>Tagged crappie: <a href="https://doi.org/10.1155/2024/7632622">Guiot and others, 2024</a>, paid for by the state. People caught and kept about 28 of every 100 in a year, and the study says the 50 a day limit is fine.</li><li>When crappie spawn: the state says late April through May, most years (KDWP news, May 2011).</li><li>Every spring since 2015: <a href="https://water.usace.army.mil/">the Army Corps gauge</a> at the dam, hour by hour. I took the middle reading for each day.</li><li>Good hatch one year in three, how fast they grow and how many are gone in a year: the state's Independence district fisheries newsletter, fall 2021, from Emporia State work.</li><li>Raising the lake for crappie: <a href="https://doi.org/10.1577/1548-8659(1983)3%3C34:TEOAWL%3E2.0.CO;2">Beam, 1983</a>. I read the summary, not the whole paper. The Corps says it still uses a seasonal plan here when the state asks for one: <a href="https://www.swt.usace.army.mil/Locations/Tulsa-District-Lakes/Kansas/Elk-City-Lake/Pertinent-Data/">Army Corps, Tulsa District</a>.</li><li>2007 flood: state parks news, August 2007. Their October story said 32 feet, not 34. May 2019: the Army Corps gauge, 829.19 feet. Normal is 796.</li><li>13,200 acres at the spillway: <a href="https://apps.dtic.mil/sti/tr/pdf/ADA103442.pdf">a 1978 report done at the lake</a>.</li><li>The flathead: <a href="https://doi.org/10.1660/062.119.0419">Neely and Lynott, 2016</a> (I read the summary) and the state record list.</li><li>Mud: <a href="https://www.kwo.ks.gov/home/showpublisheddocument/4144/639064212899430000">Kansas Water Office</a>. The state's count: KDWP's 2026 forecast.</li></ul></div></main>'''
def build(out=ROOT+'/docs/elk-city/index.html'):
    e=lambda s:html.escape(s,True);u=B+'elk-city/'
    s=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(T)} | Flores Fishing</title>{'' if LIVE else '<meta name="robots" content="noindex">'}<meta name="description" content="{e(D)}"><link rel="canonical" href="{u}"><meta property="og:type" content="article"><meta property="og:site_name" content="Flores Fishing"><meta property="og:title" content="{e(T)}"><meta property="og:description" content="{e(D)}"><meta property="og:url" content="{u}"><meta property="og:image" content="{u}elk-city-lake.jpg"><meta name="twitter:card" content="summary_large_image"><meta name="theme-color" content="#0d1430">
<link rel="icon" href="../favicon.png"><link rel="apple-touch-icon" href="../icon-180.png"><link rel="preload" href="../app/bc.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="../site.css"></head><body class="dr">
{body()}
{boxes.FOOT('../')}<script src="../app/lake3d.js"></script>{JS.replace('__SP__',RLE())}</body></html>
''';os.makedirs(os.path.dirname(out),exist_ok=True);open(out,'w').write(s)
if __name__=='__main__':build();print('ok')
