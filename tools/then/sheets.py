"""Get the old USGS sheets for a window and lay them flat in one UTM picture."""
import json,re,os,subprocess,numpy as np,rasterio,cv2
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_origin
from pyproj import Transformer,CRS
from shapely.geometry import shape,box
from shapely.ops import unary_union,transform
from shapely import make_valid
RES=2.032
def slug(n):return re.sub(r'\W+','-',n.lower())
def lake(n):
    fs=json.load(open(f'poly/{slug(n)}.json'))['features'];return unary_union([make_valid(shape(q['geometry'])) for q in fs])
def items(n,y,smax=24000,ymin=0):
    R=[]
    for i in json.load(open(f'tnm/{slug(n)}.json')):
        m=re.search(r'1:(\d+)-scale.*?for (.*?) (\d{4})$',i['title']);u=(i.get('urls') or {}).get('GeoTIFF')
        if not(m and u) or not(ymin<=int(m[3])<=y) or int(m[1])>smax:continue
        b=i['boundingBox'];cx,cy=(b['minX']+b['maxX'])/2,(b['minY']+b['maxY'])/2;w=b['maxX']-b['minX']
        R.append(dict(s=int(m[1]),y=int(m[3]),n=m[2],u=u,cell=(round((cx-w/2)*8)/8,round((cy-w/2)*8)/8,round(w*8)/8),id=i['sourceId']))
    return R
def get(u):
    f='tif/'+u.split('/')[-1]
    if not os.path.exists(f) or os.path.getsize(f)<1e5:
        for _ in range(3):
            if subprocess.run(['curl','-sfL','-m','180','-o',f,u]).returncode==0:break
    return f
def level(a):
    """Same paper colour on every sheet: divide by the sheet's own paper, piece by piece, so stains and folds go too."""
    o=np.empty_like(a);k=128;h,w=a.shape[1]//k,a.shape[2]//k
    for c in range(3):
        b=np.percentile(a[c,:h*k,:w*k].reshape(h,k,w,k).transpose(0,2,1,3).reshape(h,w,-1)[...,::7],96,axis=2).astype(np.float32)
        glob=np.percentile(b,60);b=np.clip(b,glob*.82,glob*1.1);b=cv2.GaussianBlur(cv2.medianBlur(b,5),(0,0),2)
        g=cv2.resize(b,(a.shape[2],a.shape[1]),interpolation=cv2.INTER_LINEAR);o[c]=np.clip(a[c]*(245/g),0,255)
    return o
def mosaic(n,y,win,pick=None,ymin=0,smax=24000,avoid=()):
    """win: lon,lat centre and width,height in metres. Newest sheet before the lake wins, one per cell."""
    lon,lat,w,h=win;z=int((lon+180)//6)+1;C=CRS.from_epsg(26900+z);T=Transformer.from_crs(4326,C,always_xy=True);x,yy=T.transform(lon,lat)
    X0,Y1=x-w/2,yy+h/2;W,H=int(w/RES),int(h/RES);tr=from_origin(X0,Y1,RES,RES);out=np.zeros((H,W,3),np.uint8);got=np.zeros((H,W),np.uint8)
    B=Transformer.from_crs(C,4267,always_xy=True);cs=[B.transform(X0+a*w,Y1-b*h) for a in(0,.5,1) for b in(0,.5,1)];wb=box(min(c[0] for c in cs),min(c[1] for c in cs),max(c[0] for c in cs),max(c[1] for c in cs))
    best={}
    for r in sorted(items(n,y,smax,ymin),key=lambda r:(-r['s'],r['y'],r['id'])):
        if r['id'] in avoid:continue
        cx,cy,cw=r['cell']
        if box(cx,cy,cx+cw,cy+cw).intersects(wb):best[r['cell']]=r
    used=[]
    for cell,r in sorted(best.items(),key=lambda k:-k[0][2]):
        f=get(r['u']);s=rasterio.open(f);t=Transformer.from_crs(4267,s.crs,always_xy=True);cx,cy,cw=cell
        e=[(cx+cw*k/8,cy) for k in range(8)]+[(cx+cw,cy+cw*k/8) for k in range(8)]+[(cx+cw-cw*k/8,cy+cw) for k in range(8)]+[(cx,cy+cw-cw*k/8) for k in range(8)]
        px=np.array([~s.transform*t.transform(*p) for p in e],np.int32);a=level(s.read([1,2,3]));m=np.zeros(a.shape[1:],np.uint8);cv2.fillPoly(m,[px],255)
        d=np.zeros((3,H,W),np.uint8)
        reproject(a,d,src_transform=s.transform,src_crs=s.crs,dst_transform=tr,dst_crs=C,resampling=Resampling.cubic,num_threads=2)
        dm=np.zeros((H,W),np.uint8);reproject(m,dm,src_transform=s.transform,src_crs=s.crs,dst_transform=tr,dst_crs=C,resampling=Resampling.nearest,num_threads=2)
        k=dm>0
        if k.mean()<.004:
            for c in range(3):out[...,c][k]=d[c][k]
            got[k]=255;continue
        for c in range(3):out[...,c][k]=d[c][k]
        got[k]=255;used.append((r['n'],r['y'],r['s'],r['id']))
    P=transform(Transformer.from_crs(4326,C,always_xy=True).transform,lake(n))
    return out,got,tr,C,P,used
