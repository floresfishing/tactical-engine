import numpy as np,json,cv2,time
from scipy import ndimage as nd
x0,y1,res,W2,H2,m=np.load('meta2.npy');W2,H2,m=int(W2),int(H2),int(m);dem=np.load('dem20.npy')*3.28084;mb=np.full((H2,W2),np.nan,np.float32);g=np.load('g20.npy');mb[m:m+g.shape[0],m:m+g.shape[1]]=g*3.28084
P=743.0;flat=np.abs(dem-743.12)<.32;has=np.isfinite(mb)
lab,n=nd.label(flat|has);keep=np.zeros(n+1,bool);keep[np.unique(lab[has])]=True;keep[0]=False;lake=keep[lab];lake=nd.binary_fill_holes(nd.binary_closing(lake,iterations=1))|lake
isl=lake&~has&(dem>P+3);lake&=~isl;lake=nd.binary_opening(lake,iterations=1)|has
print('lake acres',round(lake.sum()*res*res/4046.86),'with sonar',round(100*has[lake].mean(),1),'%')
d=np.where(has,P-mb,np.nan);d=np.where(has&(d<.3),.3,d)
# fill the shallows between the sonar and the bank: relax to a smooth sheet pinned at the bank (0) and at every sounding
fix=~lake|has;v=np.where(has,d,0).astype(np.float32);
def relax(v,fix,it):
    k=np.array([[0,1,0],[1,0,1],[0,1,0]],np.float32)/4
    for _ in range(it):a=cv2.filter2D(v,-1,k,borderType=cv2.BORDER_REPLICATE);v=np.where(fix,v,a)
    return v
# coarse to fine so big gaps settle
for s in(16,8,4,2,1):
    h,w=H2//s,W2//s
    if s>1:
        F=cv2.resize(fix.astype(np.float32),(w,h),interpolation=cv2.INTER_AREA);V=cv2.resize(np.where(fix,v,0),(w,h),interpolation=cv2.INTER_AREA)/np.maximum(F,1e-6);f=F>.35
        t=relax(np.where(f,V,cv2.resize(v,(w,h),interpolation=cv2.INTER_AREA)).astype(np.float32),f,400);v=np.where(fix,v,cv2.resize(t,(W2,H2),interpolation=cv2.INTER_LINEAR))
    else:v=relax(v.astype(np.float32),fix,120)
dep=np.where(lake,np.maximum(v,.3),0).astype(np.float32);land=np.where(lake,0,np.maximum(dem-P,.6)).astype(np.float32)
np.savez_compressed('grand20.npz',dep=dep,land=land,lake=lake,has=has);print('deepest',dep.max(),'mean',dep[lake].mean(),'volume acre-ft',round(dep[lake].sum()*res*res/4046.86))
e=np.where(lake,-dep,land*.35);gy,gx=np.gradient(e/3.28084,res);z=6;nrm=np.sqrt((gx*z)**2+(gy*z)**2+1);sh=np.clip((gx*z*.55-gy*z*-.55+.62)/nrm,0,1)
im=np.zeros((H2,W2,3),np.float32);t=np.clip(dep/125,0,1)[...,None];im[:]=np.where(lake[...,None],np.array([190,170,120])*(1-t)+np.array([90,40,15])*t,np.array([70,95,80]))*(.35+.9*sh[...,None]);im[lake&~has]=im[lake&~has]*.6+np.array([30,30,140])*.4
cv2.imwrite('/tmp/grand.jpg',cv2.resize(np.clip(im,0,255).astype(np.uint8),(W2//2,H2//2),interpolation=cv2.INTER_AREA),[1,85])
