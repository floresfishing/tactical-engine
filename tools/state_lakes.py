"""The state's own sonar maps of small lakes: 41 lakes the University of Kansas never published, with a line every 2 feet.
Lines: Kansas Department of Wildlife and Parks, the Google Earth files on their Bathymetric Lake Maps page, pulled December 28, 2026 (tools/state_lines.json.gz).
Two things in their files we had to sort out. The one named Hiawatha City Lake sits on Holyrood Lake (their own code in the file is HLCL). And some shorelines come in pieces, so we join them.
   python3 tools/state_lakes.py bottoms|entries"""
import json,gzip,math,re,os,sys,numpy as np
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/';A=R+'docs/app/'
LAKES={  # slug: (name in the state's file, what we call it)
'idle-hour-east':('Altamont Idle Hour Lake - East','Idle Hour East'),'idle-hour-west':('Altamont Idle Hour Lake - West','Idle Hour West'),'anthony-city':('Anthony City Lake','Anthony City Lake'),'atwood':('Atwood City Lake','Atwood'),
'bourbon-sfl':('Bourbon SFL','Bourbon State Lake'),'brown-sfl':('Brown SFL','Brown State Lake'),'butler-sfl':('Butler SFL','Butler State Lake'),'chanute-city':('Chanute City Lake','Chanute City Lake'),'tanko':('Cherryvale City Lake','Tanko'),'leclere':('Coffeyville','LeClere'),
'cowley-sfl':('Cowley SFL','Cowley State Lake'),'crawford-sfl':('Crawford SFL','Crawford State Lake'),'edna-city':('Edna City Lake','Edna City Lake'),'ellis-city':('Ellis City Lake','Ellis City Lake'),'garnett-north':('Garnett City Lake North','Garnett City Lake North'),'crystal-garnett':('Garnett City Lake South','Crystal Lake (Garnett)'),
'geary-sfl':('Geary SFL','Geary State Lake'),'holyrood':('Hiawatha City Lake','Holyrood'),'jewell-sfl':('Jewell SFL','Jewell State Lake'),'kingman-sfl':('Kingman SFL','Kingman State Lake'),'louisburg-city':('Louisburg City Lake','Louisburg City Lake'),'lyon-sfl':('Lyon SFL','Lyon State Lake'),
'melvern-river-pond':('Melvern Reservoir - River Pond','Melvern River Pond'),'miami-sfl':('Miami SFL','Miami State Lake'),'milford-hatchery':('Milford Hatchery - Water Supply Lake','Milford Hatchery Pond'),'montgomery-sfl':('Montgomery SFL','Montgomery State Lake'),'neosho-sfl':('Neosho SFL','Neosho State Lake'),'ottawa-sfl':('Ottawa SFL','Ottawa State Lake'),
'parker-city':('Parker City Lake','Parker City Lake'),'plainville-city':('Plainville City Lake','Plainville City Lake'),'rooks-sfl':('Rooks SFL','Rooks State Lake'),'sedan-city-north':('Sedan Old City Lake - North','Sedan City North'),'shawnee-sfl':('Shawnee SFL','Shawnee State Lake'),'sterling-city':('Sterling City Lake','Sterling City Lake'),
'stone-park':('Stone Lake','Stone Park'),'thayer-city':('Thayer City Lake','Thayer City Lake'),'thayer-new':('Thayer City Lake - New','Thayer New City Lake'),'trexler':('Trexler Lake','Trexler'),'vets-park':('Vets Park Lake','Vets Park'),'washington-sfl':('Washington SFL','Washington State Lake'),'woodson-sfl':('Woodson SFL','Woodson State Lake')}
import functools
@functools.lru_cache(1)
def raw():return {o['n']:o['L'] for o in json.load(gzip.open(R+'tools/state_lines.json.gz'))}
def shape(L):
    """the shoreline as one ring with its islands, and every depth line by its depth"""
    from shapely.geometry import LineString,Polygon,Point
    from shapely.ops import unary_union,polygonize,linemerge
    pts=lambda c:[(c[i],c[i+1]) for i in range(0,len(c),2)];S=[LineString(pts(c)) for f,n,c in L if 'Shoreline' in f and len(c)>=6];P=list(polygonize(unary_union(S)))
    if not P or sum(p.area for p in P)<.6*max(Polygon(s.coords).area for s in S):         # ends that don't quite meet
        m=linemerge(S);m=[m] if m.geom_type=='LineString' else list(m.geoms);P+=[Polygon(x.coords).buffer(0) for x in m if len(x.coords)>3]
    big=unary_union(P);big=max(big.geoms,key=lambda g:g.area) if big.geom_type=='MultiPolygon' else big
    isl=[p for s in S for p in polygonize(s) if p.area<.3*big.area and big.contains(p.representative_point())]
    for i in isl:big=big.difference(i)
    if big.geom_type=='MultiPolygon':big=max(big.geoms,key=lambda g:g.area)
    lv={}
    for f,n,c in L:
        m=re.match(r'(\d+)',n)
        if 'Shoreline' in f or not m:continue
        lv.setdefault(int(m[1]),[]).append([list(p) for p in pts(c)])
    return [[list(p) for p in r.coords] for r in [big.exterior,*[h for h in big.interiors if Polygon(h).area>big.area*2e-4]]],lv
def ring(s):
    """the shoreline in degrees, thinned to about 3 feet"""
    from shapely.geometry import LineString
    return [[[round(x,7),round(y,7)] for x,y in LineString(r).simplify(.00001).coords] for r in shape(raw()[LAKES[s][0]])[0]]
def acres(G):
    k=111320*math.cos(math.radians(G[0][0][1]));a=lambda r:abs(sum(p[0]*q[1]-q[0]*p[1] for p,q in zip(r,r[1:]+r[:1])))/2*k*110540/4046.86;return a(G[0])-sum(a(h) for h in G[1:])
def one(s):
    import factory_hi as F
    F.OUT=A;G,lv=shape(raw()[LAKES[s][0]]);ac=acres(G);top=max(lv);sh=json.load(open(R+'data/state_lakes.json')).get(s,{}).get('sheet') if s not in OLD else None;top=max(top,sh['max']) if sh else top;l=dict(s=s,Max_dep_ft=top,Elev_ft=-9999,Vol_acre_f=1,Surfarea_a=ac);r=F.make((l,dict(G=G,lv=lv,nm=s)));m=r[1];x=[p[0] for p in G[0]];y=[p[1] for p in G[0]]
    if m:m.update(acres=round(ac,1),lines=sum(map(len,lv.values())),levels=sorted(lv),c=[round((min(y)+max(y))/2,4),round((min(x)+max(x))/2,4)],hold=len(G)-1)
    return s,m,r[2]
OLD={'plainville-city':'The state measured it again in November 2016 with about 2 feet more water in it and got 15.5 feet at the deepest. This is the map before that one.','rooks-sfl':'The state measured it again in November 2016 with about 2 feet more water in it and got 13.5 feet at the deepest. This is the map before that one.'}
NEAR={'idle-hour-east':'Altamont','idle-hour-west':'Altamont','tanko':'Cherryvale','leclere':'Coffeyville','crystal-garnett':'Garnett','garnett-north':'Garnett','stone-park':'Great Bend','vets-park':'Great Bend','trexler':'Hill City','bourbon-sfl':'Elsmore','brown-sfl':'Hiawatha','butler-sfl':'Latham','cowley-sfl':'Arkansas City','crawford-sfl':'Girard','geary-sfl':'Junction City','jewell-sfl':'Mankato','kingman-sfl':'Kingman','lyon-sfl':'Emporia','miami-sfl':'Osawatomie','montgomery-sfl':'Independence','neosho-sfl':'St. Paul','ottawa-sfl':'Bennington','rooks-sfl':'Stockton','shawnee-sfl':'Topeka','washington-sfl':'Washington','woodson-sfl':'Toronto','melvern-river-pond':'Melvern','milford-hatchery':'Milford'}
def wx(u):
    import subprocess,time
    for k in range(5):
        try:return json.loads(subprocess.run(['curl','-s','-m','30','-A','floresfishing-lakes/1.0',u],capture_output=True,text=True).stdout)['properties']
        except Exception:time.sleep(2+k)
    raise SystemExit('no answer '+u)
up=lambda v:int(v+.5)
def entries():
    """add or refresh the 41 in docs/app/lakes.js, after the ones already there, and redraw thumbs.png"""
    sys.path[:0]=[R+'data',R+'tools'];import state_limits as T,limits as LM;from concurrent.futures import ThreadPoolExecutor;from PIL import Image
    M=json.load(open(R+'data/state_lakes.json'));raw_=open(A+'lakes.js',encoding='utf8').read();i0=raw_.index('[');LK,end=json.JSONDecoder().raw_decode(raw_,i0);had={l['s']:l for l in LK};LK=[l for l in LK if l['s'] not in LAKES]
    def place(s):
        o=had.get(s)
        if o and o.get('g') and o.get('co'):return o['g'],o['co']
        g=wx('https://api.weather.gov/points/%.4f,%.4f'%tuple(M[s]['c']));return f"{g['gridId']}/{g['gridX']},{g['gridY']}",wx(g['county'])['name']+' County'
    with ThreadPoolExecutor(4) as ex:W=dict(zip(LAKES,ex.map(place,LAKES)))
    for s,(_,k) in LAKES.items():
        m=M[s];z=None if s in OLD else m.get('sheet');b,rows=LM.bass(s),LM.rows(s);code=(T.BOOK.get(s,'')+' '+T.TABLE[s][1]);f=[x for x in('lmb','smb','crp','blg','wal','wht','chn','blu','flt') if x in('lmb','crp','blg','chn') or re.search(rf"\b{ {'wht':'wip'}.get(x,x)}",code) or (x=='wal' and 'sge' in code)]
        l=dict(k=k,s=s,co=W[s][1],c=m['c'],f=f,d=[up(z['max']),up(z['mean']),up(z['acres']),int(z['when'][-4:]) if z['when'] else 0] if z else [m['max'],up(m['mean']),up(m['acres']),0],ax=m['ax'],src='state',st=2 if (z or m)['max']<=14 else 5,u=1,g=W[s][0],i=0,b=b,m=rows)
        if s in NEAR and NEAR[s].lower() not in k.lower():l['near']=NEAR[s]
        if z and z['when']:l['when']=z['when']
        if s in OLD:l['old']=OLD[s]
        if LM.notes(s):l['w']=LM.notes(s)
        LK.append(l)
    for i,l in enumerate(LK):l['i']=i
    open(A+'lakes.js','w',encoding='utf8').write(raw_[:i0]+json.dumps(LK,separators=(',',':'),ensure_ascii=False)+raw_[end:])
    W_=Image.new('RGBA',(8*128,math.ceil(len(LK)/8)*128),(0,0,0,0))
    for i,l in enumerate(LK):
        a=np.asarray(Image.open(A+f"t-{l['s']}.png"))[...,0].astype(float);k=a>0;d=np.clip((a-20)/2,0,None)/max(l['d'][0],1);im=np.zeros((*a.shape,4),np.uint8);t=np.clip(d,0,1)[...,None];im[...,:3]=(1-t)*np.array([126,205,214])+t*np.array([22,78,120]);im[...,3]=k*255
        ys,xs=np.where(k);im=Image.fromarray(im[ys.min():ys.max()+1,xs.min():xs.max()+1]);im.thumbnail((112,112),Image.LANCZOS);W_.paste(im,(i%8*128+(128-im.width)//2,i//8*128+(128-im.height)//2))
    W_.quantize(128,method=Image.FASTOCTREE).save(A+'thumbs.png');return LK
if __name__=='__main__':
    sys.path.insert(0,'/home/claude/geo');os.chdir('/home/claude/geo');what=sys.argv[1]
    if what=='bottoms':
        from concurrent.futures import ProcessPoolExecutor
        O={};was=json.load(open(R+'data/state_lakes.json')) if os.path.exists(R+'data/state_lakes.json') else {}
        with ProcessPoolExecutor(2) as ex:
            for s,m,w in ex.map(one,sys.argv[2:] or LAKES):print(s,w,m and {k:m[k] for k in('w','h','max','mean','acres','lines','hold','kb')},flush=True);O[s]={**m,**({'sheet':was[s]['sheet']} if 'sheet' in was.get(s,{}) else {})}
        json.dump({**was,**O},open(R+'data/state_lakes.json','w'),indent=0)
    if what=='entries':print(len(entries()),'lakes')
