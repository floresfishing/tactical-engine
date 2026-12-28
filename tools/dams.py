"""Where the dam is on every lake, so the 3D view can stand a wall there. Without it the deep end looks like it falls off the earth.
Dam lines are OpenStreetMap (credited in the app). Writes docs/app/dams.js: for each lake, lines as thousandths across and down its own picture. No GPS in it, so the March 20 lakes can have one too.
   python3 tools/dams.py"""
import json,os,sys,time,urllib.request,urllib.parse
import re
from shapely.geometry import LineString,Polygon,box
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/';A=R+'docs/app/';C='/tmp/ways/dams.json'
OSM=['https://overpass.kumi.systems/api/interpreter','https://overpass.private.coffee/api/interpreter','https://maps.mail.ru/osm/tools/overpass/api/interpreter']
# read off the airphoto by eye, where the map had no line or only a scrap of one
HAND={'rock-creek':[222,125,260,101,355,113,500,105,535,122],'lake-fort-scott':[235,97,405,95],'toronto':[568,888,600,893,750,911],'wyandotte-county':[759,103,888,211],'eureka':[906,411,812,650],'el-dorado':[150,775,285,893,345,893],'lake-kahola':[768,180,893,450],'cedar-creek-garnett':[742,100,782,165],'banner-creek':[906,205,906,435],
 'leavenworth-county-sfl':[277,872,466,903],'wilson-county-sfl':[160,904,330,900],'new-olathe':[120,108,240,100,346,121],'sedan-city-south':[598,911,820,860],'atchison-county-park':[109,460,120,758,246,771],'yates-center-reservoir':[828,594,887,689],'augusta-santa-fe':[773,806,898,712,849,645]}
HAND.update({'holyrood':[410,100,800,175],'parker-city':[545,885,750,700],'thayer-new':[105,310,185,165],'trexler':[400,880,450,780,560,745,690,690,815,655],'cowley-sfl':[115,410,118,545],'montgomery-sfl':[835,775,888,625],'idle-hour-west':[800,258,885,480,800,730],'idle-hour-east':[884,420,890,600,880,735,750,893],'louisburg-city':[169,883,554,877],'geary-sfl':[130,183,315,107],'crawford-sfl':[660,105,820,175],'thayer-city':[117,355,127,673]})
# dug ponds, river cutoffs and ones where I can't see a dam on the photo: no wall is better than a wrong one
NONE={'atwood','chanute-city','tanko','leclere','melvern-river-pond','miami-sfl','milford-hatchery','sterling-city','stone-park','vets-park'}
def pull(B):
    if os.path.exists(C):return json.load(open(C))
    q='[out:json][timeout:170];('+''.join(f'way["waterway"~"^(dam|weir)$"]({s},{w},{n},{e});way["man_made"~"^(dyke|embankment)$"]({s},{w},{n},{e});' for w,s,e,n in B.values())+');out geom tags;'
    for k in range(9):
        try:
            j=json.load(urllib.request.urlopen(urllib.request.Request(OSM[k%3],data=urllib.parse.urlencode({'data':q}).encode(),headers={'User-Agent':'FloresFishing lake maps, floresfishing.github.io/tactical-engine'}),timeout=190))
            if 'runtime error' in str(j.get('remark','')):raise RuntimeError(j['remark'])
            json.dump(j,open(C,'w'));return j
        except Exception as e:print(k,repr(e)[:90],flush=True);time.sleep(4+3*k)
    raise SystemExit('no answer')
def guess(t):
    """no line on the map: the straightest stretch of bank with the deepest water right against it"""
    import cv2
    H,W=t.shape[:2];lake=(t[...,0]>0).astype(np.uint8);dep=np.where(lake>0,(t[...,0].astype(float)-20)/2,0);c=max(cv2.findContours(lake,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=len)[:,0,:].astype(float);n=len(c);D=cv2.dilate(dep,np.ones((9,9)));v=np.array([D[int(y),int(x)] for x,y in c]);best=None
    for k in range(int(max(W,H)*.06),int(max(W,H)*.42),3):
        for i in range(0,n,3):
            a,b=c[i],c[(i+k)%n];l=np.hypot(*(b-a))
            if l<.93*k:continue
            m=v[np.arange(i,i+k)%n];z=np.percentile(m,55)*l**.45*(l/k)**4
            if best is None or z>best[0]:best=(z,a,b)
    if not best:return None
    _,a,b=best;u=(b-a)/np.hypot(*(b-a));o=np.array([-u[1],u[0]]);q=(a+b)/2+o*4
    if lake[min(H-1,max(0,int(q[1]))),min(W-1,max(0,int(q[0])))]:o=-o
    return [round(v*1000/z) for p in (a+o*1.5,b+o*1.5) for v,z in zip(p,(W,H))]
def snap(t,a):
    """lay the line on the water's edge, so it bends where the dam bends and never crosses the lake"""
    import cv2
    from scipy.ndimage import gaussian_filter
    H,W=t.shape[:2];lake=(t[...,0]>0).astype(np.uint8);c=max(cv2.findContours(lake,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=len)[:,0,:].astype(float);n=len(c);P=np.array([(a[i]/1000*W,a[i+1]/1000*H) for i in range(0,len(a),2)]);L=np.hypot(*np.diff(P,axis=0).T).sum()
    i,j=(int(np.hypot(*(c-q).T).argmin()) for q in(P[0],P[-1]));A=[c[np.arange(i,i+(j-i)%n+1)%n],c[np.arange(j,j+(i-j)%n+1)%n][::-1]];A=min(A,key=len)
    if len(A)<5 or len(A)>1.9*L+8:return a
    k=max(3,int(max(W,H)/640*9))|1;pad=np.vstack([A[:1]*2-A[1:k][::-1],A,A[-1:]*2-A[-k:-1][::-1]]);S=np.stack([np.convolve(pad[:,d],np.ones(k)/k,'same') for d in(0,1)],1)[k-1:len(pad)-k+1];S[0]=A[0];S[-1]=A[-1]
    f=gaussian_filter(lake.astype(float),2.5);gy,gx=np.gradient(f);o=[]
    for x,y in S:
        for _ in range(40):
            X,Y=min(W-2,max(1,int(round(x)))),min(H-2,max(1,int(round(y))));g=np.array([gx[Y,X],gy[Y,X]]);m=np.hypot(*g)
            if m<1e-6 or f[Y,X]<.30:break
            x,y=x-g[0]/m*.5,y-g[1]/m*.5
        o.append((x,y))
    o=np.array(o)
    for _ in range(3):
        q=np.vstack([o[:1]*2-o[1:k][::-1],o,o[-1:]*2-o[-k:-1][::-1]]) if len(o)>k else None
        if q is not None:o=np.stack([np.convolve(q[:,d],np.ones(k)/k,'same') for d in(0,1)],1)[k-1:len(q)-k+1]
    o=np.array(LineString(o).simplify(.35).coords);return [round(v*1000/z,1) for p in o for v,z in zip(p,(W,H))]
def main():
    B=json.loads(re.search(r'const GEO=(\{.*\});',open(A+'geo.js').read())[1]);j=pull(B);O={};miss=[]
    raw=open(A+'lakes.js').read();every=[l['s'] for l in json.JSONDecoder().raw_decode(raw,raw.index('['))[0]]
    for s in every:
        if s in NONE:continue
        w,so,e,n=B.get(s,(0,0,1,1));had=s in B
        t=np.array(Image.open(A+f't-{s}.png').convert('RGB'));H,W=t.shape[:2];lake=t[...,0]>0;d=distance_transform_edt(~lake);dep=(t[...,0].astype(float)-20)/2;out=[]
        for x in j['elements'] if had else []:
            G=[((q['lon']-w)/(e-w)*W,(n-q['lat'])/(n-so)*H) for q in x.get('geometry',[]) if q]
            if len(G)<2:continue
            if G[0]==G[-1] and len(G)>4:                         # some dams are drawn as a shape: take the long way down the middle
                r=Polygon(G).buffer(0).minimum_rotated_rectangle.exterior.coords[:-1] if Polygon(G).buffer(0).area else None
                if not r:continue
                m=[((r[i][0]+r[(i+1)%4][0])/2,(r[i][1]+r[(i+1)%4][1])/2) for i in range(4)];G=max(([m[0],m[2]],[m[1],m[3]]),key=lambda g:np.hypot(g[0][0]-g[1][0],g[0][1]-g[1][1]))
            L=LineString(G).intersection(box(0,0,W-1,H-1))
            for l in (L.geoms if hasattr(L,'geoms') else [L]):
                if l.geom_type!='LineString' or l.length<4:continue
                P=[l.interpolate(k,normalized=True).coords[0] for k in np.linspace(0,1,max(8,int(l.length)))];near=np.array([d[int(b),int(a)] for a,b in P])
                y=np.array([dep[max(0,int(b)-4):int(b)+5,max(0,int(a)-4):int(a)+5].max() for a,b in P]).max()
                if (near<=4).mean()<.45 or y<6:continue          # runs along this lake, and there's real water against it
                out.append((l.length,[round(v*1000/z) for a,b in l.simplify(.4).coords for v,z in((a,W),(b,H))]))
        out.sort(key=lambda o:-o[0]);out=[o for o in out if o[0]>=.25*out[0][0]][:4] if out else []
        if s in HAND:O[s]=[HAND[s]]
        elif out:O[s]=[o[1] for o in out]
        else:
            g=guess(t);miss.append(s)
            if g:O[s]=[g]
        O[s]=[snap(t,a) for a in O.get(s,[])]
        if not O[s]:del O[s]
        print(f'{s:28} {len(out)} lines, longest {out[0][0] if out else 0:.0f} of {max(W,H)}')
    open(A+'dams.js','w').write('/* Built by tools/dams.py. Where each dam is, in thousandths of the picture. Dam lines: OpenStreetMap contributors. */\nconst DAMS='+json.dumps(O,separators=(',',':'))+';\n');print('no dam line:',miss)
if __name__=='__main__':main()
