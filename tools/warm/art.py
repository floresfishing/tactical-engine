import json,lakes,math,subprocess,base64,io,datetime as D
from book import F
from shapely.geometry import shape
from pyproj import Transformer
from PIL import Image
from playwright.sync_api import sync_playwright
T=Transformer.from_crs(4326,5070,always_xy=True);G=[(f['properties']['STUSAB'],shape(f['geometry'])) for f in json.load(open('states.json'))['features'] if f['properties']['STUSAB'] not in('AK','HI','PR','VI','GU','MP','AS')]
K=[r for r in lakes.load() if r['ac']>=500 or 'KS' in r['sts']];PT=[T.transform(r['x'],r['y']) for r in K]
B=[T.transform(x,y) for _,g in G for p in (g.geoms if hasattr(g,'geoms') else [g]) for x,y in list(p.exterior.coords)[::6]];x0,x1=min(p[0] for p in B),max(p[0] for p in B);y0,y1=min(p[1] for p in B),max(p[1] for p in B);W=1000;z=W/(x1-x0);H=(y1-y0)*z;P=lambda p:((p[0]-x0)*z,(y1-p[1])*z)
ST=[(1,'#c92a2a'),(45,'#e8590c'),(75,'#f59f00'),(95,'#ffd43b'),(112,'#94d82d'),(130,'#38b2ac'),(150,'#4c8dff'),(185,'#a48bff')]
def col(q):
    q=max(1,min(185,q))
    for (a,c),(b,d) in zip(ST,ST[1:]):
        if q<=b:
            t=(q-a)/(b-a);h=lambda s:[int(s[i:i+2],16) for i in(1,3,5)];return '#%02x%02x%02x'%tuple(round(u+(v-u)*t) for u,v in zip(h(c),h(d)))
def us(line='#33406f',fill='#131c40'):
    d=''.join('<path d="'+''.join('M'+'L'.join('%.1f %.1f'%P(T.transform(*c)) for c in p.simplify(.02).exterior.coords)+'Z' for p in (g.geoms if hasattr(g,'geoms') else [g]) if p.area>.02)+'"/>' for _,g in G)
    o=sorted(zip(K,PT),key=lambda t:-t[0]['ac']);dots=''.join('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>'%(*P(p),1.7+5*math.sqrt(min(r['ac'],60000)/60000),col(r['up']['60'][0]) if r['up']['60'] else '#a48bff') for r,p in o)
    return f'<svg viewBox="-4 -4 {W+8} {H+8:.0f}" style="display:block;width:100%"><g fill="{fill}" stroke="{line}" stroke-width="1">{d}</g><g fill-opacity=".93">{dots}</g></svg>'
def pg(f,n,w):
    subprocess.run(['pdftoppm','-r','130','-f',str(n),'-l',str(n),'-png','-singlefile',f,'/tmp/pg']);im=Image.open('/tmp/pg.png').convert('RGB');b=io.BytesIO();im.resize((w,round(w*im.size[1]/im.size[0])),Image.LANCZOS).save(b,'JPEG',quality=90);return 'data:image/jpeg;base64,'+base64.b64encode(b.getvalue()).decode()
lab=lambda q:(D.date(2027,1,1)+D.timedelta(q-1)).strftime('%b')
bar='<div class=bar>'+''.join(f'<i style="background:{col(q)}"></i>' for q in range(1,186,4))+'</div><div class=bl><span>January</span><span>April</span><span>June</span></div>'
if __name__=='__main__':
    m=us();S=[pg('book/First to 60 Texas.pdf',1,520),pg('book/First to 60 Texas.pdf',2,520),pg('book/First to 60 Kansas.pdf',3,520)]
    h=f'''<meta charset=utf8><style>{F}*{{box-sizing:border-box;margin:0}}.x{{position:relative;overflow:hidden;width:1280px;height:720px;background:#0d1430;color:#fff;font:700 27px/1.25 A}}h1{{font:900 132px/.84 A;letter-spacing:-.05em}}.bar{{display:flex;height:16px;border-radius:8px;overflow:hidden}}.bar i{{flex:1}}.bl{{display:flex;justify-content:space-between;font:700 20px/1 A;margin-top:9px;color:#c8d0e6}}
#a .m{{position:absolute;right:-14px;top:132px;width:905px}}#a h1{{position:absolute;left:48px;top:44px}}#a p{{position:absolute;left:52px;top:372px;width:300px}}#a .l{{position:absolute;left:52px;bottom:46px;width:300px}}
#b{{background:#e9edf1}}#b img{{position:absolute;box-shadow:0 14px 40px #0004;width:470px}}#t{{width:600px;height:600px}}#t h1{{position:absolute;left:34px;top:34px;font-size:118px}}#t .m{{position:absolute;left:6px;top:226px;width:590px}}
#o{{width:1200px;height:630px}}#o .m{{position:absolute;left:180px;top:40px;width:1000px}}#o h2{{position:absolute;left:44px;top:40px;font:900 78px/.9 A;letter-spacing:-.04em;width:420px}}#o .l{{position:absolute;left:48px;bottom:44px;width:270px}}#o .bl{{font-size:17px}}#w{{width:1400px;background:#0d1430;padding:0}}</style>
<div class=x id=a><h1>First<br>to 60</h1><p>When 3,881 lakes normally warm up in spring</p><div class=m>{m}</div><div class=l>{bar}</div></div>
<div class=x id=b><img src="{S[0]}" style="left:40px;top:44px;transform:rotate(-3deg)"><img src="{S[1]}" style="left:410px;top:70px"><img src="{S[2]}" style="left:775px;top:44px;transform:rotate(3deg)"></div>
<div class=x id=t><h1>First<br>to 60</h1><div class=m>{m}</div></div><div class=x id=o><h2>When does your lake hit 60?</h2><div class=m>{m}</div><div class=l>{bar}</div></div><div id=w>{m}</div>'''
    open('/tmp/art.html','w').write(h)
    with sync_playwright() as p:
        b=p.chromium.launch();q=b.new_page(viewport=dict(width=1420,height=4000));q.goto('file:///tmp/art.html');q.wait_for_timeout(600)
        for i,n in(('a','cover1.png'),('b','cover2.png'),('t','thumb.png'),('o','card.png'),('w','us.png')):q.locator('#'+i).screenshot(path='ship/'+n)
        b.close()
    Image.open('ship/card.png').convert('RGB').save('ship/card.jpg',quality=86);Image.open('ship/us.png').convert('RGB').save('ship/us.webp',quality=82,method=6)
