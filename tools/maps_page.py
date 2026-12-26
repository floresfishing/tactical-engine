"""/maps/ is where the map post sends people: all the lakes, a box to find yours, and a tap opens its depth map with a Save button.
   python3 tools/maps_page.py pics    small square pictures and the link card (slow, gets airphotos)
   python3 tools/maps_page.py         the page itself. Run tools/bottom_bar.py after."""
import sys,os,json,html,datetime,re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D0=R+'/docs/';sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import boxes
B='https://floresfishing.github.io/tactical-engine/';HOLD=('bone-creek','cedar-creek','lake-fort-scott');e=lambda s:html.escape(s,quote=True)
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
def page():
    os.makedirs(D0+'maps',exist_ok=True);T='Kansas Lake Depth Maps';DS=f'Depth maps of {len(LAKES)} Kansas lakes. Find yours, tap the water to read it, and save it to your phone. Free.'
    pic=lambda s:f'../drain/img/{s}-s.webp' if s in HOLD else f'img/{s}.webp'
    grid=''.join(f'<a href="../app/?map&amp;lake={l["s"]}" data-q="{e((nm(l)+" "+l["k"]+" "+l["co"]+" "+(l.get("near") or "")).lower())}"><img src="{pic(l["s"])}" alt="" width="320" height="320"{"" if i<9 else " loading=lazy"}><b>{e(nm(l))}</b><span>{e(l["co"])}</span></a>' for i,l in enumerate(sorted(LAKES,key=lambda l:nm(l))))
    nav='<nav class="nav" aria-label="Main"><a class="b" href="../"><img src="../logo.webp" alt="" width="52" height="52">Flores Fishing</a><a href="../lakes/">Lakes</a><a href="../fish/">Fish</a><a href="../water/">Water</a><a href="../science/">Science</a><a href="../about.html">About</a></nav>'
    h=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{T} | Flores Fishing</title><meta name="description" content="{e(DS)}"><link rel="canonical" href="{B}maps/"><meta name="robots" content="index,follow,max-image-preview:large"><meta name="theme-color" content="#0d1430">
<meta property="og:site_name" content="Flores Fishing"><meta property="og:type" content="website"><meta property="og:title" content="{T}"><meta property="og:description" content="{e(DS)}"><meta property="og:url" content="{B}maps/"><meta property="og:image" content="{B}maps/card.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../favicon.png"><link rel="apple-touch-icon" href="../icon-180.png"><link rel="preload" href="../app/bc.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="../site.css"></head><body class="mp">
{nav}<main><h1>Find your lake</h1><p class="lead">Tap it to see how deep it is, then save the map to your phone.</p><div class="find"><input id="q" type="search" autocomplete="off" placeholder="Type your lake or county" aria-label="Type your lake or county" enterkeyhint="search"></div><a class="td" href="../prints/" style="max-width:560px"><img src="../prints/img/s.webp" alt="" width="96" height="96"><span><b>Your lake on the wall</b><i>An 18 by 24 print with your cabin marked. Council Grove City Lake is first.</i><u>See it</u></span></a><div class="ls" id="ls">{grid}</div><p id="no" hidden>That one isn't in here yet. Tell me about it in the box below.</p><p class="s">The depths come from sonar the University of Kansas ran, mostly 2006 to 2013. Silt has moved in since, so trust your finder over the map.</p>
{boxes.ASK("Is your lake missing?","Tell me which one. If somebody has mapped the bottom and I can get to it, I'll add it.","Email or name, only if you want","../")}</main><script>document.getElementById("q").oninput=e=>{{const q=e.target.value.toLowerCase().trim();let n=0;document.querySelectorAll("#ls a").forEach(a=>{{const v=a.dataset.q.includes(q);a.hidden=!v;n+=v}});document.getElementById("no").hidden=n>0}}</script>
{boxes.FOOT('../')}</body></html>
'''
    open(D0+'maps/index.html','w',encoding='utf8').write(h)
    p=D0+'sitemap.xml';s=open(p,encoding='utf8').read();u=f'<url><loc>{B}maps/</loc><lastmod>{datetime.date.today()}</lastmod></url>\n';s=re.sub(rf'<url><loc>{re.escape(B)}maps/</loc>.*?</url>\n','',s);open(p,'w',encoding='utf8').write(s.replace('</urlset>',u+'</urlset>'))
    print(len(LAKES),'lakes on /maps/')
if __name__=='__main__':pics() if sys.argv[1:]==['pics'] else page()
