"""The home page. One job since December 30, 2026: where can I fish near me, how far is the walk, what's it like out there, and what lives in it.
Your town or a lake, how you're fishing, what you're after, and the closest places. Tap one and it all opens. Everything else on the site sits under that.
Keeps the top of the page that build_site.py writes (title, sharing, who we are) and lays out the rest. Run it after every other builder, then tools/bottom_bar.py.
   python3 tools/home_page.py"""
import re,os,sys,json
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=R+'/docs/';sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),R+'/data']
import boxes,live
h=open(D+'index.html',encoding='utf8').read();HEAD=h[:h.index('<body')];N=len(json.loads(re.search(r'window\.ALL=(\[\[.*?\]\]);',open(D+'all.js',encoding='utf8').read())[1]));T=re.search(r'Browse all ([\d,]+) lakes',open(D+'temp/index.html',encoding='utf8').read())[1];W=len([f for f in os.listdir(D+'app/m') if f.endswith('-w.json')])
foot=re.search(r'<footer>.*?</footer>',h,re.S)[0];fish=re.search(r'<div class="g sm">.*?</div>',h,re.S)[0];start=re.search(r'<div class="g">(?:(?!</div>).)*?lakes/clinton\.html.*?</div>',h,re.S)[0];best=re.search(r'<p class="pills">.*?</p>',h,re.S)[0];sign=re.search(r'<section class="sg".*?</section>',h,re.S)[0]
HEAD=re.sub(r'<link rel="preload"[^>]*>','',re.sub(r'<style id="home">.*?</style>|<style>.*?</style>','',HEAD,flags=re.S)).replace('</head>','')+'</head>'
from gear import SHELF
FIRST=['kansas','missouri','texas','oklahoma','tennessee','arkansas']
ST=sorted((f[14:-5] for f in os.listdir(D+'temp') if f.startswith('crappie-spawn-')),key=lambda s:(FIRST.index(s) if s in FIRST else 9,s))
IC=dict(temp='<path d="M10 14.2V5a2.5 2.5 0 0 1 5 0v9.200a4.500 4.500 0 1 1-5 0z"/><path d="M12.500 9v8"/>',deep='<path d="M3 7c2 0 2 1.500 4.500 1.500S10 7 12 7s2 1.500 4.500 1.500S19 7 21 7"/><path d="M4 13c3 5 6 7 8 7s5-2 8-7"/>',brush='<path d="M12 21V9M12 14l-5-4M12 12l5-5M12 18l6-4M12 18l-6-3"/>',gear='<path d="M12 3v8a4.500 4.500 0 1 0 4.500 4.500"/><path d="M16.500 15.500l-2.300 1.600M16.500 15.500l1.800 2"/><circle cx="12" cy="3.800" r="1"/>')
tile=lambda u,i,k,b,t:f'<a class="tile" href="{u}"><svg viewBox="0 0 24 24" aria-hidden="true">{IC[i]}</svg><span class="k">{k}</span><b>{b}</b><span>{t}</span></a>'
row=lambda u,b,s:f'<a class="row" href="{u}"><b>{b}</b><span>{s}</span></a>'
fold=lambda t,b:f'<details class="all"><summary>{t}</summary>{b}</details>'
BR=len([f for f in os.listdir(D+'brush') if f.endswith('.html') and f not in('index.html','how-to-load.html')]);K3=len(json.JSONDecoder().raw_decode((lambda s:s[s.index('['):])(open(D+'app/lakes.js',encoding='utf8').read()))[0])
NR=len(json.load(open(R+'/data/river_gauges.json'))['g'])and len(json.loads(re.search(r'window\.NEAR=(\{.*\});',open(D+'near.js',encoding='utf8').read())[1])['riv'])
PL=json.loads(re.search(r'window\.NEAR=(\{.*\});',open(D+'near.js',encoding='utf8').read())[1]);NP=len(PL['places']);NW=sum(v[0] is not None for v in PL['walk'].values());NS=len({y for x in json.loads(re.search(r'window\.ALL=(\[\[.*?\]\]);',open(D+'all.js',encoding='utf8').read())[1]) for y in x[1].split(' and ')})
ASKS=['Crappie near Emporia tomorrow','Calm lake for a kayak near Topeka Saturday','Bank fishing near Wichita this weekend','Is Milford good Sunday?','Walleye within 60 miles of Salina']
pick=lambda i,o:f'<p class="pick" id="{i}">'+''.join(f'<button type="button" data-v="{v}" aria-pressed="{"true" if n==0 else "false"}">{t}</button>' for n,(v,t) in enumerate(o))+'</p>'
body=f'''<body><!--home--><nav class="nav" aria-label="Main"><a class="b" href="./"><img src="logo.webp" alt="" width="40" height="40">Flores Fishing</a><a href="lakes/">Lakes</a><a href="fish/">Fish</a><a href="water/">Water</a><a href="science/">Science</a><a href="about.html">About</a></nav>
<main class="hm"><p class="eb" id="tdy">December 30, 2026</p><script>tdy.textContent=new Date().toLocaleDateString("en-US",{{weekday:"long",month:"long",day:"numeric"}})</script>
<div id="hl" hidden></div><h1>Check your lake before you head out</h1><p class="sub">Type a lake or a town. Or just ask, and it picks one by the wind, the drive and the fish counts.</p>
<section id="td"><div class="fnd"><input id="fl" type="search" aria-label="A lake, a town, or a question" placeholder="Lake, town, or just ask" autocomplete="off" enterkeyhint="go"><div aria-live="polite"></div></div><p class="go"><button class="btn" id="me" type="button">Use where I am</button></p><p class="chips qs">{"".join(f'<button type="button" data-ask="{q}">{q}</button>' for q in ASKS)}</p>
<div id="inw"><div id="ins" hidden><div><b>Put FishFlores on your phone</b><span>Opens right to your lake, like an app. No app store, no account.</span></div><button type="button" class="btn">Put it on my phone</button><button type="button" class="no">Not now</button></div></div>
<div class="flt"><p class="eb">How are you fishing?</p>{pick('how',[('bank','From the bank'),('boat','Kayak or boat')])}
<p class="eb">After anything special?</p>{pick('aft',[('','Anything'),('crp','Crappie'),('cat','Catfish'),('wal','Walleye'),('bass','Bass'),('wht','White bass')])}</div>
<div id="out"></div></section>{live.board()}<section>
<p class="s">{NP} public places to fish in Kansas, {NW} lakes with the walk measured, {NR} river spots with a live gauge, and {N:,} lakes in {NS} states. Your town stays on your phone. A rounded spot goes to the National Weather Service to get your forecast.</p></section><script src="warn.js" defer></script><script src="launch.js" defer></script><script src="ask.js" defer></script><script src="res.js" defer></script><script src="brief.js" defer></script><script src="today.js" defer></script>
<h2>Look something up</h2><div class="rows">{row('temp/','Water temperatures and crappie dates',f'{T} lakes, and when each one hits 60°')}{row('app/?catch','What did I catch?','And can I keep it at this lake?')}{row('drain/','Let the water out',f'{K3} Kansas lakes in 3D')}{row('maps/','Depth maps','Zoom in until you see the bottom')}{row('brush/','Brush pile maps',f'{BR} lakes in seven states, with GPS spots')}{row('ask/','Ten questions anglers ask','Lure color, barometer, rain, and when to go')}{row('under/',"What's under the lake",'Towns and roads from before the dam')}{row('data/','Free lake data','Every mapped lake in one file')}{row('partners/','Put your lake on your own site','For shops, marinas, guides and brands')}{row('gear.html','Everyday gear','Plain picks and why')}</div>
<div style="height:14px"></div>
{fold('When crappie spawn, by state','<ul class="chips">'+''.join(f'<li><a href="temp/crappie-spawn-{s}.html">{s.replace("-"," ").title()}</a></li>' for s in ST)+'</ul>')}
{fold('Which lake has the most?','<p>The state samples lakes with nets and electric current and counts what comes up. Pick a fish.</p>'+best)}
{fold('138 kinds of Kansas fish','<p>Type your town and see which ones live around you.</p>'+fish+'<p><a class="btn q" href="fish/">Find the fish around your town</a></p>')}
{fold('Worth knowing',f'''<div class="rows">{row('science/shad-removal-kansas.html',"Everybody says it's the shad",'So the state took out 99.8% of them at one lake and watched')}{row('science/blue-cats-and-channel-cats.html',"Won't the blue cats push out the channels?",'They looked at what 639 catfish had been eating')}{row('science/','All the science','What somebody measured, in plain words')}{row('water/','What happens to the water','Mud, dams, dry rivers, and how you can have a say')}</div>''')}
{fold('Start with a Kansas lake',start+'<p><a class="btn q" href="lakes/">All the lakes</a></p>')}
<div class="one"><h2>I won't tell you where they're biting</h2><p>You'll get the shape of the bottom, the conditions and what's been measured. Where they're biting, I don't know. Nobody does until they fish it.</p></div>
{sign}{boxes.TELL('')}</main>
{foot}
</body></html>
'''
open(D+'index.html','w',encoding='utf8').write(HEAD+body);print('home',len(HEAD+body)//1024,'KB')
