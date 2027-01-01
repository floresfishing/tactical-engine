"""Every boat ramp we have on the map, what end of the lake it's on, and how much open water the wind crosses to get to it from each direction.
Less open water upwind means smaller waves where you put in, and that's what a kayak cares about. near.py calls ramps().
Ramps: OpenStreetMap, out of data/walks.json. Shorelines: the same ones the maps use, docs/app/m/."""
import json,math,os,re
import numpy as np
from shapely.geometry import LineString,Point,Polygon
from shapely.ops import nearest_points
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));A=R+'/docs/app/'
GEO=json.loads(re.search(r'const GEO=(\{.*?\});',open(A+'geo.js',encoding='utf8').read(),re.S)[1]);WALK=json.load(open(R+'/data/walks.json'))
DIRS=[(0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1)]     # N NE E SE S SW W NW on the map, where down is south
def lake(s):
    d=json.load(open(A+f'm/{s}.json'));P=sorted((Polygon(np.array(a,float).reshape(-1,2)).buffer(0) for a in d['shore'] if len(a)>6),key=lambda p:-p.area);k=P[0]
    for p in P[1:]:k=k.symmetric_difference(p)                       # islands are holes, same as the app draws it
    return k.buffer(0),d['w']*2,d['h']*2,d['ft']/2
def far(k,p,dx,dy,ft):
    """miles of open water from the ramp, straight into the wind. Three lines 12 degrees apart, and the middle one of the three counts"""
    o=[];b=math.atan2(dy,dx)
    for t in(-12,0,12):
        a=b+math.radians(t);x=k.intersection(LineString([p,(p[0]+math.cos(a)*2e5/ft,p[1]+math.sin(a)*2e5/ft)]));best=0
        for g in getattr(x,'geoms',[x]):
            if g.geom_type=='LineString' and Point(p).distance(g)*ft<60:best=max(best,g.length*ft/5280)
        o.append(best)
    return round(sorted(o)[1],1)
def ramps():
    o={}
    for s,v in WALK.items():
        if s not in GEO or not v.get('ramps'):continue
        k,W,H,ft=lake(s);g=GEO[s];x0,y0,x1,y1=k.bounds;got=[]
        for la,lo,n in v['ramps']:
            q=((lo-g[0])/(g[2]-g[0])*W,(g[3]-la)/(g[3]-g[1])*H);e=nearest_points(k.buffer(-90/ft) or k,Point(q))[0]
            if Point(q).distance(k)*ft>500:continue                 # a ramp on the river below the dam isn't on the lake
            if any(math.hypot(e.x-z[0],e.y-z[1])*ft<800 for z in got):continue   # lanes of one ramp
            got.append((e.x,e.y));a=(e.x-x0)/(x1-x0);b=(e.y-y0)/(y1-y0)
            ew='west' if a<.34 else 'east' if a>.66 else '';ns='north' if b<.34 else 'south' if b>.66 else ''
            o.setdefault(s,[]).append([round(la,5),round(lo,5),(ns+ew).capitalize()+' end' if ns+ew else 'Middle of the lake',[far(k,(e.x,e.y),*d,ft) for d in DIRS],n])
    return o
if __name__=='__main__':
    for s,r in ramps().items():print(s,len(r),r[:3])
