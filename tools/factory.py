"""Every Kansas lake with a published KU depth survey -> docs/app/t-<slug>.png plus lakes_all.json. Checks each one against KU's own average depth."""
import json,math,subprocess,urllib.parse,os,re,sys,hashlib,time,numpy as np,rasterio,warnings
from concurrent.futures import ThreadPoolExecutor,ProcessPoolExecutor
from rasterio.transform import from_bounds as tfb
from rasterio.features import geometry_mask
from scipy import sparse
from scipy.sparse.linalg import splu
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import distance_transform_edt
from PIL import Image
warnings.filterwarnings('ignore')
OUT='/home/claude/tactical-engine/docs/app/';LONG=360
HAVE={'Wilson Lake':'wilson','Perry Lake':'perry','Milford Lake':'milford','Melvern Lake':'melvern','Big Hill Lake':'big-hill','Fort Scott City Lake':'lake-fort-scott'}
def get(u,tries=4,js=False):
    f='cache/'+hashlib.md5(u.encode()).hexdigest()
    if os.path.exists(f) and os.path.getsize(f)>20:return open(f,'rb').read()
    for t in range(tries):
        p=subprocess.run(['curl','-s','-m','120','-A','floresfishing-lakes/1.0','-o',f+'.tmp','-w','%{http_code}',u],capture_output=True,text=True).stdout
        if p=='200':
            b=open(f+'.tmp','rb').read()
            if js:
                try:
                    if 'error' in json.loads(b):time.sleep(2);continue
                except Exception:time.sleep(2);continue
            os.rename(f+'.tmp',f);return b
        time.sleep(1.5*(t+1))
    return None
q=urllib.parse.urlencode
def slug(l):
    s=HAVE.get(l['Name'])
    return s or re.sub(r'[^a-z0-9]+','-',l['Name'].lower().replace('co.','county').replace('(elk co. sfl)','')).strip('-').replace('-lake','') if l['Name']!='Cedar Creek Lake' else 'cedar-creek-garnett'
def fetch(l):
    d=.05 if l['Surfarea_a']>1500 else .02
    env=lambda d:f"{l['lon']-d},{l['lat']-d},{l['lon']+d},{l['lat']+d}"
    b=get('https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer/12/query?'+q(dict(where='AREASQKM>%.4f'%(l['Surfarea_a']*.004047*.35),geometry=env(d),geometryType='esriGeometryEnvelope',inSR=4326,spatialRel='esriSpatialRelIntersects',outFields='gnis_name,areasqkm',returnGeometry='true',maxAllowableOffset='0.0002' if l['Surfarea_a']>1000 else '0.00003',outSR=4326,f='geojson')),js=True)
    if not b:return None,'no shoreline'
    F=json.loads(b).get('features',[]);best=None
    for f in F:
        g=f['geometry']['coordinates'];P=[g] if f['geometry']['type']=='Polygon' else g
        p=max(P,key=lambda p:len(p[0]));a=f['properties'].get('AREASQKM') or 0;r=abs(math.log(max(a,.001)/(l['Surfarea_a']*.004047)));xs=[c[0] for c in p[0]];ys=[c[1] for c in p[0]]
        off=0 if min(xs)<=l['lon']<=max(xs) and min(ys)<=l['lat']<=max(ys) else 1
        if best is None or r+off<best[0]:best=(r+off,p,f['properties'].get('GNIS_NAME'),a)
    if not best or best[0]>.7:return None,'no matching shoreline '+str(best and (round(best[0],2),best[2]))
    r=best[1][0];xs=[c[0] for c in r];ys=[c[1] for c in r];lv={}
    for d in range(1,95):
        if d%5 and l['Surfarea_a']>1500:continue
        if d%5 and d not in(2,4,6,8,12,14,16,18):continue
        b=get('https://services.kars.geoplatform.ku.edu/arcgis/rest/services/WaterResources/BathymetryContour/MapServer/0/query?'+q(dict(geometry=f'{min(xs)},{min(ys)},{max(xs)},{max(ys)}',geometryType='esriGeometryEnvelope',inSR=4326,spatialRel='esriSpatialRelIntersects',where=f'CONTOUR={d}',outFields='CONTOUR',returnGeometry='true',maxAllowableOffset='0.0002' if l['Surfarea_a']>1500 else '0.00003',outSR=4326,f='json')),js=True)
        if b:
            L=[p for f in json.loads(b).get('features',[]) if f.get('geometry') for p in f['geometry']['paths']]
            if L:lv[d]=L
        if d>l['Max_dep_ft']+18:break
    if not lv:return None,'no depth lines'
    return dict(G=best[1],lv=lv,nm=best[2]),'ok'
def dem(b,W,H):
    u='https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage?'+q(dict(bbox=','.join('%.6f'%x for x in b),bboxSR=4326,imageSR=4326,size=f'{W},{H}',format='tiff',pixelType='F32',interpolation='RSP_BilinearInterpolation',f='image'))
    for t in range(4):
        r=get(u);f='cache/'+hashlib.md5(u.encode()).hexdigest()
        try:
            with rasterio.open(f) as d:return d.read(1)*3.28084
        except Exception:
            if os.path.exists(f):os.remove(f)
            time.sleep(2)
def make(a):
    l,g=a;s0=l['s'];G=g['G'];lv=g['lv'];r=G[0];kx=111320*math.cos(math.radians(r[0][1]));ky=110540
    x0,x1=min(p[0] for p in r),max(p[0] for p in r);y0,y1=min(p[1] for p in r),max(p[1] for p in r)
    m=max((x1-x0)*kx,(y1-y0)*ky)*.13;b=(x0-m/kx,y0-m/ky,x1+m/kx,y1+m/ky);w,h=(b[2]-b[0])*kx,(b[3]-b[1])*ky;s=LONG/max(w,h);W,H=round(w*s),round(h*s);T=tfb(*b,W,H)
    E=dem(b,W,H)
    if E is None:return s0,None,'no land heights'
    E=np.where(E<-500,np.nan,E);E=np.where(np.isnan(E),np.nanmedian(E),E);lake=geometry_mask([{'type':'Polygon','coordinates':G}],(H,W),T,invert=True)
    if lake.sum()<400:return s0,None,'too small'
    ks=sorted(lv);step=min([y-x for x,y in zip(ks,ks[1:])] or [5]);P=[];V=[];con=np.full((H,W),np.nan)
    def add(L,d,mark):
        q=[((p[0]-b[0])*kx*s,(b[3]-p[1])*ky*s) for p in L]
        for a,c in zip(q,q[1:]):
            n=max(1,int(math.dist(a,c)/.7))
            for t in range(n):
                X,Y=a[0]+(c[0]-a[0])*t/n,a[1]+(c[1]-a[1])*t/n;P.append((X,Y));V.append(d)
                if mark and 0<=int(Y)<H and 0<=int(X)<W:con[int(Y),int(X)]=d
    for ring in G:add(ring,0,False)
    for d,L in lv.items():
        for x in L:add(x,d,True)
    P=np.array(P);V=np.array(V,float);_,u=np.unique(np.round(P*2).astype(int),axis=0,return_index=True)
    Z=np.nan_to_num(LinearNDInterpolator(P[u],V[u])(*np.meshgrid(np.arange(W)+.5,np.arange(H)+.5)))
    idx=-np.ones((H,W),int);N=int(lake.sum());idx[lake]=np.arange(N);I=[];J=[];A=[]
    for n,(y,x) in enumerate(np.argwhere(lake)):
        for dy,dx in((0,1),(1,0),(0,-1),(-1,0)):
            yy,xx=y+dy,x+dx
            if 0<=yy<H and 0<=xx<W and idx[yy,xx]>=0:I.append(n);J.append(idx[yy,xx]);A.append(-1.)
        I.append(n);J.append(n);A.append(4)
    Lp=sparse.csr_matrix((A,(I,J)),shape=(N,N));cv=con[lake];hit=~np.isnan(cv);t=Z[lake]
    z=splu((Lp.T@Lp+sparse.diags(np.where(hit,8.,2e-4))).tocsc()).solve(np.where(hit,8*np.nan_to_num(cv),2e-4*t))
    ar=np.array([0]+ks+[ks[-1]+step]);k=np.clip(np.searchsorted(ar,t+1e-6,'right')-1,0,len(ar)-2);lo,hi=ar[k].astype(float),ar[k+1].astype(float);flat=np.abs(t-lo)<.05
    top=max(l['Max_dep_ft'],ks[-1]+step*.35);z=np.clip(np.clip(z,np.where(flat,np.maximum(lo-step*.6,0),lo),np.where(flat,lo+step*.6,hi)),.3,top)
    dep=np.zeros((H,W));dep[lake]=z;pool=l['Elev_ft'];land=E-pool;lk=float(np.median(E[lake]))
    if abs(lk-pool)>12:land=E-lk        # some surveys use a local datum
    near=distance_transform_edt(~lake)<=2.5;land=np.where(near&~lake,np.maximum(land,.8),land)
    im=np.dstack([np.where(lake,np.round(dep*2)+20,0).clip(0,255),np.where(lake,80,((land+100)*.8).clip(1,255)).round(),np.zeros((H,W))]).astype(np.uint8);Image.fromarray(im).save(OUT+f't-{s0}.png',optimize=True)
    c=np.argwhere(lake).astype(float);c-=c.mean(0);_,_,vt=np.linalg.svd(c[::7],full_matrices=False);ku=l['Vol_acre_f']/l['Surfarea_a']
    return s0,dict(w=W,h=H,ax=round(math.degrees(math.atan2(vt[0][1],-vt[0][0]))%180,1),max=round(float(top)),mean=round(float(z.mean()),1),ku=round(ku,1),step=int(step),kb=os.path.getsize(OUT+f't-{s0}.png')//1024,lakeft=round(lk-pool,1),nm=g['nm'],top=int(ks[-1])),'ok'
if __name__=='__main__':
    K=json.load(open('ku.json'));S=set()
    for l in K:l['s']=slug(l);assert l['s'] not in S,l['s'];S.add(l['s'])
    todo=[l for l in K if l['s'] not in HAVE.values()]
    with ThreadPoolExecutor(6) as ex:R=list(ex.map(fetch,todo))
    bad=[(l['Name'],w) for l,(g,w) in zip(todo,R) if not g];print('no data:',bad,flush=True)
    done={}
    with ProcessPoolExecutor(2) as ex:
        for s,m,w in ex.map(make,[(l,g) for l,(g,_) in zip(todo,R) if g]):
            print(s,w,m,flush=True)
            if m:done[s]=m
    json.dump(dict(done=done,ku=K),open('factory.json','w'))
    print('built',len(done))
