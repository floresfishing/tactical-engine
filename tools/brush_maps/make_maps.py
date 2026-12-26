import json,os,sys,re,time,io
import lakemap as m
from playwright.sync_api import sync_playwright
from PIL import Image
sys.path.insert(0,'/home/claude/shop/site/tools')
import base64;BC=base64.b64encode(open('/home/claude/shop/site/docs/app/bc.woff2','rb').read()).decode()
BUY='https://fishflores3.gumroad.com/l/brush-pile-maps'
TEN=[(('Ouachita Lake','Arkansas'),'Lake Ouachita',''),(('Bull Shoals Lake','Arkansas'),'Bull Shoals Lake','Arkansas side'),(('Norfork Lake','Arkansas'),'Norfork Lake','Arkansas side'),(('Beaver Lake','Arkansas'),'Beaver Lake','Arkansas'),(('Lanier Lake','Georgia'),'Lake Lanier',''),((('Kentucky Lake','Kentucky'),('Kentucky Lake','Tennessee')),'Kentucky Lake',''),(('Eufaula Lake','Oklahoma'),'Lake Eufaula',''),(('Grand Lake','Oklahoma'),'Grand Lake',''),(('Oologah Lake','Oklahoma'),'Oologah Lake',''),(('Cave Run Lake','Kentucky'),'Cave Run Lake','')]
sl=lambda s:re.sub(r'[^a-z0-9]+','-',s.lower()).strip('-')
if __name__=='__main__':
    what=sys.argv[1:] or ['pdf','web']
    for d in('full','free','web'):os.makedirs('maps/'+d,exist_ok=True)
    with sync_playwright() as p:
        b=p.chromium.launch()
        if 'pdf' in what:
            info=[]
            g=b.new_page(viewport=dict(width=816,height=1056))
            for k,n,w in TEN:
                L=m.Lake(list(k) if isinstance(k[0],tuple) else [k],n,w)
                if n in('Bull Shoals Lake','Norfork Lake'):L.extra=' Missouri keeps its own list for its side of the lake.'
                for kind,fr in(('full',None),('free',BUY)):
                    open('map.html','w').write(L.doc(fr));g.goto('file:///home/claude/spots/map.html');g.wait_for_timeout(300);f=f'maps/{kind}/'+(f'{n} Brush Pile Map.pdf' if kind=='full' else sl(n)+'-brush-pile-map.pdf')
                    tall=g.evaluate("[...document.querySelectorAll('section')].map((s,i)=>{const f=s.querySelector('footer'),t=[...s.children].filter(c=>c!==f).pop();return [i,Math.round(t.getBoundingClientRect().bottom-(f?f.getBoundingClientRect().top:s.getBoundingClientRect().bottom-30))]}).filter(x=>x[1]>0)");lab=g.evaluate("document.querySelectorAll('.nb').length");g.pdf(path=f,prefer_css_page_size=True,print_background=True,tagged=True)
                    print(kind,n,len(L.P),'spots',len(L.B),'sections',len(L.R),'ramps',os.path.getsize(f)//1024,'KB','too tall',tall,'labels',lab,flush=True)
                info.append(dict(n=n,keys=[list(q) for q in (k if isinstance(k[0],tuple) else [k])],spots=len(L.P),sections=len(L.B),free=len(L.B[L.freepick()]),letter=m.ltr(L.freepick()),slug=sl(n)))
            json.dump(info,open('maps/ten.json','w'))
        if 'web' in what:
            import brush_pages as bp
            g=b.new_page(viewport=dict(width=1200,height=800));ok=[]
            for k,a in m.LAKES.items():
                if a['n']<bp.MIN:continue
                n=bp.NM.get(k[0],k[0]);
                if os.path.exists(f'maps/web/{m.slug(*k)}.webp') and '-f' not in what:ok.append(m.slug(*k));continue
                L=m.Lake([k],n)
                if L.wet<.85:print('no map',k,round(L.wet,2));continue
                f=f'maps/web/{m.slug(*k)}.webp';g.set_content('<style>@font-face{font-family:BC;src:url(data:font/woff2;base64,'+BC+');font-weight:700}body{margin:0}</style>'+L.web());g.evaluate('document.fonts.ready');Image.open(io.BytesIO(g.screenshot())).convert('RGB').save(f,quality=80);ok.append(m.slug(*k))
            print(len(ok),'web maps')
        b.close()
