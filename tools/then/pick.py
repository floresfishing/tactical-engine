import json,sheets as S,numpy as np,os
from names import names
from pyproj import Transformer
from shapely.geometry import box
from shapely.ops import unary_union,transform
def pick(n,y,ymin=0,sc=24000,avoid=()):
    w,h=22.2*.0254*sc,31.6*.0254*sc;P=S.lake(n);lon,lat=P.centroid.x,P.centroid.y;z=int((lon+180)//6)+1
    T=Transformer.from_crs(4326,26900+z,always_xy=True);I=Transformer.from_crs(26900+z,4326,always_xy=True)
    cov=transform(T.transform,unary_union([box(r['cell'][0],r['cell'][1],r['cell'][0]+r['cell'][2],r['cell'][1]+r['cell'][2]) for r in S.items(n,y,24000,ymin) if r['id'] not in avoid]))
    H=json.load(open(f'out/h-{S.slug(n)}.json')) if os.path.exists(f'out/h-{S.slug(n)}.json') else [];N=[r for r in names(n) if 'historical' in r[0] or r[1]=='Populated Place'];Pm=transform(T.transform,P).simplify(30)
    pts=[(*T.transform(*p),1.) for p in H]+[(*T.transform(r[4],r[5]),8. if r[1]=='Populated Place' else 2.) for r in N];pts=np.array(pts) if pts else np.zeros((0,3))
    b=Pm.bounds;best=[]
    for cx in np.arange(b[0],b[2]+1,1200):
        for cy in np.arange(b[1],b[3]+1,1200):
            f=box(cx-w/2,cy-h/2,cx+w/2,cy+h/2);c=cov.intersection(f).area/f.area
            if c<.995:continue
            a=Pm.intersection(f).area/f.area
            if a<.07:continue
            m=(abs(pts[:,0]-cx)<w/2*.9)&(abs(pts[:,1]-cy)<h/2*.9) if len(pts) else [];s=(pts[m,2].sum() if len(pts) else 0)*(.5+min(a,.3)/.3)+60*min(a,.3)
            best.append((round(float(s),1),round(a,2),*[round(v,4) for v in I.transform(cx,cy)]))
    best.sort(reverse=True);return best[:1]+[q for q in best if abs(q[3]-best[0][3])>.09 or abs(q[2]-best[0][2])>.09][:2] if best else []
if __name__=='__main__':
    for n,y,m in (('Norris Lake',1936,1935),('Douglas Lake',1940,0),('Cherokee Lake',1941,0),('Guntersville Lake',1938,0),('Lake Hartwell',1960,1950),('Beaver Lake',1963,1957),('Folsom Lake',1954,1940),('Fontana Lake',1943,0),('Canyon Lake TX',1963,0),('Raystown Lake',1968,1955),('Lake Keowee',1968,1950),('Lake Jocassee',1968,1950),('Table Rock Lake',1957,1950),('Milford Lake',1964,1950),('Watts Bar Lake',1941,0),('Pickwick Lake',1937,0),('Stockton Lake',1960,1950),('Perry Lake',1962,1949)):
        try:print(n,pick(n,y,m))
        except Exception as e:print(n,'ERR',repr(e)[:200])
