"""Builds docs/lakes/*.html from data/lake_guides.json. Run: python lake_pages.py
Rule: a page only carries what answers a question an angler asks. A fact with no use stays out."""
import html, json, pathlib
R = pathlib.Path(__file__).parent
L = json.loads((R / "data/lake_guides.json").read_text())
CHECKED = "December 21, 2026"
e = html.escape

CSS = """
:root{--ink:#12231f;--mid:#4d5f5a;--line:#cfd9d5;--soft:#eef3f1;--water:#17657f;--keep:#2c7a4b;--back:#c94f1b;--deep:#05080f}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:#fff;color:var(--ink);font:400 18px/1.55 Barlow,system-ui,sans-serif}
a{color:var(--water);text-underline-offset:3px}a:focus-visible{outline:3px solid var(--back);outline-offset:3px}
.bar{background:var(--deep);color:#fff}.bar div{max-width:760px;margin:auto;padding:12px 20px;display:flex;gap:10px;align-items:center;justify-content:space-between}
.bar a{color:#fff;text-decoration:none;font-weight:600}.bar .b{display:flex;gap:10px;align-items:center}.bar img{width:32px;height:32px;border-radius:50%}
main{max-width:760px;margin:auto;padding:0 20px 60px}
h1{font:700 clamp(38px,8.6vw,60px)/1 "Barlow Condensed",sans-serif;margin:34px 0 8px;text-wrap:balance}
h2{font:700 30px/1.1 "Barlow Condensed",sans-serif;margin:0 0 14px}
.where{color:var(--mid);margin:0}section{padding:34px 0 0}
p{margin:0 0 14px;max-width:64ch}
.today{display:grid;grid-template-columns:104px 1fr;gap:22px;align-items:start;margin-top:26px;padding-top:26px;border-top:4px solid var(--ink)}
.today.nolevel{grid-template-columns:1fr}
.today svg{width:104px;height:auto;display:block}
.big{font:700 34px/1.1 "Barlow Condensed",sans-serif;margin:0 0 6px}.note{color:var(--mid);font-size:16px}
.wind{display:flex;align-items:flex-end;gap:4px;height:112px;margin:12px 0 0;position:relative;border-bottom:2px solid var(--ink)}
.wind i{flex:1;background:var(--water);position:relative;min-width:0}.wind i.hi{background:var(--back)}
.wind i b{position:absolute;top:-21px;left:0;right:0;text-align:center;font:600 14px/1 Barlow;color:var(--ink)}
.hrs{display:flex;gap:4px;font-size:13px;color:var(--mid)}.hrs span{flex:1;text-align:center;min-width:0}
.board{margin:18px 0 8px}.board svg{width:100%;height:auto;display:block}
.key{display:flex;gap:18px;font-size:15px;color:var(--mid);margin:0 0 18px;flex-wrap:wrap}.key i{display:inline-block;width:16px;height:12px;margin-right:6px;vertical-align:-1px}
table{border-collapse:collapse;width:100%}td{padding:10px 12px 10px 0;border-top:1px solid var(--line);vertical-align:top}td:first-child{font-weight:600}
td small{display:block;color:var(--mid);font-size:15px}
ul.know{margin:0;padding:0;list-style:none}ul.know li{padding:10px 0;border-top:1px solid var(--line);max-width:66ch}
.btn{display:inline-block;background:var(--ink);color:#fff;text-decoration:none;font-weight:600;padding:12px 18px;border-radius:6px;margin:14px 10px 0 0}
.btn.alt{background:none;color:var(--ink);box-shadow:inset 0 0 0 2px var(--ink)}
.rank{margin:6px 0 14px}.rank div{display:grid;grid-template-columns:104px 1fr 44px;gap:10px;align-items:center;padding:4px 0;font-size:16px;color:var(--mid)}
.rank i{height:14px;background:var(--line);display:block}.rank .me{color:var(--ink);font-weight:600}.rank .me i{background:var(--keep)}
.lesson{background:var(--soft);margin:40px -20px 0;padding:30px 20px}.lesson p{font-size:19px}
.src{font-size:15px;color:var(--mid)}
.pick a{display:grid;grid-template-columns:1fr auto;gap:4px 14px;padding:16px 0;border-top:1px solid var(--line);text-decoration:none;color:var(--ink)}
.pick b{font:700 27px/1.1 "Barlow Condensed",sans-serif}.pick span{color:var(--mid);font-size:16px}.pick em{font-style:normal;font-weight:600;text-align:right;color:var(--water)}
@media(min-width:800px){.lesson{margin:40px 0 0;padding:34px;border-radius:8px}}
@media(max-width:480px){.today{grid-template-columns:84px 1fr;gap:16px}.today svg{width:84px}.wind i b{font-size:12px}.hrs{font-size:11px}}
"""

# One script for both page kinds. Levels: USGS (new API) or the Corps. Wind: National Weather Service.
JS = r"""
async function level(l){
  const now=Date.now(),wk=now-7*864e5;let pts;
  if(l.src==='usgs'){
    const r=await fetch('https://api.waterdata.usgs.gov/ogcapi/v0/collections/continuous/items?f=json&monitoring_location_id=USGS-'+l.id+'&parameter_code=62614&time=P7D&limit=1000&skipGeometry=true&properties=time,value');
    if(!r.ok)throw 0;pts=(await r.json()).features.map(f=>[Date.parse(f.properties.time),+f.properties.value]);
  }else{
    const q=new URLSearchParams({name:l.id,office:l.office,unit:'ft',begin:new Date(wk).toISOString(),end:new Date(now).toISOString(),'page-size':400});
    const r=await fetch('https://cwms-data.usace.army.mil/cwms-data/timeseries?'+q,{headers:{Accept:'application/json;version=2'}});
    if(!r.ok)throw 0;pts=(await r.json()).values.filter(v=>v[1]!=null).map(v=>[v[0],v[1]]);
  }
  pts=pts.filter(p=>p[1]>100).sort((a,b)=>a[0]-b[0]);
  const last=pts[pts.length-1];if(!last||now-last[0]>2*864e5)throw 0;
  return{ft:last[1],at:last[0],off:last[1]-l.normal,week:last[1]-pts[0][1]};
}
const IN=x=>{const a=Math.abs(x);return a<1?Math.round(a*12)+(Math.round(a*12)===1?' inch':' inches'):a.toFixed(1)+' feet'};
const offText=o=>Math.abs(o)<.13?'Right at normal':IN(o)+(o>0?' high':' low');
const moveText=w=>Math.abs(w)<.13?'Holding steady this week.':(w>0?'Up ':'Down ')+IN(w)+' in 7 days.';
"""
PAGE_JS = JS + r"""
const C=JSON.parse(document.getElementById('cfg').textContent),$=i=>document.getElementById(i);
if(C.level)level(C.level).then(d=>{
  $('lv').textContent=offText(d.off);
  const rising=d.week>.13,falling=d.week<-.13;
  $('mv').textContent=moveText(d.week)+' '+(rising?'Rising water usually pulls fish shallow, into whatever just got covered.':falling?'Falling water usually pulls fish off the bank, to the first drop-off.':'Steady water means fish have settled. Trust the pattern that worked last trip.');
  $('at').textContent=d.ft.toFixed(1)+' ft at '+new Date(d.at).toLocaleString([],{weekday:'short',hour:'numeric',minute:'2-digit'})+'. Normal is '+C.level.normal.toFixed(1)+' ft.';
  const y=100-Math.max(-6,Math.min(6,d.off))*13;$('w').setAttribute('y',y);$('w').setAttribute('height',Math.max(0,196-y));
}).catch(()=>{$('lv').textContent='Level feed is down';$('mv').textContent='Try again in a bit, or call the lake office.'});
fetch('https://api.weather.gov/gridpoints/'+C.grid+'/forecast/hourly').then(r=>{if(!r.ok)throw 0;return r.json()}).then(j=>{
  const P=j.properties.periods.filter(p=>Date.parse(p.endTime)>Date.now()),hr=p=>+p.startTime.slice(11,13),day=p=>p.startTime.slice(0,10);
  let ok=P.filter(p=>hr(p)>=7&&hr(p)<=18);if(!ok.length)throw 0;
  let d=day(ok[0]);if(ok.filter(p=>day(p)===d).length<4){const n=ok.find(p=>day(p)!==d);if(n)d=day(n)}
  ok=ok.filter(p=>day(p)===d);
  const mph=p=>Math.max(...p.windSpeed.match(/\d+/g).map(Number)),m=ok.map(mph),top=Math.max(...m),low=Math.min(...m);
  const today=new Date().toLocaleDateString('en-CA'),when=d===today?'today':new Date(d+'T12:00').toLocaleDateString([],{weekday:'long'});
  const temps=ok.map(p=>p.temperature),D={N:'north',S:'south',E:'east',W:'west'},dir=ok[m.indexOf(top)].windDirection.slice(-2).split('').map(c=>D[c]).join('');
  $('wh').textContent='Wind '+when+': '+(low===top?top:low+' to '+top)+' mph';
  $('wt').textContent=(top>=20?'Too much for a kayak on open water. Pick a protected cove or another day.':top>=15?'Rough for a kayak on open water. Stay near the '+dir+' bank, where the land blocks it.':'Good kayak wind.')+' Strongest out of the '+dir+'. Air '+Math.min(...temps)+' to '+Math.max(...temps)+'°F.';
  $('wb').innerHTML=ok.map((p,i)=>'<i class="'+(m[i]>=15?'hi':'')+'" style="height:'+Math.min(100,m[i]/30*100)+'%"><b>'+m[i]+'</b></i>').join('');
  $('hr').innerHTML=ok.map(p=>{const h=hr(p);return'<span>'+(h%12||12)+(h<12?'a':'p')+'</span>'}).join('');
}).catch(()=>{$('wh').textContent='Wind forecast is down';$('wt').textContent='Check weather.gov before you launch.'});
"""

def head(title, desc, path):
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="https://floresfishing.github.io/tactical-engine/lakes/{path}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><link rel="icon" href="../favicon.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@700&family=Barlow:wght@400;600&display=swap" rel="stylesheet"><style>{CSS}</style></head><body>
<div class="bar"><div><a class="b" href="../"><img src="../logo.png" alt="">Flores Fishing</a><a href="./">All lakes</a></div></div><main>"""

def gauge():
    """The staff gauge bolted to a dam, one mark per foot from 6 under normal to 6 over."""
    t = "".join(f'<path d="M46 {100-i*13}h{16 if i%2==0 else 9}" stroke="#12231f" stroke-width="2"/>' + (f'<text x="68" y="{105-i*13}" font-size="13" fill="#4d5f5a">{"+" if i>0 else ""}{i}</text>' if i%2==0 and i else "") for i in range(-6, 7))
    return f'<svg viewBox="0 0 116 200" role="img" aria-label="Lake level compared with normal, in feet"><rect x="8" y="4" width="38" height="192" fill="#eef3f1"/><rect id="w" x="8" y="196" width="38" height="0" fill="#17657f"/>{t}<path d="M4 100h60" stroke="#c94f1b" stroke-width="3"/><text x="68" y="105" font-size="13" font-weight="600" fill="#c94f1b">normal</text><path d="M46 4v192" stroke="#12231f" stroke-width="2"/></svg>'

def board(zones):
    """A bump board, 0 to 24 inches. Green is what you can keep."""
    X = lambda i: 14 + i * 28
    z = "".join(f'<rect x="{X(a)}" y="8" width="{(b-a)*28}" height="50" fill="#2c7a4b"/>' for a, b in zones)
    t = "".join(f'<path d="M{X(i)} 58v-{22 if i%3==0 else 12}" stroke="#12231f" stroke-width="2"/>' + (f'<text x="{X(i)}" y="82" text-anchor="middle" font-size="20" font-weight="600" fill="#12231f">{i}</text>' if i%3==0 else "") for i in range(25))
    edges = sorted({v for a, b in zones for v in (a, b) if 0 < v < 24})
    m = "".join(f'<path d="M{X(v)} 0v58" stroke="#12231f" stroke-width="5"/>' for v in edges)
    lab = " and ".join(("under " + str(b)) if a == 0 else ("over " + str(a) if len(zones) > 1 else f"{a} or longer") for a, b in zones)
    return f'<div class="board"><svg viewBox="0 0 700 90" role="img" aria-label="Measuring board. Largemouth you can keep: {lab} inches"><rect x="14" y="8" width="672" height="50" fill="#f3cdb9"/>{z}{t}{m}</svg></div><p class="key"><span><i style="background:#2c7a4b"></i>Can keep</span><span><i style="background:#f3cdb9"></i>Goes back</span><span>Largemouth, in inches</span></p>'

def page(x):
    n, s = x["name"], x["slug"]
    alt = f' Also called {x["alt"]}.' if x.get("alt") else ""
    o = [head(f"{n} Fishing Report: Conditions, Limits, Ramps (Kansas)", f"{n} near {x['near']}, Kansas. Today's wind{' and lake level' if x['level'] else ''}, what you can keep, ramps, and one thing to learn before you go.", s + ".html")]
    o.append(f'<h1>{e(n)} fishing report</h1><p class="where">Near {e(x["near"])}, Kansas. {e(x["acres"][0].upper()+x["acres"][1:])}{", "+x["depth"] if x.get("depth") else ""}.{alt}</p>')
    lv = f'{gauge()}<div><p class="big" id="lv">Checking the level</p><p id="mv"></p><p class="note" id="at"></p>' if x["level"] else "<div>"
    o.append(f'<div class="today{"" if x["level"] else " nolevel"}">{lv}</div></div>' if x["level"] else "")
    o.append('<section><h2 id="wh">Checking the wind</h2><p id="wt"></p><div class="wind" id="wb" style="margin-top:34px"></div><div class="hrs" id="hr"></div>')
    o.append('<p class="note" style="margin-top:16px">Orange is 15 mph or more. I couldn\'t find a live water temperature for this lake, so read it off your own graph. Under 60 degrees, dress for the water and not the air.</p></section>')
    rows = "".join(f'<tr><td>{e(r[0])}</td><td>{e(r[1])}</td><td>{e(r[2])}{"<small>"+e(r[3])+"</small>" if len(r)>3 else ""}</td></tr>' for r in x["limits"])
    o.append(f'<section><h2>What can I keep?</h2><p>{e(x["bassline"])}</p>{board(x["bass"])}<table>{rows}</table><p class="note" style="margin-top:14px">Checked {CHECKED}. The sign at the ramp and <a href="https://ksoutdoors.gov/Fishing/Fishing-Regulations">KDWP\'s current rules</a> win if they say something different.</p></section>')
    know = "".join(f"<li>{e(k)}</li>" for k in x["know"])
    algae = '<a class="btn alt" href="https://www.kdhe.ks.gov/777/Harmful-Algal-Blooms">Algae advisories</a>' if any("algae" in k for k in x["know"]) else ""
    o.append(f'<section><h2>Before you drive</h2><ul class="know">{know}</ul><a class="btn" href="https://www.google.com/maps/search/boat+ramp/@{x["lat"]},{x["lon"]},13z">Find the ramps</a>{algae}</section>')
    if x.get("p15") is not None:
        ranked = sorted((y for y in L if y.get("p15") is not None), key=lambda y: -y["p15"]); top = ranked[0]["p15"]
        b = "".join(f'<div class="{"me" if y is x else ""}"><span>{e(y["name"].replace(" Lake",""))}</span><i style="width:{y["p15"]/top*100:.0f}%"></i><span>{y["p15"]:.1f}</span></div>' for y in ranked)
        big = "None over 20 inches showed up." if x["p20"] == 0 else f"Bass over 20 inches: {x['p20']:.2f} for the same effort."
        o.append(f'<section><h2>Is it a good bass lake?</h2><p>Biologists shock the shoreline and count what floats up. This is how many bass over 15 inches they got for the same amount of effort at each derby lake.</p><div class="rank">{b}</div><p>{big} The heaviest bass in the sample was {x["big"]:.1f} pounds.</p></section>')
    t, *ps = x["lesson"]
    o.append(f'<section class="lesson"><h2>{e(t)}</h2>{"".join(f"<p>{e(p)}</p>" for p in ps)}</section>')
    derby = "The March 20, 2027 Kansas Kayak Anglers opener covers three lakes, and this is one of them." if x["derby"].startswith("March") else f"I fish a Kansas Kayak Anglers derby here on {x['derby']}."
    if x.get("my_read"): o.append(f'<section><h2>My read</h2><p>{e(x["my_read"])}</p></section>')
    o.append(f'<section><h2>Been out there lately?</h2><p>{e(derby)} Tell me what you saw and I\'ll add it. No spots, just water color, temperature and how it fished.</p><a class="btn" href="https://www.facebook.com/profile.php?id=61589792454767">Send a report</a><a class="btn alt" href="https://floresfishing.beehiiv.com">Get the newsletter</a></section>')
    src = ", ".join(f'<a href="{e(u)}">{e(a)}</a>' for a, u in x["src"])
    if x.get("p15") is not None: src += ', <a href="https://ksoutdoors.gov/Fishing/Fishing-Forecast/Black-Bass-Combined">KDWP 2026 black bass forecast</a>'
    feed = {"usgs": "U.S. Geological Survey", "cwms": "U.S. Army Corps of Engineers"}.get((x["level"] or {}).get("src"))
    o.append(f'<section class="src"><p>Limits and lake facts: {src}. {"Lake level: "+feed+". " if feed else ""}Wind: National Weather Service. By Ernesto Flores, former fisheries biologist. Wear your life jacket.</p></section></main>')
    cfg = json.dumps({"level": x["level"], "grid": x["grid"]})
    o.append(f'<script type="application/json" id="cfg">{cfg}</script><script>{PAGE_JS}</script></body></html>')
    return "".join(o)

def index():
    o = [head("Kansas Lake Fishing Reports: Level, Wind, Limits", "Today's lake level and wind, what you can keep, and one thing to learn at eight Kansas lakes.", "")]
    o.append('<h1>Pick a lake</h1><p class="where">Today\'s water, what you can keep, and one thing worth knowing at each.</p><section class="pick">')
    o += [f'<a href="{x["slug"]}.html"><b>{e(x["name"])}</b><em id="l-{x["slug"]}"></em><span>Near {e(x["near"])}</span><span></span></a>' for x in L]
    cfg = json.dumps({x["slug"]: x["level"] for x in L if x["level"]})
    o.append(f'</section></main><script type="application/json" id="cfg">{cfg}</script><script>{JS}for(const[k,l]of Object.entries(JSON.parse(document.getElementById("cfg").textContent)))level(l).then(d=>document.getElementById("l-"+k).textContent=offText(d.off)).catch(()=>{{}})</script></body></html>')
    return "".join(o)

if __name__ == "__main__":
    out = R / "docs/lakes"; out.mkdir(parents=True, exist_ok=True)
    for x in L: (out / f"{x['slug']}.html").write_text(page(x))
    (out / "index.html").write_text(index()); 
    base = "https://floresfishing.github.io/tactical-engine/"
    urls = [base, base + "lakes/"] + [f"{base}lakes/{x['slug']}.html" for x in L]
    (R / "docs/sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>")
    print("built", len(L) + 1)
