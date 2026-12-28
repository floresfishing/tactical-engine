"""The state's own list of public places to fish, and the state's own public land lines, from the map behind the Kansas Fishing Atlas (Kansas Department of Wildlife and Parks).
Writes data/atlas.json (the list), data/state_land.json (public ground around our lakes, used by ways.py) and docs/app/places.js (what the app shows).
Leased walk-in ponds stay out on purpose. They're private ground, the leases come and go, and most close November through February. The app links to the state's map for those.
   python3 tools/atlas.py      then ways.py, so the walks use the new lines"""
import json,re,os,math,datetime,urllib.request,urllib.parse
from shapely.geometry import Polygon,box
from shapely.ops import unary_union
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'
MAP='5e206e1a08ed4446af19d6a6df9dd664';B='https://services1.arcgis.com/q2CglofYX6ACNEeu/arcgis/rest/services/'
LAY=[('Res_SFL_CFAP_NoFee_Current2022',0),('CFAP_Fee_STWD_2022',1),('River_Access_STWD_2022',2)]
get=lambda u:json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'FloresFishing lake maps, floresfishing.github.io/tactical-engine'}),timeout=90))
def tidy(n):
    n=re.sub(r'\s+',' ',n or '').strip()
    for a,b in((r'\bRes\.?(?=\s|$)','Reservoir'),(r'\bSFL\b','State Fishing Lake'),(r'\bCo\.(?=\s)','County'),(r'Wabunsee','Wabaunsee'),(r'\bFt\.','Fort'),(r'^WY County','Wyandotte County'),(r'\bCFAP\b','Lake'),(r'\bJO County','Johnson County'),(r'\bSedg\.','Sedgwick'),(r'\bComm Park','Community Park')):n=re.sub(a,b,n)
    return re.sub(r'[<>"]','',n.replace(' & ',' and ').replace('&','and'))
def main():
    raw=open(R+'docs/app/lakes.js').read();LK=json.JSONDecoder().raw_decode(raw,raw.index('['))[0];GEO=json.loads(re.search(r'const GEO=(\{.*\});',open(R+'docs/app/geo.js').read())[1])
    P=[];edit=0
    for name,k in LAY:
        u=B+name+'/FeatureServer/0';edit=max(edit,get(u+'?f=json')['editingInfo']['dataLastEditDate']);j=get(u+'/query?where=1%3D1&outFields=*&outSR=4326&f=json');assert not j.get('exceededTransferLimit')
        for f in j['features']:
            a={x:(v.strip() if isinstance(v,str) else v) for x,v in f['attributes'].items()};g=f.get('geometry')
            if not g:continue
            if k==2:
                if a['STATUS']!='Active':continue
                n,town,kind,ac,note=tidy(a['RiverName'])+' access','','river',0,tidy(a['Notes'])
                if note=='River Access':note=''
                if 2<len(note)<40:town,note=note,''
            else:
                n=tidy(a['ImpndmtNam']);town='';m=re.match(r'(.+?) - (.+)$',n)
                if m:town,n=m[1],m[2]
                if re.search(r'Pond$|Access$',town):town,n=n,town           # listed as 'Perry Wildlife Area Pond - 134th St': the pond is the place
                if n.lower() in('old','new','east','west','north','south') or n=='South (Owl)':n,town=(town if 'Lake' in town else town+' Lake')+', '+n,''
                c=a['CLASS'];kind={'Res':'reservoir','SFL':'state','CFAP':'town','Fee':'fee','Other':'pond','Pond':'pond'}[c];ac=float((re.findall(r'[0-9.]+',str(a['ACRES'] or '').replace(',','')) or [0])[-1]);note=tidy(a.get('NOTES') or a.get('Notes_ATLA'))
                note=('The town or county charges to fish here. ' if k==1 and 'fee' not in note.lower() else '')+(note.rstrip('.')+'.' if note else '')
                if a.get('ANS') or a.get('ANS_ALERT'):note=note+' Invasive species here. Clean, drain and dry.'
            P.append(dict(n=n,town=town,kind=kind,ac=round(ac) if ac>=1 else 0,note=re.sub(r'\s+',' ',note).strip(),la=round(g['y'],5),lo=round(g['x'],5)))
    # which ones are ours already? same name, or close enough to be the same water and about the same size
    mi=lambda l,p:math.hypot((l['c'][0]-p['la'])*69,(l['c'][1]-p['lo'])*69*math.cos(math.radians(p['la'])));core=lambda n:set(re.sub(r'\b(lake|reservoir|city|county|co|state|fishing|new|old|the|sfl)\b',' ',re.sub(r'[^a-z ]',' ',n.lower())).split())
    Q=sorted((not(core(l['k'])&core(p['n']+' '+p['town'])),mi(l,p),i,l['s']) for l in LK for i,p in enumerate(P) if p['kind']!='river' and mi(l,p)<(4.5 if l['d'][2]>1500 else 1.5) and (.4<max(1,p['ac'])/l['d'][2]<2.5 or mi(l,p)<.5 and core(l['k'])&core(p['n']) and (p['ac']<1 or p['ac']>l['d'][2])));done=set()
    for _,_,i,s in Q:
        if s not in done and 's' not in P[i]:P[i]['s']=s;done.add(s)
    off=[l['s'] for l in LK if l['s'] not in done and l['s']!='idle-hour-west']      # the state lists Idle Hour East and West as one place
    day=datetime.datetime.fromtimestamp(edit/1000,datetime.UTC).strftime('%B %-d, %Y');P.sort(key=lambda p:(p['n'],p['town']))
    json.dump(dict(source='Kansas Department of Wildlife and Parks, 2026 Fishing Access map',map='https://www.arcgis.com/home/item.html?id='+MAP,updated=day,not_listed=off,places=P),open(R+'data/atlas.json','w'),indent=0,ensure_ascii=False)
    K=['reservoir','state','town','fee','river','pond'];rows=[[p['n'],p['town'],K.index(p['kind']),p['ac'],p['la'],p['lo'],p['note'],p.get('s',0)] for p in P]
    open(R+'docs/app/places.js','w').write(f'/* Built by tools/atlas.py. Public places to fish, from the Kansas Department of Wildlife and Parks 2026 Fishing Access map, updated {day}. */\nconst PLACES='+json.dumps(rows,separators=(',',':'),ensure_ascii=False)+f',OFFLIST={json.dumps(off)};\n')
    # the state's public land lines, cut to our maps. Fort Riley and the closed refuge stay out
    inv=lambda x,y:(x/6378137*180/math.pi,(2*math.atan(math.exp(y/6378137))-math.pi/2)*180/math.pi);S=[]
    for f in get(f'https://www.arcgis.com/sharing/rest/content/items/{MAP}/data?f=json')['operationalLayers'][0]['featureCollection']['layers'][0]['featureSet']['features']:
        a=f['attributes']
        if a['MGT_UNIT'] in('Military Reservation','State Wildlife Refuge') or 'Riley' in a['NAME']:continue
        z=None
        for r in f['geometry']['rings']:
            if len(r)>3:p=Polygon([inv(*q[:2]) for q in r]).buffer(0);z=p if z is None else z.symmetric_difference(p)
        if z is not None:S.append((z,a['NAME'].strip()))
    L={}
    for s,(w,so,e,n) in GEO.items():
        b=box(w,so,e,n);h=[(z.intersection(b),nm) for z,nm in S if z.intersects(b)]
        if h:L[s]=dict(names=sorted({nm for z,nm in h if z.area}),rings=[[[round(x,6),round(y,6)] for x,y in r.coords] for g in [unary_union([z for z,_ in h]).simplify(.00003)] for p in (g.geoms if hasattr(g,'geoms') else [g]) if p.geom_type=='Polygon' for r in [p.exterior,*p.interiors]])
    json.dump(L,open(R+'data/state_land.json','w'),separators=(',',':'))
    print(len(P),'places, updated',day);print('ours:',sum('s' in p for p in P),'not on the list:',off);print('public land lines for',len(L),'lakes,',os.path.getsize(R+'data/state_land.json')//1024,'KB; places.js',os.path.getsize(R+'docs/app/places.js')//1024,'KB')
    for p in P:
        if 's' in p:print('  ',p['s'],'<-',p['n'],'/',p['town'],p['ac'])
if __name__=='__main__':main()
