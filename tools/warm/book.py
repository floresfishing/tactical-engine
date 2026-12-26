"""First to 60: one short book per state, and a sheet with every lake."""
import json,lakes,datetime as D,html,os,base64,math,collections,sys
from playwright.sync_api import sync_playwright
from shapely.geometry import shape
FD='/home/claude/spots/node_modules/@fontsource/archivo/files/archivo-latin-%d-normal.woff2'
F=''.join(f"@font-face{{font-family:A;font-weight:{w};src:url(data:font/woff2;base64,{base64.b64encode(open(FD%w,'rb').read()).decode()})}}" for w in(500,700,800,900) if os.path.exists(FD%w))
e=html.escape;Y=2027;day=lambda q:D.date(Y,1,1)+D.timedelta(q-1);f=lambda q:day(q).strftime('%b %-d')
def when(v,i=0):return 'rarely' if v is None else 'all winter' if v[i]<=4 else f(v[i])
COL=['#d9480f','#f08c00','#e0b100','#5c9e31','#1c7fb6','#4a3fa0']
G={x['properties']['STUSAB']:shape(x['geometry']) for x in json.load(open('states.json'))['features']}
CSS=F+'''@page{size:8.5in 11in;margin:.55in .6in .6in}*{box-sizing:border-box;margin:0}body{font:500 11.5pt/1.36 A;color:#16202a}h1{font:900 64pt/.88 A;letter-spacing:-.045em;margin:2pt 0 8pt}h2{font:900 25pt/1 A;letter-spacing:-.025em;margin:0 0 7pt}.k{font:800 13pt/1 A;color:#d9480f}.s{font:700 15pt/1.25 A;margin-bottom:10pt}p{margin-bottom:7pt}.n{font-size:9.5pt;color:#51606d;line-height:1.35}.pb{break-before:page}
table{width:100%;border-collapse:collapse}th{font:800 9pt/1.1 A;text-align:left;border-bottom:1.6pt solid #16202a;padding:0 5pt 4pt 0;vertical-align:bottom}td{padding:3.6pt 5pt 3.6pt 0;border-bottom:.6pt solid #ccd4db;font-size:10pt;white-space:nowrap}td:first-child{white-space:normal;font-weight:700}td.b{font-weight:900}td.r,th.r{text-align:right;padding-right:12pt}tr{break-inside:avoid}thead{display:table-header-group}
.two{display:grid;grid-template-columns:1fr 1fr;gap:26pt}.d{display:inline-block;width:9pt;height:9pt;border-radius:50%;margin-right:5pt;vertical-align:-1pt}.lg{display:flex;flex-wrap:wrap;gap:3pt 15pt;font:700 10pt/1.3 A;margin:4pt 0 12pt}.w{break-inside:avoid;display:grid;grid-template-columns:84pt 1fr;gap:12pt;border-top:.8pt solid #aab4bd;padding:6pt 0 5pt}.w b{font:900 16pt/1 A;letter-spacing:-.02em}.w p{margin:0;font-size:10.5pt;line-height:1.3}ul{padding-left:14pt}li{margin-bottom:5pt}'''
def bins(L):
    v=sorted(r['up']['60'][0] for r in L if r['up']['60'] and r['up']['60'][0]>4)
    if not v:return []
    a,b=v[int(.02*len(v))],v[min(len(v)-1,int(.98*len(v)))];n=6 if b-a>=30 else max(2,(b-a)//6+1);st=max(1,math.ceil((b-a+1)/n));return [(a+i*st,a+(i+1)*st-1) for i in range(n)]
def color(r,B):
    u=r['up']['60']
    if u is None:return '#8b98a3'
    if u[0]<=4:return '#a01313'
    for i,(a,b) in enumerate(B):
        if u[0]<=b:return COL[round(i*(5/(max(len(B)-1,1))))]
    return COL[-1]
def smap(st,L,B,w=700,h=370):
    g=G[st].simplify(.012);x0,y0,x1,y1=g.bounds;k=math.cos(math.radians((y0+y1)/2));z=min(w/((x1-x0)*k),h/(y1-y0));W=(x1-x0)*k*z;H=(y1-y0)*z;P=lambda x,y:((x-x0)*k*z,(y1-y)*z)
    d=''.join('M'+'L'.join('%.1f %.1f'%P(*c) for c in p.exterior.coords)+'Z' for p in (g.geoms if hasattr(g,'geoms') else [g]))
    big=max(r['ac'] for r in L);dots=''.join('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="#fff" stroke-width=".9"/>'%(*P(r['x'],r['y']),2.6+7*math.sqrt(min(r['ac'],40000)/40000),color(r,B)) for r in sorted(L,key=lambda r:-r['ac']))
    return f'<svg viewBox="-6 -6 {W+12:.0f} {H+12:.0f}" style="display:block;width:{min(100,100*(W+12)/712):.0f}%;max-height:3.75in"><path d="{d}" fill="#eef2f5" stroke="#8b98a3" stroke-width="1.2" stroke-linejoin="round"/>{dots}</svg>'
FISH=(('Walleye start','45 to 50°'),('White bass head up the creeks','55 to 60°'),('Crappie start','mid 50s'),('Largemouth start making beds','60°'),('Most crappie are on beds','low to mid 60s'),('Bluegill start','70°'),('Channel catfish','75°'))
def book(st,L):
    name=lakes.ST[st];n=len(L);B=bins(L);T=[r for r in L if r['up']['60'] and r['up']['60'][0]>4];big=[r for r in T if r['ac']>=1000] or T;win=[r for r in L if r['up']['60'] and r['up']['60'][0]<=4]
    leg=''.join(f'<span><i class=d style="background:{COL[round(i*(5/(max(len(B)-1,1))))]}"></i>{f(a)} to {f(b)}</span>' for i,(a,b) in enumerate(B))+('<span><i class=d style="background:#a01313"></i>Stays over 60</span>' if win else '')+('<span><i class=d style="background:#8b98a3"></i>Rarely gets there early</span>' if any(r['up']['60'] is None for r in L) else '')
    first=sorted(big,key=lambda r:(r['up']['60'][0],-r['ac']))[:10]
    h=f'''<meta charset=utf8><title>First to 60: {name}</title><style>{CSS}</style><p class=k>First to 60</p><h1 style="font-size:{64 if len(name)<11 else 50}pt">{name}</h1><p class=s>When {n:,} lakes normally warm up, so you can pick one that's ready.</p>{smap(st,L,B)}<p style="margin:9pt 0 2pt;font-weight:800">Normally hits 60 degrees</p><div class=lg>{leg}</div>
<div class=two><div>{'<h2 style="font-size:19pt">First ten to 60</h2><table>'+''.join(f'<tr><td>{e(r["name"])}<td class=b style="text-align:right">{f(r["up"]["60"][0])}' for r in first)+'</table>' if first else '<h2 style="font-size:19pt">Warm all year</h2><p>Lakes here normally stay over 60 all winter.</p>'}</div><div><h2 style="font-size:19pt">How to use it</h2><ul><li><b>This weekend:</b> go to the Saturday pages and see what just hit 60.</li><li><b>Your lake:</b> find it in the back. It's A to Z.</li><li><b>Early or late year?</b> Check your lake against the normal date. If it's a week behind, the rest probably are too.</li></ul></div></div>'''
    if T:
        wk=collections.defaultdict(list)
        for r in T:
            d=day(r['up']['60'][0]);s=d+D.timedelta((5-d.weekday())%7);wk[s].append(r)
        h+='<div class=pb></div><h2>Saturday by Saturday, spring 2027</h2><p>Each lake shows up once, on the first Saturday after it normally hits 60.</p>'
        for s in sorted(wk):
            v=sorted(wk[s],key=lambda r:-r['ac']);sh=v[:12];h+=f'<div class=w><b>{s.strftime("%b %-d")}</b><p>{", ".join(e(r["name"]) for r in sh)}{f", and {len(v)-12} smaller {'one' if len(v)==13 else 'ones'}" if len(v)>12 else ""}</p></div>'
    h+='<div class=pb></div><h2>Every lake, A to Z</h2><p>These are normal dates. In one year out of ten a lake hits 60 before the early date, and in one out of ten it’s after the late date.</p><table><thead><tr><th>Lake<th class=r>Acres<th>50°<th>55°<th>60°<th>60° early, late<th>65°<th>70°<th>Hottest<th>Back to 60°</thead>'
    key=lambda r:(r['name'][5:] if r['name'].startswith('Lake ') else r['name']).lower()
    for r in sorted(L,key=key):
        u=r['up'];q=u['60'];rg='' if q is None or q[0]<=4 else (('Jan' if q[1]<=4 else f(q[1]))+' to '+f(q[2]));h+=f'<tr><td>{e(r["name"])}<td class=r>{r["ac"]:,}<td>{when(u["50"])}<td>{when(u["55"])}<td class=b>{when(q)}<td>{rg}<td>{when(u["65"])}<td>{when(u["70"])}<td>{round(max(r["cl"]))}°<td>{"never" if r["dn"]["60"] is None and q and q[0]<=4 else "" if r["dn"]["60"] is None else f(r["dn"]["60"][0])}'
    h+=f'''</table><div style="break-inside:avoid;margin-top:26pt"><h2>What the fish do</h2><table style="max-width:4.6in">{''.join(f'<tr><td>{a}<td class=b>{b}' for a,b in FISH)}</table><p class=n style="margin-top:7pt">Crappie: Missouri Department of Conservation. Largemouth: Wisconsin DNR. The rest: Texas Parks and Wildlife. Day length, muddy water and cold fronts move fish too, so this gets you close and the fish decide the rest.</p></div>
<div style="break-inside:avoid;margin-top:20pt"><h2>Straight talk</h2><ul><li><b>These aren't live readings.</b> They're what's normal, from 30 years, 1991 to 2020.</li><li><b>The numbers come from a U.S. Geological Survey computer model</b> of the top of the water on 185,549 lakes. We checked it against real readings between 50 and 70 degrees in spring on 1,433 lakes over 500 acres. Half the time it was within 2 degrees, and 9 times out of 10 it was within 6.</li><li><b>Two degrees is about four or five days in spring.</b> Treat every date as "about."</li><li><b>It's one number for a whole lake.</b> The backs of shallow coves warm up first, sometimes by a lot. The deep end by the dam goes last.</li><li><b>Power plant lakes run warmer</b> than this says.</li></ul><p class=n>Data: Willard and others, 2022, Daily surface temperature predictions for 185,549 U.S. lakes, USGS, doi.org/10.5066/P9CEMS0M. Lake names: USGS. They didn't make or approve this. Made by Flores Fishing with help from AI. floresfishing.github.io/tactical-engine</p></div>'''
    return h
FOOT='<div style="font:8pt Arial;width:100%;padding:0 .6in;color:#51606d;display:flex;justify-content:space-between"><span>First to 60</span><span class="pageNumber"></span></div>'
if __name__=='__main__':
    K=[r for r in lakes.load() if r['ac']>=500 or 'KS' in r['sts']];by=collections.defaultdict(list)
    for r in K:
        for s in r['sts']:by[s].append(r)
    os.makedirs('book',exist_ok=True);W=sys.argv[1:]
    with sync_playwright() as p:
        b=p.chromium.launch();q=b.new_page()
        for s in sorted(by):
            if W and s not in W:continue
            if len(by[s])<4:print('skip',s,len(by[s]));continue
            q.set_content(book(s,by[s]));q.wait_for_timeout(120);fn=f'book/First to 60 {lakes.ST[s]}.pdf';q.pdf(path=fn,prefer_css_page_size=True,print_background=True,display_header_footer=True,header_template='<span></span>',footer_template=FOOT);print(s,len(by[s]),os.path.getsize(fn)//1024,'KB',flush=True)
        b.close()
