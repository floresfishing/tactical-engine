import numpy as np,rasterio
from rasterio.warp import reproject,Resampling,transform_bounds
from rasterio.transform import from_origin
from rasterio.windows import from_bounds
import subprocess,re
x0,y1,res,W,H=np.load('meta.npy');W,H=int(W),int(H);m=int(max(W,H)*.10);X0,Y1=x0-m*res,y1+m*res;W2,H2=W+2*m,H+2*m;T=from_origin(X0,Y1,res,res)
b=transform_bounds('EPSG:32124','EPSG:4269',X0,Y1-H2*res,X0+W2*res,Y1);print('bounds',b,W2,H2)
out=np.full((H2,W2),np.nan,np.float32)
for t in('n37w095','n37w096','n38w095','n38w096'):
    la,lo=int(t[1:3]),-int(t[4:]);
    if b[0]>lo+1 or b[2]<lo or b[1]>la or b[3]<la-1:continue
    u=f'/vsicurl/https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current/{t}/USGS_13_{t}.tif'
    with rasterio.Env(CURL_CA_BUNDLE='/root/.ccr/ca-bundle.crt',GDAL_CURL_CA_BUNDLE='/root/.ccr/ca-bundle.crt',GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif',GDAL_HTTP_MERGE_CONSECUTIVE_RANGES='YES'):
        with rasterio.open(u) as d:
            w=from_bounds(max(b[0],lo),max(b[1],la-1),min(b[2],lo+1),min(b[3],la),d.transform).round_offsets().round_lengths();a=d.read(1,window=w).astype(np.float32);a[a<-500]=np.nan;print(t,a.shape,np.nanmin(a),np.nanmax(a),flush=True)
            o=np.full_like(out,np.nan);reproject(a,o,src_transform=d.window_transform(w),src_crs=d.crs,dst_transform=T,dst_crs='EPSG:32124',src_nodata=np.nan,dst_nodata=np.nan,resampling=Resampling.average if res>10 else Resampling.bilinear);out=np.where(np.isfinite(out),out,o)
np.save('dem20.npy',out);np.save('meta2.npy',np.array([X0,Y1,res,W2,H2,m]));print('dem',np.nanmin(out),np.nanmax(out),'missing',np.isnan(out).mean())
v,c=np.unique(np.round(out[np.isfinite(out)]*3.28084,1),return_counts=True);i=np.argsort(-c)[:6];print('flat levels ft',[(float(v[k]),int(c[k])) for k in i])
