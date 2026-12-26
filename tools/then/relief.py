import os,cv2,numpy as np,rasterio,math
from rasterio.vrt import WarpedVRT
from rasterio.warp import reproject,Resampling
from pyproj import Transformer
os.environ.setdefault('GDAL_DISABLE_READDIR_ON_OPEN','EMPTY_DIR');os.environ.setdefault('CPL_VSIL_CURL_ALLOWED_EXTENSIONS','.tif')
for k in('/root/.ccr/ca-bundle.crt',):
    if os.path.exists(k):os.environ.setdefault('CURL_CA_BUNDLE',k)
def elev(C,tr,W,H,f):
    if os.path.exists(f):return np.load(f)
    w,h=W//4,H//4;from rasterio.transform import Affine
    t4=Affine(tr.a*4,0,tr.c,0,tr.e*4,tr.f);T=Transformer.from_crs(C,4269,always_xy=True)
    c=[T.transform(tr.c+a*W*tr.a,tr.f+b*H*tr.e) for a in(0,.5,1) for b in(0,.5,1)];x0,x1=min(p[0] for p in c),max(p[0] for p in c);y0,y1=min(p[1] for p in c),max(p[1] for p in c)
    out=np.full((h,w),np.nan,np.float32)
    for la in range(math.floor(y0)+1,math.floor(y1)+2):
        for lo in range(math.floor(x0),math.floor(x1)+1):
            n=f'n{la:02d}w{abs(lo):03d}';u=f'/vsicurl/https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current/{n}/USGS_13_{n}.tif'
            with rasterio.Env(CURL_CA_BUNDLE='/root/.ccr/ca-bundle.crt',GDAL_CURL_CA_BUNDLE='/root/.ccr/ca-bundle.crt',GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR'),rasterio.open(u) as s:
                d=np.full((h,w),np.nan,np.float32);b=s.bounds;win=rasterio.windows.from_bounds(max(x0-.005,b.left),max(y0-.005,b.bottom),min(x1+.005,b.right),min(y1+.005,b.top),s.transform)
                a=s.read(1,window=win).astype(np.float32)
                reproject(a,d,src_transform=s.window_transform(win),src_crs=s.crs,src_nodata=s.nodata,dst_transform=t4,dst_crs=C,dst_nodata=np.nan,resampling=Resampling.bilinear)
                k=np.isfinite(d)&~np.isfinite(out);out[k]=d[k]
    out[~np.isfinite(out)]=np.nanmedian(out);np.save(f,out);return out
def shade(z,cell,s=2.4):
    z=cv2.GaussianBlur(z,(0,0),1.5);gx=cv2.Sobel(z,cv2.CV_32F,1,0,ksize=3)/(8*cell);gy=cv2.Sobel(z,cv2.CV_32F,0,1,ksize=3)/(8*cell);v=0
    for az,wt in((315,.6),(270,.2),(0,.2)):
        a,l=np.deg2rad(az),np.deg2rad(48);v=v+wt*(-s*gx*np.sin(a)*np.cos(l)+s*gy*np.cos(a)*np.cos(l)+np.sin(l))/np.sqrt(1+(s*gx)**2+(s*gy)**2)
    return v/np.sin(np.deg2rad(48))
