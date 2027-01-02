"""The one list of lakes, the zoomable map, the free data file, the box for other websites, and the plain questions. The network is made up here."""
import csv,json,os,re,subprocess,functools,threading,http.server,datetime as dt
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/';D=R+'docs/';rd=lambda p:open(D+p,encoding='utf8').read()
LOCK=('bone-creek','cedar-creek','lake-fort-scott')
ROWS=list(csv.DictReader(open(D+'data/kansas-lake-depths.csv',encoding='utf8')))
def serve():
    H=functools.partial(type('Q',(http.server.SimpleHTTPRequestHandler,),{'log_message':lambda *a:None}),directory=D);v=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=v.serve_forever,daemon=True).start();return v,f'http://127.0.0.1:{v.server_port}/'
def test_the_same_96_lakes_everywhere_and_the_derby_lakes_stay_out():
    S={r['slug'] for r in ROWS};assert len(S)==96 and not S&set(LOCK)
    for p in('maps/index.html','lakes/index.html','drain/index.html'):
        h=rd(p);assert set(re.findall(r'<li data-s="([^"]+)"',h))==S,p
        assert h.index('Milford')<h.index('Anthony City Lake'),p
    assert {f[:-5] for f in os.listdir(D+'maps/o')}==S
    for p in('maps/index.html','data/kansas-lake-depths.json','data/kansas-lake-depths.geojson','embed/lakes.js','partners/index.html','data/index.html'):
        t=rd(p).lower();assert not any(x in t for x in('bone creek','bone-creek','lake-fort-scott','lake fort scott')),p
def test_the_numbers_hold_together():
    raw=rd('app/lakes.js');L={l['s']:l for l in json.JSONDecoder().raw_decode(raw,raw.index('['))[0]};half=json.load(open(D+'app/half.json'));E=[0,5,10,20,30,55];off=[]
    for r in ROWS:
        m=[int(r[k]) for k in('under_5_ft_pct','5_to_10_ft_pct','10_to_20_ft_pct','20_to_30_ft_pct','over_30_ft_pct')];assert sum(m)==100 and min(m)>=0
        assert [int(r['deepest_ft']),int(r['average_ft']),int(r['acres'])]==L[r['slug']]['d'][:3] and 36.9<float(r['lat'])<40.1 and -102.1<float(r['lon'])<-94.5
        if r['slug'] in half:
            c=0
            for i,x in enumerate(m):
                if c+x>=50:off.append(abs(E[i]+(50-c)/x*(E[i+1]-E[i])-half[r['slug']]));break
                c+=x
    assert sum(off)/len(off)<1 and max(off)<4
    B={r['slug']:r['deep_bank_pct'] for r in ROWS}            # what the bank work on the same surveys already said
    for s,v in {'leavenworth-county-sfl':68,'gardner-city':64,'lone-star':62,'wyandotte-county':62,'lake-shawnee':48,'milford':23,'perry':22,'clinton':16,'cheney':1}.items():assert abs(int(B[s])-v)<=1,s
def test_the_box_leaves_visitors_alone():
    h=rd('embed/index.html');j=rd('embed/embed.js');assert 'clarity' not in (h+j).lower() and not re.search(r'localStorage|sessionStorage|document\.cookie',h+j)
    assert set(re.findall(r'https://([a-z.]+)/',j))<={'api.weather.gov','api.waterdata.usgs.gov','cwms-data.usace.army.mil','fishflores.com'}
    p=rd('partners/index.html');assert not re.search(r'\$\d',p) and 'biologist' not in p.lower()
def test_plain_questions():
    js='''global.window={};const fs=require('fs');for(const f of['ask.js','near.js'])eval(fs.readFileSync(process.argv[1]+f,'utf8'));const N=window.NEAR,P=N.places.map(r=>({n:r[0],w:r[1],k:r[2],a:r[3],s:r[7]||"",ks:1})),now=new Date(2027,0,1,12).getTime();
    console.log(JSON.stringify(JSON.parse(process.argv[2]).map(q=>{const o=window.Ask.read(q,N.towns,P,now);return[o.f,o.h,o.d,o.w&&o.w[0],o.x&&o.x.n,o.mi,o.me]})))'''
    Q={"calm lake for crappie near Emporia Saturday":["crp","","2027-01-02","Emporia",None,0,False],"where can I take my kids bank fishing near Topeka tomorrow":["","bank","2027-01-02","Topeka",None,0,False],"Is Milford good Sunday?":["","","2027-01-03",None,"Milford Reservoir",0,False],"walleye within 60 miles of Manhattan":["wal","","","Manhattan",None,60,False],"kayak bass near me this weekend":["bass","boat","2027-01-02",None,None,0,True],"white bass wichita":["wht","","","Wichita",None,0,False],"Ottawa bank":["","bank","","Ottawa",None,0,False],"fishing near Perry sat":["","","2027-01-02","Perry",None,0,False],"El Dorado crappie sunday":["crp","","2027-01-03",None,"El Dorado Reservoir",0,False],"where should I go":["","","",None,None,0,False]}
    out=json.loads(subprocess.run(['node','-e',js,D,json.dumps(list(Q))],capture_output=True,text=True,check=True,env={**os.environ,'TZ':'America/Chicago'}).stdout)
    for (q,w),g in zip(Q.items(),out):assert g==w,(q,g)
    assert not re.search(r'fetch|XMLHttp|https?://',rd('ask.js'))
def test_it_all_on_a_phone():
    from playwright.sync_api import sync_playwright
    v,B=serve()
    def hours(calm):
        n=dt.datetime.now().replace(minute=0,second=0,microsecond=0);o=[]
        for i in range(100):t=n+dt.timedelta(hours=i);o.append(dict(startTime=t.strftime('%Y-%m-%dT%H:%M:%S-06:00'),endTime=(dt.datetime.now(dt.timezone.utc)+dt.timedelta(hours=i+1)).isoformat(),temperature=50,windSpeed='4 mph' if calm else '22 mph',windDirection='S',shortForecast='Sunny',probabilityOfPrecipitation=dict(value=0)))
        return dict(properties=dict(periods=o))
    def point(r):
        la,lo=map(float,r.request.url.rsplit('/',1)[1].split(','));calm=abs(la-38.51)<.06 and abs(lo+95.72)<.1;r.fulfill(json=dict(properties=dict(forecastHourly='https://api.weather.gov/'+('calm' if calm else 'rough'),timeZone='America/Chicago')))
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);c=b.new_context(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True,timezone_id='America/Chicago',geolocation=dict(latitude=38.4,longitude=-96.18),permissions=['geolocation'])
        c.route(lambda u:not u.startswith(B),lambda r:r.abort());c.route('https://api.weather.gov/points/**',point);c.route('https://api.weather.gov/calm',lambda r:r.fulfill(json=hours(1)));c.route('https://api.weather.gov/rough',lambda r:r.fulfill(json=hours(0)))
        g=c.new_page();E=[];g.on('pageerror',lambda e:E.append(str(e)))
        g.goto(B+'maps/');g.wait_for_selector('#am canvas');top=lambda:g.inner_text('#ll li:not([hidden]) b');assert top()=='Milford Lake'
        g.click('[data-o=deep]');assert top()=='Wilson Lake';g.click('[data-o=near]');g.wait_for_function("()=>/closest first/.test(document.querySelector('#lln').textContent)");assert top()!='Wilson Lake'
        g.fill('#q','melvern');assert g.locator('#ll li:not([hidden])').count()==2;g.click('#ll li:not([hidden])>a');assert 'Open the depth map' in g.inner_text('#ll li.on')
        g.goto(B+'maps/?lake=melvern');g.wait_for_selector('#amc:not([hidden])');assert 'Melvern Lake' in g.inner_text('#amc');g.wait_for_selector('#am img.bt')
        # the lake with no wind should win over closer ones that are blowing
        g.goto(B);g.fill('#fl','calm kayak lake near emporia tomorrow');g.wait_for_selector('.ak');g.press('#fl','Enter');g.wait_for_selector('.pk3 li');assert 'Melvern' in g.inner_text('.pk3 li:first-child') and 'looks best' in g.inner_text('#pl')
        g.click('.pk3 li:first-child summary');g.wait_for_selector('.pk3 .vd.c0');assert g.inner_text('.pk3 .vd')=='Good all day' and g.inner_text('.pk3 .dys [aria-pressed=true]')=='Tomorrow'
        assert g.evaluate('()=>document.documentElement.scrollWidth')<=390
        g.goto(B+'embed/?lake=melvern');g.wait_for_selector('#vd.c0');g.goto(B+'embed/?at=34.2,-83.95&name=%3Cb%3EHi');g.wait_for_selector('#vd.c2');assert g.inner_text('h1')=='<b>Hi'
        g.goto(B+'partners/');g.fill('#pq','melvern');g.click('#po button');assert 'lake=melvern"' in g.input_value('#pc')
        for u in('maps/','lakes/','drain/','partners/','data/'):g.goto(B+u);assert g.evaluate('()=>document.documentElement.scrollWidth')<=390,u
        assert not E,E;b.close()
    v.shutdown()
