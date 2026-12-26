import sys,json,subprocess,cfg,numpy as np
from PIL import Image,ImageDraw
from pyproj import Transformer
import sheets as S,os
def spot(c):
    f=f'out/h-{S.slug(c["lake"])}.json';i=json.load(open(f'out/{c["slug"]}.json'));x0,y0,x1,y1=i['box'];T=Transformer.from_crs(4326,i['epsg'],always_xy=True)
    p=[T.transform(*q) for q in (json.load(open(f)) if os.path.exists(f) else [])];p=np.array([q for q in p if x0+800<q[0]<x1-800 and y0+800<q[1]<y1-800])
    if not len(p):return (x0+x1)/2,(y0+y1)/2
    k=max(p,key=lambda q:(np.hypot(*(p-q).T)<700).sum());return p[np.hypot(*(p-k).T)<700].mean(0)
def crop(c,xy=None,n=560,dpi=150):
    i=json.load(open(f'out/{c["slug"]}.json'));x0,y0,x1,y1=i['box'];x,y=xy or spot(c);px=(.9+(x-x0)/(x1-x0)*22.2)*dpi;py=(.9+(y1-y)/(y1-y0)*31.6)*dpi
    subprocess.run(['pdftoppm','-r',str(dpi),'-x',str(int(px-n/2)),'-y',str(int(py-n/2)),'-W',str(n),'-H',str(n),'-png','-singlefile',f'out/{c["slug"]}.pdf','/tmp/q']);return Image.open('/tmp/q.png').convert('RGB')
if __name__=='__main__':
    L=[c for c in cfg.LAKES if c['slug'] in sys.argv[2:]] if len(sys.argv)>2 else cfg.LAKES;n=620;W=Image.new('RGB',((n+6)*3,(n+6)*((len(L)+2)//3)),'white')
    for k,c in enumerate(L):
        im=crop(c,n=n);ImageDraw.Draw(im).text((8,8),c['slug'],fill='red');W.paste(im,((k%3)*(n+6),(k//3)*(n+6)))
    W.save(sys.argv[1],quality=88)
