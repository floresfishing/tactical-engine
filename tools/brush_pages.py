"""Free brush pile pages, one per lake outside Kansas, that lead to the paid files on Gumroad. No money changes hands here.
The full list of spots is NOT in this public repo and must never be. Only a small free sample per lake is.
   python3 tools/brush_pages.py /path/to/lakes.json /path/to/maps     then tools/bottom_bar.py
maps/ has web/<lake>-<state>.webp for every lake, free/<lake>-brush-pile-map.pdf for the ten most searched, and ten.json.
Missouri is out of the pages and the paid files as of December 26, 2026. Its site asks for permission first. Texas stays out for good (its data says not for profit)."""
import sys,os,json,html,re,math,subprocess,collections,zipfile,datetime,shutil,random
from PIL import Image,ImageDraw
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=R+'/docs/';sys.path.insert(0,R+'/tools')
import boxes
HOLD={'Missouri'};MIN=25;OUT=D+'brush/';B='https://floresfishing.github.io/tactical-engine/';BUY='https://fishflores3.gumroad.com/l/brush-pile-files';MAPB='https://fishflores3.gumroad.com/l/brush-pile-maps';e=lambda s:html.escape(str(s),quote=True)
IT='https://www.arcgis.com/home/item.html?id='
SRC={'Tennessee':('Tennessee Wildlife Resources Agency',IT+'ce62f590d8874bd48e2bc671a8059c5d'),'North Carolina':('North Carolina Wildlife Resources Commission',IT+'467c43d4cec543e099928011f78d9510'),'South Carolina':('South Carolina Department of Natural Resources',IT+'abc04ddd2ff24a53862ac9f1d9867b44'),'Georgia':('Georgia Wildlife Resources Division',IT+'ef111f404af847ce8703d22ef8556f68'),'Arkansas':('Arkansas Game and Fish Commission','https://gis.arkansas.gov/arcgis/rest/services/FEATURESERVICES/Location/FeatureServer/23'),'Oklahoma':('Oklahoma Department of Wildlife Conservation','https://experience.arcgis.com/experience/5ed6dca9c208436fb5b01db5caa9b909'),'Kentucky':('Kentucky Department of Fish and Wildlife Resources',IT+'7516994b68f44838b9d0722a54453301')}
W=dict(BRSH='Brush or trees',CEDR='Cedar trees',XMAS='Christmas trees',PVC='PVC or plastic',CUBE='Cubes',MOSS='MossBack',PIPE='Pipe',SPDR='Spider blocks',PALT='Pallets',STAK='Stake beds',BAMB='Bamboo or cane',ROCK='Rock or concrete',GRVL='Gravel',TIRE='Tires',STMP='Stumps or logs',SPOT="The state didn't say")
# what people call the lake, when the state's list says it another way
NM={'Falls Of The Neuse Reservoir':'Falls Lake','Jordan Reservoir':'Jordan Lake','Fontana Reservoir':'Fontana Lake','Hiwassee Reservoir':'Hiwassee Lake','Randleman Reservoir':'Randleman Lake','Swepco Lake':'SWEPCO Lake','Degray Lake':'DeGray Lake',"Bartlett's Ferry":'Lake Harding (Bartletts Ferry)','Walter F George Lake':'Lake Eufaula (Walter F. George)','Hogue Lake Lower':'Lower Hogue Lake','White Oak Lake Lower':'Lower White Oak Lake','White Oak Lake Upper':'Upper White Oak Lake','Hugh M. Gillis PFA':'Hugh M. Gillis Public Fishing Area','Ocmulgee PFA':'Ocmulgee Public Fishing Area','Flat Creek':'Flat Creek Public Fishing Area','J Percy Priest Lake':'J. Percy Priest Lake','Sugar Loaf Lake':'Sugar Loaf Lake'}
for n in 'Greeson Ouachita Dardanelle Conway Maumelle Chicot Poinsett Monticello Charles Columbia Lanier Sinclair Allatoona Tobesofkee Nottely Tenkiller Thunderbird Ellsworth Texoma Eufaula'.split():NM[n+' Lake']='Lake '+n
SOFT={'J. Percy Priest Lake'}
def slug(s):return re.sub(r'[^a-z0-9]+','-',s.lower()).strip('-')
DAY=datetime.date.today().isoformat();MAP=[]
NAV='<nav class="nav" aria-label="Main"><a class="b" href="../"><img src="../logo.webp" alt="" width="52" height="52">Flores Fishing</a><a href="../lakes/">Lakes</a><a href="../fish/">Fish</a><a href="../water/">Water</a><a href="../science/">Science</a><a href="../about.html">About</a></nav>'
CSS='<style>.bt{border-collapse:collapse;width:100%;max-width:700px}.bt td,.bt th{border-top:1px solid var(--line);padding:9px 12px 9px 0;text-align:left;vertical-align:top}.bt.w td:first-child,.bt.w td:last-child{white-space:nowrap}.bt.n td:last-child{white-space:nowrap}@media(max-width:640px){.bt{font-size:15px}.bt td,.bt th{padding-right:8px}}.big{display:block;width:100%;max-width:760px;height:auto;border-radius:12px;margin:18px 0 6px}.sale{background:#182252;border-radius:14px;padding:20px 22px 14px;margin:34px 0;max-width:760px}.sale h2{margin:0 0 8px}.find{width:100%;max-width:520px;font:inherit;padding:13px 14px;border-radius:9px;border:1px solid var(--line);background:#222b31;color:var(--ink)}.lib{list-style:none;padding:0;margin:18px 0 6px;display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:22px 18px}.lib li{display:grid;grid-template-columns:1fr auto;gap:2px 10px;align-items:baseline}.lib li>a:first-child{grid-column:1/-1;text-decoration:none;color:var(--ink)}.lib img{width:100%;height:auto;border-radius:10px;display:block;margin-bottom:8px}.lib b{font:700 24px/1.1 BC,sans-serif}.lib span{color:var(--mid);font-size:15px}.dl{font-weight:700}@media(max-width:560px){.lib{grid-template-columns:1fr 1fr;gap:18px 12px}.lib li{grid-template-columns:1fr}.lib b{font-size:21px}}.bpl{list-style:none;padding:0;columns:2 300px;max-width:860px}.bpl li{break-inside:avoid;padding:9px 0;border-top:1px solid var(--line);display:flex;justify-content:space-between;gap:12px}</style>'
def page(f,title,desc,body,ld,img='brush/img/card.jpg'):
    u=B+'brush/'+('' if f=='index.html' else f);MAP.append(u)
    open(OUT+f,'w',encoding='utf8').write(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{u}"><meta name="robots" content="index,follow,max-image-preview:large"><meta name="theme-color" content="#0d1430">
<meta property="og:site_name" content="Flores Fishing"><meta property="og:type" content="website"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{u}"><meta property="og:image" content="{B}{img}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../favicon.png"><link rel="apple-touch-icon" href="../icon-180.png"><link rel="preload" href="../app/bc.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="../site.css">{CSS}<script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@graph":ld},separators=(",",":")).replace("<",chr(92)+"u003c")}</script></head><body>
{NAV}<main>{body}</main>
{boxes.FOOT('../')}</body></html>
''')
crumb=lambda *x:{"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":i+1,"name":n,"item":B+u} for i,(n,u) in enumerate((('Flores Fishing',''),('Brush pile maps','brush/'))+x)]}
faq=lambda qa:{"@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in qa]}
def dots(pts,w,h,f,r=6):
    """A picture of where they sit. No scale and no grid on purpose."""
    k=math.cos(math.radians(pts[0][1]));xs=[p[0]*k for p in pts];ys=[p[1] for p in pts];z=min((w-90)*2/max(max(xs)-min(xs),.004),(h-90)*2/max(max(ys)-min(ys),.004))
    im=Image.new('RGB',(w*2,h*2),'#0a2f4a');d=ImageDraw.Draw(im)
    for a,b in zip(xs,ys):
        x=w+(a-(max(xs)+min(xs))/2)*z;y=h-(b-(max(ys)+min(ys))/2)*z;d.ellipse((x-r*2,y-r*2,x+r*2,y+r*2),fill='#f0c53c',outline='#0a2f4a',width=2)
    im=im.resize((w,h),Image.LANCZOS)
    im.save(f,quality=82)
def gpx(f,nm,rows):
    X=e;open(f,'w',encoding='utf8').write(f'<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="Flores Fishing" xmlns="http://www.topografix.com/GPX/1/1">\n<metadata><name>{X(nm)} free sample</name></metadata>\n'+''.join(f'<wpt lat="{y:.6f}" lon="{x:.6f}"><name>{X(n)}</name><desc>{X(nm)} | {X(t or W[k])}</desc><sym>Fishing Area</sym></wpt>\n' for x,y,k,_,n,t in rows)+'</gpx>\n')
def buybox(N,K,line):return f'<div class="sale"><h2>{line}</h2><p>Brush Pile Files is {N:,} public spots on {K} lakes in 7 states, one file per lake, for Garmin, Humminbird and Lowrance. Load it before you leave the house.</p><p><a class="btn" href="{BUY}">Get all of them, $29</a></p><p class="s">The states give their raw lists away free, and some even have files you can load. You\'re paying for one cleaned up set with names your graph can show.</p></div>'
def main(src,maps):
    TEN=json.load(open(maps+'/ten.json'));BY={tuple(k):t for t in TEN for k in t['keys']}
    L=json.load(open(src));N=sum(x['n'] for x in L);K=len(L);shutil.rmtree(OUT,ignore_errors=True)
    for d in('img','free','pdf'):os.makedirs(OUT+d)
    for t in TEN:
        shutil.copy(f"{maps}/free/{t['slug']}-brush-pile-map.pdf",OUT+'pdf/')
    P=[]
    for x in L:
        if x['s'] in HOLD or x['n']<MIN:continue
        x['nm']=NM.get(x['l'],x['l']);x['cx']=sum(p[0] for p in x['pts'])/x['n'];x['cy']=sum(p[1] for p in x['pts'])/x['n'];P.append(x)
    dup=collections.Counter(slug(x['nm']) for x in P)
    for x in P:x['sl']=slug(x['nm'])+('-'+slug(x['s']) if dup[slug(x['nm'])]>1 else '')
    for x in P:
        nm,st,n=x['nm'],x['s'],x['n'];rows=[(*p,a,t) for p,a,t in zip(x['pts'],x['names'],x['what'])];m=min(10,max(3,n//10));random.seed(x['sl']);pick=sorted(random.sample(range(n),m));free=[rows[i] for i in pick]
        c=collections.Counter(p[2] for p in x['pts']);known=[(k,v) for k,v in c.most_common() if k!='SPOT'];top=known[0] if known else None;dep=sorted(p[3] for p in x['pts'] if p[3]);yrs=sorted(int(y) for y in x['yrs'] if y.isdigit() and 1950<int(y)<=2026)
        x['im']=f'img/{x["sl"]}-brush-pile-map.webp';w=f"{maps}/web/{re.sub(r'[^a-z0-9]+','-',(x['l']+' '+st).lower()).strip('-')}.webp";x['real']=os.path.exists(w)
        if x['real']:shutil.copy(w,OUT+x['im'])
        else:dots(x['pts'],1200,800,OUT+x['im'],6 if n>150 else 8)
        ten=BY.get((x['l'],st));x['ten']=ten;gpx(OUT+f'free/{x["sl"]}.gpx',nm,free)
        t='/tmp/bp/matrix';shutil.rmtree('/tmp/bp',ignore_errors=True);os.makedirs(t);subprocess.run(['gpsbabel','-i','gpx','-f',OUT+f'free/{x["sl"]}.gpx','-o','humminbird','-F',t+'/DATA.HWR'],check=True)
        with zipfile.ZipFile(OUT+f'free/{x["sl"]}-helix.zip','w',zipfile.ZIP_DEFLATED) as z:z.write(t+'/DATA.HWR','matrix/DATA.HWR')
        a1=f"The state lists {n:,} public fish attractors on {nm}"+(f". The most common kind is {W[top[0]].lower().replace('pvc','PVC').replace('mossback','MossBack')}, with {top[1]:,}." if top else '.')
        half=len(dep)>=max(8,n*.25);a2=f"{len(dep):,} of the {n:,} came with a depth. The middle one is {dep[len(dep)//2]} feet, and they run from {dep[0]} to {dep[-1]} feet." if half else (f"Mostly not on the list. Only {len(dep)} of the {n:,} came with a depth." if dep else "The state didn't list depths here, so scan them when you get there.")
        a3=(f"{len(yrs):,} of them have a date. The oldest is from {yrs[0]} and the newest is from {yrs[-1]}. {sum(y>=2021 for y in yrs):,} went in since 2021." if len(yrs)>=5 and yrs[0]!=yrs[-1] else '')
        near=sorted((q for q in P if q is not x),key=lambda q:math.hypot((q['cx']-x['cx'])*90,(q['cy']-x['cy'])*111))[:5];ag,url=SRC[st]
        pdf=f'<p><a class="btn" href="pdf/{ten["slug"]}-brush-pile-map.pdf">Free PDF map</a><a class="btn q" href="{MAPB}">Full map, $9</a></p><p class="s">The free one has the whole lake plus {ten["free"]} spots with GPS. The full one has all {ten["spots"]:,}. Tap a GPS number and it opens on your phone. You don\'t need a graph.</p>' if ten else ''
        body=f'''<p class="crumb"><a href="./">Brush pile maps</a> / {e(st)}</p><h1 class="t">{e(nm)} brush pile map</h1><p class="lead">{e(st)}. {n:,} public spots the state put in for people to fish.</p>{pdf}
<img class="big" src="{x["im"]}" alt="Map of the {n} public brush piles and fish attractors on {e(nm)}, {e(st)}" width="1200" height="800" fetchpriority="high"><p class="s">Every dot is one spot on the state's list.</p>
<h2>What's down there</h2><table class="bt n">{''.join(f"<tr><td>{W[k]}</td><td>{v:,}</td></tr>" for k,v in c.most_common())}</table><div class="col"><h3>How deep are they?</h3><p>{a2}</p>{f"<h3>How old are they?</h3><p>{a3}</p>" if a3 else ''}</div>
<h2>{m} free spots for your graph</h2><p>Load these first. If they show up on your graph, the rest will too.</p><p><a class="btn" href="free/{x["sl"]}.gpx" download>GPX file</a><a class="btn q" href="free/{x["sl"]}-helix.zip" download>Older Humminbird file</a></p><p class="s">GPX is for Garmin, newer Lowrance and Simrad, and Humminbird SOLIX, APEX and up. <a href="how-to-load.html">How to load it</a>.</p>
<table class="bt w"><tr><th>Spot</th><th>What it is</th><th>Where</th></tr>{''.join(f"<tr><td>{e(r[4])}</td><td>{e(r[5] or W[r[2]])}</td><td>{r[1]:.5f},<br>{r[0]:.5f}</td></tr>" for r in free)}</table>
{buybox(N,K,f'Get all {n:,} on {e(nm)}')}
<h2>Before you go</h2><ul class="k"><li><b>They're public.</b> Anybody can fish them, so be decent about it.</li><li><b>Scan first.</b> Old brush rots, and some will be off by a cast or two.</li><li><b>Don't steer by this.</b> It's not a navigation chart.</li></ul><p class="s">From the <a href="{url}">{e(ag)}'s public list</a>, downloaded December 26, 2026. They didn't make or approve this page.</p>
<h2>Lakes close by</h2><ul class="bpl">{''.join(f'<li><a href="{q["sl"]}.html">{e(q["nm"])}</a><span>{q["n"]:,}</span></li>' for q in near)}</ul>'''
        page(x['sl']+'.html',f'{nm} Brush Pile Map, {st}: {n:,} Fish Attractors'+(' (Free PDF)' if ten else ' With GPS'),f'Map of the {n:,} public brush piles and fish attractors on {nm}, {st}. '+(f'Free PDF with GPS spots you can tap on your phone or print.' if ten else f'See what they are, and load {m} of them on your graph free.'),body,[crumb((nm,f'brush/{x["sl"]}.html')),faq([(f'How many brush piles are in {nm}?',a1),(f'How deep are the fish attractors on {nm}?',a2)])],'brush/'+x['im'])
    how='''<p class="crumb"><a href="./">Brush pile maps</a></p><h1 class="t">How to load GPX waypoints on your graph</h1><p class="lead">Garmin, Lowrance and Humminbird. You need a memory card and a computer.</p><div class="col"><p><b>Save your own waypoints to a card first.</b> When the unit asks, pick merge or add. Never pick replace.</p></div>
<h2>Garmin</h2><ol class="col"><li>On the card, make a folder called Garmin. Inside it, make one called UserData.</li><li>Put the GPX file in UserData.</li><li>Turn the unit on, then put the card in. If it offers to load the file by itself, back out.</li><li>Go to Nav Info, User Data, then Data Transfer.</li><li>Set File Type to GPX.</li><li>Pick Merge From Card and choose the file.</li></ol>
<h2>Lowrance and Simrad</h2><ol class="col"><li>Put the GPX file on the card.</li><li>Open Files or Storage, then the memory card.</li><li>Pick the file and hit Import.</li></ol>
<h2>Humminbird HELIX and older</h2><div class="col"><p>These want a folder called matrix, not a GPX file.</p></div><ol class="col"><li>Unzip the older Humminbird file. Inside is a folder called matrix.</li><li>Copy the whole folder to the card. Don't rename it.</li><li>Turn the unit on, then put the card in.</li><li>When it asks to upload nav data, say yes.</li></ol>
<h2>Humminbird SOLIX, APEX and newer</h2><ol class="col"><li>Put the GPX file on the card.</li><li>Open the card on the unit and pick the file.</li></ol><p class="s">Menus move around when brands update their units. If yours looks different, search your model and "import GPX". Not connected to Garmin, Humminbird, Lowrance or Simrad.</p>'''+buybox(N,K,f'{N:,} spots, ready to load')
    page('how-to-load.html','How to Load GPX Waypoints on Garmin, Lowrance and Humminbird','Step by step: get a GPX waypoint file from a memory card onto a Garmin, Lowrance, Simrad or Humminbird fish finder without losing your own spots.',how,[crumb(('How to load waypoints','brush/how-to-load.html'))])
    big=max(P,key=lambda x:x['n']);dots(big['pts'],1200,630,OUT+'img/card.jpg',6);S=sorted({x['s'] for x in P})
    first=[(t,next(x for x in P if (x['l'],x['s'])==tuple(t['keys'][0]))) for t in TEN]
    lib=''.join(f'<li><a href="{x["sl"]}.html"><img src="{x["im"]}" alt="{e(t["n"])} brush pile map" width="1200" height="800" loading="lazy"><b>{e(t["n"])}</b></a><span>{t["spots"]:,} spots</span><a class="dl" href="pdf/{t["slug"]}-brush-pile-map.pdf">Free PDF</a></li>' for t,x in first)
    idx=f'''<h1 class="t">Free brush pile maps</h1><p class="lead">States sink brush, cedars, stake beds and cubes for people to fish. Find your lake, open the map on your phone or print it.</p><p><label class="s" for="q">Find your lake</label><br><input class="find" id="q" placeholder="Type a lake or a state" autocomplete="off"></p>
<section id="lib"><h2>The 10 lakes people look for most</h2><p>Each one is a PDF with the whole lake and a section of GPS spots. Tap a number and it opens in your map app.</p><ul class="lib">{lib}</ul><p class="s">Picked from what Google fills in when you type "brush pile map", December 26, 2026.</p></section>
<h2>All {len(P)} lakes</h2>{''.join(f'<section class="st"><h3>{s}</h3><ul class="bpl">'+''.join(f'<li><a href="{x["sl"]}.html">{e(x["nm"])}</a><span>{x["n"]:,}</span></li>' for x in sorted((x for x in P if x["s"]==s),key=lambda x:-x["n"]))+'</ul></section>' for s in S)}
<p id="no" hidden>No page for that one yet. The full set has {K} lakes, so <a href="{BUY}">check the list there</a>.</p>{buybox(N,K,f'All {N:,} spots in one download')}<p><a href="how-to-load.html">How to load them on your graph</a></p>
<script>{{const q=document.getElementById("q"),no=document.getElementById("no");q.oninput=()=>{{const v=q.value.toLowerCase().trim();let any=0;document.querySelectorAll(".st").forEach(s=>{{const sn=s.querySelector("h3").textContent.toLowerCase();let n=0;s.querySelectorAll("li").forEach(l=>{{const ok=!v||sn.includes(v)||l.textContent.toLowerCase().includes(v);l.hidden=!ok;l.style.display=ok?"":"none";n+=ok}});s.hidden=!n;any+=n}});no.hidden=!!any;document.getElementById("lib").hidden=!!v}}}}</script>'''
    page('index.html','Free Brush Pile Maps by Lake: AR, GA, KY, NC, OK, SC, TN',f'Brush pile and fish attractor maps for {len(P)} lakes in Arkansas, Georgia, Kentucky, North Carolina, Oklahoma, South Carolina and Tennessee. Free PDFs with GPS spots.',idx,[crumb(),{"@type":"ItemList","itemListElement":[{"@type":"ListItem","position":i+1,"name":x['nm'],"url":B+f'brush/{x["sl"]}.html'} for i,x in enumerate(P)]}])
    MAP.extend(B+f"brush/pdf/{t['slug']}-brush-pile-map.pdf" for t in TEN)
    p=D+'sitemap.xml';s=re.sub(rf'<url><loc>{re.escape(B)}brush/.*?</url>\n','',open(p,encoding='utf8').read(),flags=re.S);open(p,'w',encoding='utf8').write(s.replace('</urlset>',''.join(f'<url><loc>{u}</loc><lastmod>{DAY}</lastmod></url>\n' for u in MAP)+'</urlset>'))
    p=D+'lakes/index.html';s=re.sub(r'<!--brush-->.*?<!--/brush-->','',open(p,encoding='utf8').read(),flags=re.S);k='</main>';assert s.count(k)==1;open(p,'w',encoding='utf8').write(s.replace(k,f'<!--brush--><h2>Fishing outside Kansas?</h2><a class="td" href="../brush/"><img src="../brush/img/card.webp" alt="" width="96" height="96" style="object-fit:cover" loading="lazy"><span><b>Free brush pile maps</b><i>Public fish attractors on {len(P)} lakes in 7 states. Print one or open it on your phone.</i><u>Find a lake</u></span></a><!--/brush-->'+k))
    p=D+'index.html';h=re.sub(r'<!--brush-->.*?<!--/brush-->','',open(p,encoding='utf8').read(),flags=re.S);k='<p class="two2">';assert h.count(k)==1;eu=next(x for x in P if x['l']=='Eufaula Lake' and x['s']=='Oklahoma')
    from PIL import Image
    Image.open(OUT+eu['im']).convert('RGB').crop((240,10,960,730)).resize((240,240),Image.LANCZOS).save(OUT+'img/card.webp',quality=86)
    open(p,'w',encoding='utf8').write(h.replace(k,f'<!--brush--><a class="td" href="brush/"><img src="brush/img/card.webp" alt="" width="96" height="96" style="object-fit:cover"><span><b>Free brush pile maps</b><i>Lake Eufaula, Kentucky Lake, Lanier and more, with GPS.</i><u>Get your lake</u></span></a><!--/brush-->'+k))
    print(len(P),'lake pages',len(MAP),'pages in all')
if __name__=='__main__':main(sys.argv[1],sys.argv[2])
