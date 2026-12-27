"""The free depth map page for Council Grove City Lake. Nothing is for sale on the fishing pages (Ernesto, December 27, 2026), so /prints/ just sends people to the free maps.
   python3 tools/prints_page.py, then tools/all_lakes.py (it puts the weather warnings back), then tools/bottom_bar.py"""
import sys,os,json,html,datetime,re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=R+'/docs/';sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import boxes
B='https://floresfishing.github.io/tactical-engine/';HOLD=('bone-creek','cedar-creek','lake-fort-scott');e=lambda s:html.escape(s,quote=True)
raw=open(D+'app/lakes.js',encoding='utf8').read();LAKES=json.JSONDecoder().raw_decode(raw,raw.index('['))[0]
NAV='<nav class="nav" aria-label="Main"><a class="b" href="../"><img src="../logo.webp" alt="" width="52" height="52">Flores Fishing</a><a href="../lakes/">Lakes</a><a href="../fish/">Fish</a><a href="../water/">Water</a><a href="../science/">Science</a><a href="../about.html">About</a></nav>'
def page(path,title,desc,img,body,ld,css=''):
    u=B+re.sub(r'index\.html$','',path)
    open(D+path,'w',encoding='utf8').write(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{u}"><meta name="robots" content="index,follow,max-image-preview:large"><meta name="theme-color" content="#0d1430">
<meta property="og:site_name" content="Flores Fishing"><meta property="og:type" content="website"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{u}"><meta property="og:image" content="{B}{img}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../favicon.png"><link rel="apple-touch-icon" href="../icon-180.png"><link rel="preload" href="../app/bc.woff2" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="../site.css">{css}<script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@graph":ld},separators=(",",":")).replace("<",chr(92)+"u003c")}</script></head><body>
{NAV}<main>{body}</main>
{boxes.FOOT('../')}</body></html>
''')
    p=D+'sitemap.xml';s=open(p,encoding='utf8').read();s=re.sub(rf'<url><loc>{re.escape(u)}</loc>.*?</url>\n','',s,flags=re.S);open(p,'w',encoding='utf8').write(s.replace('</urlset>',f'<url><loc>{u}</loc><lastmod>{datetime.date.today()}</lastmod></url>\n</urlset>'))
crumb=lambda *x:{"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":i+1,"name":n,"item":B+u} for i,(n,u) in enumerate((('Flores Fishing',''),)+x)]}
def lake():
    q='Council Grove City Lake is 41 feet at its deepest and 20 feet on average, at normal level. Half of it is about 23 feet deep or less.'
    b=f'''<p class="why">A free place to learn how Kansas lakes and fish work. <a href="../about.html">About this place</a></p>
<p class="crumb"><a href="../lakes/">Lakes</a></p><h1>Council Grove City Lake depth map</h1><p class="lead">Morris County, in the Flint Hills. 41 feet at the deepest. This is the smaller of the two lakes at Council Grove, the one with the cabins.</p>
<a class="map" style="display:block;max-width:760px" href="../app/maps/council-grove-city.jpg"><img src="../app/maps/council-grove-city.jpg" alt="Council Grove City Lake depth map, Kansas, with depths in feet from the bank to 41 feet" width="1080" height="1350" fetchpriority="high"></a><p class="s">Tap it to open it full size and save it to your phone. It's free.</p>
<p><a class="btn" href="../app/?map&amp;lake=council-grove-city">Tap the water, read the depth</a><a class="btn q" href="../drain/council-grove-city.html">Let the water out of it</a></p>
<h2>How deep is Council Grove City Lake?</h2><div class="col"><p>{q}</p><p>The deep water is up against the dam. The west end and the backs of the coves are the shallow parts.</p><p class="s">The Kansas Biological Survey at the University of Kansas mapped it in 2008 and measured 379 acres that day. The city calls it 434. I smoothed between their depth lines, and silt has moved in since. Don't steer by it.</p></div>
<h2>What can you keep there?</h2><div class="col"><p>It has its own limits, and they aren't the statewide ones. <a href="../app/?lake=council-grove-city">See them on the lake's card</a>, and check the sign at the ramp.</p><p>Zebra mussels are in this lake. Don't move water, live fish or bait to another one. Clean, drain, dry.</p></div>

{boxes.SIGN()}{boxes.TELL('../')}'''
    page('lakes/council-grove-city.html','Council Grove City Lake Depth Map, Kansas','Free depth map of Council Grove City Lake in Morris County, Kansas. 41 feet at the deepest, 20 on average. Tap the water to read the depth.','app/maps/council-grove-city.jpg',b,[crumb(('Lakes','lakes/'),('Council Grove City Lake','lakes/council-grove-city.html')),{"@type":"LakeBodyOfWater","name":"Council Grove City Lake","url":B+"lakes/council-grove-city.html","geo":{"@type":"GeoCoordinates","latitude":38.6781,"longitude":-96.555},"containedInPlace":{"@type":"AdministrativeArea","name":"Morris County, Kansas"},"image":B+"app/maps/council-grove-city.jpg"},{"@type":"FAQPage","mainEntity":[{"@type":"Question","name":"How deep is Council Grove City Lake?","acceptedAnswer":{"@type":"Answer","text":q}}]}])
    # the list of lakes should open this page, not just the 3D
    p=D+'lakes/index.html';s=open(p,encoding='utf8').read();open(p,'w',encoding='utf8').write(s.replace('<a href="../app/?lake=council-grove-city">','<a href="council-grove-city.html">'))
def prints():
    u=B+'maps/';open(D+'prints/index.html','w',encoding='utf8').write(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Free Kansas lake depth maps</title><meta name="robots" content="noindex"><link rel="canonical" href="{u}"><meta http-equiv="refresh" content="0;url=../maps/"></head><body><p><a href="../maps/">The maps are here, and they\'re free.</a></p></body></html>\n')
    p=D+'sitemap.xml';s=open(p,encoding='utf8').read();open(p,'w',encoding='utf8').write(re.sub(rf'<url><loc>{re.escape(B)}prints/</loc>.*?</url>\n','',s,flags=re.S))
if __name__=='__main__':os.makedirs(D+'prints',exist_ok=True);lake();prints();print('the lake page and the send-along')
