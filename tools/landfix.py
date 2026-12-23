"""Put the hills back where they belong: the height server had quietly widened each box. Rewrites only the land (green) in docs/app/t-*.png."""
from glasslib import *
from concurrent.futures import ThreadPoolExecutor
from scipy.ndimage import distance_transform_edt
from PIL import Image
def one(s):
    f=APP+f't-{s}.png';t=np.array(Image.open(f).convert('RGB'));H,W=t.shape[:2];lake=t[...,0]>0;b,_,_=bounds(s);Wd=round(H*(b[2]-b[0])/(b[3]-b[1]));E=F.dem(b,Wd,H)
    if E is None:return s,'no heights'
    E=np.where(E<-500,np.nan,E);E=np.where(np.isnan(E),np.nanmedian(E),E).astype('f4');E=cv2.resize(E,(W,H),interpolation=cv2.INTER_AREA);lk=float(np.median(E[lake]));old=t[...,1]/.8-100;land=E-lk
    near=distance_transform_edt(~lake)<=2.5;land=np.where(near&~lake,np.maximum(land,.8),land);t[...,1]=np.where(lake,t[...,1],((land+100)*.8).clip(1,255)).round().astype(np.uint8);Image.fromarray(t).save(f,optimize=False)
    in_=np.percentile(np.abs(E[lake]-lk),90);return s,(W,H),'flat inside the lake to',round(float(in_),1),'ft; tallest land',round(float(land[~lake].max())),'was',round(float(old[~lake].max()))
if __name__=='__main__':
    with ThreadPoolExecutor(6) as ex:
        for r in ex.map(one,sys.argv[1:] or list(LK)):print(*r,flush=True)
