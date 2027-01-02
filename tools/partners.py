"""Three pages for shops, agencies and companies, built January 1, 2027.
   /embed/      the lake box anybody can put on their own website (docs/embed/embed.js). No Clarity in it, because it runs on other people's pages
   /partners/   what this is in plain words, and a maker for the box's code (docs/partners/partners.js)
   /data/       every mapped Kansas lake in one free file: CSV, JSON and GeoJSON, marked up so Google Dataset Search can find it
Run after maps_page.py and before bottom_bar.py.   python3 tools/partners.py
No prices, no visitor numbers and no claims on here that aren't counted below. The three lakes in data/lock.py are never in any of it."""
import csv,datetime,html,io,json,os,re,sys
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=R+'/docs/';B='https://fishflores.com/';sys.path[:0]=[R+'/data',os.path.dirname(os.path.abspath(__file__))]
import boxes,lakelist as K,live
from lock import LOCK,NAMES
e=lambda s:html.escape(str(s),quote=True);rd=lambda p:open(D+p,encoding='utf8').read()
def wr(p,s):os.makedirs(os.path.dirname(D+p),exist_ok=True);open(D+p,'w',encoding='utf8',newline='').write(s)
NAV='<nav class="nav" aria-label="Main"><a class="b" href="../"><img src="../logo.webp" alt="" width="52" height="52">Flores Fishing</a><a href="../lakes/">Lakes</a><a href="../fish/">Fish</a><a href="../water/">Water</a><a href="../science/">Science</a><a href="../about.html">About</a></nav>'
def page(u,T,DS,body,ld=None,css=''):
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(T)}</title><meta name="description" content="{e(DS)}"><link rel="canonical" href="{B}{u}"><meta name="robots" content="index,follow,max-image-preview:large"><meta name="theme-color" content="#06101E">
<meta property="og:site_name" content="Flores Fishing"><meta property="og:type" content="website"><meta property="og:title" content="{e(T)}"><meta property="og:description" content="{e(DS)}"><meta property="og:url" content="{B}{u}"><meta property="og:image" content="{B}maps/card.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../favicon.png"><link rel="apple-touch-icon" href="../icon-180.png"><link rel="stylesheet" href="../site.css">{css}{'<script type="application/ld+json">'+json.dumps(ld,separators=(",",":"),ensure_ascii=False).replace("<",chr(92)+"u003c")+'</script>' if ld else ''}</head><body>
{NAV}<main>{body}</main>
{boxes.FOOT('../')}
</body></html>
'''
def counts():
    ALL=json.loads(re.search(r'window\.ALL=(\[\[.*?\]\]);',rd('all.js'))[1]);N=json.loads(re.search(r'window\.NEAR=(\{.*\});',rd('near.js'))[1]);b=rd('brush/index.html')
    return dict(lakes=len(ALL),states=len({y for x in ALL for y in x[1].split(' and ')}),places=len(N['places']),spots=re.search(r'([\d,]+) of them on (\d+) lakes',b)[1],blakes=re.search(r'([\d,]+) of them on (\d+) lakes',b)[2])
COLS=[('slug','Our short name for it. fishflores.com/?lake=slug opens it'),('name','Name'),('county','Kansas county'),('lat','Middle of the lake, latitude'),('lon','Middle of the lake, longitude'),('acres','Acres at normal level, from the survey'),('deepest_ft','Deepest spot the survey found, in feet'),('average_ft','Average depth, in feet'),('under_5_ft_pct','Percent of the lake under 5 feet deep'),('5_to_10_ft_pct','Percent from 5 to 10 feet'),('10_to_20_ft_pct','Percent from 10 to 20 feet'),('20_to_30_ft_pct','Percent from 20 to 30 feet'),('over_30_ft_pct','Percent over 30 feet'),('deep_bank_pct','Percent of the shoreline with 10 feet of water within 100 feet. Blank when it can\'t be measured'),('survey_year','Year the sonar was run. Blank when the state didn\'t post one'),('survey_by','Who ran it'),('url','Page on fishflores.com')]
def data(C):
    L=sorted(K.lakes(),key=lambda l:l['n']);rows=[]
    for l in L:
        assert l['s'] not in LOCK
        rows.append(dict(zip([c[0] for c in COLS],[l['s'],l['n'],l['co'].replace(' County',''),l['p'][0],l['p'][1],l['ac'],l['ft'],l['avg'],*l['mix'],'' if l['bank'] is None else l['bank'],l['yr'] or '','U.S. Geological Survey' if l['yr']==2024 else 'Kansas Department of Wildlife and Parks' if l['by']=='KDWP' else 'Kansas Biological Survey, University of Kansas',f"{B}lakes/{l['s']}.html" if l['pg'] else f"{B}?lake={l['s']}"])))
    f=io.StringIO();w=csv.DictWriter(f,[c[0] for c in COLS],lineterminator='\n');w.writeheader();w.writerows(rows);wr('data/kansas-lake-depths.csv',f.getvalue())
    clean=[{k:(None if v=='' else v) for k,v in r.items()} for r in rows];day=datetime.date.today().isoformat();note='Depths at normal lake level on the day of the survey. Mud has moved in since. Not for navigation. Credit: Flores Fishing (fishflores.com) and the agency in survey_by.'
    wr('data/kansas-lake-depths.json',json.dumps(dict(title='Kansas lake depths',built=day,note=note,lakes=clean),indent=1,ensure_ascii=False))
    wr('data/kansas-lake-depths.geojson',json.dumps(dict(type='FeatureCollection',name='Kansas lake depths',note=note,features=[dict(type='Feature',geometry=dict(type='Point',coordinates=[r['lon'],r['lat']]),properties={k:v for k,v in r.items() if k not in('lat','lon')}) for r in clean]),separators=(',',':'),ensure_ascii=False))
    T=f'Free Kansas Lake Depth Data: {len(L)} Lakes, CSV and GeoJSON';DS=f'Acres, deepest spot, average depth, how much of the lake is shallow, and how much bank reaches 10 feet of water, for {len(L)} Kansas lakes. Free to use. CSV, JSON and GeoJSON.'
    dl=[dict([('@type','DataDownload'),('encodingFormat',m),('contentUrl',B+'data/kansas-lake-depths.'+x)]) for x,m in(('csv','text/csv'),('json','application/json'),('geojson','application/geo+json'))]
    ld={"@context":"https://schema.org","@type":"Dataset","name":f"Kansas lake depths: {len(L)} lakes","description":DS+" Worked out from sonar surveys by the Kansas Biological Survey at the University of Kansas, the Kansas Department of Wildlife and Parks, and the U.S. Geological Survey, mostly 2006 to 2017.","url":B+"data/","keywords":["Kansas","lakes","reservoirs","bathymetry","depth","fishing","bank access"],"isAccessibleForFree":True,"license":B+"data/#use","creator":{"@type":"Organization","name":"Flores Fishing","url":B},"dateModified":day,"temporalCoverage":"2006/2024","spatialCoverage":{"@type":"Place","name":"Kansas, United States","geo":{"@type":"GeoShape","box":"36.99 -102.05 40.00 -94.59"}},"variableMeasured":[c[1] for c in COLS[5:14]],"distribution":dl}
    big=max(L,key=lambda l:l['ac']);deep=max(L,key=lambda l:l['ft']);bk=max((l for l in L if l['bank'] is not None and l['ac']>=100),key=lambda l:l['bank'])
    body=f'''<p class="eb">Free data</p><h1>Every Kansas lake we've mapped, in one file</h1><p class="lead">{len(L)} lakes, {len(COLS)} columns. How big, how deep, how much of it is shallow, and how much of the bank has deep water a person can reach.</p>
<p class="has dlb"><a class="btn" href="kansas-lake-depths.csv" download>CSV, for Excel or Sheets</a><a href="kansas-lake-depths.geojson" download>GeoJSON, for maps</a><a href="kansas-lake-depths.json" download>JSON, for code</a></p>
<div class="now"><div><b>{big['n']}</b><span>The biggest, {big['ac']:,} acres</span></div><div><b>{deep['n']}</b><span>The deepest, {deep['ft']} feet</span></div><div><b>{bk['n']}</b><span>Best bank for deep water on a lake over 100 acres. {bk['bank']}% of it has 10 feet within 100 feet</span></div></div>
<h2 id="use">How you can use it</h2><p>Use the numbers anywhere, for anything, free. Say where they came from: Flores Fishing and the agency that ran the sonar. A link to this page is enough.</p><p>It's for planning and learning. Don't steer a boat by it.</p>
<h2>What's in it</h2><div class="wrap"><table><tr><th>Column</th><th>What it means</th></tr>{"".join(f"<tr><td>{a}</td><td>{e(b)}</td></tr>" for a,b in COLS)}</table></div>
<h2>Where it came from</h2><p>The University of Kansas ran most of the big lakes, mostly 2006 to 2013. The Kansas Department of Wildlife and Parks ran 41 small ones, mostly 2016 and 2017. The U.S. Geological Survey mapped Marion and Council Grove again in 2024.</p><p>Acres, deepest and average are the survey's own numbers. The percents are measured off the same survey's depth map. I checked them against the depth that leaves each lake half dry, and they land within about half a foot on average. The bank number is measured from the 10 foot line to the shore.</p><p class="s">These lakes fill with mud, so the shallow ends are shallower now than they were. If you've got a newer survey, tell me and I'll use it.</p>
<h2>More you can have</h2><div class="rows"><a class="row" href="../maps/"><b>See it on a map</b><span>Zoom in until the bottom shows</span></a><a class="row" href="../brush/"><b>Brush pile files</b><span>{C["spots"]} public spots on {C["blakes"]} lakes, for Garmin, Humminbird and Lowrance</span></a><a class="row" href="../partners/"><b>Put a lake on your own site</b><span>A free box with today's wind and launch call</span></a></div>
{boxes.ASK("Using it for something?","I'd like to hear about it. Tell me what's missing or what looks wrong too.","Email, if you want me to write back","../")}'''
    wr('data/index.html',page('data/',T,DS,body,ld));return len(L)
def embed():
    g={};raw=rd('app/lakes.js');A={l['s']:l for l in json.JSONDecoder().raw_decode(raw,raw.index('['))[0]}
    for l in K.lakes():g[l['s']]=dict(n=l['n'],p=l['p'],**({'l':{k:v for k,v in (A[l['s']].get('l') or live.LEV[l['s']]).items() if k in('src','id','normal','office')}} if A[l['s']].get('l') or l['s'] in live.LEV else {}))
    for s,n,p,_,lv,_ in live.MORE:g[s]=dict(n=n+' Lake' if 'Norton' not in n else 'Norton Lake (Sebelius)',p=p,**({'l':lv} if lv else {}))
    assert not set(LOCK)&set(g);wr('embed/lakes.js','/* Built by tools/partners.py. Where each Kansas lake is, and its gauge. */\nwindow.BOXES='+json.dumps(g,separators=(',',':'),ensure_ascii=False)+';\n')
    wr('embed/index.html','''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Is it good to launch today? | Flores Fishing</title><meta name="robots" content="noindex"><meta name="referrer" content="no-referrer"><style>
:root{--b:#0A1728;--i:#F8FAFC;--m:rgba(248,250,252,.72);--l:rgba(255,255,255,.14);--g:#6FD39B;--y:#F6CB4B;--r:#FF8A66}.light{--b:#fff;--i:#0A1728;--m:#4A5A70;--l:#D5DDE8;--g:#1B7F4B;--y:#8A6100;--r:#B93A17}
*{box-sizing:border-box}body{margin:0;background:transparent;font:400 15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;color:var(--i);font-variant-numeric:tabular-nums}main{background:var(--b);border:1px solid var(--l);border-radius:18px;padding:16px 16px 12px;max-width:420px;min-height:320px;display:flex;flex-direction:column}
h1{font-size:17px;line-height:1.25;margin:0;font-weight:600}#dy{display:flex;gap:6px;margin:12px 0 0;min-height:48px}#dy button{flex:1;min-width:0;min-height:48px;border:1px solid var(--l);border-radius:12px;background:none;color:var(--i);font:500 13px/1.2 inherit;font-family:inherit;padding:6px 2px;cursor:pointer}#dy button:first-child{flex:1.5}#dy button[aria-pressed=true]{border-color:#38BDF8;box-shadow:inset 0 0 0 1px #38BDF8}#dy i{display:block;width:18px;height:4px;border-radius:2px;margin:0 auto 6px}
#vd{font-size:25px;line-height:1.15;letter-spacing:-.02em;font-weight:600;margin:14px 0 4px}.c0{color:var(--g)}.c1{color:var(--y)}.c2{color:var(--r)}#why{margin:0;color:var(--m)}#hr{display:flex;gap:2px;margin:12px 0 3px;min-height:10px}#hr i{flex:1;height:10px;border-radius:3px}i.r0{background:#4fb477}i.r1{background:#F6CB4B}i.r2{background:#ef6a45}.ax{display:flex;justify-content:space-between;color:var(--m);font-size:12px}#lv{margin:8px 0 0;color:var(--m)}#lv:empty{display:none}
footer{margin-top:auto;padding-top:10px;display:flex;justify-content:space-between;align-items:center;gap:10px;font-size:12px;color:var(--m)}footer a{color:#38BDF8;font-weight:600;text-decoration:none;min-height:44px;display:inline-flex;align-items:center;font-size:14px;white-space:nowrap}.light footer a{color:#0062C4}:focus-visible{outline:2px solid #38BDF8;outline-offset:2px}</style></head><body><main><h1>Your lake</h1><div id="dy" role="group" aria-label="Which day"></div><p id="vd" aria-live="polite">Checking the wind</p><p id="why"></p><div id="hr" aria-hidden="true"></div><div class="ax"><span id="h0"></span><span id="h1"></span></div><p id="lv"></p><footer><span>For kayaks and small boats. National Weather Service.</span><a id="all" href="https://fishflores.com/" target="_blank" rel="noopener">fishflores.com</a></footer></main><script src="lakes.js"></script><script src="../launch.js"></script><script src="embed.js"></script></body></html>
''');return len(g)
def partners(C,n):
    T='For Shops, Marinas, Agencies and Brands | Flores Fishing';DS=f"Put today's launch call for your lake on your own website, free. Download Kansas lake depth data. See what fishflores.com is and how to work with it."
    css='<style>.mk3{display:grid;gap:18px;margin:14px 0 0}.mk3 iframe{width:100%;max-width:420px;height:330px;border:0;display:block}.mk3 textarea{display:block;width:100%;min-height:128px;font:400 13.5px/1.5 ui-monospace,Menlo,Consolas,monospace;color:var(--ink);background:rgba(255,255,255,.07);border:1px solid var(--line);border-radius:14px;padding:12px 14px;resize:vertical}.mk3 label.c{display:inline-flex;gap:10px;align-items:center;min-height:44px}.mk3 label.c input{width:20px;height:20px;accent-color:#38BDF8}@media(min-width:800px){.mk3{grid-template-columns:420px 1fr}}</style>'
    ld={"@context":"https://schema.org","@type":"WebPage","name":"For shops, marinas, agencies and brands","url":B+"partners/","about":{"@type":"WebApplication","name":"Flores Fishing","url":B,"applicationCategory":"SportsApplication","operatingSystem":"Any","isAccessibleForFree":True,"offers":{"@type":"Offer","price":"0","priceCurrency":"USD"},"description":"Checks wind, lake level and depth before you launch. Runs in a phone's browser with no account."}}
    body=f'''<p class="eb">For shops, marinas, agencies and brands</p><h1>Put today's lake call on your own site</h1><p class="lead">Your customers ask one thing before they drive out: is it any good today? This free box answers it for your lake, hour by hour, and it keeps itself up to date.</p>
<div class="mk3"><div><iframe id="pf" src="../embed/?lake=milford" title="What the box looks like"></iframe></div><div><div class="fnd"><label for="pq">Pick your lake. Any of {C["lakes"]:,}</label><input id="pq" type="search" placeholder="Type a lake, like Lanier" autocomplete="off" enterkeyhint="search"><div id="po" aria-live="polite"></div></div><label class="c"><input type="checkbox" id="pt">Light background</label><label class="s" for="pc">Paste this where you want it to show up</label><textarea id="pc" readonly spellcheck="false"></textarea><p class="go"><button type="button" class="btn" id="pb">Copy the code</button></p></div></div>
<p class="s">Free, no account, no key. It doesn't track your visitors, set cookies or show ads. It's the forecast, so it can be wrong, and it links back here.</p>
<h2>What this is</h2><p>fishflores.com is one place to check a lake before you go. It pulls public data that's scattered across agency websites and says it in plain words, on a phone, with nothing to sign up for.</p>
<div class="now"><div><b>{C["lakes"]:,} lakes</b><span>In {C["states"]} states, with live wind, rain and weather warnings</span></div><div><b>{n} lake bottoms</b><span>Kansas lakes drawn from real sonar, in 3D and on <a href="../maps/">one map</a></span></div><div><b>{C["spots"]} brush piles</b><span>Public spots on {C["blakes"]} lakes, with files for Garmin, Humminbird and Lowrance</span></div><div><b>{C["places"]} places to fish</b><span>Public ones in Kansas, off the state's own list</span></div></div>
<h2>How it works</h2><ul class="k"><li><b>Live from the source.</b> Wind comes from the National Weather Service. Lake levels come from the U.S. Geological Survey and the Army Corps of Engineers.</li><li><b>Just ask.</b> Type "calm crappie lake near Emporia Saturday" and it ranks lakes by that day's wind, the drive, and the state's fish counts. It shows its reasons.</li><li><b>It stays on the phone.</b> Your lake, your town and your fish log aren't sent to me. Saved pages still open at a ramp with no signal.</li><li><b>Every number has a source.</b> When something's wrong, I fix it.</li></ul>
<h2>Ways to work together</h2><div class="rows"><a class="row" href="#pq"><b>Shops, marinas, guides and parks</b><span>Put the box on your site. It's up there, and it's free</span></a><a class="row" href="../data/"><b>Agencies, schools and reporters</b><span>Take the lake data. CSV, JSON and GeoJSON, free with credit</span></a><a class="row" href="#talk"><b>Brands</b><span>Back a season, a lake or a whole state. Write below</span></a></div>
<h2>What money can't change</h2><p>A sponsor never changes what a page says. Nobody's private spots go up. The lakes stay free to look up. If that works for you, let's talk.</p><p>The site went up in December 2026, so it's new. Ask for the visitor numbers and you'll get the real ones.</p>
<div id="talk">{boxes.ASK("Talk to me","Say who you are and what you're thinking. It goes straight to Ernesto Flores in Emporia, Kansas.","Your email, so I can write back","../",need=True)}</div><script src="partners.js" defer></script>'''
    wr('partners/index.html',page('partners/',T,DS,body,ld,css))
def sitemap():
    p='sitemap.xml';s=rd(p);t=datetime.date.today()
    for u in('partners/','data/'):s=re.sub(rf'<url><loc>{re.escape(B+u)}</loc>.*?</url>\n','',s).replace('</urlset>',f'<url><loc>{B}{u}</loc><lastmod>{t}</lastmod></url>\n</urlset>')
    open(D+p,'w',encoding='utf8').write(s)
def llms(C,n):
    wr('llms.txt',f'''# Flores Fishing (fishflores.com)

> Free, no-login site for checking a lake before you go fishing. Live wind, lake level and weather warnings for {C["lakes"]:,} lakes in {C["states"]} states, sonar depth maps for {n} Kansas lakes, normal water temperatures from a 30-year U.S. Geological Survey model, and {C["spots"]} state-published brush pile locations on {C["blakes"]} lakes.

## Check a lake
- [Today](https://fishflores.com/): Type a lake, a town or a plain question, like "calm crappie lake near Emporia Saturday". Ranks lakes by that day's wind, the drive and the state's fish counts.
- Open one Kansas lake directly: https://fishflores.com/?lake=milford

## Maps and data
- [Kansas lake depth maps](https://fishflores.com/maps/): {n} lakes on one map. Sort by biggest, deepest, closest, or deep water you can reach from the bank.
- [Kansas lake depth data](https://fishflores.com/data/): The same {n} lakes as CSV, JSON and GeoJSON. Free to use with credit to Flores Fishing and the survey agency.
- [3D lakes](https://fishflores.com/drain/): Lower the water to any depth and see what's left.
- [Water temperatures and crappie spawn dates](https://fishflores.com/temp/): When each lake normally hits 55, 60 and 65 degrees. These are 1991 to 2020 averages, not live readings.
- [Brush pile maps](https://fishflores.com/brush/): Spots published by state agencies, with files for Garmin, Humminbird and Lowrance.

## For other websites
- [Free lake box and partner page](https://fishflores.com/partners/): An embeddable box with a lake's launch call, hour by hour.

## Sources
National Weather Service, U.S. Geological Survey, U.S. Army Corps of Engineers, Kansas Biological Survey at the University of Kansas, Kansas Department of Wildlife and Parks, other state agencies, and OpenStreetMap contributors. Not official, and not for navigation. Agency rules win.

## Newsletter
- [Flores Fishing](https://floresfishing.beehiiv.com/): Once a month, what changed.
''')
if __name__=='__main__':
    C=counts();n=data(C);m=embed();partners(C,n);sitemap();llms(C,n);print(C,n,'lakes in the file,',m,'Kansas lakes in the box')
