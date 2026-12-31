"""New-look map for every lake with a University of Kansas sonar survey: airphoto on the land, depth colors on the bottom, the survey's own depth lines.
The airphoto is the statewide 2014 set, which Kansas NG911 lists as public domain. Writes docs/app/m/<slug>.webp and .json, lined up exactly with docs/app/t-<slug>.png. The three March 20 derby lakes are drawn only from the depths that were already public in the app, on purpose."""
from glasslib import *
from concurrent.futures import ThreadPoolExecutor,ProcessPoolExecutor
import rasterio.features as rf,contourpy
OUT=APP+'m/';os.makedirs(OUT,exist_ok=True);HOLD={'bone-creek','cedar-creek','lake-fort-scott'}
ST=[(0,(250,226,172)),(4,(243,204,128)),(7,(196,214,150)),(10,(126,203,186)),(15,(66,170,198)),(20,(44,134,192)),(25,(42,102,176)),(30,(44,76,156)),(35,(46,54,134)),(40,(47,38,112)),(46,(40,24,86)),(54,(28,14,58))]
X=np.linspace(0,54,1081);LUT=np.stack([np.interp(X,[s[0] for s in ST],[s[1][c] for s in ST]) for c in range(3)],1)
B='https://services.kars.geoplatform.ku.edu/arcgis/rest/services/WaterResources/BathymetryContour/MapServer/0/query?'
SCAN={'marion':('MarionReservoirDTM.tif',1351.0),'council-grove':('CouncilGroveLakeDTM.tif',1274.5)}      # USGS, summer 2024, doi.org/10.5066/P13U34QO: a depth every 2 meters, and the normal level in the same feet
SCANS='/home/claude/shop/better/'
def scan(s,b,W,H):
    from rasterio.warp import reproject,Resampling;from rasterio.transform import from_bounds;import rasterio
    f,pool=SCAN[s];o=np.full((H,W),np.nan,'f4')
    with rasterio.open(SCANS+f) as d:
        a=d.read(1).astype('f4');a[a<-900]=np.nan;reproject(a,o,src_transform=d.transform,src_crs='EPSG:32614',dst_transform=from_bounds(*b,W,H),dst_crs='EPSG:4326',src_nodata=np.nan,dst_nodata=np.nan,resampling=Resampling.average)
    return pool-o*3.28084
def lines(s,ring,big):
    if s in SCAN:return None
    if s in SL.LAKES:return SL.shape(SL.raw()[SL.LAKES[s][0]])[1]
    xs=[p[0] for p in ring];ys=[p[1] for p in ring];top=BY[s]['Max_dep_ft'];D=[d for d in range(1,95) if d%5==0 or (not big and d in(2,4,6,8,12,14,16,18))]
    def one(d):
        if d>top+18:return d,[]
        L=[];o=0
        while 1:
            b=F.get(B+q(dict(geometry=f'{min(xs)},{min(ys)},{max(xs)},{max(ys)}',geometryType='esriGeometryEnvelope',inSR=4326,spatialRel='esriSpatialRelIntersects',where=f'CONTOUR={d}',outFields='CONTOUR',returnGeometry='true',maxAllowableOffset='0.00004' if big else '0.00001',outSR=4326,f='json',**({'resultOffset':o} if o else {}))),js=True)
            if not b:return d,L
            j=json.loads(b);f=[x for x in j.get('features',[]) if x.get('geometry')];L+=[p for x in f for p in x['geometry']['paths']]
            if not j.get('exceededTransferLimit') or not f:return d,L
            o+=len(j['features'])
    with ThreadPoolExecutor(5) as ex:return {d:L for d,L in ex.map(one,D) if L}
def gather(s):
    ring=coarse(s)[0];big=LK[s]['d'][2]>1500;lv=None if s in HOLD else lines(s,ring,big);b,w,h=bounds(s);A=LK[s]['d'][2];LONG=2400 if A>5000 else 2000 if A>900 else 1500
    t=cv2.imread(APP+f't-{s}.png',-1);H0,W0=t.shape[:2];f=LONG/max(W0,H0);W,H=round(W0*f),round(H0*f);photo(s,b,W,H,'hro14');return s,lv,b,(W,H)
def lap(g,sg):return cv2.GaussianBlur(g,(0,0),sg)
def make(a):
    s,lv,b,(W,H)=a;cv2.setNumThreads(1);t=cv2.imread(APP+f't-{s}.png',-1);r=t[...,2].astype('f4');m0=(r>0).astype('f4');d0=np.where(r>0,(r-20)/2,0).clip(0);H0,W0=r.shape;f=W/W0
    # spread the depths past the shore so enlarging doesn't pull land into the water
    z,k=d0*m0,m0.copy()
    for sg in(1.2,3,8):
        n=lap(z*(k>0),sg)/np.maximum(lap((k>0).astype('f4'),sg),1e-4);z=np.where(k>0,z,n);k=np.where((k>0)|(lap(m0,sg)>.01),1,0).astype('f4')
    up=lambda i,c=cv2.INTER_CUBIC:cv2.resize(i,(W,H),interpolation=c);z=up(z.astype('f4'));lake=lap(up(m0),f*.45)>.5
    T=lambda L:np.array([((p[0]-b[0])/(b[2]-b[0])*W,(b[3]-p[1])/(b[3]-b[1])*H) for p in L],'f4')
    M=np.zeros((H,W),np.uint8);V=np.zeros((H,W),'f4');con=[]
    own=lv is None;top=LK[s]['d'][0] if own else BY[s]['Max_dep_ft']
    if s in SCAN:q_=scan(s,b,W,H);z=np.where(np.isnan(q_),z,q_)
    if own:
        k_=f*(.45 if s in SCAN else 1.6);z=lap(np.where(lake,z,0),k_)/np.maximum(lap(lake.astype('f4'),k_),.3);g_=contourpy.contour_generator(z=np.where(lake,np.maximum(z,.05),-.6).astype('f8'));lv={}
        for d in range(LK[s]['st'],95,LK[s]['st']):
            for l in g_.lines(d):
                n=np.hypot(*np.diff(l,axis=0).T).sum()
                if n>70:con.append([d,np.round(cv2.approxPolyDP(l.astype('f4')[:,None],.7,False)[:,0]*2).astype(int).ravel().tolist()])
    for d,L in sorted(lv.items()):
        for p in L:
            p=T(p)
            if len(p)<2:continue
            n=np.hypot(*np.diff(p,axis=0).T).sum()
            if n<(26 if d%10==0 else 40):continue
            P=[np.round(p*8).astype(np.int32)];cv2.polylines(M,P,False,1,1,cv2.LINE_8,3);cv2.polylines(V,P,False,float(d),1,cv2.LINE_8,3);g=cv2.approxPolyDP(p[:,None],.55,False)[:,0];con.append([d,np.round(g*2).astype(int).ravel().tolist()])
    if own:M[:]=0
    e=lake.astype(np.uint8)-cv2.erode(lake.astype(np.uint8),np.ones((3,3),np.uint8));M[(e>0)&(M==0)]=1;V[(e>0)&(V==0)]=.0;w=M.astype('f4')
    for sg in(() if own else(f*7,f*3,f*1.2)):
        q_=(V-z)*w;den=lap(w,sg);z=z+lap(q_,sg)/np.maximum(den,1e-5)*np.clip(den/np.percentile(den[M>0],30),0,1)
    z=np.where(lake,z.clip(.2,top+1),0);far=np.clip(cv2.distanceTransform((M==0).astype(np.uint8),cv2.DIST_L2,5)/(f*5),0,0 if s in SCAN else 1);sm=lap(z,f*4)/np.maximum(lap(lake.astype('f4'),f*4),.2);z=np.where(lake,z*(1-far)+sm*far,0);z=lap(z,f*.35)/np.maximum(lap(lake.astype('f4'),f*.35),.3);mx=float(max(top,np.percentile(z[lake],99.8)))
    # colors: same recipe as this morning's maps, stretched to each lake's own depth, with light from the northwest
    col=LUT[np.clip((z*min(45/mx,2.1)*20).astype(int),0,1080)]
    zs=lap(z,f*1.9)/np.maximum(lap(lake.astype('f4'),f*1.9),.35);gx=cv2.Sobel(zs,cv2.CV_32F,1,0,ksize=3)/8;gy=cv2.Sobel(zs,cv2.CV_32F,0,1,ksize=3)/8;ftpx=(b[2]-b[0])*111320*math.cos(math.radians(b[1]))*3.281/W;ex=9;nx,ny=gx*ex/ftpx,gy*ex/ftpx;sh=((nx+ny)*.7+.75)/np.sqrt(nx*nx+ny*ny+1)
    inside=col*np.clip(.50+.66*sh,.45,1.28)[...,None]
    N=cv2.imread(C+f'{s}_hro14_{W}.jpg')[...,::-1].astype('f4');lo,hi=np.percentile(N[~lake],[1,99.2]);N=np.clip((N-lo)/(hi-lo),0,1)*235;y=N@np.array([.3,.59,.11],'f4');land=N*.86+y[...,None]*.14
    a_=lap(lake.astype('f4'),.8)[...,None];o=land*(1-a_)+np.clip(inside,0,255)*a_
    out=OUT+s
    for ql in(74,66,58,50):
        cv2.imwrite(out+'.webp',np.clip(o,0,255).astype(np.uint8)[...,::-1],[cv2.IMWRITE_WEBP_QUALITY,ql])
        if os.path.getsize(out+'.webp')<760e3:break
    shore=[]
    cs,_=cv2.findContours(cv2.resize(lake.astype(np.uint8)*255,(W*2,H*2),interpolation=cv2.INTER_LINEAR),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
    for c in cs:
        if len(c)>60:c=cv2.GaussianBlur(np.vstack([c[-6:],c,c[:6]]).astype('f4').reshape(-1,1,2),(1,9),0)[6:-6];shore.append(np.round(cv2.approxPolyDP(c,.9,True)[:,0]).astype(int).ravel().tolist())
    vs={c[0] for c in con};st=10 if any(v%10==0 for v in vs) else 6 if {6,12}<=vs else 5       # which lines carry the numbers. Three surveys never drew a ten
    json.dump(dict(w=W,h=H,ft=round(ftpx,2),mx=round(mx,1),**({} if st==10 else dict(st=st)),con=con,shore=shore),open(out+'.json','w'),separators=(',',':'))
    # how far the finished depths sit from the survey's own lines
    er=np.abs(V-z)[(M>0)&(V>0)&lake] if not own else np.zeros(1);return s,(W,H),len(con),round(mx,1),[round(float(np.percentile(er,p)),2) for p in(50,90)],os.path.getsize(out+'.webp')//1024,os.path.getsize(out+'.json')//1024
if __name__=='__main__':
    S=sys.argv[1:] or list(LK);t0=time.time()
    with ThreadPoolExecutor(5) as ex:G=list(ex.map(gather,S))
    print('fetched',len(G),round(time.time()-t0),'s',flush=True);print('no lines',[g[0] for g in G if not g[1] and g[1] is not None])
    import multiprocessing as mp
    with ProcessPoolExecutor(2,mp_context=mp.get_context('spawn')) as ex:
        for r in ex.map(make,[g for g in G if g[1] or g[1] is None]):print(*r,flush=True)
    print('done',round(time.time()-t0),'s')
