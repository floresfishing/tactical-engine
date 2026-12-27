"""How to get to the bank: roads, trails, parking, ramps, docks and public land around every mapped lake, plus how long a walk each piece of shoreline is from the closest place to park.
Roads, trails, parking and ramps are OpenStreetMap (ODbL, so the app says so).
Nobody gets walked across a yard. Walks only use ground we can show is public, plus regular public roads. Public ground is the government's PAD-US set, the state's own land lines (tools/atlas.py)
and, at lakes on the state's public fishing list, parks named on OpenStreetMap. Lots, trails and park roads off that ground are left out.
Writes docs/app/m/<lake>-w.json. The March 20 derby lakes aren't in geo.js, so they don't get one.
   python3 tools/ways.py [lake ...]      needs scikit-image and shapely"""
import json,re,os,sys,time,math,urllib.request,urllib.parse,numpy as np
from PIL import Image,ImageDraw
from shapely.geometry import LineString,Polygon,Point,box,MultiPolygon,MultiLineString
from shapely.ops import unary_union
from skimage.graph import MCP_Geometric
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/';A=R+'docs/app/';C='/tmp/ways/';os.makedirs(C,exist_ok=True)
GEO=json.loads(re.search(r'const GEO=(\{.*\});',open(A+'geo.js').read())[1])
UA={'User-Agent':'FloresFishing lake maps, floresfishing.github.io/tactical-engine'}
OSM=['https://overpass.kumi.systems/api/interpreter','https://overpass.private.coffee/api/interpreter','https://maps.mail.ru/osm/tools/overpass/api/interpreter']
PAD='https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/PADUS_Public_Access/FeatureServer/0/query'
def ask(u,data=None):
    for n in range(6):
        try:return json.load(urllib.request.urlopen(urllib.request.Request(u if isinstance(u,str) else u[n%3],data=data,headers=UA),timeout=75))
        except Exception as e:err=e;time.sleep(2+3*n)
    raise err
def saved(k,f):
    p=C+k+'.json'
    if not os.path.exists(p):
        j=f()
        if 'error' in j or 'runtime error' in str(j.get('remark','')):raise RuntimeError((k,j.get('error') or j['remark']))
        json.dump(j,open(p,'w'));time.sleep(1.5)
    return json.load(open(p))
def pull(s):
    w,so,e,n=GEO[s];b=f'({so},{w},{n},{e})'
    q=f'[out:json][timeout:120];(way["highway"]{b};nwr["amenity"="parking"]{b};nwr["leisure"~"^(slipway|fishing)$"]{b};nwr["man_made"="pier"]{b};way["waterway"="river"]{b};way["natural"="water"]{b};relation["natural"="water"]{b};);out geom tags;'
    o=saved(s+'-osm',lambda:ask(OSM,urllib.parse.urlencode({'data':q}).encode()))
    p=saved(s+'-pad',lambda:ask(PAD+'?'+urllib.parse.urlencode(dict(where="Pub_Access IN ('OA','RA') AND FeatClass<>'Easement'",geometry=f'{w},{so},{e},{n}',geometryType='esriGeometryEnvelope',inSR=4326,outSR=4326,spatialRel='esriSpatialRelIntersects',outFields='Unit_Nm,Pub_Access,MngNm_Desc,FeatClass',returnGeometry='true',geometryPrecision=6,f='json'))))
    k=saved(s+'-park',lambda:ask(OSM,urllib.parse.urlencode({'data':f'[out:json][timeout:90];(nwr["leisure"~"^(park|nature_reserve|recreation_ground)$"]{b};nwr["landuse"="recreation_ground"]{b};);out geom tags;'}).encode())) if s in SMALL else {'elements':[]}
    h=saved(s+'-home',lambda:ask(OSM,urllib.parse.urlencode({'data':f'[out:json][timeout:90];(way["landuse"="residential"]{b};way["building"~"^(house|detached|residential|cabin|bungalow|farm|static_caravan|terrace|semidetached_house)$"]{b};);out geom tags;'}).encode())) if p.get('features') or s in STATE or k['elements'] else {'elements':[]}
    return o['elements'],p.get('features',[]),k['elements'],h['elements']
STATE=json.load(open(R+'data/state_land.json'));OFF=json.load(open(R+'data/atlas.json'))['not_listed']
SMALL={s for s in GEO if (s not in STATE or s=='council-grove-city') and s not in OFF}      # town and county lakes the big land maps skip. Council Grove City only touches the big lake's lines
NOCAR={'footway','path','cycleway','steps','pedestrian','bridleway','track','corridor'};BIG={'motorway','motorway_link','trunk','trunk_link'};SKIP={'construction','proposed','raceway','abandoned','corridor','platform','rest_area','services'}
def build(s,look=False):
    E,F,KP,HM=pull(s);g=GEO[s];d=json.load(open(A+f'm/{s}.json'));W,H,ft=d['w']*2,d['h']*2,d['ft']/2     # same units the map uses
    X=lambda lo:(lo-g[0])/(g[2]-g[0])*W;Y=lambda la:(g[3]-la)/(g[3]-g[1])*H;pt=lambda q:(X(q['lon']),Y(q['lat']))
    rings=[np.array(a,float).reshape(-1,2) for a in d['shore']];polys=[Polygon(r).buffer(0) for r in rings if len(r)>3]
    lake=polys[0].__class__() if not polys else None
    polys.sort(key=lambda p:-p.area);lake=polys[0]
    for p in polys[1:]:lake=lake.symmetric_difference(p)                 # islands are holes, same as the app draws it
    deep=lake.buffer(-40/ft);frame=box(0,0,W,H);near=lake.buffer(4200/ft).intersection(frame);ways=[];park=[];water=[]
    for x in E:
        t=x.get('tags',{});G=[pt(q) for q in x.get('geometry',[]) if q];h=t.get('highway');shut=t.get('access') in('private','no','permit','customers','military')or t.get('foot')=='no'and h in NOCAR
        ctr=pt(x) if x['type']=='node' else (sum(p[0] for p in G)/len(G),sum(p[1] for p in G)/len(G)) if G else ((X((x['bounds']['minlon']+x['bounds']['maxlon'])/2),Y((x['bounds']['minlat']+x['bounds']['maxlat'])/2)) if 'bounds' in x else None)
        ramp=t.get('leisure')=='slipway'
        if (t.get('amenity')=='parking' or ramp) and ctr and not shut:
            if t.get('parking')in('underground','multi-storey','street_side')or not near.contains(Point(ctr)):continue
            q=LineString(G).interpolate(.5,normalized=True).coords[0] if ramp and len(G)>1 else ctr
            park.append([q[0],q[1],1 if ramp else 0,re.sub(r'\s+',' ',t.get('name',''))[:40]])
        if t.get('man_made')=='pier' and len(G)>1 and not shut and LineString(G).length*ft<400:ways.append((3,G))      # fishing docks. The long ones are marinas
        if h and len(G)>1 and h not in SKIP and not shut and t.get('service') not in('driveway','emergency_access','drive-through'):      # nobody gets started in a stranger's driveway
            ty=4 if h in BIG else 2 if h in NOCAR else 1 if h=='service' else 0
            # old roads the lake covered up are still on the map. A trail, a track or a park road only crosses water if it's marked as a bridge
            if ty in(1,2) and not t.get('bridge') and LineString(G).intersection(deep).length*ft>60:
                z=LineString(G).difference(lake.buffer(-15/ft));ways+=[(ty,list(q.coords)) for q in (z.geoms if hasattr(z,'geoms') else [z]) if q.geom_type=='LineString' and len(q.coords)>1]
            else:ways.append((ty,G))
        if t.get('natural')=='water' and t.get('intermittent')!='yes':
            for r in ([G] if x['type']=='way' else [[pt(q) for q in m.get('geometry',[]) if q] for m in x.get('members',[]) if m.get('role')=='outer']):
                if len(r)>3:
                    p=Polygon(r).buffer(0);
                    if p.area*ft*ft>4000 and p.intersection(lake).area<.35*p.area:water.append(p.difference(lake.buffer(30/ft)))
        if t.get('waterway')=='river' and len(G)>1:water.append(LineString(G).buffer(25/ft).difference(lake))
    pub=[];who=[]
    for f in F:
        z=None
        for r in f['geometry']['rings']:
            p=Polygon([(X(a),Y(b)) for a,b in (q[:2] for q in r)]).buffer(0);z=p if z is None else z.symmetric_difference(p)
        z=z.intersection(frame)
        if z.is_empty:continue
        pub.append(z);who.append((z.difference(lake).intersection(near).area,f['attributes']['MngNm_Desc'],f['attributes']['Unit_Nm']))
    if s in STATE:
        z=None
        for r in STATE[s]['rings']:p=Polygon([(X(a),Y(b)) for a,b in r]).buffer(0);z=p if z is None else z.symmetric_difference(p)
        z=z.intersection(frame)
        if not z.is_empty:pub.append(z);who+=[(0,'',n) for n in STATE[s]['names']]
    for x in KP:
        t=x.get('tags',{});n=t.get('name','')
        if not n or t.get('access') in('private','no','customers','members','permit') or t.get('ownership')=='private' or re.search(r'HOA|homeowner|private|golf|club',n+t.get('operator',''),re.I) or t.get('leisure') not in('park','nature_reserve','recreation_ground') and t.get('landuse')!='recreation_ground':continue
        for r in ([x['geometry']] if x['type']=='way' else [m.get('geometry',[]) for m in x.get('members',[]) if m.get('role')=='outer']):
            r=[pt(q) for q in r if q]
            if len(r)>3:
                p=Polygon(r).buffer(0).intersection(frame)
                if not p.is_empty:pub.append(p);who.append((p.difference(lake).intersection(near).area,'',n))
    P=unary_union(pub) if pub else Polygon()
    # leased cabins and neighborhoods can sit inside public lines. That's still somebody's yard: 75 feet around a house, 20 around a neighborhood
    yard=[Polygon(r).buffer((20 if x['tags'].get('landuse') else 75)/ft) for x in HM for r in [[pt(q) for q in x.get('geometry',[]) if q]] if len(r)>3]
    if yard and pub:P=P.difference(unary_union(yard)).buffer(0)
    land=near.difference(lake)
    if look:return P,unary_union([LineString(G) for ty,G in ways if ty in(0,4)])
    dry=P.intersection(land);rim=lake.exterior if lake.geom_type=='Polygon' else max(lake.geoms,key=lambda q:q.area).exterior
    share=rim.intersection(P.buffer(120/ft)).length/rim.length if pub else 0
    ok=P.buffer(15/ft);W0=ways;ways=[]
    for ty,G in W0:
        if ty in(0,4):ways.append((ty,G));continue
        z=LineString(G).intersection(ok)
        ways+=[(ty,list(q.coords)) for q in (z.geoms if hasattr(z,'geoms') else [z]) if q.geom_type=='LineString' and q.length*ft>40]
    park=[p for p in park if P.buffer(40/ft).contains(Point(p[0],p[1]))]
    # ---- how long a walk is each piece of bank? same rules the phone uses
    c=max(30,math.sqrt(W*H*ft*ft/1.6e6));k=ft/c;gw,gh=int(W*k)+1,int(H*k)+1
    def mask(gs):
        im=Image.new('L',(gw,gh));D=ImageDraw.Draw(im)
        for q in gs:
            for p in (q.geoms if hasattr(q,'geoms') else [q]):
                if p.geom_type!='Polygon' or p.is_empty:continue
                D.polygon([(a*k,b*k) for a,b in p.exterior.coords],fill=1)
                for i in p.interiors:D.polygon([(a*k,b*k) for a,b in i.coords],fill=0)
        return np.array(im)>0
    wet=mask([lake])|mask(water);pm=mask([ok]) if pub else np.zeros((gh,gw),bool);known=dry.area*ft*ft>43560
    cost=np.full((gh,gw),2.4,np.float32)
    cost[~pm]=-1
    for ty,G in sorted(ways,key=lambda w:-w[0]):
        im=Image.new('L',(gw,gh));ImageDraw.Draw(im).line([(a*k,b*k) for a,b in G],fill=1,width=1);m=np.array(im)>0;cost[m]={0:1.1,1:1,2:1,3:1,4:7}[ty];cost[m&wet&(ty==0)]=5;wet[m&(ty!=4)]=False
    cost[wet]=-1;src=[(min(gh-1,max(0,int(p[1]*k))),min(gw-1,max(0,int(p[0]*k)))) for p in park]
    def dryest(q):      # a ramp's middle can sit in the water: slide it to the closest land
        if cost[q]>0:return q
        a,b=q;r=12;ya,xa=max(0,a-r),max(0,b-r);z=np.argwhere(cost[ya:a+r+1,xa:b+r+1]>0)
        return None if not len(z) else tuple(int(v) for v in z[np.argmin(((z-[a-ya,b-xa])**2).sum(1))]+[ya,xa])
    src=[q for q in map(dryest,src) if q];cum=np.full((gh,gw),np.inf)
    if src:cum=MCP_Geometric(np.where(cost>0,cost,-1).astype(np.float64),fully_connected=True).find_costs(src)[0]*c
    easy=[];tot=0;got=[0,0]
    for ri,r in enumerate(rings):
        if len(r)<8:continue
        cl=[]
        for a,b in r:
            i,j=int(b*k),int(a*k);w=np.where(pm,cum,np.inf)[max(0,i-2):i+3,max(0,j-2):j+3];v=w.min() if w.size else np.inf
            cl.append(1 if v<900 else 2 if v<3000 else 0)
        L=np.hypot(*(r-np.roll(r,-1,0)).T)*ft;tot+=L.sum();cl=np.array(cl)
        for v in(1,2):got[v-1]+=L[cl==v].sum()
        i=0
        while i<len(cl):
            j=i
            while j+1<len(cl) and cl[j+1]==cl[i]:j+=1
            if cl[i] and L[i:j+1].sum()>60:easy.append([ri,i,min(j+1,len(cl)-1),int(cl[i])])
            i=j+1
    # ---- write it small: whole numbers, about 3 feet apart, each point as a step from the last
    q=max(1,round(ft/3));I=lambda v:int(round(v*q))
    def step(G):
        o=[];x=y=0
        for a,b in G:o+=[I(a)-x,I(b)-y];x,y=I(a),I(b)
        return o
    def cut(g_,tol):
        g_=g_.simplify(tol/ft);return[p for p in (g_.geoms if hasattr(g_,'geoms') else [g_]) if not p.is_empty]
    o=dict(q=q,known=int(known),p=[],k=[[I(a),I(b),r]+([n] if n else []) for a,b,r,n in park],w=[],l=[],e=easy)
    for ty,G in ways:
        z=LineString(G).intersection(near)
        for p in cut(z,5):
            if p.geom_type=='LineString':o['p'].append([ty]+step(p.coords))
    for z in water:
        for p in cut(z.intersection(near) if not z.is_empty else z,8):
            if p.geom_type=='Polygon' and p.area*ft*ft>3000:o['w'].append(step(p.exterior.coords))
    z=dry.buffer(12/ft).buffer(-12/ft) if pub else Polygon()
    for p in cut(P.intersection(near.buffer(200/ft)) if pub else Polygon(),25):
        if p.geom_type=='Polygon' and p.area*ft*ft>20000:o['l'].append([step(p.exterior.coords)]+[step(i.coords) for i in p.interiors if Polygon(i).area*ft*ft>40000])
    who.sort(reverse=True);o['who']=list(dict.fromkeys(n for a,m,n in who if a*ft*ft>43560*5))[:3]
    j=json.dumps(o,separators=(',',':'));open(A+f'm/{s}-w.json','w').write(j)
    print(f"{s:28} {len(j)//1024:4} KB  parking {sum(1 for p in park if not p[2]):3}  ramps {sum(p[2] for p in park):2}  ways {len(ways):5}  bank on public land {share:4.0%}  green {got[0]/max(tot,1):4.0%}  gold {got[1]/max(tot,1):4.0%}  cell {c:.0f} ft",flush=True);return s,len(j),len(park),share
def public(s):
    """the public ground and the regular roads for a lake, for checking walks against"""
    return build(s,look=True)
if __name__=='__main__':
    bad=[]
    for s in(sys.argv[1:] or GEO):
        try:build(s)
        except Exception as e:bad.append(s);print('NO',s,repr(e)[:200],flush=True)
    print('done',len(bad),bad)
