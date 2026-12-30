"""How warm is my lake? Free pages: normal water temperature for a lake, and when crappie spawn in a state. They lead to First to 60 on Gumroad.
   python3 tools/temp_pages.py /path/to/warm     then tools/bottom_bar.py
warm/ holds lakes.py and raw/*-stats.json, made from the USGS data by the scripts in tools/warm/."""
import sys,os,json,re,shutil,datetime as D,math,collections,html
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));DOC=R+'/docs/';sys.path.insert(0,R+'/tools')
import boxes,brush_pages as bp
OUT=DOC+'temp/';B=bp.B;BUY='https://fishflores3.gumroad.com/l/first-to-60';e=bp.e;DAY=D.date.today().isoformat();MAP=[];Y=2027
day=lambda q:D.date(Y,1,1)+D.timedelta(q-1);f=lambda q:day(q).strftime('%B %-d');fs=lambda q:day(q).strftime('%b %-d')
MN='January February March April May June July August September October November December'.split();ME=[0,31,59,90,120,151,181,212,243,273,304,334,365]
CRAP='TX OK KS MO AR LA MS AL GA SC NC TN KY VA IL IN OH NE IA MI MN WI PA NY NM CO MD WV'.split()
CSS='''<style>.now{background:#1d1f18;border-radius:4px;padding:18px 22px 16px;margin:22px 0 8px;max-width:760px;display:flex;flex-wrap:wrap;gap:6px 22px;align-items:baseline}.now b{font:700 clamp(46.4px,12vw,67.2px)/1.04 Helvetica Neue,Helvetica,Arial,sans-serif;letter-spacing:-.02em;color:var(--sun)}.now span{font-size:19px;line-height:1.35;flex:1 1 220px}.ch{display:block;width:100%;max-width:680px;height:auto;margin:22px 0 4px}.ch text{font:600 13px Inter,system-ui,sans-serif;fill:#c8c6ba}.ch .t{fill:#ffffff;font-weight:700}
.bt{border-collapse:collapse;width:100%;max-width:700px}.bt td,.bt th{border-top:1px solid var(--line);padding:9px 12px 9px 0;text-align:left;vertical-align:top}.bt td:nth-child(n+2){white-space:nowrap;font-variant-numeric:tabular-nums}@media(max-width:640px){.bt{font-size:15.5px}.bt td,.bt th{padding-right:8px}}
.sale{background:#1d1f18;border-radius:4px;padding:20px 22px 14px;margin:34px 0;max-width:760px}.sale h2{margin:0 0 8px}.find{width:100%;max-width:520px;font:inherit;padding:13px 14px;border-radius:4px;border:1px solid var(--line);background:#24261f;color:var(--ink)}.bpl{list-style:none;padding:0;columns:2 300px;max-width:860px}.bpl li{break-inside:avoid;padding:9px 0;border-top:1px solid var(--line);display:flex;justify-content:space-between;gap:12px}.bpl span{color:var(--mid);white-space:nowrap}</style>'''
def page(fn,title,desc,body,ld):
    u=B+'temp/'+('' if fn=='index.html' else fn);MAP.append(u)
    open(OUT+fn,'w',encoding='utf8').write(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{u}"><meta name="robots" content="index,follow,max-image-preview:large"><meta name="theme-color" content="#10110d">
<meta property="og:site_name" content="Flores Fishing"><meta property="og:type" content="website"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{u}"><meta property="og:image" content="{B}temp/card.jpg"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../favicon.png"><link rel="apple-touch-icon" href="../icon-180.png"><link rel="stylesheet" href="../site.css">{CSS}<script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@graph":ld},separators=(",",":")).replace("<",chr(92)+"u003c")}</script></head><body>
{bp.NAV}<main>{body}</main>
{boxes.FOOT('../')}</body></html>
''')
crumb=lambda *x:{"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":i+1,"name":n,"item":B+u} for i,(n,u) in enumerate((('Flores Fishing',''),('Lake temperatures','temp/'))+x)]}
faq=lambda qa:{"@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in qa]}
def chart(r):
    W,H,L,T,Bm=430,250,36,12,26;lo0,hi0=30,95;X=lambda i:L+(W-L-10)*i/364;Yy=lambda v:T+(H-T-Bm)*(hi0-v)/(hi0-lo0);S=range(0,365,4)
    band='M'+'L'.join(f'{X(i):.1f} {Yy(r["hi"][i]):.1f}' for i in S)+'L'+'L'.join(f'{X(i):.1f} {Yy(r["lo"][i]):.1f}' for i in reversed(S))+'Z';line='M'+'L'.join(f'{X(i):.1f} {Yy(r["cl"][i]):.1f}' for i in S)
    g=''.join(f'<line x1="{L}" x2="{W-10}" y1="{Yy(v):.0f}" y2="{Yy(v):.0f}" stroke="#383b30" stroke-width="1"/><text x="{L-8}" y="{Yy(v)+5:.0f}" text-anchor="end"{" class=t" if v==60 else ""}>{v}°</text>' for v in(40,50,60,70,80,90))
    m=''.join(f'<text x="{X((ME[k]+ME[k+1])/2):.0f}" y="{H-8}" text-anchor="middle">{MN[k][0]}</text>' for k in range(12))
    return f'<svg class="ch" viewBox="0 0 {W} {H}" role="img" aria-label="Normal water temperature through the year on {e(r["name"])}">{g}{m}<path d="{band}" fill="#2f6f93" opacity=".55"/><path d="{line}" fill="none" stroke="#ffd21f" stroke-width="3" stroke-linejoin="round"/><line id="tl" x1="0" x2="0" y1="{T}" y2="{H-Bm}" stroke="#ffffff" stroke-width="2" visibility="hidden"/></svg>'
# the state books and the sheet are free on the site. No prices on these pages at all. (Ernesto, December 26, 2026)
def book(names):return '<p>'+''.join(f'<a class="btn{" q" if i else ""}" href="../books/{bp.slug(x)}.pdf">{x} book, free PDF</a>' for i,x in enumerate(names))+'</p>'
SRC='''<h2>Where this comes from</h2><div class="col"><p>These are normal temperatures for the top of the water, from 30 years, 1991 to 2020. They come from a U.S. Geological Survey computer model, not a thermometer in this lake. We checked it against real spring readings on 1,433 big lakes. Half the time it was within 2 degrees, and 9 times out of 10 it was within 6.</p><p>The backs of shallow coves warm up first. The deep end by the dam goes last. Lakes that cool a power plant run warmer than this says.</p><p class="s"><a href="https://doi.org/10.5066/P9CEMS0M">USGS data, Willard and others, 2022</a>. They didn't make or approve this page. Ice, wind and cold water can kill you, so don't use this to decide if it's safe to get in.</p></div>'''
fit=lambda m,*t:next((x for x in t if len(x)<=m),t[-1])   # the first one short enough for Google to show whole
def warm(u,t):
    v=u[str(t)]
    return 'Rarely' if v is None else 'Over it most winters' if v[0]<=4 else f'{fs(v[0])}'
def left(u):
    """the normal day it hits 60 and 65, for the count down in docs/ff.js"""
    a,b=u['60'],u['65'];return '' if not a or a[0]<=4 else f' data-d60="{day(a[0]):%m-%d}"'+(f' data-d65="{day(b[0]):%m-%d}"' if b else '')
def rng(u,t):
    v=u[str(t)];return '' if v is None or v[0]<=4 else f"{'January' if v[1]<=4 else fs(v[1])} to {fs(v[2])}"
def main(src):
    os.chdir(src);sys.path.insert(0,src);import lakes;LP=json.load(open(R+'/data/lake_points.json'))
    A=lakes.load();K=[r for r in A if r['ac']>=500 or 'KS' in r['sts']];N=len(K);os.makedirs(OUT,exist_ok=True)
    for x in os.listdir(OUT):os.remove(OUT+x)
    BK=DOC+'books/';shutil.rmtree(BK,ignore_errors=True);os.makedirs(BK);BOOKS=[]
    for x in sorted(os.listdir('book')):
        if x.endswith('.pdf'):BOOKS.append(x[len('First to 60 '):-4]);shutil.copy('book/'+x,BK+bp.slug(BOOKS[-1])+'.pdf')
        else:shutil.copy('book/'+x,BK+'every-lake.xlsx')
    for x in('card.jpg','us.webp'):shutil.copy('ship/'+x,OUT+x)
    bl={}
    for x in os.listdir(DOC+'brush'):
        if x.endswith('.html'):bl[x[:-5]]=1
    P=[r for r in K if r['ac']>=2500 or 'KS' in r['sts'] or (bp.slug(r['name']) in bl and r['ac']>=700)]
    dup=collections.Counter(bp.slug(r['name']) for r in P)
    for r in P:r['sl']=bp.slug(r['name'])+('-'+bp.slug(lakes.ST[r['sts'][0]]) if dup[bp.slug(r['name'])]>1 else '')
    un=set(os.listdir(DOC+'under')) if os.path.exists(DOC+'under') else set();by=collections.defaultdict(list)
    for r in P:
        for s in r['sts']:by[s].append(r)
    spr=[s for s in CRAP if len([r for r in K if s in r['sts'] and r['up']['60'] and r['up']['60'][0]>4])>=8]
    for r in P:
        n,u=r['name'],r['up'];S=[lakes.ST[s] for s in r['sts']];st=' and '.join(S);mo=[(round(sum(r[k][a:b])/(b-a))) for a,b in zip(ME,ME[1:]) for k in('cl','lo','hi')];mo=[mo[i:i+3] for i in range(0,36,3)];hot=max(range(365),key=lambda i:r['cl'][i]);cold=min(range(365),key=lambda i:r['cl'][i]);q=u['60'];sl=r['sl']
        w=(f"Crappie start spawning when the water gets to the mid 50s, and most of them are on beds in the low to mid 60s. In a normal year {n} gets to 55 "+('before the end of winter' if u['55'] and u['55'][0]<=4 else 'about '+f(u['55'][0]))+f" and to 65 about {f(u['65'][0])}." if u['55'] and u['65'] and u['65'][0]>4 else '')
        ck=w and not set(r['sts'])&{'MT','ID','WY','UT','NV','OR','WA','FL'}
        a1=f"The top of the water on {n} is normally about {mo[0][0]} degrees in January, {mo[3][0]} in April, {mo[6][0]} in July and {mo[9][0]} in October."
        near=sorted((x for x in P if x is not r),key=lambda x:math.hypot((x['x']-r['x'])*.8,x['y']-r['y']))[:6]
        ex=[];lvl=bool((LP.get('temp/'+sl) or {}).get('g'))
        # links to the brush map, the old map and the 3D lake go on top, from all_lakes.py. It matches them by name and state.
        sg=next((s for s in r['sts'] if s in spr),None)
        body=f'''<p class="crumb"><a href="./">Lake temperatures</a> / {e(st)}</p><h1 class="t">{e(n)} {'water level and temperature' if lvl else 'water temperature'}</h1><p class="lead">{"Today's level, the wind and rain, and when the water warms up." if lvl else "What's normal through the year, and when it warms up."}</p>
<div class="now"><b id="nb">{mo[D.date.today().month-1][0]}°</b><span id="nt">is about normal for {MN[D.date.today().month-1]}. This isn't a live reading.</span></div>
{f'<p class="cd"{left(u)}>Normally hits 60° about {f(q[0])}.</p>' if left(u) else ''}
{chart(r)}<p class="s">The line is normal. The blue is where it lands 8 years out of 10.</p>
<h2>When it warms up</h2><table class="bt"><tr><th>Gets to</th><th>Normally</th><th>Early to late year</th></tr>{''.join(f'<tr><td><b>{t}°</b></td><td>{warm(u,t)}</td><td>{rng(u,t)}</td></tr>' for t in(50,55,60,65,70))}</table>
{f"<h2>When do crappie spawn on {e(n)}?</h2><div class=col><p>{e(w)} Day length, muddy water and cold fronts move it around too.</p></div>" if ck else ''}
<h2>Month by month</h2><table class="bt"><tr><th>Month</th><th>Normal</th><th>Cool year</th><th>Warm year</th></tr>{''.join(f'<tr><td>{MN[i]}</td><td>{a}°</td><td>{l}°</td><td>{h}°</td></tr>' for i,(a,l,h) in enumerate(mo))}</table><p class="s">It's normally warmest around {f(hot+1)} and coldest around {f(cold+1)}.</p>
<h2>Every lake in {e(' and '.join(S))}</h2><p>When each one warms up, Saturday by Saturday for spring 2027.</p>{book(S)}
<h2>More on this one</h2><ul class="k"><li>In {e(st)}</li>{''.join(f'<li>{x}</li>' for x in ex)}{f'<li><a href="crappie-spawn-{bp.slug(lakes.ST[sg])}.html">When crappie spawn in {lakes.ST[sg]}, lake by lake</a></li>' if sg else ''}</ul>
<h2>Lakes close by</h2><ul class="bpl">{''.join(f'<li><a href="{x["sl"]}.html">{e(x["name"])}</a><span>{"60° "+fs(x["up"]["60"][0]) if x["up"]["60"] and x["up"]["60"][0]>4 else ""}</span></li>' for x in near)}</ul>{SRC}
<script>{{const c={json.dumps([round(r['cl'][i]) for i in range(0,365,5)],separators=(',',':'))},d=new Date(),n=Math.min(364,Math.floor((Date.UTC(d.getFullYear(),d.getMonth(),d.getDate())-Date.UTC(d.getFullYear(),0,1))/864e5));document.getElementById("nb").textContent=c[Math.min(72,Math.round(n/5))]+"°";document.getElementById("nt").textContent="is about normal for "+d.toLocaleDateString("en-US",{{month:"long",day:"numeric"}})+". This isn't a live reading.";const l=document.getElementById("tl"),x=36+384*n/364;l.setAttribute("x1",x);l.setAttribute("x2",x);l.setAttribute("visibility","visible")}}</script>'''
        qa=[(f'What is the water temperature of {n}?',a1+' These are normal temperatures, not a live reading.')]
        if ck:qa.append((f'When do crappie spawn on {n}?',w))
        ab=', '.join(r['sts']);jan=f'{mo[0][0]} degrees in January, {mo[3][0]} in April, {mo[6][0]} in July, {mo[9][0]} in October.'
        page(sl+'.html',fit(60,f'{n} Water Level Today, Wind, Temperature ({ab})',f'{n} Water Level Today and Temperature ({ab})',f'{n} Water Level Today ({ab})',f'{n} Water Level ({ab})') if lvl else fit(60,f'{n} Water Temperature by Month, {" and ".join(r["sts"])}',f'{n} Water Temperature, {ab}'),fit(155,f'{n} water level right now, with wind and rain. The water is normally {jan}',f'{n} water level right now. The water is normally {jan}') if lvl else fit(155,f'Normal water temperature on {n}: {jan} See when it hits 50, 55, 60 and 65.',f'Normal water temperature on {n}: {jan}'),body,[crumb((n,f'temp/{sl}.html')),faq(qa)])
    for s in spr:
        n=lakes.ST[s];L=[r for r in K if s in r['sts'] and r['up']['55'] and r['up']['60'] and r['up']['65'] and r['up']['60'][0]>4];part=s in PART
        v55=sorted(max(1,r['up']['55'][0]) for r in L);v65=sorted(r['up']['65'][0] for r in L);a,b=v55[int(.08*len(v55))],v55[min(len(v55)-1,int(.92*len(v55)))];c,d=v65[int(.08*len(v65))],v65[min(len(v65)-1,int(.92*len(v65)))]
        soft=lambda q:(lambda x:('early ' if x.day<=10 else 'mid ' if x.day<=20 else 'late ')+x.strftime('%B'))(day(q))
        lead=f"It starts in {'the middle of winter' if a<=4 else soft(a)} on the warmest lakes and {soft(b)} on the coldest. Most of it is over by {soft(d)}."
        big=sorted(L,key=lambda r:-r['ac'])[:40];big.sort(key=lambda r:r['up']['60'][0])
        lk=lambda r:f'<a href="{r["sl"]}.html">{e(r["name"])}</a>' if 'sl' in r else e(r['name'])
        body=f'''<p class="crumb"><a href="./">Lake temperatures</a> / {n}</p><h1 class="t">When do crappie spawn in {n}?</h1><p class="lead">{lead}</p>
<div class="col"><p>Crappie start when the water gets to the mid 50s. Most of them are on beds in the low to mid 60s, and it winds down in the low 70s. So the date depends on your lake.</p></div>
<h2>Lake by lake</h2><p>These are normal dates{'' if len(L)<=40 else f' for the 40 biggest lakes'}, with the first ones to warm up on top.</p><table class="bt"><tr><th>Lake</th><th>Starts, 55°</th><th>Going good, 60°</th><th>65°</th></tr>{''.join(f"<tr><td>{lk(r)}</td><td>{'All winter' if r['up']['55'][0]<=4 else fs(r['up']['55'][0])}</td><td><b>{fs(r['up']['60'][0])}</b></td><td>{fs(r['up']['65'][0])}</td></tr>" for r in big)}</table>{f'<p class="s">{part}</p>' if part else ''}
<h2>Take it with you</h2><p>Every big lake in {n}, Saturday by Saturday for spring 2027.</p>{book([n])}
<h2>What moves the date</h2><ul class="k"><li><b>The kind of spring.</b> An early or late year can move it a week or two.</li><li><b>Where you are on the lake.</b> The backs of shallow, muddy coves go first. Clear, deep water by the dam goes last.</li><li><b>Black crappie usually go a little before white crappie.</b></li><li><b>Cold fronts.</b> They'll back off for a few days and come right back.</li></ul>
<p class="s">Spawning temperatures: <a href="https://mdc.mo.gov/node/245974">Missouri Department of Conservation</a>.</p>{SRC}'''
        page(f'crappie-spawn-{bp.slug(n)}.html',fit(60,f'When Do Crappie Spawn in {n}? 2027 Dates, {min(40,len(L))} Lakes',f'When Do Crappie Spawn in {n}? 2027 Dates by Lake',f'When Do Crappie Spawn in {n}? 2027 Dates'),fit(155,f"When do crappie spawn in {n}? {'Mid winter' if a<=4 else soft(a).capitalize()} on the warmest lakes to {soft(b)} on the coldest. {min(40,len(L))} lakes, from 30 years of USGS water temps.",f"{'Mid winter' if a<=4 else soft(a).capitalize()} on the warmest lakes to {soft(b)} on the coldest. {min(40,len(L))} {n} lakes, from 30 years of USGS water temps."),body,[crumb((f'Crappie spawn in {n}',f'temp/crappie-spawn-{bp.slug(n)}.html')),faq([(f'When do crappie spawn in {n}?',lead+' Crappie start when the water gets to the mid 50s and most are on beds in the low to mid 60s.')])])
    sts=sorted({s for r in P for s in r['sts']},key=lambda s:lakes.ST[s])
    idx=f'''<h1 class="t">Crappie, lake by lake</h1><p class="lead">Crappie move shallow to spawn when the water warms into the mid 50s and low 60s. That date is different on every lake. Pick your state, then your lake.</p><p><label class="s" for="q">Know your lake already?</label><br><input class="find" id="q" placeholder="Type a lake or a state" autocomplete="off"></p>
<section id="cs" class="hub"><h2>Pick your state</h2><p>You'll see every big lake there, with the normal date it gets started (55°), gets going (60°) and winds down (65°).</p><ul class="chips">{''.join(f'<li><a href="crappie-spawn-{bp.slug(lakes.ST[s])}.html">{lakes.ST[s]}</a></li>' for s in sorted(spr,key=lambda s:lakes.ST[s]))}</ul>
<div class="gs"><div class="gc"><h3>Brush piles near you</h3><p>Public brush piles and fish attractors, with GPS, on 121 lakes in AR, GA, KY, NC, OK, SC and TN. Free, no sign up.</p><a href="../brush/">Open the brush pile maps</a></div><div class="gc"><h3>Fishing Kansas?</h3><a href="crappie-spawn-kansas.html">When Kansas lakes warm up</a><a href="../best/crappie-lakes-in-kansas.html">Best crappie lakes, by the state's 2026 count</a><!-- Ernesto's hold, December 29, 2026: <a href="../drain/">See a Kansas lake with the water let out</a> --></div><div class="gc"><h3>Crappie gear that works</h3><p>A short list of plain crappie basics.</p><a href="../gear.html#crappie">See the list</a></div></div>
<h2>When it hits 60, coast to coast</h2><img src="us.webp" alt="Map of the lower 48 with every lake colored by when it normally hits 60 degrees, red in January down south to purple in June up north" width="1400" height="886" style="display:block;width:100%;max-width:860px;height:auto;margin:26px 0 6px"><p class="s">{N:,} lakes, colored by when they normally hit 60. Red is January. Yellow is April. Purple is June.</p></section>
<h2>{len(P):,} lakes</h2>{''.join(f'<section class="st"><h3>{lakes.ST[s]}</h3><ul class="bpl">'+''.join(f'<li{left(r["up"])}><a href="{r["sl"]}.html">{e(r["name"])}</a></li>' for r in sorted(by[s],key=lambda r:r["name"].replace("Lake ","",1) if r["name"].startswith("Lake ") else r["name"]))+'</ul></section>' for s in sts)}<p id="no" hidden>I don\'t have a page for that one. It might be in the <a href="../books/every-lake.xlsx">spreadsheet</a>, which has {N:,}.</p><h2>Print it or sort it</h2><p>Each state has a short book: every lake, when it warms up, Saturday by Saturday for spring 2027. The spreadsheet has all {N:,} lakes. They\'re free.</p><p><a class="btn" href="../books/every-lake.xlsx" download>Every lake, spreadsheet</a></p><ul class="bpl">{''.join(f'<li><a href="../books/{bp.slug(x)}.pdf">{x}</a></li>' for x in BOOKS)}</ul>{SRC}
<script>{{const q=document.getElementById("q"),no=document.getElementById("no");q.oninput=()=>{{const v=q.value.toLowerCase().trim();let any=0;document.querySelectorAll(".st").forEach(s=>{{const sn=s.querySelector("h3").textContent.toLowerCase();let n=0;s.querySelectorAll("li").forEach(l=>{{const ok=!v||sn.includes(v)||l.textContent.toLowerCase().includes(v);l.style.display=ok?"":"none";n+=ok}});s.hidden=!n;any+=n}});no.hidden=!!any;document.getElementById("cs").hidden=!!v}}}}</script>'''
    page('index.html',f'Crappie Spawn 2027: 55–65°F Dates for {N:,} U.S. Lakes','When do crappie spawn on your lake? Normal 2027 dates every lake hits 55, 60 and 65°F, from 30 years of USGS model data (1991–2020). Free.',idx,[crumb()])
    p=DOC+'sitemap.xml';s=re.sub(rf'<url><loc>{re.escape(B)}temp/.*?</url>\n','',open(p,encoding='utf8').read(),flags=re.S);open(p,'w',encoding='utf8').write(s.replace('</urlset>',''.join(f'<url><loc>{u}</loc><lastmod>{DAY}</lastmod></url>\n' for u in MAP)+'</urlset>'))
    p=DOC+'index.html';h=re.sub(r'<!--temp-->.*?<!--/temp-->','',open(p,encoding='utf8').read(),flags=re.S);k='<!--brush-->';assert h.count(k)==1 or '<!--home-->' in h
    from PIL import Image
    Image.open('ship/us.png').convert('RGB').crop((590,330,1090,830)).resize((240,240),Image.LANCZOS).save(OUT+'tile.webp',quality=86)
    open(p,'w',encoding='utf8').write(h.replace(k,f'<!--temp--><a class="td" href="temp/"><img src="temp/tile.webp" alt="" width="96" height="96" style="object-fit:cover"><span><b>How warm is your lake?</b><i>What\'s normal today and when it hits 60, on {len(P):,} lakes.</i><u>Check yours</u></span></a><!--/temp-->'+k))
    print(len(P),'lake pages',len(spr),'state pages',len(MAP),'in all',N,'lakes in the product')
_p='Only lakes south of about 40 degrees north are in here for now, so the top end of the state is missing.'
PART=dict(IL=_p,IN=_p,OH=_p) if not os.path.exists('/home/claude/warm/raw/n-stats.json') else {}
if __name__=='__main__':main(os.path.abspath(sys.argv[1]))
