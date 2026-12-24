"""The links that go under a post.
/drain/ is the 58 lakes with the water let out, A to Z. Tap yours.
/drain/<lake>.html drains that lake right there on the page, with the newsletter signup and the note box under it.
Each link carries its own picture, so a pasted link shows the lake."""
import json,sys,html,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import boxes
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));B='https://floresfishing.github.io/tactical-engine/';e=lambda s:html.escape(s,quote=True)
HOLD=['bone-creek','cedar-creek','lake-fort-scott']
def page(title,desc,url,img,cls,body):
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} | Flores Fishing</title><meta name="robots" content="noindex"><meta name="description" content="{e(desc)}"><meta name="theme-color" content="#0d1430"><meta property="og:site_name" content="Flores Fishing"><meta property="og:type" content="website"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{B}{url}"><meta property="og:image" content="{B}{img}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../favicon.png"><link rel="apple-touch-icon" href="../icon-180.png"><link rel="preload" href="../app/bc.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="../site.css"></head><body class="{cls}">
{body}
{boxes.FOOT('../')}</body></html>
'''
def main(site):
    H=json.load(open(ROOT+'/docs/app/half.json'));D=ROOT+'/docs/drain/';os.makedirs(D,exist_ok=True);L=json.load(open(site))['LAKES'];n=0
    import public_lakes as P
    A2Z=sorted(L,key=lambda l:l['k']);home='<nav class="nav" aria-label="Main"><a class="b" href="../"><img src="../logo.webp" alt="" width="52" height="52">Flores Fishing</a></nav>'
    grid=''.join(f'<a href="{l["s"]}.html" data-q="{e((l["k"]+" "+l["co"]+" "+(l.get("near") or "")).lower())}"><img src="img/{l["s"]}-s.webp" alt="" width="300" height="300"{"" if i<12 else " loading=lazy"}><b>{e(l["k"])}</b><span>{l["d"][0]} ft</span></a>' for i,l in enumerate(A2Z))
    open(D+'index.html','w').write(page('Kansas lakes with the water let out','Biting at 12 feet? Pick your lake, slide it to 12 and see everywhere that deep. Free, nothing to sign up for.','drain/','drain/img/front.jpg','dl',f'''{home}<main><h1 class="t">Biting at 12 feet? See everywhere on your lake that deep.</h1><p>Pick your lake and slide the water down. Everywhere on the gold line is the same depth.</p><p class="why">A free place to learn how Kansas lakes work. <a href="../about.html">About this place</a></p><div class="find"><input id="q" type="search" autocomplete="off" placeholder="Type your lake or county" aria-label="Type your lake or county" enterkeyhint="search"></div><div class="ls" id="ls">{grid}</div><p id="no" hidden>That one isn't in here yet. It needs a depth survey I can get to before I'll draw it.</p><p class="s">The number is how deep it was at the deepest spot when it was mapped, mostly 2006 to 2013.</p>
{boxes.SIGN()}{boxes.TELL('../')}</main><script>document.getElementById("q").oninput=e=>{{const q=e.target.value.toLowerCase().trim();let n=0;document.querySelectorAll("#ls a").forEach(a=>{{const v=a.dataset.q.includes(q);a.hidden=!v;n+=v}});document.getElementById("no").hidden=n>0}}</script>'''))
    # what the slider is for. The three lakes for March 20 don't get one until that derby is over.
    def use(l,f):
        n=12 if l['d'][0]>=24 else 6 if l['d'][0]>=12 else 4
        return f+' Turn it with your finger.' if l['s'] in HOLD else f"Biting at {n} feet? Slide it to {n} and see everywhere on {l['k']} that deep. Free."
    more=lambda l:(f'<a href="../lakes/{l["s"]}.html" id="pg">Depth map, limits and what the state counted</a>' if l['s'] in P.PUBLIC else '<a href="../lakes/" id="pg">More Kansas lakes</a>')
    AGE={'john-redmond':' when it was mapped in 2007.',**{x:' when it was mapped in 2008. The U.S. Geological Survey mapped it again in 2024, and that one isn\'t in here yet.' for x in('marion','council-grove')}}
    for l in L:
        k,s,d=l['k'],l['s'],l['d'];f=f'{d[0]} feet at the deepest, {d[1]} on average'+AGE.get(s,'.')
        open(D+s+'.html','w').write(page(f'{k} with the water let out',use(l,f),f'drain/{s}.html',f'drain/img/{s}.jpg','dr',f'''<iframe id="lk" src="../app/?lake={s}&amp;dry" title="{e(k)} in 3D with the water going out"></iframe>
<main><h1 class="t" id="nm">{e(k)} with the water let out</h1><p class="lead" id="fx">{f}</p><p id="wy"{" hidden" if s in HOLD else ""}>Slide it to the depth you're catching them. Everywhere on the gold line is that deep.</p><p class="why">A free place to learn how Kansas lakes work. <a href="../about.html">About this place</a></p><p class="lk"><a href="./">Pick another lake</a>{more(l)}</p>
{boxes.SIGN()}{boxes.TELL('../')}</main>
<script>/* changed lakes up there? keep the words under it right */
addEventListener("message",e=>{{const m=e.data&&e.data.ff;if(e.origin!==location.origin||!m)return;document.title=m.k+" with the water let out | Flores Fishing";nm.textContent=m.k+" with the water let out";wy.hidden={json.dumps(HOLD)}.includes(m.s);fx.textContent=m.d[0]+" feet at the deepest, "+m.d[1]+" on average"+({json.dumps(AGE)}[m.s]||".");pg.href="../lakes/"+(m.pg?m.s+".html":"");pg.textContent=m.pg?"Depth map, limits and what the state counted":"More Kansas lakes";try{{history.replaceState(null,"",m.s+".html")}}catch(_){{}}}})</script>'''));n+=1
    return n
if __name__=='__main__':sys.path.insert(0,ROOT+'/data');print(main(sys.argv[1]),'lake links')
