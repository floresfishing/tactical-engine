"""The January 1, 2027 pass: lake levels, the briefing, the phone install, the home lake locker, the one-foot buttons, the answer boxes, the forecast tool and the test map. No network."""
import functools,http.server,json,os,re,subprocess,sys,threading,time
T=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/';R=T+'docs/';sys.path[:0]=[T+'tools',T+'data']
rd=lambda p:open(R+p,encoding='utf8').read()
AND='Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36'
def server():
    H=functools.partial(type('Q',(http.server.SimpleHTTPRequestHandler,),{'log_message':lambda *a:None}),directory=R);v=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=v.serve_forever,daemon=True).start();return v,f'http://127.0.0.1:{v.server_port}/'
def test_nothing_google_sees_moved():
    import seo_lock;assert seo_lock.problems()==[]
def test_no_old_gauge_addresses_anywhere():
    F=subprocess.run(['git','-c','safe.directory=*','ls-files','*.py','*.js','*.html'],cwd=T,capture_output=True,text=True).stdout.split();assert len(F)>1000
    for f in F:
        if f.startswith('tests/') or f=='tools/audit_site.py' or not os.path.exists(T+f):continue
        assert not re.search(r'waterservices\.usgs\.gov|ogcapi/v0',open(T+f,encoding='utf8',errors='replace').read()),f
def test_every_lake_with_temperatures_is_in_the_search():
    A=json.loads(re.search(r'window\.ALL=(\[.*?\]);\n',rd('all.js'),re.S)[1]);s=json.dumps(A);P=[f for f in os.listdir(R+'temp') if f.endswith('.html') and f!='index.html' and not f.startswith('crappie-spawn-')]
    assert len(P)==1129 and not [p for p in P if f'temp/{p}' not in s]
def test_the_forecast_tool_reads_last_year_back_and_stops_on_junk(tmp_path):
    import update_kdwp_forecast as u;raw,i,n,S=u.book();N=dict(blu='BLUE CATFISH',chn='CHANNEL CATFISH',flt='FLATHEAD CATFISH',blg='BLUEGILL',lmb='LARGEMOUTH BASS',smb='SMALLMOUTH BASS',crp='WHITE CRAPPIE',wht='WHITE BASS',wal='WALLEYE')
    t='\n'.join(N[k]+'\n'+'\n'.join(f'{r[0]}  {r[1]}  {r[2]}  {r[3]}  {r[4]}  G' for r in S[k]) for k in S);new,bad=u.read(t,S);assert not bad,bad
    assert {k:[r[5] for r in new[k]] for k in S}=={k:[r[5] for r in S[k]] for k in S}
    f=tmp_path/'f.txt';f.write_text(t+'\nSomewhere Nobody Knows Lake 4 3 2 1 G\n');before=rd('app/lakes.js');assert u.main([str(f),'--year','2027','--write'])==1 and rd('app/lakes.js')==before
    lock=t.replace('WHITE CRAPPIE\n','WHITE CRAPPIE\nBOURBON CO. CEDAR CREEK LAKE 9 8 7 1 G\n');new,bad=u.read(lock,S);assert not bad and len(new['crp'])==len(S['crp'])
def test_the_test_map_is_hidden_and_has_every_two_feet():
    h=rd('preview/milford-vector.html');assert 'noindex' in h and 'preview/' not in rd('sitemap.xml')+rd('index.html')+rd('maps/index.html') and os.path.getsize(R+'preview/milford.pmtiles')<1_000_000 and open(R+'preview/milford.pmtiles','rb').read(7)==b'PMTiles'
def test_on_a_phone():
    from playwright.sync_api import sync_playwright
    v,B=server()
    def corps(r):
        q=r.request.url;now=int(time.time()*1000)
        if 'Elev' in q:r.fulfill(json=dict(values=[[now-h*36e5,1037.0+h*.01,0] for h in range(170,-1,-1)]),headers={'access-control-allow-origin':'*'})
        else:r.fulfill(json=dict(values=[[now-d*864e5,400,0] for d in range(3,-1,-1)]),headers={'access-control-allow-origin':'*'})
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']);E=[]
        def new(ua):
            import datetime as dt
            c=b.new_context(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True,user_agent=ua,timezone_id='America/Chicago',service_workers='block');c.route(lambda u:not u.startswith(B),lambda r:r.abort());c.route('https://cwms-data.usace.army.mil/**',corps)
            g=c.new_page();g.on('pageerror',lambda e:E.append(str(e)));return c,g
        c,g=new(AND);g.goto(B);assert g.is_visible('#ins')                              # Android gets the phone's own box in one tap
        g.evaluate("()=>{const e=new Event('beforeinstallprompt');e.prompt=()=>{window.ASKED=1};e.userChoice=Promise.resolve({outcome:'accepted'});dispatchEvent(e)}");g.click('#ins .btn');g.wait_for_function('()=>window.ASKED');g.wait_for_function("()=>document.querySelector('#ins').hidden")
        c,g=new(AND);g.goto(B);g.click('#ins .no');assert not g.is_visible('#ins');g.reload();assert not g.is_visible('#ins')     # no means no for 14 days
        g.evaluate("()=>localStorage.setItem('ff.ins',Date.now()-15*864e5)");g.reload();assert g.is_visible('#ins')
        for w in('app/','drain/','lakes/'):g.goto(B+w);assert not g.is_visible('#ins') if g.locator('#ins').count() else True
        c,g=new(AND);g.goto(B+'lakes/melvern.html');g.wait_for_function("()=>/1 foot high|1\\.0 feet high/.test(document.querySelector('#lv').textContent)")
        x=g.evaluate("()=>window.Res.read('melvern')");assert abs(x['el']-1037)<.02 and abs(x['day']+.24)<.02 and x['normal']==1036 and x['out']['v']==400,x
        g.goto(B+'drain/melvern.html');f=g.frames[1];f.wait_for_selector('#dn1',state='visible',timeout=40000);say=lambda d:f.wait_for_function(f"()=>/\\b{d} f(ee|oo)t/.test(document.querySelector('#half').textContent)",timeout=15000)
        f.evaluate("()=>{const l=document.querySelector('#wat');l.value=500;l.dispatchEvent(new Event('input'))}");g.wait_for_timeout(2500);n=int(re.search(r'(\d+) feet down',f.evaluate("()=>document.querySelector('#half').textContent"))[1])
        f.click('#dn1');say(n+1);f.click('#up1');g.wait_for_timeout(300);f.click('#up1');say(n-1);assert all(f.locator(i).bounding_box()['height']>=48 for i in('#dn1','#up1'))
        assert not E,E;b.close()
    v.shutdown()
def test_the_home_lake_opens_with_no_signal_even_after_the_other_box_is_emptied():
    from playwright.sync_api import sync_playwright
    v,B=server()
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);c=b.new_context(viewport=dict(width=390,height=844));g=c.new_page();g.goto(B+'lakes/melvern.html');g.evaluate('()=>navigator.serviceWorker.ready');g.reload();g.wait_for_function('()=>navigator.serviceWorker.controller');g.click('[data-pin]')
        g.wait_for_function("async()=>{const k=await caches.open('ff-pinned-v1');return(await k.keys()).some(r=>/lakes\\/melvern/.test(r.url))}",timeout=30000);g.wait_for_timeout(2500)
        g.evaluate("async()=>{for(const k of await caches.keys())if(k.startsWith('site-'))await caches.delete(k)}");c.set_offline(True);v.shutdown();g.goto(B+'lakes/melvern.html');assert 'Melvern' in g.inner_text('h1') and g.evaluate("()=>getComputedStyle(document.documentElement).backgroundColor")=='rgb(6, 16, 30)';b.close()
def test_the_partner_line_stays_out_of_the_footer():
    for w,_,fs in os.walk(R):
        for f in fs:
            if f.endswith('.html'):t=open(os.path.join(w,f),encoding='utf8').read();assert 'Partner here' not in t and 'data-partner' not in t,f
