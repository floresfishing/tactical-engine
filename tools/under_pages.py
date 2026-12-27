"""What's under the lake: the government's map from before the dam, with today's water on top.
   python3 tools/under_pages.py /path/to/then     then tools/bottom_bar.py
then/ has web/<slug>-then.webp, -now.webp, <slug>.webp and out/places.json, made by the scripts in tools/then/."""
import sys,os,json,html,re,shutil,datetime
from PIL import Image
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=R+'/docs/';sys.path.insert(0,R+'/tools')
import boxes,brush_pages as bp
OUT=D+'under/';B=bp.B;e=bp.e;DAY=datetime.date.today().isoformat();MAP=[]
# slug: name, place, what's drowned there (title), map years, the story, brush page, temperature page
L={
'kentucky-lake':('Kentucky Lake','Kentucky','Birmingham','1936 and 1938',"Birmingham, Kentucky sat on the west bank of the Tennessee River. The government started buying land in 1942, the town was torn down in 1943, and the water came up in 1944. The streets, the ferry and the road down to it are all on the old map."),
'lake-guntersville':('Lake Guntersville','Alabama','the old valley','1936',"This was the valley floor next to Guntersville, with farm roads running straight across it. The dam closed in 1939. The numbers on the old map are survey squares, one mile on a side, so you can count how far across the water is."),
'cherokee-lake':('Cherokee Lake','Tennessee','old Bean Station','1939 and 1940',"Old Bean Station was a crossroads, and you can see the two main roads meet right where the water is now. The dam on the Holston was finished in late 1941. The town had to move."),
'douglas-lake':('Douglas Lake','Tennessee','Shady Grove','1939 and 1940',"They built this dam in a hurry for the war. Work started in February 1942 and the lake was filling a year later. Shady Grove was on the north side, and the old bend of the French Broad is still drawn under the water."),
'table-rock-lake':('Table Rock Lake','Missouri','the old White River','1956',"This is the White River around Kimberling, mapped in 1956 while the dam was being built. The dam was done in 1958. The old bridge at Kimberling is still down there, with the lake about 100 feet over it."),
'fontana-lake':('Fontana Lake','North Carolina','Judson and Bushnell','1940 and 1941',"Judson, Bushnell, Almond and Forney were all along this river. Fontana Dam went up between 1942 and 1944 to make power for the war, and the railroad went under with the towns."),
'watts-bar-lake':('Watts Bar Lake','Tennessee','Rhea Springs','1935 to 1941',"Rhea Springs was a little town on Piney Creek. The dam opened on the first day of 1942, and the town went under with the creek bottoms around it."),
'milford-lake':('Milford Lake','Kansas','old Milford','1955 to 1964',"The town of Milford used to run down the hill toward the Republican River, and the railroad ran along the other side. Work on the dam started in 1962. Parts of Milford and Wakefield were moved to higher ground."),
'perry-lake':('Perry Lake','Kansas','old Ozawkie','1950 to 1960',"Old Ozawkie sat right on the Delaware River. It wasn't an official city, so the government wouldn't move it. The people got together and moved it themselves in 1966."),
'clinton-lake':('Clinton Lake','Kansas','the Wakarusa valley','1951 to 1957',"The Wakarusa used to wind back and forth through all this farm ground. They started filling the lake in 1977, and nine little communities had to move for it. <a href=\"../before/#clinton\">See it from the air in the 1930s</a>."),
}
CSS='''<style>.bf{position:relative;margin:16px 0 0;border-radius:14px;overflow:hidden;background:#f1e8d4;aspect-ratio:1440/1200;max-width:860px;touch-action:pan-y;cursor:ew-resize;user-select:none;-webkit-user-select:none;--x:52%}
.bf img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;pointer-events:none;-webkit-user-drag:none}.bf .a{clip-path:inset(0 calc(100% - var(--x)) 0 0)}
.bf i{position:absolute;top:0;bottom:0;left:var(--x);width:4px;margin-left:-2px;background:#fff;box-shadow:0 0 0 1px rgba(0,0,0,.35);pointer-events:none}.bf i::after{content:"";position:absolute;top:50%;left:50%;width:52px;height:52px;margin:-26px;border-radius:50%;background:#fff;box-shadow:0 2px 10px rgba(0,0,0,.45)}.bf i::before{content:"\\2039\\2002\\203A";position:absolute;z-index:1;top:50%;left:50%;transform:translate(-50%,-56%);font:700 30px/1 BC,sans-serif;color:#1a1206;white-space:nowrap}
.bf b{position:absolute;bottom:10px;font:700 clamp(18px,4.4vw,26px)/1 BC,sans-serif;background:rgba(13,20,48,.82);color:#f7efdf;padding:7px 11px 6px;border-radius:8px;pointer-events:none}.bf .l{left:10px}.bf .r{right:10px}.bf input{position:absolute;inset:auto 0 0 0;width:100%;height:1px;opacity:0;margin:0}.bf:focus-within{outline:3px solid var(--sun);outline-offset:3px}
.pr{display:grid;grid-template-columns:minmax(0,270px) 1fr;gap:26px;align-items:start;max-width:820px;margin:36px 0}.pr img{width:100%;height:auto;display:block;box-shadow:0 8px 26px rgba(0,0,0,.45)}.pr h2{margin:0 0 8px}@media(max-width:620px){.pr{grid-template-columns:1fr}.pr img{max-width:300px}}
.nm{columns:2 200px;max-width:700px;padding:0;list-style:none}.nm li{break-inside:avoid;padding:5px 0;border-top:1px solid var(--line)}
.ul{list-style:none;padding:0;margin:20px 0;display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:26px 20px}.ul a{text-decoration:none;color:var(--ink);display:block}.ul img{width:100%;height:auto;aspect-ratio:6/5;object-fit:cover;border-radius:10px;display:block;margin-bottom:9px}.ul b{font:700 25px/1.1 BC,sans-serif;display:block}.ul span{color:var(--mid)}@media(max-width:560px){.ul{grid-template-columns:1fr 1fr;gap:20px 12px}.ul b{font-size:21px}.ul span{font-size:15px}}</style>'''
JS='''<script>for(const f of document.querySelectorAll(".bf")){const r=f.querySelector("input"),s=v=>{v=Math.max(0,Math.min(100,v));f.style.setProperty("--x",v+"%");r.value=v;r.setAttribute("aria-valuetext",Math.round(v)+" percent the old map")},at=e=>{const b=f.getBoundingClientRect();s((e.clientX-b.left)/b.width*100)};let d=0;
f.addEventListener("pointerdown",e=>{d=1;try{f.setPointerCapture(e.pointerId)}catch(_){}at(e)});f.addEventListener("pointermove",e=>d&&at(e));for(const n of["pointerup","pointercancel","lostpointercapture"])f.addEventListener(n,()=>d=0);r.addEventListener("input",()=>s(+r.value))}</script>'''
def page(f,title,desc,body,ld,img):
    u=B+'under/'+('' if f=='index.html' else f);MAP.append(u)
    open(OUT+f,'w',encoding='utf8').write(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{u}"><meta name="robots" content="index,follow,max-image-preview:large"><meta name="theme-color" content="#0d1430">
<meta property="og:site_name" content="Flores Fishing"><meta property="og:type" content="website"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{u}"><meta property="og:image" content="{B}under/img/{img}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../favicon.png"><link rel="apple-touch-icon" href="../icon-180.png"><link rel="preload" href="../app/bc.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="../site.css">{CSS}<script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@graph":ld},separators=(",",":")).replace("<",chr(92)+"u003c")}</script></head><body>
{bp.NAV}<main>{body}</main>{JS if 'class="bf"' in body else ''}
{boxes.FOOT('../')}</body></html>
''')
crumb=lambda *x:{"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":i+1,"name":n,"item":B+u} for i,(n,u) in enumerate((('Flores Fishing',''),('Under the lake','under/'))+x)]}
def main(src):
    PL=json.load(open(src+'/out/places.json'));shutil.rmtree(OUT,ignore_errors=True);os.makedirs(OUT+'img')
    for s in L:
        for k in('-then','-now',''):shutil.copy(f'{src}/web/{s}{k}.webp',OUT+'img/')
        a=Image.open(f'{src}/web/{s}-then.webp').convert('RGB');b=Image.open(f'{src}/web/{s}-now.webp').convert('RGB');a.paste(b.crop((720,0,1440,1200)),(720,0));a.crop((0,222,1440,978)).resize((1200,630),Image.LANCZOS).save(OUT+f'img/{s}.jpg',quality=84)
    keys=list(L)
    for i,s in enumerate(keys):
        n,st,w,y,story=L[s];P=[o for _,g in PL[s]['places'] for o in g];tn=[o[0] for t,g in PL[s]['places'] if t=='Towns' for o in g];k=PL[s]['n'];rest=[o[0] for t,g in PL[s]['places'] if t!='Towns' for o in g]
        show=(tn+[x for x in dict.fromkeys(rest) if x not in tn])[:16] if k else []
        names=f'''<h2>Places that had a name</h2><p>{'The government’s name file puts these' if s!='fontana-lake' else 'These were on the old map'}{' inside today’s shoreline.' if s!='fontana-lake' else ', and they’re under the lake now.'}{f' We found {k} in all.' if k>len(show) else ''}</p><ul class="nm">{''.join(f'<li>{e(x)}</li>' for x in show)}</ul>''' if show else ''
        gps=f', and all {k} places with GPS you can tap' if k else ''
        br={'kentucky-lake':'kentucky-lake-kentucky','table-rock-lake':'','fontana-lake':'fontana-lake','douglas-lake':'douglas-lake','cherokee-lake':'cherokee-lake','watts-bar-lake':'watts-bar-lake'}.get(s,'');br=br if br and os.path.exists(D+f'brush/{br}.html') else ''
        ks={'milford-lake':'milford','perry-lake':'perry','clinton-lake':'clinton'}.get(s);more=(f'<a href="../brush/{br}.html">Brush pile map</a>' if br else '')+(f'<a href="../lakes/{ks}.html">Depth map, level and limits</a>' if ks else '')
        near=[q for q in keys if q!=s and L[q][1]==st]+[q for q in keys if q!=s and L[q][1]!=st];near=near[:4]
        body=f'''<p class="crumb"><a href="./">Under the lake</a> / {st}</p><h1 class="t">What's under {e(n)}</h1><p class="lead">Slide it. The left side is the government's own map from {y}. The right side has today's lake on top.</p>
<div class="bf"><img src="img/{s}-now.webp" alt="The old map with today's {e(n)} laid over it" width="1440" height="1200" fetchpriority="high"><img class="a" src="img/{s}-then.webp" alt="The same ground on the map from {y}, before the lake" width="1440" height="1200" fetchpriority="high"><i></i><b class="l">Before the dam</b><b class="r">Now</b><input type="range" min="0" max="100" step="2" value="52" aria-label="Slide between the old map and today"></div>
<div class="col" style="margin-top:20px"><p>{story}</p>{f"<p>{more}</p>" if more else ''}</div>
{names}
<h2>Before you go looking</h2><ul class="k"><li><b>It might not be there.</b> A lot of buildings were moved or torn down before the water came up.</li><li><b>Look, don't take.</b> It's against the law to dig up or take old things from government lake land.</li><li><b>Don't steer by this.</b> It's not a navigation chart.</li></ul>
<h2>More lakes</h2><ul class="ul">{''.join(f'<li><a href="{q}.html"><img src="img/{q}-now.webp" alt="" width="1440" height="1200" loading="lazy"><b>{e(L[q][0])}</b><span>{e(L[q][2][0].upper()+L[q][2][1:])}</span></a></li>' for q in near)}</ul>
<p class="s">Old map: U.S. Geological Survey{' and Tennessee Valley Authority' if st in('Tennessee','Alabama','North Carolina') or s=='kentucky-lake' else ''}. Shoreline: U.S. Geological Survey. They didn't make or approve this page.</p>'''
        q1=re.sub('<[^>]+>','',story).replace('See it from the air in the 1930s.','').strip()
        page(s+'.html',f"What's Under {n}? See {w[0].upper()+w[1:] if not w.startswith(('old ','the ')) else w} Before the Dam",f'Slide between the government map from {y} and {n} today. See the roads, houses and river that are under the water now.',body,[crumb((n,f'under/{s}.html')),{"@type":"FAQPage","mainEntity":[{"@type":"Question","name":f"What is under {n}?","acceptedAnswer":{"@type":"Answer","text":q1}}]},{"@type":"ImageObject","contentUrl":B+f'under/img/{s}.webp',"name":f'{n} then and now map',"creditText":"Flores Fishing"}],s+'.jpg')
    idx=f'''<h1 class="t">What's under the lake</h1><p class="lead">Most big lakes used to be a valley, and somebody lived there. These are the government's own maps from before the dam, with today's water on top.</p><ul class="ul">{''.join(f'<li><a href="{s}.html"><img src="img/{s}-now.webp" alt="{e(L[s][0])} with the old map showing through" width="1440" height="1200"{"" if i<4 else " loading=lazy"}><b>{e(L[s][0])}</b><span>{e(L[s][2][0].upper()+L[s][2][1:])}, {L[s][1]}</span></a></li>' for i,s in enumerate(keys))}</ul>
<p class="s" style="margin-top:34px">These are free to look at.</p>'''
    page('index.html',"What's Under the Lake? Old Maps From Before the Dam",'See the towns, roads and rivers under Kentucky Lake, Guntersville, Cherokee, Douglas, Fontana, Table Rock and more on the maps drawn before the dams.',idx,[crumb(),{"@type":"ItemList","itemListElement":[{"@type":"ListItem","position":i+1,"name":L[s][0],"url":B+f'under/{s}.html'} for i,s in enumerate(keys)]}],'kentucky-lake.jpg')
    p=D+'sitemap.xml';s=re.sub(rf'<url><loc>{re.escape(B)}under/.*?</url>\n','',open(p,encoding='utf8').read(),flags=re.S);open(p,'w',encoding='utf8').write(s.replace('</urlset>',''.join(f'<url><loc>{u}</loc><lastmod>{DAY}</lastmod></url>\n' for u in MAP)+'</urlset>'))
    p=D+'before/index.html';s=re.sub(r'<!--under-->.*?<!--/under-->','',open(p,encoding='utf8').read(),flags=re.S);k='</main>';assert s.count(k)==1;open(p,'w',encoding='utf8').write(s.replace(k,'<!--under--><h2>On the old maps</h2><p>Milford, Perry and Clinton, plus seven lakes in other states. <a href="../under/">See what\'s under the lake</a></p><!--/under-->'+k))
    p=D+'index.html';h=re.sub(r'<!--under-->.*?<!--/under-->','',open(p,encoding='utf8').read(),flags=re.S);k='<!--/brush-->';assert h.count(k)==1
    Image.open(f'{src}/web/kentucky-lake-now.webp').convert('RGB').crop((380,260,1000,880)).resize((240,240),Image.LANCZOS).save(OUT+'img/tile.webp',quality=86)
    open(p,'w',encoding='utf8').write(h.replace(k,k+'<!--under--><a class="td" href="under/"><img src="under/img/tile.webp" alt="" width="96" height="96" style="object-fit:cover"><span><b>What\'s under the lake</b><i>Towns and roads from before the dam, on the old maps.</i><u>Slide it</u></span></a><!--/under-->'))
    print(len(MAP),'pages')
if __name__=='__main__':main(sys.argv[1])
