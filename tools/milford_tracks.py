"""K-State's 2012 Milford blue catfish groups, placed on the app's map.
Source: Blue Catfish Final Report, Kansas Cooperative Fish and Wildlife Research Unit, Chapter 1 Figure 3 (receivers) and Chapter 2 Figures 19-21 (fish per group, hours per receiver, read off the charts)."""
import numpy as np, json, sys
from PIL import Image
sx,sy,ox,oy=4.09908405,3.54807616,184.15974089,245.04826545   # figure pixels -> app pixels, fitted on the shoreline, overlap 0.93
R={2:(240,245),3:(285,303),4:(745,393),5:(764,549),6:(928,585),9:(1070,488),10:(1053,390),12:(1024,745),14:(958,890),15:(1078,1168),16:(1048,1317),17:(880,1427),18:(908,1592),19:(1230,1697)}
t=np.array(Image.open(sys.argv[1]));lake=t[:,:,0]>24;P=np.argwhere(lake);pos={}
for k,(x,y) in R.items():
    X,Y=(x/2+311-ox)/sx,(y/2+437-oy)/sy;d=np.hypot(P[:,1]-X,P[:,0]-Y);i=d.argmin();pos[k]=[int(P[i][1]),int(P[i][0])];print(k,round(X),round(Y),'moved',round(d[i],1),'px')
# month -> [group, fish, {receiver: relative hours}]   group 0 moved south, 1 stayed at the narrows, 2 Madison Creek
M={7:[[0,23,{4:14,5:5,6:17,9:8,12:11}],[0,4,{6:137,4:8}],[1,2,{12:152,6:19}],[2,2,{9:140,10:7}]],
 8:[[0,22,{4:10,5:5,6:17,9:8,10:3,12:6}],[0,4,{6:125,12:16}],[1,5,{6:152,12:152,14:48}]],
 9:[[0,3,{12:16,15:25,16:16,17:19}],[0,5,{4:28,5:23}],[0,4,{12:1}],[0,4,{6:1,12:1}],[0,2,{3:1}],[0,2,{6:1}],[1,9,{6:111,4:33,12:14,5:10}],[2,2,{9:138,10:17}]],
 10:[[0,23,{4:5,5:4,6:11,12:13,14:6,15:6,16:4,17:6}],[0,1,{19:1}],[1,3,{6:138,5:16}],[2,4,{9:140,10:38}]],
 11:[[0,19,{6:52,12:45,14:88,15:104,16:50,17:105,18:57,19:28}],[1,8,{12:136,6:90,4:47,5:30,14:30}],[2,4,{9:143,10:50}]]}
out={}
for m,g in M.items():
    L=[]
    for grp,n,w in g:
        tot=sum(w.values());q={k:v/tot*n for k,v in w.items()};c={k:int(v) for k,v in q.items()}
        for k in sorted(q,key=lambda k:c[k]-q[k])[:n-sum(c.values())]:c[k]+=1
        for k,v in c.items():L+=[[*pos[k],grp]]*v
    assert len(L)==31,(m,len(L));out[m]=L
open(sys.argv[2],'w').write('/* Built by tools/milford_tracks.py. Each entry is one tagged fish: map x, map y, group. */\nconst TRACK='+json.dumps(out,separators=(',',':'))+';\n')
