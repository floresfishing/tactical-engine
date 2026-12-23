"""grand20.npz -> t-grand.png for the 3D viewer. red = depth x 1.8 + 20, green = land height."""
import numpy as np,math,sys,os
from PIL import Image
LONG=int(sys.argv[1]) if len(sys.argv)>1 else 640
z=np.load('grand20.npz');dep,land,lake,has=z['dep'],z['land'],z['lake'],z['has']
r=np.where(has.any(1))[0];c=np.where(has.any(0))[0];H0,W0=lake.shape;m=int(max(r[-1]-r[0],c[-1]-c[0])*.09)
# north edge: stop where the sonar stops, so the picture isn't mostly river nobody mapped
a,b=max(0,r[0]-m//2),min(H0,r[-1]+m);l,q=max(0,c[0]-m),min(W0,c[-1]+m);S=lambda x:x[a:b,l:q]
dep,land,lake,has=S(dep),S(land),S(lake).copy(),S(has)
# water with no sonar in reach is river, not mapped lake
from scipy import ndimage as nd
far=nd.distance_transform_edt(~has)>45;lab,n=nd.label(lake&~has);sz=nd.sum(np.ones_like(lab),lab,np.arange(n+1));big=np.isin(lab,np.where(sz>1500)[0]);cut=lake&(far|(big&(nd.distance_transform_edt(~has)>14)));lake&=~cut
h,w=lake.shape;s=LONG/max(h,w);H,W=round(h*s),round(w*s)
import cv2
A=cv2.INTER_AREA;f=cv2.resize(lake.astype(np.float32),(W,H),interpolation=A);L=f>.42
D=cv2.resize(np.where(lake,dep,0).astype(np.float32),(W,H),interpolation=A)/np.maximum(f,1e-3);G=cv2.resize(np.where(lake,0,land).astype(np.float32),(W,H),interpolation=A)/np.maximum(1-f,1e-3)
G=np.maximum(G,.8);im=np.dstack([np.where(L,np.round(D*1.8)+20,0).clip(0,255),np.where(L,80,((G+100)*.8).clip(1,255)).round(),np.zeros((H,W))]).astype(np.uint8);Image.fromarray(im).save('t-grand.png',optimize=True)
c=np.argwhere(L).astype(float);c-=c.mean(0);_,_,vt=np.linalg.svd(c[::7],full_matrices=False)
print(W,H,'kb',os.path.getsize('t-grand.png')//1024,'ax',round(math.degrees(math.atan2(vt[0][1],-vt[0][0]))%180,1),'max',D[L].max(),'mean',D[L].mean(),'cell m',round(20/s))
