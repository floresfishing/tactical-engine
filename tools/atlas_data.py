"""What the map page knows about each of the lakes, worked out from the same sonar surveys as the depth maps. Writes data/atlas96.json and the see-through depth pictures in docs/maps/o/.
   python3 tools/atlas_data.py
mix    how much of the lake is under 5, 5 to 10, 10 to 20, 20 to 30, and over 30 feet (percent of its water)
bank   how much of the shoreline has 10 feet of water within 100 feet of it. Measured from the survey's own 10 foot line to the shore
box    west, south, east, north of the picture, from docs/app/geo.js
Depths are at normal level, on the day it was surveyed. Mud has moved in since. The three lakes in data/lock.py are never in here."""
import json,os,re,sys
import numpy as np
from PIL import Image
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));A=R+'/docs/app/';O=R+'/docs/maps/o/';sys.path[:0]=[R+'/data']
from lock import LOCK
RAMP=[(0,'fae2ac'),(4,'f3cc80'),(7,'c4d696'),(10,'7ecbba'),(15,'42aac6'),(20,'2c86c0'),(25,'2a66b0'),(30,'2c4c9c'),(35,'2e3686'),(40,'2f2670'),(46,'281856')]
def dense(rings,step,shut):
    """points every `step` along a line, with how much line each one stands for"""
    P=[];W=[]
    for a in rings:
        p=np.array(a,float).reshape(-1,2)
        if shut and len(p)>2:p=np.vstack([p,p[:1]])
        for q,r in zip(p[:-1],p[1:]):
            d=float(np.hypot(*(r-q)))
            if d==0:continue
            n=max(1,int(np.ceil(d/step)));t=(np.arange(n)+.5)/n;P.append(q+(r-q)*t[:,None]);W.append(np.full(n,d/n))
    return (np.vstack(P),np.concatenate(W)) if P else (np.zeros((0,2)),np.zeros(0))
def bank(s,z):
    from scipy.spatial import cKDTree
    d=json.load(open(A+f'm/{s}.json'));ft=d['ft']/2;c=[a for v,a in d['con'] if v==10]
    S,w=dense(d['shore'],25/ft,True)
    if not c:return 0 if float(z.max())<10.5 else None
    T,_=dense(c,10/ft,False);k,_=cKDTree(T).query(S);return round(float(w[k*ft<=100].sum()/w.sum()*100))
def main():
    os.makedirs(O,exist_ok=True);raw=open(A+'lakes.js',encoding='utf8').read();L=json.JSONDecoder().raw_decode(raw,raw.index('['))[0];g=open(A+'geo.js',encoding='utf8').read();G=json.JSONDecoder().raw_decode(g,g.index('{',g.index('GEO')))[0];out={}
    X=[r[0] for r in RAMP];C=np.array([[int(h[i:i+2],16) for i in(0,2,4)] for _,h in RAMP],float)
    for l in L:
        s=l['s'];assert s not in LOCK,s
        a=np.array(Image.open(A+f't-{s}.png'))[...,0].astype(float);wet=a>0;z=np.clip((a-20)/2,0,None);v=z[wet];n=len(v)
        mix=[float(((v>=lo)&(v<hi)).sum())/n*100 for lo,hi in((0,5),(5,10),(10,20),(20,30),(30,999))]
        # the picture's outline leaves out some of the shallow edge (see tools/half.py), so put that much back until the average matches the survey's own
        av=l['d'][1];f=min(.3,max(0,(v.mean()-av)/(v.mean()-2))) if v.mean()>3 else 0;mix=[m*(1-f) for m in mix];mix[0]+=f*100;r=[int(m) for m in mix]
        for i in sorted(range(5),key=lambda i:mix[i]-r[i],reverse=True)[:100-sum(r)]:r[i]+=1
        k=min(45/max(1,v.max()),2.1);rgb=np.stack([np.interp(z*k,X,C[:,i]) for i in range(3)],-1);im=Image.fromarray(np.dstack([rgb,wet*255.]).astype('uint8'),'RGBA')
        m=json.load(open(A+f'm/{s}.json'));im.resize((im.width*2,im.height*2),Image.LANCZOS).save(O+s+'.webp',quality=72,method=6,alpha_quality=80)
        out[s]=dict(mix=r,bank=bank(s,v),box=[round(x,5) for x in G[s]])
    json.dump(out,open(R+'/data/atlas96.json','w'),separators=(',',':'),sort_keys=True);return out
if __name__=='__main__':
    o=main();print(len(o),'lakes')
