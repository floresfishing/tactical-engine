"""The launch call, the calmest ramp, my lake, no signal, and the home screen box. The weather is made up here so it runs with no network."""
import json,re,os,functools,threading,http.server,datetime as dt
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/docs/';rd=lambda p:open(R+p,encoding='utf8').read()
N=json.loads(re.search(r'window\.NEAR=(\{.*\});',rd('near.js'))[1])
IOS='Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1'
def test_ramps_are_real_places_and_the_derby_lakes_stay_out():
    r=N['ramp'];assert len(r)>40 and not {'bone-creek','cedar-creek','lake-fort-scott'}&set(r)
    for s,a in r.items():
        for la,lo,e,f,n in a:assert 36.9<la<40.1 and -102.1<lo<-94.5 and len(f)==8 and all(0<=x<15 for x in f),s
def test_the_icons_and_the_file_a_phone_needs():
    from PIL import Image
    m=json.loads(rd('manifest.json'));assert m['display']=='standalone' and m['start_url']=='/' and {'192x192','512x512'}<={i['sizes'] for i in m['icons']}
    for i in m['icons']:assert 'x'.join(map(str,Image.open(R+i['src'][1:]).size))==i['sizes']
def test_it_on_a_phone():
    from playwright.sync_api import sync_playwright
    H=functools.partial(type('Q',(http.server.SimpleHTTPRequestHandler,),{'log_message':lambda *a:None}),directory=R);v=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=v.serve_forever,daemon=True).start();B=f'http://127.0.0.1:{v.server_port}/'
    D0=dt.datetime(2027,4,24,5,0);ms=lambda d:d.strftime('%Y-%m-%dT%H:%M:%S-05:00')
    def hours(r):
        o=[]
        for i in range(150):
            t=D0+dt.timedelta(hours=i);w=(6 if t.hour<11 else 20) if t.day==24 else 5 if t.day==25 else 22
            o.append(dict(startTime=ms(t),endTime=ms(t+dt.timedelta(hours=1)),temperature=55,windSpeed=f'{w} mph',windDirection='S',shortForecast='Sunny',probabilityOfPrecipitation=dict(value=0)))
        r.fulfill(json=dict(properties=dict(periods=o)))
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);E=[]
        def new(ua):
            c=b.new_context(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True,user_agent=ua,timezone_id='America/Chicago',service_workers='block');c.clock.install(time=dt.datetime(2027,4,24,10,10,tzinfo=dt.timezone.utc))
            c.route(lambda u:not u.startswith(B),lambda r:r.abort());c.route('https://api.weather.gov/points/**',lambda r:r.fulfill(json=dict(properties=dict(forecastHourly='https://api.weather.gov/h',timeZone='America/Chicago'))));c.route('https://api.weather.gov/h',hours)
            g=c.new_page();g.on('pageerror',lambda e:E.append(str(e)));return c,g
        c,g=new(IOS);g.goto(B);assert g.is_visible('#ins');g.click('#ins .btn');assert 'Add to Home Screen' in g.inner_text('#iss');g.keyboard.press('Escape');assert not g.is_visible('#iss')
        g.fill('#fl','perry');g.wait_for_selector('.fnd button');assert 'Perry Reservoir' in g.inner_text('.fnd button >> nth=0');g.press('#fl','Enter');g.wait_for_selector('#out .vd.c0');t=g.inner_text('#out .lc');assert 'Today' in t and 'Good until 11 AM' in t and 'Out of the south' in t,t
        g.click('#out [data-h=boat]');g.wait_for_selector('#out .rw');t=g.inner_text('#out .rp');assert 'Calmest ramps in a south wind' in t and 'upwind' in t
        first=g.get_attribute('#out .rw a >> nth=0','href').split('destination=')[1];f=[x for x in N['ramp']['perry'] if f'{x[0]},{x[1]}'==first][0];assert f[3][4]==min(x[3][4] for x in N['ramp']['perry'])
        g.click('#out [data-d="1"]');assert 'Good all day' in g.inner_text('#out .vd');g.click('#out [data-d="2"]');assert 'Too much wind' in g.inner_text('#out .vd')
        g.click('#out [data-mine]');g.go_back();g.wait_for_selector('#hl .vd.c0');assert 'Perry Reservoir' in g.inner_text('#hl h2') and g.is_visible('#hl #ins') and g.locator('.hm > h1').bounding_box()['height']<3
        c.unroute('https://api.weather.gov/points/**');c.unroute('https://api.weather.gov/h');g.goto(B);c.clock.run_for(4000);g.wait_for_selector('#hl .vd.c0',timeout=15000);assert 'No signal' in g.inner_text('#hl .lc') and 'Good until 11 AM' in g.inner_text('#hl .vd')
        assert g.evaluate('()=>document.documentElement.scrollWidth')<=390
        g.click('#hl .un');assert not g.is_visible('#hl') and g.locator('.hm > h1').bounding_box()['height']>20
        c,g=new(IOS.replace(' Safari/604.1','')+' [FBAN/FBIOS;FBAV/500.0]');g.goto(B);g.click('#ins .btn');t=g.inner_text('#iss');assert 'Facebook' in t and 'Safari' in t and g.is_visible('#iss button')
        c,g=new('Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/140');g.goto(B);assert not g.is_visible('#ins')
        assert not E,E;b.close()
    v.shutdown()
