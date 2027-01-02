"""The front page: type a town, pick how you're fishing, open a lake. The weather and the gauges are made up here so it runs with no network."""
import json,re,os,functools,threading,http.server,datetime as dt
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/docs/';rd=lambda p:open(R+p,encoding='utf8').read()
N=json.loads(re.search(r'window\.NEAR=(\{.*\});',rd('near.js'))[1])
def test_the_places_come_from_the_state_and_the_derby_lakes_stay_out():
    assert len(N['places'])>450 and all(37<=p[4]<=40.01 and -102.1<=p[5]<=-94.5 for p in N['places']) and len(N['towns'])>700
    t=json.dumps(N).lower();assert 'bone creek' not in t and 'bone-creek' not in t and 'lake fort scott' not in t and 'fort scott lake' not in t
    assert not {'bone-creek','cedar-creek','lake-fort-scott'}&({p[7] for p in N['places'] if p[7]}|set(N['off'])|set(N['walk'])|set(N['story']))
def test_every_walk_has_a_place_to_park_and_a_sane_distance():
    w={k:v for k,v in N['walk'].items() if v[0] is not None};assert len(w)>45 and all(0<=v[0]<5280 and 36.9<v[1]<40.1 for v in w.values())
def test_wyandotte_says_the_new_rule():
    p=[x for x in N['places'] if x[7]=='wyandotte-county'][0];assert 'January 1, 2027' in p[6] and 'boat permit' in p[6] and 'charges to fish' not in p[6]
def test_the_code_keeps_to_itself():
    s=rd('today.js');assert 'identify' not in s and not re.search(r'amazon|gumroad',s,re.I) and '\u2014' not in s and "A good first guess" in s and "Where I'd start" not in s
    assert set(re.findall(r'https://([a-z.]+)/',s))<={'api.weather.gov','api.waterdata.usgs.gov','cwms-data.usace.army.mil','www.google.com','fishflores.com'}
def test_town_to_lake_on_a_phone():
    from playwright.sync_api import sync_playwright
    H=functools.partial(type('Q',(http.server.SimpleHTTPRequestHandler,),{'log_message':lambda *a:None}),directory=R);v=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=v.serve_forever,daemon=True).start();B=f'http://127.0.0.1:{v.server_port}/'
    def hours():
        n=dt.datetime.now().replace(minute=0,second=0,microsecond=0);o=[]
        for i in range(60):
            t=n+dt.timedelta(hours=i);o.append(dict(startTime=t.strftime('%Y-%m-%dT%H:%M:%S-06:00'),endTime=(dt.datetime.now(dt.timezone.utc)+dt.timedelta(hours=i+1)).isoformat(),temperature=41,windSpeed='12 mph',windDirection='NW',shortForecast='Mostly Sunny',probabilityOfPrecipitation=dict(value=5)))
        return dict(properties=dict(periods=o))
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);c=b.new_context(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True)
        c.route(lambda u:not u.startswith(B),lambda r:r.abort());c.route('https://api.weather.gov/points/**',lambda r:r.fulfill(json=dict(properties=dict(forecastHourly='https://api.weather.gov/h',timeZone='America/Chicago',astronomicalData=dict(sunset='2026-12-31T17:15:00-06:00')))));c.route('https://api.weather.gov/h',lambda r:r.fulfill(json=hours()))
        g=c.new_page();E=[];g.on('pageerror',lambda e:E.append(str(e)));g.goto(B);g.fill('#fl','emporia');g.wait_for_selector('.fnd button');g.press('#fl','Enter');g.wait_for_selector('#out .lks')
        g.wait_for_function("()=>/41°/.test(document.querySelector('#ar').textContent)");t=g.inner_text('#out');assert 'Around Emporia' in t and 'Worth the drive' in t and 'mile' in t and 'northwest' in t
        g.click('#aft [data-v=crp]');g.wait_for_function("()=>/White crappie: /.test(document.querySelector('#out').textContent)");assert 'Worth the drive' not in g.inner_text('#out')
        g.goto(B+'?lake=melvern');g.wait_for_selector('.lks[open] .vd.c1');t=g.inner_text('.lks[open]')
        assert t.index('Right now')<t.index('Getting to the water')<t.index('More about this lake');g.click('.lks .more > summary');t=g.inner_text('.lks[open]')
        for w in('How deep is it?','What lives here','A good first guess','Getting to the water','Text it to a buddy','Take me to that parking'):assert w in t,w
        g.evaluate("()=>{navigator.share=undefined;navigator.clipboard.writeText=t=>{window.T=t;return Promise.resolve()}}");g.wait_for_function("()=>/41°/.test(document.querySelector('.lks .sk').textContent)");g.click('[data-send]');T=g.evaluate('()=>window.T');assert re.match(r'Melvern Reservoir\. (Today|Tomorrow): [Cc]hoppy all day\. Wind 12\.\n(?s:.*)Keep: bass 5 a day(?s:.*)You in\? https://fishflores.com/\?lake=melvern$',T),T
        assert g.evaluate('()=>document.documentElement.scrollWidth')<=390 and not E,E
        b.close()
    v.shutdown()
def test_a_catch_goes_to_buddies_without_the_spot():
    s=rd('app/log.js');i=s.index('async function tell(');f=s[i:s.index('ACT.tell')];assert 'Send it to my buddies' in s and not re.search(r'x\.(la|lo|d|bait|note)\b',f) and 'gps(' not in f
def test_the_derbies_stay_in_the_back():
    """Ernesto, Dec 30: keep it, but out of the way. One fold at the bottom of About, and a quiet way to see derby day on a lake."""
    a=rd('about.html');assert a.count('id="season"')==1 and a.count('kansaskayakanglers.com')>=1 and '<details class="all" id="season"><summary>' in a and 'app/?derby' in a
    for w,_,fs in os.walk(R):
        for f in fs:
            p=os.path.relpath(os.path.join(w,f),R)
            if f.endswith('.html') and p!='about.html':
                s=rd(p);assert 'kansaskayakanglers' not in s.lower() and 'Kansas Kayak Anglers' not in s and '#season"' not in s and not re.search(r'\d+ derby<',s),p
    s=rd('app/app.js');assert 'if(!/[?&]derby\\b/.test(location.search))for(const x of LAKES)delete x.e;' in s
