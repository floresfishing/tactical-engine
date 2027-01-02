"""What the front page needs to answer "where can I fish near me": every public place to fish in Kansas, the walk from parking to the water, one good story per lake, and where the towns are.
Run after lock.py and state_lakes.py, before home_page.py.
   python3 tools/near.py
Everything here is free public data. Places: KDWP's 2026 Fishing Access map. Walks: measured on OpenStreetMap roads and parking and public land, by the same code the app uses (data/walks.json).
Towns: U.S. Census Bureau 2026 gazetteer. Counts: KDWP's 2026 forecast. Clear water: state samples, 2005 to 2020. Stories come off the lake pages, so there's one copy of each."""
import json,re,os,html,math,ramps
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=R+'/docs/';rd=lambda p:open(D+p,encoding='utf8').read()
lk=rd('app/lakes.js');dec=json.JSONDecoder();LAKES=dec.raw_decode(lk[lk.index('['):])[0];SAMPLE=dec.raw_decode(lk[lk.index('SAMPLE=')+7:])[0];w=rd('app/water.js');WATER=dec.raw_decode(w[w.index('WATER=')+6:])[0]
L={l['s']:l for l in LAKES};HALF=json.load(open(R+'/data/half_depths.json'));WALK=json.load(open(R+'/data/walks.json'))
NAMES=dict(lmb='largemouth',smb='smallmouth',crp='white crappie',blg='bluegill',wal='walleye',wht='white bass',chn='channel catfish',blu='blue catfish',flt='flathead')
nth=lambda n:{1:'first',2:'second',3:'third',4:'fourth',5:'fifth'}.get(n,f"{n}{'th' if 10<n%100<14 else {1:'st',2:'nd',3:'rd'}.get(n%10,'th')}")
# The county dropped its own fishing permit at its lakes on January 1, 2027, and boats still need theirs. Read off wycokck.org on December 30, 2026.
WY='No county fishing permit starting January 1, 2027. Your Kansas license covers it. A boat still needs the county\'s boat permit.'
def places():
    t=rd('app/places.js');m=re.search(r'PLACES=(\[\[.*?\]\]),OFFLIST',t,re.S);P=json.loads(m[1])
    for p in P:
        if p[7]=='wyandotte-county' or p[0] in('Pierson Lake','Pierson Park Lake','Big Eleven Lake','Wyandotte County Park Lake') and abs(p[4]-39.1)<.15:
            tail=re.search(r'Invasive species here\..*$',p[6]);p[6]=WY+(' '+tail[0] if tail else '')
    t=t[:m.start(1)]+json.dumps(P,ensure_ascii=False,separators=(',',':'))+t[m.end(1):];open(D+'app/places.js','w',encoding='utf8').write(t);return P
def story(s):
    """the lake page's own story if it has one. If not, the thing it's best at"""
    f=D+f'lakes/{s}.html'
    if os.path.exists(f):
        t=open(f,encoding='utf8').read();i=t.find('What can you keep at');j=t.find('What did the state count')
        if i>0 and j>i:
            m=re.search(r'<h2[^>]*>((?!What|How).*?)</h2>\s*(?:<div[^>]*>\s*)*<p[^>]*>(.*?)</p>',t[i:j],re.S)
            if m:
                c=lambda x:' '.join(html.unescape(re.sub(r'<[^>]+>','',x)).split());return[c(m[1]),c(m[2])]
    b=sorted((i+1,len(v),k) for k,v in SAMPLE.items() for i,r in enumerate(v) if r[5]==s)
    if b and b[0][0]<=5:
        i,n,k=b[0];r=[x for x in SAMPLE[k] if x[5]==s][0];return[f'{nth(i).capitalize()} of {n} lakes for {NAMES[k]}',f"That's from the state's 2026 count, on the lakes I could check. The heaviest one they handled weighed {r[4]:.1f} pounds."]
    if s in WATER and WATER[s][2]<=8:
        v=WATER[s];return['Clear water, for Kansas',f'On a usual summer visit you could see about {v[0]:.0f} feet down. That\'s {nth(v[2])} of {len(WATER)} lakes. Fish that can see you can also see your line, so stay back.']
    dr=sorted(LAKES,key=lambda l:-l['d'][0]);k=[l['s'] for l in dr].index(s)+1;l=L[s];h=round(HALF[s]['half']) if s in HALF else None
    if k<=12:return[f'{nth(k).capitalize()} deepest of {len(LAKES)} Kansas lakes',f"It's {l['d'][0]} feet at the deepest spot on the map, and {l['d'][1]} on average."]
    if s in WATER and WATER[s][0]<2:return['Muddy, and that\'s fine',f'You could see about {round(WATER[s][0]*12)} inches down on a usual summer visit. Fish in dirty water find food by feel, sound and smell.']
    if h:return[f'Half of it is {h} feet deep or less',f'So when the level drops a few feet, a lot of this lake changes. The deepest spot on the map is {l["d"][0]} feet.']
    return None
def spots(a):
    """the map draws every lane of a ramp, so lanes within 800 feet of each other are one ramp"""
    g=[]
    for x in a:
        if not any(math.hypot((x[0]-y[0])*364000,(x[1]-y[1])*364000*math.cos(math.radians(x[0])))<800 for y in g):g.append(x)
    return len(g)
def walks():
    o={}
    for s,v in WALK.items():
        if s not in L or 'err' in v:continue
        best=min([x for x in v['out'] if not x[4]] or v['out'],default=None);e=round(v['easy']/5280,1);r=spots(v['ramps'])
        # [feet from the closest lot, where that lot is, its name, miles of bank within about a 3 minute walk, ramps mapped]
        if best or r:o[s]=[best[0],best[1],best[2],best[3],e,r] if best else [None,0,0,'',0,r]
    return o
RIV={'Arkansas':'Arkansas River','Big Creek':'Big Creek','Cottonwood':'Cottonwood River','Delaware':'Delaware River','Fall':'Fall River','Kansas':'Kansas River','Marais Des Cygnes':'Marais des Cygnes River','Marmaton':'Marmaton River','Missouri':'Missouri River','Neosho':'Neosho River','Republican':'Republican River','Rocky Ford':'Big Blue River','Saline':'Saline River','Shoal Creek':'Shoal Creek','Smoky Hill':'Smoky Hill River','Solomon':'Solomon River','South Fork Ninnescah':'South Fork Ninnescah','Spring':'Spring River','Verdigris':'Verdigris River','Walnut':'Walnut River','Cedar Creek':'Cedar Creek near De Soto'}
def rivers(rows):
    """a river access and the closest gauge on that same river, 10 miles at the most. The creek above Pomona Lake isn't here because its gauge is below the dam"""
    G=json.load(open(R+'/data/river_gauges.json'))['g'];o={}
    for r in rows:
        k=next((v for a,v in RIV.items() if r[2]==4 and r[0].startswith(a)),0)
        c=[(69*math.hypot(r[4]-g[1],(r[5]-g[2])*math.cos(math.radians(r[4]))),i,g[0]) for i,g in G.items() if k and g[0].startswith(k)]
        if c and min(c)[0]<=10:d,i,n=min(c);o[f'{r[4]},{r[5]}']=[i,n,round(d,1)]
    return o
def towns():
    o=[]
    for x in open(R+'/data/ks_towns.txt',encoding='utf8').read().splitlines()[1:]:
        c=x.split('|');n=re.sub(r' (city|CDP|unified government.*|\(balance\))$','',c[4]).replace(' unified government (balance)','');n=re.sub(r' (city|CDP)$','',n);o.append([n,round(float(c[-2]),3),round(float(c[-1]),3)])
    return sorted(o)
def main():
    P=places();A=json.loads(re.search(r'window\.ALL=(\[.*?\]);\n',rd('all.js'),re.S)[1]);PT=json.loads(re.search(r'window\.PTS=(\{.*\});',rd('ask/pts.js'))[1])
    mi=lambda a,b:69*math.hypot(a[0]-b[0],(a[1]-b[1])*math.cos(math.radians(a[0])));T=[(x[0],x[2]) for x in A if x[1]=='Kansas' and x[2].startswith('temp/')];rows=[];seen=set()
    word=lambda s:{y for y in re.sub(r'[^a-z ]','',s.lower()).split() if len(y)>3 and y not in('lake','reservoir','city','state','fishing','county','park')}
    for n,town,k,ac,la,lo,note,s in P:
        if note=='Temporarily Closed.':continue
        u=0
        if not s:
            c=[(mi((la,lo),PT[v]),v) for m,v in T if v in PT and (word(m)&word(n) or 'sebelius' in v and 'Norton' in n)];c=[x for x in c if x[0]<7]
            if c and (ac>300 or min(c)[0]<1.5):u=min(c)[1]
        if s:seen.add(s)
        rows.append([n,town,k,ac,la,lo,note,s,u])
        c={'Cedar Bluff Reservoir':'cedar-bluff','Kanopolis Reservoir':'kanopolis','Keith Sebelius (Norton) Reservoir':'sebelius','La Cygne Reservoir':'lacygne','Webster Reservoir':'webster'}.get(n,'glen-elder' if 'Glen Elder' in n and k==0 else 0);assert not c or any(r[5]==c for v in SAMPLE.values() for r in v),(n,c)
        if c:rows[-1].append(c)
        if c=='glen-elder':rows[-1][8]='temp/waconda-lake.html'
    # a lake we drew that isn't on the state's public list can be looked up by name, but it's never offered as a place to go
    off=[s for s in L if s not in seen];facts={s:story(s) for s in L};facts={s:v for s,v in facts.items() if v}
    o=dict(places=rows,off=off,walk=walks(),story=facts,half={s:round(HALF[s]['half']) for s in L if s in HALF},under={s:f'under/{s}-lake.html' for s in L if os.path.exists(D+f'under/{s}-lake.html')},towns=towns(),riv=rivers(rows),ramp=ramps.ramps(),bank={k:v['bank'] for k,v in json.load(open(R+'/data/atlas96.json')).items() if v['bank'] is not None})
    for k in('bone-creek','lake-fort-scott'):assert k not in json.dumps(o)
    open(D+'near.js','w',encoding='utf8').write('/* Built by tools/near.py. Public places to fish in Kansas from KDWP\'s 2026 Fishing Access map, the walk from parking to the water, and Kansas towns from the Census Bureau. Roads and parking: OpenStreetMap contributors. */\nwindow.NEAR='+json.dumps(o,ensure_ascii=False,separators=(',',':'))+';\n')
    print('near',len(rows),'places',len(o['walk']),'walks',len(facts),'stories',len(o['towns']),'towns, off list',off,os.path.getsize(D+'near.js')//1024,'KB');return o
if __name__=='__main__':main()
