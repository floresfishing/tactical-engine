import json,math,subprocess,urllib.parse,os,numpy as np,rasterio,sys
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_bounds as tfb
from rasterio.features import geometry_mask
from scipy import sparse
from scipy.sparse.linalg import splu
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import binary_dilation,gaussian_filter,distance_transform_edt
from PIL import Image
G=json.load(open('shore.json'));D=json.load(open('depth.json'));OUT='/home/claude/tactical-engine/docs/app/';meta={}
POOL={'milford':1144.4,'wilson':1516.0,'melvern':1036.0,'big-hill':858.0,'perry':891.5,'lake-fort-scott':861.5}
LONG=360
def dem(b,W,H):
    f=f'/tmp/dem_{abs(hash(b))}.tif';q=dict(bbox=','.join(map(str,b)),bboxSR=4326,imageSR=4326,size=f'{W},{H}',format='tiff',pixelType='F32',interpolation='RSP_BilinearInterpolation',f='image')
    for t in range(4):
        subprocess.run(['curl','-s','-m','90','-o',f,'https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage?'+urllib.parse.urlencode(q)])
        try:
            with rasterio.open(f) as d:return d.read(1)*3.28084
        except Exception:pass
    raise SystemExit('dem fail')
for k in G:
    r=G[k][0];kx=111320*math.cos(math.radians(r[0][1]));ky=110540
    x0,x1=min(p[0] for p in r),max(p[0] for p in r);y0,y1=min(p[1] for p in r),max(p[1] for p in r)
    span=max((x1-x0)*kx,(y1-y0)*ky);m=span*.13;b=(x0-m/kx,y0-m/ky,x1+m/kx,y1+m/ky);w,h=(b[2]-b[0])*kx,(b[3]-b[1])*ky
    s=LONG/max(w,h);W,H=round(w*s),round(h*s);T=tfb(*b,W,H);E=dem(b,W,H);E=np.where(E<-500,np.nan,E);E=np.where(np.isnan(E),np.nanmedian(E),E)
    lake=geometry_mask([{'type':'Polygon','coordinates':G[k]}],(H,W),T,invert=True,all_touched=False)
    note=''
    if k in D and D[k]:
        pool=POOL[k];P=[];V=[];lv=D[k];step=5 if '5' in lv else 10;con=np.full((H,W),np.nan)
        def add(l,d,mark=False):
            q=[((p[0]-b[0])*kx*s,(b[3]-p[1])*ky*s) for p in l]
            for a,c in zip(q,q[1:]):
                n=max(1,int(math.dist(a,c)/.7))
                for t in range(n):
                    X,Y=a[0]+(c[0]-a[0])*t/n,a[1]+(c[1]-a[1])*t/n;P.append((X,Y));V.append(d)
                    if mark and 0<=int(Y)<H and 0<=int(X)<W:con[int(Y),int(X)]=d
        for g in G[k]:add(g,0)
        for d,L in lv.items():
            for l in L:add(l,int(d),True)
        P=np.array(P);V=np.array(V,float);_,u=np.unique(np.round(P*2).astype(int),axis=0,return_index=True)
        Z=np.nan_to_num(LinearNDInterpolator(P[u],V[u])(*np.meshgrid(np.arange(W)+.5,np.arange(H)+.5)))
        # smooth surface through the survey lines, never crossing them
        idx=-np.ones((H,W),int);cells=np.argwhere(lake);idx[lake]=np.arange(len(cells));N=len(cells);I=[];J=[];A=[];
        for n,(y,x) in enumerate(cells):
            c=0
            for dy,dx in((0,1),(1,0),(0,-1),(-1,0)):
                yy,xx=y+dy,x+dx;c+=1
                if 0<=yy<H and 0<=xx<W and idx[yy,xx]>=0:I.append(n);J.append(idx[yy,xx]);A.append(-1.)
            I.append(n);J.append(n);A.append(c)
        Lp=sparse.csr_matrix((A,(I,J)),shape=(N,N));cv=con[lake];hit=~np.isnan(cv)
        WT=sparse.diags(np.where(hit,8.,2e-4));M=(Lp.T@Lp+WT).tocsc();z=splu(M).solve(np.where(hit,8*np.nan_to_num(cv),2e-4*Z[lake]))
        t=Z[lake];lo=np.floor(t/step+1e-6)*step;flat=np.abs(t-np.round(t/step)*step)<.05
        a=np.where(flat,np.maximum(t-step*.6,0),lo);c=np.where(flat,t+step*.6,lo+step);z=np.clip(z,a,c);top={'milford':63.5,'wilson':78.1,'melvern':64,'big-hill':57.5,'perry':53.4,'lake-fort-scott':43.7}[k];z=np.clip(z,.3,top)
        dep=np.zeros((H,W));dep[lake]=z;src='survey'
    else:
        with rasterio.Env(CURL_CA_BUNDLE='/root/.ccr/ca-bundle.crt',GDAL_CURL_CA_BUNDLE='/root/.ccr/ca-bundle.crt',GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR'):
            with rasterio.open('/vsicurl/https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/historical/n38w095/USGS_13_n38w095_20120401.tif') as d:
                old=np.zeros((H,W),'float32');reproject(rasterio.band(d,1),old,dst_transform=T,dst_crs='EPSG:4326',resampling=Resampling.bilinear);old*=3.28084
        pool=float(np.median(E[lake]));dep=np.where(lake,np.clip(pool-gaussian_filter(old,.8),.3,None),0);src='predam';note=f' pool {pool:.1f} old floor {old[lake].min():.1f}'
    land=E-pool;near=distance_transform_edt(~lake)<=2.5;land=np.where(near&~lake,np.maximum(land,.8),land)
    R=np.where(lake,np.round(dep*2)+20,0).clip(0,255);Gc=np.where(lake,80,((land+100)*.8).clip(1,255)).round()
    im=np.dstack([R,Gc,np.zeros_like(R)]).astype(np.uint8);Image.fromarray(im).save(OUT+f't-{k}.png',optimize=True)
    v=dep[lake];pts=cells=np.argwhere(lake).astype(float);pts-=pts.mean(0);u,sv,vt=np.linalg.svd(pts[::7],full_matrices=False);ax=math.degrees(math.atan2(vt[0][1],-vt[0][0]))
    meta[k]=dict(w=W,h=H,ft=round(1/s*3.28084,2),ax=round(ax%180,1),src=src,max=round(float(v.max())),mean=round(float(v.mean()),1),pool=round(pool,1))
    print(k,W,H,os.path.getsize(OUT+f't-{k}.png')//1024,'KB',meta[k],'land %.0f..%.0f'%(land[~lake].min(),land[~lake].max()),note,flush=True)
json.dump(meta,open('terrain.json','w'))
