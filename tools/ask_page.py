"""The ten questions page: docs/ask/index.html and docs/ask/pts.js. Run after all_lakes.py, then bottom_bar.py.
   python3 tools/ask_page.py
pts.js is where each lake is and its normal water temperature every ten days, read back off the temperature pages. The three derby lakes have no temperatures here on purpose."""
import json,re,os,html
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=R+'/docs/';rd=lambda p:open(D+p,encoding='utf8').read()
HOLD={'bone-creek','cedar-creek','lake-fort-scott'}
U='https://fishflores.com/'
# id, question, short answer, the rest, where it's from
Q=[
('today','Is today a good day to fish?','Pick your lake and I\'ll check','<p>That tells you about the water. It doesn\'t promise a bite, and nothing can.</p><p>One angler in Utah logged 361 trips and more than 2,000 fish, then checked them against seven of those best-time calendars. None of them called it. So go when you can, and pick the calm part of the day.</p>','<a href="https://doi.org/10.1007/s42452-023-05379-8">Quigley and others 2023</a>, trout and whitefish.'),
('near','Where can I fish near me?','Pick a lake, or use where you are','<p>Check who\'s allowed before you haul anything out there. Some lakes want a city or a tribal permit on top of the state license.</p>',''),
('throw','What should I throw?','Something they haven\'t seen all week','<p>On a 27 acre lake in Florida, only two bass got fooled twice by a rattling crankbait. A quiet soft plastic slowed down too, but it kept working.</p><ul class="k"><li><b>Crappie:</b> a minnow or a small jig under a bobber.</li><li><b>Channel catfish:</b> cut bait or nightcrawlers on the bottom.</li><li><b>Bluegill:</b> a small piece of worm.</li><li><b>Walleye:</b> a jig and a minnow, or a crankbait.</li><li><b>Bass:</b> a soft plastic, and go quieter when they\'ve been fished hard.</li></ul>','<a href="https://sportsday.dallasnews.com/other-sports/outdoors/2014/06/25/sasser-study-indicates-bass-can-identify-avoid-lures">Dallas Morning News on the University of Florida study</a>. Baits: <a href="https://publications.iowa.gov/49225/1/May%2023%20Iowa%20Fishing%20Report.pdf">Iowa DNR fishing reports</a>.'),
('quiet','Why aren\'t the fish biting today?','Somebody may have beat you to them','<p>On a German lake, 25 anglers fished for pike from May to September while scientists tracked wind, rain, sun, air pressure and the moon. What hurt the catch most was how hard the lake had been fished in the last two days.</p><p>In six small lakes, bass got harder to catch as the season went on, even though every one went back. Two months with nobody fishing and it picked up again.</p><p>So try the water nobody\'s on, or show them something different.</p>','<a href="https://doi.org/10.1016/j.fishres.2010.03.011">Kuparinen and others 2010</a>, summary read. <a href="https://pubs.usgs.gov/publication/70193170">Wegener and others 2018</a>, summary read.'),
('spawn','When do crappie and bass spawn?','Crappie near 60 degrees. Bass from about 59 to 75','<p>That\'s water temperature, not air. Shallow, muddy coves warm up first. Don\'t set your watch by it. Fish go by the season too, and a biologist in Nebraska will tell you the magic numbers are overrated.</p>','<a href="https://cleanairtn.org/twra/fish/FishFacts/spawn.html">Tennessee Wildlife Resources Agency</a>. <a href="https://www.fws.gov/media/freshwater-fish-america-largemouth-bass">US Fish and Wildlife Service</a>. <a href="https://magazine.outdoornebraska.gov/?p=97014">Outdoor Nebraska</a>.'),
('rain','Is it good to fish in the rain or wind?','Rain, yes. Lightning, no','<p>If you hear thunder, get off the water and wait 30 minutes after the last one.</p><p>Wind can help. The German pike came easier when it blew. For the trout in Utah it made no difference. A kayak cares more than the fish do.</p>','<a href="https://www.weather.gov/safety/lightning">National Weather Service</a>. <a href="https://doi.org/10.1016/j.fishres.2010.03.011">Kuparinen and others 2010</a>, summary read. <a href="https://doi.org/10.1007/s42452-023-05379-8">Quigley and others 2023</a>.'),
('baro','Does barometric pressure matter for fishing?','Less than you\'ve been told','<p>Water is heavy. Going down one foot changes the pressure on a fish by about 0.88 on your barometer. A strong front usually moves it less than that, so a fish can cancel out the whole thing by moving a few inches.</p><p>The one feeding test I could find used yellow perch. They ate about the same with the pressure going up, going down or sitting still. It was small, 12 trials.</p><p>A front also brings wind, clouds and a change in temperature. If the fishing changes, I\'d look there first.</p>','<a href="https://pines.bemidjistate.edu/j-earth-life-sci/50/">VanderWeyst 2014, Bemidji State</a>. The inches are just the weight of water.'),
('color','What color lure should I use?','The one you\'ll keep in the water','<p>Anglers in Canada caught 119 largemouth on six colors of worm, and no color clearly beat the others. The bright ones did catch bigger bass, by about an inch.</p><p>Change your depth, your speed or your spot before you change your color.</p><p><a href="../science/does-lure-color-matter-bass.html">Everything they tested on color</a></p>','<a href="https://doi.org/10.1016/j.fishres.2015.06.010">Moraga, Wilson and Cooke 2015</a>, summary read.'),
('what','What fish is this?','Tap a few pictures and I\'ll name it','<p>No photo to send and nothing to download. It\'s built for fish in Kansas, but bass, crappie, catfish and sunfish look the same where you are.</p><p><a class="btn" href="../app/?catch">Name my fish</a></p>',''),
('eat','Do I need a license, and how many can I keep?','Your state decides. Almost everybody needs one','<p>Most states let young kids fish without one, and the ages are different everywhere. Limits can change from one lake to the next, so read the sign at the ramp.</p><p><a class="btn st" hidden href="../app/">Limits on this lake</a><a class="btn q" href="https://www.takemefishing.org/get-your-fishing-license/#stateList">Find my state\'s license</a></p>','The Fish and Wildlife Service <a href="https://www.fws.gov/initiative/fishing/purchase-fishing-license">sends you to that same list</a>.'),
]
CSS='''<style>#me{font-family:inherit;font-size:17px;line-height:1.2;cursor:pointer;border:0}#whol{font-size:18px;margin:6px 0 0}#whol b{color:var(--sun)}
.jump{columns:2 260px;column-gap:36px;list-style:none;padding:0;margin:26px 0 0;max-width:860px}.jump li{break-inside:avoid;border-top:1px solid var(--line)}.jump a{display:block;padding:11px 0;color:var(--ink);text-decoration:none;font-weight:600}
.qa{max-width:700px;border-top:3px solid var(--sun);margin:44px 0 0;padding:14px 0 0;scroll-margin-top:14px}.qa h2{margin:0 0 5px;font-family:-apple-system,system-ui,"Segoe UI",Roboto,sans-serif;font-weight:600;font-size:18px;line-height:1.35;color:var(--mid)}.qa .big{font:600 clamp(25.6px,5.9vw,36.8px)/1.08 var(--f);letter-spacing:-.02em;margin:0 0 14px;text-wrap:balance}.qa .lv{background:var(--card);border-radius:14px;padding:16px 18px 6px;margin:0 0 18px}.qa .lv p{margin:0 0 10px}.nl{list-style:none;margin:0 0 10px;padding:0}.nl li{display:flex;justify-content:space-between;gap:14px;border-top:1px solid var(--line)}.nl li:first-child{border:0}.nl a{padding:10px 0;font-weight:600;color:var(--ink)}.nl span{color:var(--mid);white-space:nowrap;padding:10px 0}.sp{margin:0 0 10px;font-size:16px}.sp td:nth-child(3),.sp th:nth-child(3){white-space:normal}.qa .src{color:var(--mid);font-size:14.5px;margin-top:16px}.qa .src a{color:var(--mid)}</style>'''
def pts():
    P=json.load(open(R+'/data/lake_points.json'));A=json.loads(re.search(r'window\.ALL=(\[.*?\]);\n',rd('all.js'),re.S)[1]);K={k['s']:k for k in json.loads(re.search(r'const LAKES=(\[.*?\]);?\s*(?:\n|const|$)',rd('app/lakes.js'),re.S)[1])};out={}
    def tt(p):
        m=re.search(r'const c=(\[[\d.,-]+\])',rd(p)) if os.path.exists(D+p) else None
        if not m:return None
        c=json.loads(m[1]);return ''.join(chr(max(32,min(110,round(c[min(72,i*2)])))) for i in range(37))
    def d60(p):
        m=re.search(r'class="cd" data-d60="(\d\d-\d\d)"',rd(p)) if p and os.path.exists(D+p) else None
        return [m[1]] if m else []
    link={}
    for k in P:
        if k.startswith('temp/'):
            m=re.search(r'href="\.\./app/\?lake=([a-z0-9-]+)"',rd(k+'.html'))
            if m:link[m[1]]=k
    for n,s,u,f,*_ in A:
        if f=='k':
            sl=re.search(r'([^/=]+?)(?:\.html)?$',u)[1];c=K[sl]['c'];t=None if sl in HOLD or sl not in link else tt(link[sl]+'.html');out[u]=[round(c[0],3),round(c[1],3)]+([t]+d60(link[sl]+'.html') if t else [])
        else:
            v=P[u[:-5]];t=tt(u) if u.startswith('temp/') else None;out[u]=[round(v['p'][0],3),round(v['p'][1],3)]+([t]+d60(u) if t else [])
    open(D+'ask/pts.js','w',encoding='utf8').write('/* Built by tools/ask_page.py. The middle of each lake, and its normal water temperature every ten days as one letter each, then the day it normally hits 60. No spots in here. */\nwindow.PTS='+json.dumps(out,separators=(',',':'),ensure_ascii=False)+';\n');return len(out),sum(len(x)>2 for x in out.values())
def main():
    a,b=pts();src=rd('science/does-lure-color-matter-bass.html');nav=re.search(r'<nav class="nav".*?</nav>',src,re.S)[0];foot=re.search(r'<footer>.*?</footer>',src,re.S)[0]
    T='Is Today a Good Day to Fish? 10 Questions Answered for Your Lake';d='Best time today, wind and lightning, barometric pressure, spawn dates and lakes near you. Free answers for 1,250 lakes, with the studies behind them.'
    strip=lambda s:re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',s))).strip()
    ld={"@context":"https://schema.org","@graph":[{"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"Flores Fishing","item":U},{"@type":"ListItem","position":2,"name":"Ask","item":U+"ask/"}]},{"@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":s+'. '+strip(re.sub(r'<p><a.*?</p>','',b,flags=re.S))}} for i,q,s,b,_ in Q if i not in('today','near','what')]}]}
    body=''.join(f'<section class="qa" id="{i}"><h2>{q}</h2><p class="big" aria-live="polite">{s}</p><div class="lv" hidden></div>{b}{f"<p class=src>{c}</p>" if c else ""}</section>' for i,q,s,b,c in Q)
    h=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{T}</title><meta name="description" content="{d}"><link rel="canonical" href="{U}ask/">
<meta property="og:site_name" content="Flores Fishing"><meta property="og:type" content="website"><meta property="og:title" content="{T}"><meta property="og:description" content="{d}"><meta property="og:url" content="{U}ask/"><meta property="og:image" content="{U}share.jpg"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../favicon.png"><link rel="apple-touch-icon" href="../icon-180.png"><link rel="stylesheet" href="../site.css">{CSS}<script type="application/ld+json">{json.dumps(ld,separators=(",",":"),ensure_ascii=False).replace("<",chr(92)+"u003c")}</script></head><body>
{nav.replace(' aria-current="page"','')}<main>
<h1>Ask it before you go</h1><p class="lead">Ten questions fishermen keep typing into Google, answered for your lake, right now. Free, no sign up.</p>
<div class="fnd" id="al"><label for="al-i">Which lake?</label><input id="al-i" type="search" placeholder="Type a lake, like Melvern" autocomplete="off" enterkeyhint="go"><div></div></div><button class="btn q" id="me" type="button">Use where I am</button>
<p id="whol" hidden>Answers for <b id="who"></b>. <a id="pg" href="../lakes/">See the lake</a></p>
<ul class="jump">{''.join(f'<li><a href="#{i}">{q}</a></li>' for i,q,*_ in Q)}</ul>
{body}
<div class="one"><h2>Write down what happened</h2><p>The best answer to all ten is what your lake did last time. Keep your own journal. It's free and it stays on your phone.</p><p><a class="btn" href="../app/?log">Start my journal</a></p></div>
</main>
<script src="ask.js" defer></script>
{foot}
</body></html>
'''
    open(D+'ask/index.html','w',encoding='utf8').write(h);print(a,'lakes,',b,'with water temperatures')
if __name__=='__main__':main()
