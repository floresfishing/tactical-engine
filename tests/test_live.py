"""The live map on the front page. Readings are made up here so it runs with no network."""
import json,re,os,functools,threading,http.server,datetime as dt
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/docs/';rd=lambda p:open(R+p,encoding='utf8').read()
F=json.loads(re.search(r'window\.FFW=(\{.*?\})</script>',rd('index.html'))[1])
def test_the_lakes_on_it():
    assert len(F['lakes'])==25 and len(F['therm'])==19 and not {'bone-creek','cedar-creek','lake-fort-scott'}&{l['s'] for l in F['lakes']}
    for k in('lakes','therm'):
        P=[x['b'] for x in F[k]];assert all(((a[0]-b[0])**2+(a[1]-b[1])**2)**.5>50 for i,a in enumerate(P) for b in P[i+1:]),'two circles sit on top of each other'
def test_normal_levels_match_the_corps_and_the_bureau():
    n={l['s']:l['l']['normal'] for l in F['lakes'] if 'l' in l};assert n['john-redmond']==1041 and n['cheney']==1421.6 and n['cedar-bluff']==2144 and n['kanopolis']==1463
    assert '1420.7' not in rd('lakes/cheney.html') and '"normal":1039' not in rd('app/lakes.js')
def test_it_only_talks_to_the_government():
    s=rd('live.js');assert set(re.findall(r'https://([a-z.-]+)/',s))=={'api.weather.gov','api.waterdata.usgs.gov','cwms-data.usace.army.mil'} and 'geolocation' not in s and '\u2014' not in s
def test_wind_level_water_and_a_tap():
    from playwright.sync_api import sync_playwright
    H=functools.partial(type('Q',(http.server.SimpleHTTPRequestHandler,),{'log_message':lambda *a:None}),directory=R);v=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=v.serve_forever,daemon=True).start();B=f'http://127.0.0.1:{v.server_port}/'
    U=dt.datetime.now(dt.timezone.utc).replace(minute=0,second=0,microsecond=0)
    def wind(r):
        w=22 if 'ICT/46,36' in r.request.url else 4 if 'TOP/80,24' in r.request.url else 12
        r.fulfill(json=dict(properties=dict(periods=[dict(startTime=(U+dt.timedelta(hours=i)).isoformat(),windSpeed=f'{w if i<5 else 6} mph') for i in range(60)])))
    def usgs(r):
        f=lambda i,x:dict(properties=dict(monitoring_location_id='USGS-'+i,time=U.isoformat(),value=str(x)),geometry=dict(coordinates=[-97.794,37.726]))
        r.fulfill(json=dict(features=[f('07144790',1419.6),f('06910997',1037)] if '62614' in r.request.url else [f('07144790',4.6),f('07182510',3.0)]))
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);c=b.new_context(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True)
        c.route(lambda u:not u.startswith(B),lambda r:r.abort());c.route('https://api.weather.gov/gridpoints/**',wind);c.route('https://api.waterdata.usgs.gov/**',usgs)
        g=c.new_page();E=[];g.on('pageerror',lambda e:E.append(str(e)));g.goto(B);g.wait_for_function("()=>/Melvern is the calmest, 4 mph/.test(document.querySelector('.say').textContent)");assert 'Cheney has the most at 22' in g.inner_text('.say') and g.locator('.dots .d').count()==25
        g.evaluate("()=>{const h=document.querySelector('#lvh');h.value=6;h.dispatchEvent(new Event('input'))}");assert '25 lakes have just 6 mph' in g.inner_text('.say') and g.inner_text('.hr label')!='Right now'
        g.click('#lvm [data-v=level]');g.wait_for_function("()=>/Cheney is the lowest, 2.0 feet low/.test(document.querySelector('.say').textContent)")
        g.click('#lvm [data-v=water]');g.wait_for_function("()=>/Cheney Lake measured 40°/.test(document.querySelector('.say').textContent)");g.click('#lvm [data-v=wind]');g.evaluate("()=>{const h=document.querySelector('#lvh');h.value=0;h.dispatchEvent(new Event('input'))}")
        g.click('.lvl [data-s=melvern]');g.wait_for_selector('#out .lks[open] .dp');assert 'lake=melvern' in g.url
        g.go_back();g.wait_for_function("()=>!document.querySelector('#out .lks')");assert 'lake=' not in g.url and not E,E
        assert g.evaluate('()=>document.documentElement.scrollWidth')<=390;b.close()
    v.shutdown()
