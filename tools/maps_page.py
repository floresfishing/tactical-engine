"""/maps/ is one map of Kansas you can zoom until the bottom of a lake shows, and one list under it you can sort. Rebuilt January 1, 2027.
The list is tools/lakelist.py. The map is docs/maps/atlas.js. Numbers and see-through pictures: tools/atlas_data.py.
   python3 tools/maps_page.py pics    small square pictures and the link card (slow, gets airphotos)
   python3 tools/maps_page.py         the page itself. Run tools/bottom_bar.py after."""
import sys,os,json,html,datetime,re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D0=R+'/docs/';sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import boxes
B='https://fishflores.com/';HOLD=('bone-creek','cedar-creek','lake-fort-scott');e=lambda s:html.escape(s,quote=True)
raw=open(D0+'app/lakes.js',encoding='utf8').read();LAKES=json.JSONDecoder().raw_decode(raw,raw.index('['))[0]
NAMES={'atchison-county-park':'Atchison County Lake'}
nm=lambda l:NAMES.get(l['s'],l['k'])
def pics():
    from mapcards import render,labels,np,cv2,Image,name
    O=D0+'maps/img/';os.makedirs(O,exist_ok=True)
    for l in LAKES:
        s=l['s'];f=O+s+'.webp'
        if s in HOLD or os.path.exists(f):continue
        im=render(s,600,600,(34,34,566,566),1,turn=False,land=.66)[0];im.resize((320,320),Image.LANCZOS).save(f,quality=80,method=6);print(s,flush=True)
def outline():
    """the state line, from data/basin_shapes.json, turned back into latitude and longitude"""
    out=[]
    for part in re.findall(r'[Mm]([^Mm]+)',json.load(open(R+'/data/basin_shapes.json'))['ks']):
        n=[float(x) for x in re.findall(r'-?[\d.]+',part)];out.append([[round(40.003-y/171,4),round(x/134-102.05,4)] for x,y in zip(n[::2],n[1::2])]);out[-1].append(out[-1][0])
    return out
TOWNS=[('Wichita',37.69,-97.34),('Topeka',39.05,-95.68),('Salina',38.84,-97.61),('Hays',38.88,-99.33),('Emporia',38.40,-96.18),('Kansas City',39.11,-94.72),('Pittsburg',37.41,-94.70),('Dodge City',37.75,-100.02)]
def page():
    import lakelist as K;LL=K.lakes();N=len(LL)
    os.makedirs(D0+'maps',exist_ok=True);T=f'Kansas Lake Depth Maps: {N} Lakes on One Map';DS=f'Zoom into {N} Kansas lakes until you can see the bottom. Sort by deepest, biggest, closest to you, or deep water you can reach from the bank. Free, no sign up.'
    A=dict(box={l['s']:l['box'] for l in LL},ks=outline(),towns=TOWNS);B0='https://fishflores.com/'
    ld={"@context":"https://schema.org","@graph":[{"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"Flores Fishing","item":B0},{"@type":"ListItem","position":2,"name":"Maps","item":B0+"maps/"}]},{"@type":"ItemList","name":"Kansas lake depth maps","numberOfItems":N,"itemListElement":[{"@type":"ListItem","position":i+1,"name":l['n'],"url":B0+(f"lakes/{l['s']}.html" if l['pg'] else f"app/?lake={l['s']}")} for i,l in enumerate(LL)]}]}
    nav='<nav class="nav" aria-label="Main"><a class="b" href="../"><img src="../logo.webp" alt="" width="52" height="52">Flores Fishing</a><a href="../lakes/">Lakes</a><a href="../fish/">Fish</a><a href="../water/">Water</a><a href="../science/">Science</a><a href="../about.html">About</a></nav>'
    h=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{T} | Flores Fishing</title><meta name="description" content="{e(DS)}"><link rel="canonical" href="{B}maps/"><meta name="robots" content="index,follow,max-image-preview:large"><meta name="theme-color" content="#06101E">
<meta property="og:site_name" content="Flores Fishing"><meta property="og:type" content="website"><meta property="og:title" content="{T}"><meta property="og:description" content="{e(DS)}"><meta property="og:url" content="{B}maps/"><meta property="og:image" content="{B}maps/card.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../favicon.png"><link rel="apple-touch-icon" href="../icon-180.png"><link rel="stylesheet" href="leaflet/leaflet.css"><link rel="stylesheet" href="../site.css"><script type="application/ld+json">{json.dumps(ld,separators=(",",":"),ensure_ascii=False)}</script></head><body class="mp at">
{nav}<main><div class="atl"><div class="atm"><h1>Zoom in until you see the bottom</h1><p class="lead">{N} Kansas lakes, drawn from real sonar surveys. Tap one.</p><div class="amw"><div id="am" role="application" aria-label="Map of {N} Kansas lakes. The list after it has every one of them."></div><button type="button" id="amb" class="btn q" hidden>All of Kansas</button><div id="amc" hidden></div></div></div>
<div class="atr">{K.FIND}{K.rows("maps")}</div></div>
<h2>More maps</h2><div class="rows"><a class="row" href="../drain/"><b>Let the water out</b><span>The same {N} lakes in 3D. Slide the water down and watch what dries up</span></a><a class="row" href="../brush/"><b>Brush pile maps</b><span>121 lakes in seven other states, with GPS spots</span></a><a class="row" href="../under/"><b>What's under the lake</b><span>Towns and roads from before the dam</span></a><a class="row" href="../data/"><b>Get the numbers</b><span>Every lake on this map in one free file</span></a></div>
<h2>Where the depths come from</h2><p class="s">Sonar. The University of Kansas ran the big lakes, mostly 2006 to 2013, and the Kansas Department of Wildlife and Parks ran 41 small ones, mostly 2016 and 2017. Depths are at normal lake level. Silt has moved in since, so trust your finder over the map. "Deep by the bank" is how much of the shoreline has 10 feet of water within 100 feet of it, measured off the survey's own 10 foot line.</p>
{boxes.ASK("Is your lake missing?","Tell me which one. If somebody has mapped the bottom and I can get to it, I'll add it.","Email or name, only if you want","../")}</main><script>window.ATLAS={json.dumps(A,separators=(',',':'))}</script><script src="leaflet/leaflet.js" defer></script><script src="atlas.js" defer></script>
{boxes.FOOT('../')}</body></html>
'''
    open(D0+'maps/index.html','w',encoding='utf8').write(h)
    p=D0+'sitemap.xml';s=open(p,encoding='utf8').read();u=f'<url><loc>{B}maps/</loc><lastmod>{datetime.date.today()}</lastmod></url>\n';s=re.sub(rf'<url><loc>{re.escape(B)}maps/</loc>.*?</url>\n','',s);open(p,'w',encoding='utf8').write(s.replace('</urlset>',u+'</urlset>'))
    print(N,'lakes on /maps/')
if __name__=='__main__':pics() if sys.argv[1:]==['pics'] else page()
