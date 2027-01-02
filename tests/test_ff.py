"""The shared helpers on a phone: pin, unpin, share, the count down, and what gets counted. Everything off this site is blocked, so nothing here reaches Clarity or Amazon."""
import functools,http.server,json,os,threading,pytest
pw=pytest.importorskip('playwright.sync_api');CH='/usr/bin/google-chrome';pytestmark=pytest.mark.skipif(not os.path.exists(CH),reason='no Chrome here')
D=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/docs'
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a):pass
    def send_error(s,c,*a,**k):
        if c!=404:return super().send_error(c,*a,**k)
        b=open(D+'/404.html','rb').read();s.send_response(404);s.send_header('Content-Type','text/html');s.send_header('Content-Length',str(len(b)));s.end_headers();s.wfile.write(b)
SAW="()=>(window.clarity.q||[]).map(a=>[...a].join(' '))"
def test_pin_share_count_down_and_counts():
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=D));threading.Thread(target=srv.serve_forever,daemon=True).start();B=f'http://127.0.0.1:{srv.server_port}/'
    try:
        with pw.sync_playwright() as p:
            b=p.chromium.launch(executable_path=CH,args=['--no-sandbox'])
            def new(day):
                c=b.new_context(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,service_workers='block');c.grant_permissions(['clipboard-read','clipboard-write'],origin=B[:-1]);c.clock.install(time=day)
                c.route('**/*',lambda r:r.continue_() if '127.0.0.1' in r.request.url else r.abort());g=c.new_page();g.bad=[];g.on('pageerror',lambda e:g.bad.append(str(e)));return g
            g=new('2026-12-29T12:00:00')
            g.goto(B+'temp/wister-lake.html');assert '60° in 8' in g.inner_text('.cd') and 'Normally' in g.inner_text('.cd')
            q=g.evaluate(SAW);assert 'set page_type temp_lake' in q and 'set has_pinned_lake false' in q and 'set state oklahoma' in q
            g.click('[data-pin]');assert 'unpin' in g.inner_text('[data-pin]') and 'event lake_pinned' in g.evaluate(SAW)
            g.evaluate("()=>{navigator.share=undefined}");g.click('[data-share]');g.wait_for_function("()=>/copied/.test(document.querySelector('[data-share]').textContent)");assert g.evaluate('()=>navigator.clipboard.readText()')=='Wister Lake. You in? https://fishflores.com/temp/wister-lake.html' and 'event lake_shared' in g.evaluate(SAW)
            v=json.loads(g.evaluate("()=>localStorage.getItem('ff.homeLake')"));assert v['p']=='temp/wister-lake.html' and v['n']=='Wister Lake' and v['s']=='Oklahoma'
            g.goto(B);g.wait_for_selector('#hl .un');assert 'Wister Lake' in g.inner_text('#hl') and g.inner_text('#hl [data-mine]')=='This is my lake';q=g.evaluate(SAW);assert 'set page_type home' in q and 'set has_pinned_lake true' in q
            g.click('#hl .un');assert not g.is_visible('#hl') and g.evaluate("()=>localStorage.getItem('ff.homeLake')") is None
            g.goto(B+'temp/crappie-spawn-texas.html');q=g.evaluate(SAW);assert 'set page_type temp_state' in q and 'set state texas' in q
            g.evaluate("()=>document.querySelectorAll('[data-track]').forEach(a=>a.addEventListener('click',e=>e.preventDefault()))")
            for t in('amazon','gumroad','beehiiv'):g.click(f'[data-track={t}] >> nth=0')
            q=g.evaluate(SAW);assert 'set last_asin B009F7KBR6' in q and {'event amazon_click','event gumroad_click','event beehiiv_click'}<=set(q) and not [x for x in q if 'identify' in x or '@' in x]
            g.goto(B+'temp/');assert not g.locator('.st li:visible').count();g.click('details.all >> nth=0 >> summary >> nth=0');g.click('details.st >> nth=0 >> summary');assert g.locator('.chips a').count()==28 and g.locator('#tackle').is_visible() and 'days' in g.inner_text('li[data-d60] >> nth=5');g.fill('#q','lanier');assert not g.locator('#tackle').is_visible() and g.locator('.st li:visible').count()>=1
            for u,t in(('gear.html','gear'),('brush/','brush'),('drain/','drain'),('nope/deeper/x.html','404')):
                g.goto(B+u);assert f'set page_type {t}' in g.evaluate(SAW),u;assert g.evaluate("()=>document.documentElement.scrollWidth")<=390,u
                assert all(h>=48 for h in g.evaluate("()=>[...document.querySelectorAll('nav.tb a')].map(a=>a.getBoundingClientRect().height)")) and g.locator('nav.tb a').count()==4,u
            assert g.evaluate("()=>getComputedStyle(document.documentElement).backgroundColor")=='rgb(6, 16, 30)'      # the 404 page finds its styles from any depth
            assert not g.bad,g.bad
            g=new('2027-03-30T12:00:00');g.goto(B+'temp/wister-lake.html');assert 'between 60 and 65' in g.inner_text('.cd')
            g=new('2027-06-01T12:00:00');g.goto(B+'temp/wister-lake.html');assert 'Past 60° for this year' in g.inner_text('.cd')
            b.close()
    finally:srv.shutdown()
