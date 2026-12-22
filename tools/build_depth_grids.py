import json,math,numpy as np
from scipy.interpolate import LinearNDInterpolator
from PIL import Image,ImageDraw
G=json.load(open('shore.json'));D=json.load(open('depth.json'));O='/home/claude/tactical-engine/docs/app/';box={}
sheet=Image.new('RGB',(1300,1500),'white');n=0
for k,lv in D.items():
    if not lv:continue
    rings=G[k];kx=111320*math.cos(math.radians(rings[0][0][1]));ky=110540
    X=[p[0]*kx for p in rings[0]];Y=[p[1]*ky for p in rings[0]];w,h=max(X)-min(X),max(Y)-min(Y)
    s=min(400/w,460/h);W,H=int(w*s)+1,int(h*s)+1;x0,y1=min(X),max(Y)
    f=lambda p:((p[0]*kx-x0)*s,(y1-p[1]*ky)*s)
    mask=Image.new('L',(W*2,H*2),0);dr=ImageDraw.Draw(mask)
    for i,r in enumerate(rings):dr.polygon([(a*2,b*2) for a,b in map(f,r)],fill=0 if i else 255)
    mask=np.asarray(mask.resize((W,H),Image.BOX))>110
    P=[];V=[]
    def add(l,d):
        q=[f(p) for p in l]
        for a,b in zip(q,q[1:]):
            m=max(1,int(math.dist(a,b)/2))
            for t in range(m):P.append((a[0]+(b[0]-a[0])*t/m,a[1]+(b[1]-a[1])*t/m));V.append(d)
    for r in rings:add(r,0)
    top=max(map(int,lv))
    for d,L in lv.items():
        for l in L:add(l,int(d))
    P=np.array(P);V=np.array(V,float)
    _,u=np.unique(np.round(P*2).astype(int),axis=0,return_index=True)
    Z=LinearNDInterpolator(P[u],V[u])(*np.meshgrid(np.arange(W)+.5,np.arange(H)+.5));Z=np.nan_to_num(Z);Z=np.where(mask,np.clip(Z,0,top+4),-1)
    im=np.where(mask,np.round(Z*2)+20,0).astype(np.uint8);Image.fromarray(im).save(O+f'd-{k}.png',optimize=True)
    import os
    box[k]=[W,H];a=Z[mask];step=5 if '5' in lv else 10
    # check: the mapped lines should sit at their own depth
    print(k,(W,H),os.path.getsize(O+f'd-{k}.png'),'bytes | deeper than 10 ft: %d%%, 20: %d%%, 30: %d%% | mean %.1f ft'%tuple([100*(a>=q).mean() for q in(10,20,30)]+[a.mean()]))
    t=np.clip(Z/top,0,1)[...,None];c=np.where(mask[...,None],(1-t)*np.array([205,230,238])+t*np.array([10,50,80]),255).astype(np.uint8)
    sheet.paste(Image.fromarray(c),((n%3)*430+5,(n//3)*480+5));n+=1
json.dump(box,open('box.json','w'));sheet.save('/home/claude/depths.png')
