"""What's under the lake: a phone-friendly list with GPS you can tap."""
import json,re,os,math,html,poster,cfg,sheets as S
from names import names
from pyproj import Transformer
from playwright.sync_api import sync_playwright
def px(slug,x0,y0,dpi,x,y):
    i=json.load(open(f'out/{slug}.json'));a,b,c,d=i['box'];return Transformer.from_crs(i['epsg'],4326,always_xy=True).transform(a+(x0+x/(22.2*dpi))*(c-a),d-(y0+y/(31.6*dpi))*(d-b))
F=lambda n,k,x0,y0,dpi,x,y:[n,k,'NC','',*[round(v,5) for v in px('fontana-lake',x0,y0,dpi,x,y)]]
READ={'fontana-lake':lambda:[F('Dorsey','Populated Place',0,.12,110,80,228),F('Ecola','Populated Place',0,.12,110,640,455),F('Collinwood','Populated Place',0,.12,110,968,288),F('Hyde Cemetery','Cemetery',0,.12,110,985,220),F('Bushnell','Populated Place',.5,.1,110,415,405),F('Forney','Populated Place',.5,.1,110,772,372),F('Judson','Populated Place',.5,.1,110,828,1050),F('Almond','Populated Place',.55,.36,95,522,655),F('Patterson Springs','Populated Place',.55,.36,95,705,380),F('Hyde Islands','Island',0,.12,110,840,245)]}
G=(('Towns',('Populated Place',)),('Ferries, fords and landings',('Crossing','Bridge')),('Islands and shoals',('Island','Bar','Rapids','Falls')),('Springs, ponds and swamps',('Spring','Lake','Swamp')),('Everything else',('Military','Church','School','Bend','Cliff','Building','Locale','Mine')))
def fr(slug,fx,fy):
    i=json.load(open(f'out/{slug}.json'));a,b,c,d=i['box'];return [round(v,5) for v in Transformer.from_crs(i['epsg'],4326,always_xy=True).transform(a+fx*(c-a),d-fy*(d-b))]
def near(c,dx,dy):
    import zoom
    i=json.load(open(f'out/{c["slug"]}.json'));x,y=zoom.spot(c);return [round(v,5) for v in Transformer.from_crs(i['epsg'],4326,always_xy=True).transform(x+dx,y+dy)]
def extra(c):
    s=c['slug']
    if s=='kentucky-lake':return [['Birmingham','Populated Place','KY','',*fr(s,.597,.4939)],['Birmingham Ferry','Crossing','KY','',*fr(s,.6616,.4834)],['Hillman Ferry','Crossing','KY','',*fr(s,.5938,.3986)],['Higgins Landing','Crossing','KY','',*fr(s,.7064,.5987)]]
    if s=='cherokee-lake':return [['Bean Station (the old town)','Populated Place','TN','',*near(c,-60,0)]]
    if s=='douglas-lake':return [['Shady Grove','Populated Place','TN','',*near(c,-284,40)]]
    return []
def places(c):
    if c['slug'] in READ:R=READ[c['slug']]()
    else:
        R=[r for r in names(c['lake']) if 'historical' in r[0] or r[1] in('Crossing','Island','Bar','Cemetery','Military','Church','School')]
    R=[r for r in R if r[1]!='Cemetery']+extra(c)
    out=[]
    for r in sorted(R):
        n=re.sub(r'\s*\(historical\)','',r[0]).strip()
        if any(o[0]==n and o[1]==r[1] and math.hypot((o[4]-r[4])*.8,o[5]-r[5])<.03 for o in out):continue
        out.append([n,*r[1:]])
    return [(t,[o for o in out if o[1] in k]) for t,k in G]
dm=lambda v,p,m:f'{p if v>=0 else m} {int(abs(v))}° {(abs(v)%1)*60:06.3f}′'
def make(c,b):
    P=[(t,L) for t,L in places(c) if L];n=sum(len(L) for _,L in P)
    if n<8:return 0
    src=('Read off the 1940 and 1941 maps by Flores Fishing.' if c['slug'] in READ else "Names and GPS come from the U.S. government's place name file (GNIS). We kept the ones that fall inside today's shoreline."+(' A few were read off the old map.' if extra(c) else ''))
    h=f'''<meta charset=utf8><style>{poster.CSS}@page{{size:8.5in 11in;margin:.6in .65in .65in}}*{{box-sizing:border-box;margin:0}}body{{font:500 13.5pt/1.32 B;color:#2b2622}}h1{{font:400 42pt/1 C;letter-spacing:-.01em}}.i{{margin:8pt 0 4pt;max-width:6.4in}}h2{{font:600 16pt/1 B;background:#1a5470;color:#fbeecf;padding:6pt 9pt 5pt;margin:16pt 0 2pt;break-after:avoid}}
table{{width:100%;border-collapse:collapse}}td{{padding:4.2pt 9pt;border-bottom:.6pt solid #d9cdb2;vertical-align:baseline}}td:last-child{{text-align:right;white-space:nowrap}}tr{{break-inside:avoid}}a{{color:#1a5470;text-decoration:underline}}.n{{font-size:11pt;line-height:1.3;margin-top:7pt;opacity:.82}}</style>
<h1>Under {c['title']}</h1><p class=i>{n} places that had a name before the water came up. Tap a GPS number and it opens in your map app, or type it into your graph.</p><p class=n>{src} A point marks about where a place was, not a house or a spot on the bottom. Silt and time cover a lot of it. Look, don’t take: removing old things from federal lake land is against the law. Not for navigation. Made by Flores Fishing with help from AI.</p>'''
    for t,L in P:h+=f'<h2>{t}</h2><table>'+''.join(f"<tr><td>{html.escape(o[0])}<td><a href='https://www.google.com/maps/search/?api=1&query={o[5]},{o[4]}'>{dm(o[5],'N','S')} &nbsp;{dm(o[4],'E','W')}</a>" for o in L)+'</table>'
    q=b.new_page();q.set_content(h);q.wait_for_timeout(300);q.pdf(path=f"ship/Under {c['title']}.pdf",prefer_css_page_size=True,print_background=True);q.close();return n
if __name__=='__main__':
    with sync_playwright() as p:
        b=p.chromium.launch();R={}
        for c in cfg.LAKES:
            n=make(c,b);R[c['slug']]=dict(n=n,places=places(c));print(c['title'],n,[(t,len(L)) for t,L in places(c)],[o[0] for o in places(c)[0][1]])
        json.dump(R,open('out/places.json','w'))
