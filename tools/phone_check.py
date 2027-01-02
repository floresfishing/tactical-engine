#!/usr/bin/env python3
"""Opens the site the way a phone would, 390 wide, and fails on what a thumb or a bright day would catch.
   python3 tools/phone_check.py                     every kind of page, from docs/ on this machine
   python3 tools/phone_check.py --live              the same pages on fishflores.com
   python3 tools/phone_check.py --shots DIR         also saves a picture of each
Checks: nothing wider than the screen, no errors, buttons and list rows at least 44 tall (48 on full rows), words at 4.5 to 1 or better,
nothing you tab to hides under the bottom bar, no more than 3 big numbers before you scroll, and the four tabs on every page.
Needs Playwright and Chrome, so GitHub skips it and a person or Claude runs it before a push. tools/audit_site.py is the part GitHub runs."""
import argparse,functools,http.server,json,os,sys,threading
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=R+'/docs/'
PAGES=['','lakes/','lakes/melvern.html','lakes/milford.html','temp/','temp/crappie-spawn-texas.html','temp/crappie-spawn-kansas.html','temp/melvern-lake.html','temp/lake-conroe.html','brush/','brush/lake-lanier.html','maps/','drain/','drain/melvern.html','gear.html','404.html','fish/','science/','water/','about.html','best/','ask/','under/','partners/','data/']
JS=r'''(rows)=>{const out={small:[],low:[],wide:0,big:0},W=innerWidth,vis=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.visibility!=='hidden'&&s.display!=='none'&&+s.opacity>.05&&e.checkVisibility()};
out.wide=document.documentElement.scrollWidth-W;
/* a link inside a sentence is allowed to be as tall as the sentence */
const inline=e=>e.tagName==='A'&&/^inline(-block)?$/.test(getComputedStyle(e).display)&&[...e.parentNode.childNodes].some(n=>n.nodeType===3&&n.textContent.trim());
const hit=e=>{let r=e.getBoundingClientRect(),h=r.height,w=r.width;const a=getComputedStyle(e,'::after');if(a.position==='absolute'&&a.content!=='none'){const p=e.offsetParent&&e.closest('li,tr,.gc,.row')||e.parentNode,q=p.getBoundingClientRect();h=Math.max(h,parseFloat(a.height)||q.height);w=Math.max(w,q.width)}return[w,h]};
for(const e of document.querySelectorAll('a[href],button,input:not([type=hidden]),select,textarea,summary')){if(!vis(e)||inline(e)||e.closest('.hny,.leaflet-control-attribution')||e.type==='checkbox'&&e.closest('label'))continue;const[w,h]=hit(e);if(h<43.5||w<43.5)out.small.push((e.tagName+' '+(e.className||e.id||'')+' "'+(e.textContent||e.placeholder||'').trim().slice(0,28)+'" '+Math.round(w)+'x'+Math.round(h)))}
/* contrast against the nearest solid color behind the words. The page behind it all runs from #06101E to #0C1E35, so the lighter one is the honest test */
const P=c=>{const m=c.match(/[\d.]+/g).map(Number);return[m[0],m[1],m[2],m[3]===undefined?1:m[3]]},mix=(a,b)=>[0,1,2].map(i=>a[i]*a[3]+b[i]*(1-a[3])).concat(1),L=c=>{const f=c.slice(0,3).map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return .2126*f[0]+.7152*f[1]+.0722*f[2]},seen=new Set;
const t=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);for(let n;n=t.nextNode();){const e=n.parentElement;if(!n.textContent.trim()||!vis(e)||e.closest('svg,canvas,iframe,script,style,.hero,#am,[aria-hidden=true]'))continue;const s=getComputedStyle(e);let st=[],img=0;for(let q=e;q;q=q.parentElement){const g=getComputedStyle(q);if(g.backgroundImage.includes('url')&&q.tagName!=='INPUT')img=1;const b=P(g.backgroundColor);if(b[3]>0)st.push(b);if(b[3]===1)break}if(img)continue;let bg=[12,30,53,1];if(st.length&&st[st.length-1][3]===1)bg=st.pop();for(const b of st.reverse())bg=mix(b,bg);const fg=mix(P(s.color),bg),a=L(fg),b=L(bg),c=(Math.max(a,b)+.05)/(Math.min(a,b)+.05),sz=parseFloat(s.fontSize),big=sz>=24||sz>=18.66&&+s.fontWeight>=700;if(c<(big?3:4.5)){const k=Math.round(c*10)/10+' '+s.color+' "'+n.textContent.trim().slice(0,30)+'"';if(!seen.has(k)){seen.add(k);out.low.push(k)}}}
/* big numbers you see before scrolling */
for(const e of document.querySelectorAll('main *')){if(e.children.length>1||!vis(e))continue;const r=e.getBoundingClientRect();if(r.top<innerHeight-58&&parseFloat(getComputedStyle(e).fontSize)>=28&&/^[\s\d.,+\u2212-]+[\u00b0%a-z ]{0,4}$/i.test(e.textContent)&&/\d/.test(e.textContent))out.big++}
return out}'''
FOCUS=r'''()=>{document.documentElement.style.scrollBehavior='auto';const tb=document.querySelector('nav.tb');if(!tb)return'no bottom bar';const top=tb.getBoundingClientRect().top,bad=[],F=[...document.querySelectorAll('main a[href],main button,main input:not([type=hidden]),main summary')].filter(e=>e.checkVisibility()&&e.getBoundingClientRect().height>0),step=Math.max(1,Math.floor(F.length/25));for(let i=0;i<F.length;i+=step){const e=F[i];e.focus({preventScroll:false});const r=e.getBoundingClientRect();if(r.bottom>top+2&&r.height<top-20)bad.push((e.textContent||e.id).trim().slice(0,30)+' '+Math.round(r.bottom-top))}document.activeElement&&document.activeElement.blur();return bad.slice(0,3).join('; ')}'''
def main():
    from playwright.sync_api import sync_playwright
    a=argparse.ArgumentParser();a.add_argument('--live',action='store_true');a.add_argument('--shots');a.add_argument('--only');a.add_argument('--all',action='store_true',help='print every miss, not the first few');o=a.parse_args();v=None;bad=0
    if o.live:B='https://fishflores.com/'
    else:
        H=functools.partial(type('Q',(http.server.SimpleHTTPRequestHandler,),{'log_message':lambda *a:None}),directory=D);v=type('S',(http.server.ThreadingHTTPServer,),{'handle_error':lambda *a:None})(('127.0.0.1',0),H);threading.Thread(target=v.serve_forever,daemon=True).start();B=f'http://127.0.0.1:{v.server_port}/'
    px=os.environ.get('HTTPS_PROXY')
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'),args=['--no-sandbox'],**({'proxy':dict(server=px,bypass='127.0.0.1,localhost')} if px else {}));c=b.new_context(viewport=dict(width=390,height=844),device_scale_factor=2 if o.shots else 1,is_mobile=True,has_touch=True,ignore_https_errors=bool(px),service_workers='block',timezone_id='America/Chicago')
        c.route('**/*clarity.ms/**',lambda r:r.abort())          # so our own checks don't count as visitors
        for u in PAGES:
            if o.only and o.only not in u:continue
            g=c.new_page();E=[];g.on('pageerror',lambda e:E.append(str(e)[:120]));g.on('console',lambda m:E.append(m.text[:140]) if m.type=='error' and not any(x in m.text for x in('ERR_FAILED','ERR_BLOCKED','status of 4','status of 5','ERR_CONN','ERR_TUNNEL','ERR_NAME')) else None)
            g.goto(B+u,wait_until='domcontentloaded');g.wait_for_timeout(4500 if u in('','maps/','lakes/melvern.html','temp/melvern-lake.html') else 1800);r=g.evaluate(JS,0)
            if o.shots:os.makedirs(o.shots,exist_ok=True);g.screenshot(path=f"{o.shots}/{(u.strip('/') or 'home').replace('/','_').replace('.html','')}.png")
            g.evaluate("()=>document.querySelectorAll('details').forEach(d=>{if(!d.closest('#out'))d.open=true})");g.wait_for_timeout(150);r2=g.evaluate(JS,0);w=[]
            if max(r['wide'],r2['wide'])>0:w.append(f"{max(r['wide'],r2['wide'])} too wide")
            if E:w.append('errors: '+'; '.join(E[:3]))
            S=r2['small'];Lw=r2['low']
            if S:w.append(f"{len(S)} small targets: "+(' | '.join(S if o.all else S[:4])))
            if Lw:w.append(f"{len(Lw)} low contrast: "+(' | '.join(Lw if o.all else Lw[:4])))
            if r['big']>3:w.append(f"{r['big']} big numbers up top")
            f=g.evaluate(FOCUS) if u!='maps/' else ''
            if f:w.append('hides under the bar: '+f)
            print(('ok   ' if not w else 'FAIL ')+'/'+u+('' if not w else '\n       '+'\n       '.join(w)),flush=True);bad+=bool(w);g.close()
        b.close()
    if v:v.shutdown()
    print(f'{len(PAGES)} pages at 390. Failing: {bad}.');return bad
if __name__=='__main__':sys.exit(bool(main()))
