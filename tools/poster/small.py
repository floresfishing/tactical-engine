"""A small picture of each drained lake for the list at /drain/, cut from its link picture (docs/drain/img/<lake>.jpg) and set on the page's own navy."""
from PIL import Image
import numpy as np,json,os,sys
from scipy import ndimage as N
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))));D=R+'/docs/drain/img/';NAVY=np.array([13,20,48.])
def small(s,px=300):
    a=np.asarray(Image.open(D+s+'.jpg').convert('RGB')).astype(float);bg=a[320:420,20:60].reshape(-1,3).mean(0)
    m=np.abs(a-bg).sum(2)>26;m[:14]=0;m=N.binary_opening(m,iterations=2);lb,n=N.label(m);k=int(np.argmax(N.sum(m,lb,range(1,n+1))))+1;name=N.binary_dilation((lb>0)&(lb!=k),iterations=4);m=lb==k
    ys,xs=np.where(m);cx,cy=(xs.min()+xs.max())/2,(ys.min()+ys.max())/2;h=max(xs.max()-xs.min(),ys.max()-ys.min())/2+10
    al=np.clip(N.gaussian_filter((N.binary_dilation(m,iterations=9)&~name).astype(float),2.5),0,1)[...,None];al[:12]=0
    b=Image.fromarray((a*al+NAVY*(1-al)).round().clip(0,255).astype('uint8'));q=Image.new('RGB',(int(2*h),)*2,tuple(int(v) for v in NAVY));x0,y0=int(cx-h),int(cy-h)
    bx=(max(0,x0),max(0,y0),min(1200,int(cx+h)),min(630,int(cy+h)));q.paste(b.crop(bx),(bx[0]-x0,bx[1]-y0));q=q.resize((px,px),Image.LANCZOS);q.save(D+s+'-s.webp',quality=74,method=6);return q
if __name__=='__main__':
    L=json.load(open(sys.argv[1]))['LAKES'];W=Image.new('RGB',(12*110,5*110),(13,20,48))
    for i,l in enumerate(sorted(L,key=lambda l:l['k'])):W.paste(small(l['s']).resize((108,108)),((i%12)*110,(i//12)*110))
    W.save('/tmp/thumbs58.jpg',quality=88);print(sum(os.path.getsize(D+l['s']+'-s.webp') for l in L)//1000,'kB')
