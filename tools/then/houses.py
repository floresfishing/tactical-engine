"""Count the little black squares (buildings) on the old sheets that sit under today's lake."""
import sheets as S,inks as I,json,sys,cv2,numpy as np,rasterio,os
from pyproj import Transformer
from shapely.geometry import box
from shapely.ops import transform
from shapely import contains_xy
def run(n,y,ymin=0,avoid=()):
    P=S.lake(n);best={}
    for r in sorted(S.items(n,y,24000,ymin),key=lambda r:(r['y'],r['id'])):
        if r['id'] in avoid:continue
        x,yy,w=r['cell']
        if box(x,yy,x+w,yy+w).intersection(P).area>2e-5:best[r['cell']]=r
    out=[]
    for cell,r in best.items():
        s=rasterio.open(S.get(r['u']));a=S.level(s.read([1,2,3])).transpose(1,2,0);k,b,rd=I.split(a);nn,l,st,ct=cv2.connectedComponentsWithStats((k>127).astype(np.uint8),connectivity=8)
        w,h,ar=st[:,2],st[:,3],st[:,4];f=300*24000/(r['s']*300);ok=(w>=5)&(w<=16)&(h>=5)&(h<=16)&(ar>=.62*w*h)&(ar>=26);c=ct[ok]
        t=Transformer.from_crs(s.crs,4326,always_xy=True);X,Y=s.transform*(c[:,0],c[:,1]);lo,la=t.transform(X,Y);lo,la=np.array(lo),np.array(la)
        x,yy,cw=cell;q=(lo>x)&(lo<x+cw)&(la>yy)&(la<yy+cw)&contains_xy(P,lo,la);out+=[(round(float(i),5),round(float(j),5)) for i,j in zip(lo[q],la[q])]
        print(n,r['n'],r['y'],int(q.sum()),flush=True)
    json.dump(out,open(f'out/h-{S.slug(n)}.json','w'));return len(out)
if __name__=='__main__':
    Y=dict((c[0],int(c[3])) for c in __import__('survey').C)
    for n in sys.argv[1:]:print('==',n,run(n,Y[n]-1),flush=True)
