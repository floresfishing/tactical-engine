import zoom,cfg,poster,base64,io
from PIL import Image
from playwright.sync_api import sync_playwright
D={c['slug']:c for c in cfg.LAKES}
def u(im,q=90):
    b=io.BytesIO();im.convert('RGB').save(b,'JPEG',quality=q);return 'data:image/jpeg;base64,'+base64.b64encode(b.getvalue()).decode()
import json
def at(s,fx,fy):
    a,b,c,d=json.load(open(f'out/{s}.json'))['box'];return a+fx*(c-a),d-fy*(d-b)
T={s:u(Image.open(f'out/w-{s}.png').resize((480,720),Image.LANCZOS)) for s in D}
big=u(zoom.crop(D['kentucky-lake'],at('kentucky-lake',.625,.495),n=1500,dpi=200))
cl=[('Birmingham, Kentucky','kentucky-lake',at('kentucky-lake',.61,.49)),('Bean Station, Tennessee','cherokee-lake',None),('Judson, North Carolina','fontana-lake',None),('Milford, Kansas','milford-lake',None)]
C=[(n,u(zoom.crop(D[s],xy,n=760,dpi=150))) for n,s,xy in cl]
o=['kentucky-lake','lake-guntersville','cherokee-lake','douglas-lake','table-rock-lake','fontana-lake','watts-bar-lake','milford-lake','clinton-lake','perry-lake']
H=f'''<meta charset=utf8><style>{poster.CSS}*{{box-sizing:border-box;margin:0}}.x{{position:relative;overflow:hidden;width:1280px;height:720px;background:#f1e8d4;color:#2b2622;font:500 30px/1.25 B}}h1{{font:400 104px/.95 C;letter-spacing:-.015em}}
#a .m{{position:absolute;right:0;top:0;width:760px;height:720px;object-fit:cover}}#a h1{{position:absolute;left:52px;top:64px;width:440px}}#a p{{position:absolute;left:54px;top:392px;width:400px}}#a .p{{position:absolute;right:26px;bottom:-40px;height:400px;box-shadow:0 14px 40px #0009}}
#b div{{display:grid;grid-template-columns:repeat(5,1fr);gap:16px 18px;padding:22px 34px}}#b img{{width:100%;display:block;box-shadow:0 3px 12px #0003}}#b{{height:760px}}#b div{{padding:24px 60px}}
#c{{display:grid;grid-template-columns:1fr 1fr;gap:6px;background:#2b2622}}#c span{{position:relative;overflow:hidden;height:357px}}#c img{{width:100%;height:100%;object-fit:cover}}#c b{{position:absolute;left:14px;bottom:12px;background:#f1e8d4;font:600 26px/1 B;padding:9px 13px}}
#t{{width:600px;height:600px}}#t img{{width:600px;height:600px;object-fit:cover}}</style>
<div class=x id=a><h1>The town under the lake</h1><p>A government map from before the dam, with today’s water on top. Ten lakes, ready to print.</p><img class=m src="{big}"><img class=p src="{T['kentucky-lake']}"></div>
<div class=x id=b><div>{''.join(f'<img src="{T[s]}">' for s in o)}</div></div>
<div class=x id=c>{''.join(f'<span><img src="{i}"><b>{n}</b></span>' for n,i in C)}</div>
<div class=x id=t><img src="{big}"></div>'''
open('/tmp/cov.html','w').write(H)
with sync_playwright() as p:
    b=p.chromium.launch();q=b.new_page(viewport=dict(width=1300,height=3000));q.goto('file:///tmp/cov.html');q.wait_for_timeout(700)
    for i,n in(('a','cover1'),('b','cover2'),('c','cover3'),('t','thumb')):q.locator('#'+i).screenshot(path=f'ship/{n}.jpg',type='jpeg',quality=90)
    b.close()
