"""Two pages: /lakes/council-grove-city.html, the free depth map people search for, and /prints/, where they can ask for one on paper.
No money changes hands on this site. The sale happens somewhere else. If there's ever an Etsy listing, put its address in ETSY and run this again, then tools/bottom_bar.py.
   python3 tools/prints_page.py"""
import sys,os,json,html,datetime,re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=R+'/docs/';sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import boxes
ETSY=''   # the listing's address once the shop is open
# Lakes sold as a $15 download on Gumroad. New lake: add a line here, put <slug>-files.webp and <slug>-s.webp in docs/prints/img, run this, then maps_page.py and bottom_bar.py. Run it again after build_site.py too.
SELL={'council-grove-city':('Council Grove City Lake','https://fishflores3.gumroad.com/l/council-grove-city-lake'),'clinton':('Clinton Lake','https://fishflores3.gumroad.com/l/clinton-lake')}
def buy(s):   # one quiet line, no picture and no button (Ernesto, December 26, 2026)
    n,u=SELL[s];return f'<!--buy--><p class="s">If you want {n} on your wall, there\'s a <a href="{u}">print you can download</a>, $15.</p><!--/buy-->'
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
{buy('council-grove-city')}<a class="td" href="../prints/"><img src="../prints/img/s.webp" alt="" width="96" height="96" loading="lazy"><span><b>The lake with your cabin marked</b><i>An 18 by 24 print with the water let out and the cabins lit up.</i><u>See it</u></span></a>
{boxes.SIGN()}{boxes.TELL('../')}'''
    page('lakes/council-grove-city.html','Council Grove City Lake Depth Map, Kansas','Free depth map of Council Grove City Lake in Morris County, Kansas. 41 feet at the deepest, 20 on average. Tap the water to read the depth.','prints/img/card.jpg',b,[crumb(('Lakes','lakes/'),('Council Grove City Lake','lakes/council-grove-city.html')),{"@type":"LakeBodyOfWater","name":"Council Grove City Lake","url":B+"lakes/council-grove-city.html","geo":{"@type":"GeoCoordinates","latitude":38.6781,"longitude":-96.555},"containedInPlace":{"@type":"AdministrativeArea","name":"Morris County, Kansas"},"image":B+"app/maps/council-grove-city.jpg"},{"@type":"FAQPage","mainEntity":[{"@type":"Question","name":"How deep is Council Grove City Lake?","acceptedAnswer":{"@type":"Answer","text":q}}]}])
    # the list of lakes should open this page, not just the 3D
    p=D+'lakes/index.html';s=open(p,encoding='utf8').read();open(p,'w',encoding='utf8').write(s.replace('<a href="../app/?lake=council-grove-city">','<a href="council-grove-city.html">'))
def prints():
    nm=lambda l:{'atchison-county-park':'Atchison County Lake','lake-kahola':'Lake Kahola','wabaunsee-county':'Lake Wabaunsee'}.get(l['s'],l['k'])
    o=''.join(f'<option>{e(nm(l))}</option>' for l in sorted(LAKES,key=nm) if l['s'] not in HOLD and l['s']!='council-grove-city')
    how=f'<li><b>3. Buy it on Etsy.</b> <a href="{ETSY}">It\'s here</a>. It gets printed and mailed to you.</li>' if ETSY else '<li><b>3. When you like it, you pay.</b> Not before. Then it gets printed and mailed to you.</li>'
    b=f'''<p class="crumb"><a href="../maps/">Depth maps</a></p><h1>Your lake on the wall</h1><p class="lead">An 18 by 24 inch print of Council Grove City Lake with the water let out. The cabins around it are drawn in, and yours gets marked.</p>
<p>{f'<a class="btn" href="{ETSY}">Buy it on Etsy</a><a class="btn q" href="#ask">See yours first</a>' if ETSY else '<a class="btn" href="#ask">See yours first</a>'}</p>
<div class="g two"><figure class="ph"><img src="img/council-grove-city-lake-night.webp" alt="Night print of Council Grove City Lake, Kansas, with the depths cut like paper and the cabins lit up" width="1050" height="1400" fetchpriority="high"><figcaption>Night</figcaption></figure><figure class="ph"><img src="img/council-grove-city-lake-day.webp" alt="Day print of Council Grove City Lake, Kansas, with the Flint Hills around it" width="1050" height="1400"><figcaption>Day</figcaption></figure></div>
<h2>Up close</h2><figure class="ph" style="max-width:980px"><img src="img/council-grove-city-lake-cabins.webp" alt="Close up of the cabins and the depth layers" width="1200" height="800" loading="lazy" style="max-height:none"><figcaption>Every light is a real building, put where the map says it is.</figcaption></figure>
<h2>Just want the file?</h2><p>Download it for $15 and print it anywhere. No cabin marked on these.</p><div class="g two">{''.join(f'<a href="{u}"><img src="img/{s}-files.webp" alt="{n} night print, day print and phone picture" width="1200" height="675" loading="lazy"><b>{n}</b><span>$15 on Gumroad</span></a>' for s,(n,u) in SELL.items())}</div>
<h2>How it works</h2><ul class="k"><li><b>1. Tell me which place is yours.</b> Use the box below.</li><li><b>2. I send you a picture of your print.</b> If the spot, the label or the name isn't right, I fix it. No charge to look.</li>{how}</ul>
<h2>What you get</h2><div class="col"><table class="ft"><tr><td>Price</td><td>$59, with shipping in the U.S.</td></tr><tr><td>Size</td><td>18 by 24 inches</td></tr><tr><td>Paper</td><td>Thick matte. No frame.</td></tr><tr><td>On it</td><td>Your place marked, a short label, and your name and year at the bottom</td></tr></table>
<h2>What it's made from</h2><p>The bottom of the lake comes from sonar the University of Kansas ran in 2008. The hills come from the U.S. Geological Survey, and the cabins come from a federal map of buildings. A few under the trees or built lately might be missing. If yours is, tell me and I'll put it in.</p><p class="s">Drawn by computer from those public maps, with help from AI. It's wall art, so don't steer by it. Depths: Kansas Biological Survey, University of Kansas. Buildings: Oak Ridge National Laboratory and FEMA, CC BY 4.0. Roads: U.S. Census. If you just want the depths, <a href="../lakes/council-grove-city.html">the map is free</a>.</p></div>
<form class="tell" id="ask"><h2>See yours first</h2><p>Council Grove City Lake is ready now. If you pick another one, I'll tell you when it's drawn.</p>
<label>Which lake<select name="lake"><option>Council Grove City Lake</option>{o}</select></label>
<label>Which place is yours<input name="spot" maxlength="200" placeholder="The street, or how you'd find it on the map" required></label>
<label>What should the label say<input name="lab" maxlength="24" placeholder="Our place"></label>
<label>Name and year for the bottom<input name="line" maxlength="40" placeholder="Your name, since 1998"></label>
<label>Night or day<select name="look"><option>Night</option><option>Day</option></select></label>
<label>Your email, so I can send the picture<input name="who" type="email" maxlength="120" autocomplete="email" required></label>
<textarea name="message" hidden aria-hidden="true"></textarea><input class="hny" name="_honey" tabindex="-1" autocomplete="off" aria-hidden="true"><button class="btn">Send it</button><p class="ok" role="status"></p><p class="s">It comes straight to me. I'll only use it for your print.</p></form>
<script>/* put the answers into one note, then tell.js sends it */document.getElementById("ask").addEventListener("submit",e=>{{const f=e.target.elements;f.message.value="PRINT REQUEST\\nLake: "+f.lake.value+"\\nPlace: "+f.spot.value+"\\nLabel: "+(f.lab.value||"Our place")+"\\nBottom line: "+(f.line.value||"none")+"\\nLook: "+f.look.value}})</script><script src="../tell.js" defer></script>'''
    page('prints/index.html','Council Grove City Lake Map Print with Your Cabin Marked | Flores Fishing','An 18x24 depth map print of Council Grove City Lake, Kansas, with the cabins drawn in and yours marked. See a picture of yours before you buy.','prints/img/card.jpg',b,[crumb(('Depth maps','maps/'),('Prints','prints/')),*([{"@type":"Product","name":"Council Grove City Lake map print, 18x24, your cabin marked","image":[B+f"prints/img/council-grove-city-lake-{m}.webp" for m in("night","day")],"description":"Personalized depth map print of Council Grove City Lake, Kansas.","brand":{"@type":"Brand","name":"Flores Fishing"},"offers":{"@type":"Offer","price":"59.00","priceCurrency":"USD","availability":"https://schema.org/InStock","url":ETSY}}] if ETSY else [])],
     '<style>.tell textarea[hidden]{display:none}.tell select{display:block;margin-top:6px;max-width:none;background:#222b31;border-color:rgba(253,240,210,.22);font-weight:400}</style>')
if __name__=='__main__':os.makedirs(D+'prints',exist_ok=True);lake();prints();print('two pages')
# the lakes build_site.py makes: tuck the Buy card in above the list of lakes close by
for s in SELL:
    if s=='council-grove-city':continue
    q=D+f'lakes/{s}.html';h=re.sub(r'<!--buy-->.*?<!--/buy-->\n?','',open(q,encoding='utf8').read(),flags=re.S);k='<h2>More lakes close by</h2>';assert h.count(k)==1;open(q,'w',encoding='utf8').write(h.replace(k,buy(s)+'\n'+k))
