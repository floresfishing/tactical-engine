"""Grand Lake, Oklahoma, with the water let out. One page made for one company. READ is his: what he sees in that lake as a biologist. Left empty until he says it. The page shows nothing there while it's empty."""
import sys,html,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import boxes
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B='https://floresfishing.github.io/tactical-engine/';READ=''
T='Grand Lake with the water let out';D='The old Grand River is still down there. Turn it with your finger.'
CSS='''<style>#bx{position:relative}#lk{touch-action:none;cursor:grab}#lk:active{cursor:grabbing}.bar{position:absolute;left:0;right:0;bottom:14px;display:flex;align-items:center;justify-content:center;gap:14px;flex-wrap:wrap;padding:0 16px;pointer-events:none}.bar .btn{pointer-events:auto;margin:0;border:0;font:700 17px/1.2 inherit;font-family:inherit;cursor:pointer}.bar span{color:var(--mid);font-size:15px}
.read{border-left:5px solid var(--sun);padding:4px 0 4px 18px;margin:34px 0 0;max-width:700px}.read p{font:700 clamp(25px,4.4vw,32px)/1.18 BC,sans-serif;margin:0}.blank{border:2px dashed var(--sun);border-radius:12px;padding:16px 20px;margin:34px 0 0;max-width:700px}.blank b{color:var(--sun)}.blank p{margin:4px 0 0}</style>'''
JS='''<script>
const c=document.getElementById("lk"),b=document.getElementById("go");let on=0;
const still=()=>{const i=new Image;i.src="grand-lake.jpg";i.alt="Grand Lake with the water let out";i.id="lk";i.style.objectFit="contain";document.getElementById("lk").replaceWith(i);const r=document.querySelector(".bar");r&&r.remove()};
const flip=()=>{const v=!Lake3D.draining;Lake3D.drain(v);b.textContent=v?"Put the water back":"Let the water out"};
try{if(!Lake3D.init(c))throw 0;Object.assign(Lake3D.free,{top:14,bottom:74});Lake3D.count(0);
Lake3D.show({s:"grand",src:"t-grand.png",q:1.8,bl:1,st:20,vx:.1,ax:41.4},{a:10,z:20,glow:false,L:0,doy:238,wind:200,mph:8,sun:[-.62,.6,-.5]}).then(()=>{Lake3D.count(0);b.hidden=false;b.onclick=()=>{on=1;flip()};setTimeout(()=>on||flip(),1700)}).catch(still)}
catch(e){still()}
</script>'''
def body(preview):
    r=f'<div class="read"><p>{html.escape(READ)}</p></div>' if READ else ('<div class="blank"><b>Your words go here, Ernesto.</b><p>What does this lake tell you that it wouldn\'t tell another guy? One or two lines. Nobody else sees this box.</p></div>' if preview else '')
    return f'''{CSS}<div id="bx"><canvas id="lk" aria-label="Grand Lake in 3D. Drag to turn it."></canvas><div class="bar"><button class="btn" id="go" hidden>Let the water out</button><span>Drag to turn it</span></div></div>
<main><h1 class="t">Grand Lake with the water let out</h1><p class="lead">Follow the groove that winds up it. That's the old Grand River. The dam went in around 1940, and the river's still down there.</p>{r}
<div class="col"><h2>What the bottom says</h2><ul class="k"><li><b>One end is a lot deeper.</b> It's about 130 feet by the dam. Up above the Elk River, half of it is under 8.</li><li><b>Most of it isn't deep.</b> Half the lake is under 26 feet.</li><li><b>It's holding less.</b> By the government's own two tables, it holds about a sixth less water than it did in 1940. Rivers carry mud, and a lake is where the mud settles. Some of the gap may just be a better map than they could make back then.</li></ul>
<h2>What did I get wrong?</h2><p>I'm Ernesto Flores. I studied fish populations for eight years as a fisheries biologist. Now I teach college biology in Emporia, Kansas, and fish tournaments out of a kayak. I've let the water out of <a href="../drain/">58 Kansas lakes</a> too.</p><p>If you've fished Grand, you know it better than I do.</p></div>{boxes.ASK("Tell me what's off",'I read every one, and I fix what I got wrong.','Email or name, only if you want','../')}<div class="col">
<h2>Where it comes from</h2><p class="s">The lakebed is from a <a href="https://doi.org/10.3133/sim3467">U.S. Geological Survey sonar survey</a>, April to July 2019. The land is from their elevation maps. By the bank, where the sonar boat couldn't go, I filled in between. Heights are stretched so you can see the shape. Depths are with the lake near normal. Don't run your boat by it.</p></div></main>'''
def build(out,preview=False,js='../app/lake3d.js'):
    e=lambda s:html.escape(s,True);u='grand/'
    s=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(T)} | Flores Fishing</title><meta name="robots" content="noindex"><meta name="description" content="{e(D)}"><meta name="theme-color" content="#0d1430"><meta property="og:site_name" content="Flores Fishing"><meta property="og:type" content="website"><meta property="og:title" content="{e(T)}"><meta property="og:description" content="{e(D)}"><meta property="og:url" content="{B}{u}"><meta property="og:image" content="{B}{u}grand-lake.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../favicon.png"><link rel="apple-touch-icon" href="../icon-180.png"><link rel="preload" href="../app/bc.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="../site.css"></head><body class="dr">
{body(preview)}
{boxes.FOOT('../')}<script src="{js}"></script>{JS}</body></html>
''';os.makedirs(os.path.dirname(out),exist_ok=True);open(out,'w').write(s)
if __name__=='__main__':build(ROOT+'/docs/grand/index.html');print('ok')
