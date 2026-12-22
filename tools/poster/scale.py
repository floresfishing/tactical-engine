"""58 Kansas lakes drawn to one scale. Shapes and depths come from the app's own lake grids."""
import sys;sys.path.insert(0,'/home/claude/poster')
import make as M,random
from make import *
from truth import *
from rank import base,PW,PH
A='/home/claude/tactical-engine/docs/app/'
def shape(s):
    a=np.asarray(Image.open(A+f't-{s}.png').convert('RGB')).astype(np.float32)[...,0];k=a>0;dep=np.clip((a-20)/2,0,None)*k;ft=math.sqrt(L[s]['d'][2]*43560/k.sum());y,x=np.where(k);b=(slice(y.min(),y.max()+1),slice(x.min(),x.max()+1));return k[b],dep[b],ft
def build(out,ppm):
    H0=300;C=4;im,d=base();occ=np.zeros((PH//C,PW//C),np.uint8);occ[:H0//C]=1;occ[(PH-92)//C:]=1;occ[:, :6]=1;occ[:, -6:]=1
    occ[(PH-330)//C:,(PW-270)//C:]=1
    px=np.asarray(im).copy();lab=[];sc=ppm/5280
    for s in sorted(L,key=lambda s:-L[s]['d'][2]):
        k,dep,ft=shape(s);z=ft*sc;h,w=max(3,round(k.shape[0]*z)),max(3,round(k.shape[1]*z));kk=cv2.resize(k.astype(np.float32),(w,h),interpolation=cv2.INTER_AREA);dd=cv2.resize(dep.astype(np.float32),(w,h),interpolation=cv2.INTER_AREA)
        big=L[s]['d'][2];fz=40 if big>4000 else 32 if big>1500 else 25;f=F(fz);n=name(s).replace('*','');tw=int(d.textlength(n,font=f))+10;th=fz+6
        # the footprint: the lake itself, and a box for its name just under it
        W0,H1=max(w,tw)+8,h+th+8;m=np.zeros((H1,W0),np.uint8);ox=(W0-w)//2;m[4:4+h,ox:ox+w]=(kk>.15);yb=np.where((kk>.15)[:, max(0,w//2-tw//2):w//2+tw//2+1].any(1))[0];ty=4+(int(yb.max())+4 if len(yb) else h);ty=min(ty,h+4);m[ty:ty+th,(W0-tw)//2:(W0+tw)//2]=1
        m=cv2.dilate(m,np.ones((9,9),np.uint8));mm=cv2.resize(m,(max(1,-(-W0//C)),max(1,-(-H1//C))),interpolation=cv2.INTER_AREA);mm=(mm>0).astype(np.float32)
        if mm.shape[0]>=occ.shape[0] or mm.shape[1]>=occ.shape[1]:return None,s
        hit=cv2.matchTemplate(occ.astype(np.float32),mm,cv2.TM_CCORR);free=np.argwhere(hit<.5)
        if not len(free):return None,s
        # biggest first, tucked as high as it'll go, so the page runs from big to small
        q=free[np.argmin(free[:,0]*1.0+free[:,1]*.12+(free[:,0]+mm.shape[0])*.35)];occ[q[0]:q[0]+mm.shape[0],q[1]:q[1]+mm.shape[1]]|=(mm>0).astype(np.uint8)
        y0,x0=q[0]*C+4,q[1]*C+ox;t=np.clip(dd/60,0,1)[...,None];col=np.array((126,205,214),float)*(1-t)+np.array((24,74,140),float)*t;al=np.clip(kk,0,1)[...,None];u=px[y0:y0+h,x0:x0+w].astype(float);px[y0:y0+h,x0:x0+w]=(u*(1-al)+col*al).astype(np.uint8);lab.append((n,f,q[1]*C+W0/2,q[0]*C+ty))
    im=Image.fromarray(px);d=ImageDraw.Draw(im)
    for n,f,x,y in lab:d.text((x,y),n,font=f,fill=CREAM,anchor='ma',stroke_width=4,stroke_fill=BG)
    d.text((44,28),'58 Kansas lakes',font=F(150),fill=CREAM);d.text((46,164),'all drawn to the same scale',font=F(96),fill=GOLD)
    d.line((PW-420,206,PW-420+2*ppm,206),fill=CREAM,width=6);d.text((PW-420+ppm,216),'2 miles',font=I(32),fill=CREAM,anchor='ma')
    d.text((46,PH-52),"Darker is deeper. Shapes and depths: Kansas Biological Survey, University of Kansas, mostly 2006 to 2013. Land before the dam at Bone Creek and Cedar Creek.",font=I(20,'Medium'),fill=SOFT);logo(im,200,PW-236,PH-306);im.save(out,quality=92,subsampling=0);return im,None
if __name__=='__main__':
    for ppm in range(108,50,-2):
        im,f=build(O+'19-same-scale.jpg',ppm);print(ppm,'fits' if im else f)
        if im:break
    im.resize((820,1025),Image.LANCZOS).save('/tmp/sc.png')
