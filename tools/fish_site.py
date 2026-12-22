"""The fish of Kansas: one index, one page per fish, the basin map sprite and the offline helper. Called by build_site.py."""
import json,os,re,sys
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/data");import catch_key as CK
FAM=[('catfish','Catfish and madtoms'),('sunfish','Bass, crappie and sunfish'),('perch','Walleye, sauger and perch'),('bass','White bass and its cousins'),('sucker','Suckers, buffalo and redhorse'),('gar','Gars'),('sturgeon','Sturgeons'),('paddlefish','Paddlefish'),('shad','Shad and herring'),('goldeye','Goldeye'),('drum','Drum'),('minnow','Minnows, shiners and chubs'),('darter','Darters'),('topminnow','Topminnows and killifish'),('silverside','Silversides'),('sculpin','Sculpins'),('eel','Eels'),('lamprey','Lampreys'),('burbot','Cod'),('pike','Pike'),('trout','Trout'),('carp','Carp and goldfish')]
CATCH='channel-catfish blue-catfish flathead-catfish black-bullhead yellow-bullhead largemouth-bass smallmouth-bass spotted-bass white-crappie black-crappie bluegill green-sunfish redear-sunfish warmouth longear-sunfish walleye sauger saugeye white-bass wiper striped-bass freshwater-drum common-carp grass-carp smallmouth-buffalo bigmouth-buffalo black-buffalo river-carpsucker longnose-gar shortnose-gar paddlefish northern-pike rainbow-trout yellow-perch white-perch gizzard-shad goldeye'.split()
FED={'pallid-sturgeon':'endangered','peppered-chub':'endangered','topeka-shiner':'endangered','arkansas-river-shiner':'threatened','neosho-madtom':'threatened'}
BL='5 a day in all, 15 inches or longer. Largemouth, smallmouth and spotted bass count together.';WL='5 a day in all, 15 inches or longer. Walleye, sauger and saugeye count together. The length rule doesn\'t apply in rivers, streams or below dams.'
KEEP={'largemouth-bass':BL,'smallmouth-bass':BL,'spotted-bass':BL,'channel-catfish':'10 a day, any length.','blue-catfish':'10 a day, and only 1 of them 30 inches or longer.','flathead-catfish':'5 a day, any length.','walleye':WL,'sauger':WL,'saugeye':WL,'northern-pike':'2 a day, 30 inches or longer.','striped-bass':'5 a day, any length.','wiper':'5 a day, any length.','paddlefish':'2 a day, and no more than 6 a year by snagging. You need a paddlefish permit to snag them, and only in the open season on the open waters.','white-crappie':'50 a day, black and white together.','black-crappie':'50 a day, black and white together.','rainbow-trout':'5 a day. You need a trout permit on the stocked waters from December 1 through March 31.'}
BEST={'largemouth-bass':'largemouth-bass','white-crappie':'crappie','walleye':'walleye','blue-catfish':'blue-catfish','channel-catfish':'channel-catfish','white-bass':'white-bass'}
LAW={'silver-carp','bighead-carp','white-perch'}
KU='https://doi.org/10.15468/mgjasg';FT='https://doi.org/10.5066/F7WD3ZH8';RNG='https://doi.org/10.5066/P9V390V2'
K='https://rules.ks.gov/browse/collections/0ae1e448-f5a1-4e09-9d6d-a488ac7c284a/policies/'
R1,R2,R14,R18=K+'5219fb47-e5ce-4e9c-aa79-02e6b8599a8c',K+'187bb2dd-4c63-49a3-bfbe-4f8af14e5bd9',K+'10b6718f-cc53-48f8-8f53-363e6fb1dec1',K+'bf6ad2f0-408c-4397-b1f1-4d5217e4476e'
FWS='https://www.fws.gov/office/kansas-ecological-services/species'
LINK={'mud':('../water/mud.html','Mud, and what it does to fish',"Every lake here is filling in. It changes who gets to live in it."),'dams':('../water/dams-and-dry-rivers.html','Dams, dry rivers and fish that need room',"Why so many of our river fish are in trouble, and what's bringing some back."),'carp':('../water/invasive-carp.html','Carp that weren\'t here before','What they eat, who they crowd, and the new rule on the Kansas River.'),'rule':('../water/how-a-fishing-rule-gets-made.html','How a fishing rule gets made','Who decides, when, and where you come in.'),'paper':('../science/blue-cats-and-channel-cats.html','What 639 catfish stomachs said','Milford and Tuttle Creek, 2023 and 2024.'),'shad':('../science/shad-removal-kansas.html','They took out the shad','99.8 percent gone. The bass barely noticed.')}
MON=['JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC'];MN='January February March April May June July August September October November December'.split()
yes=lambda t,k:bool(t) and t.get(k) not in(None,'',0,0.0,-555.0,-999.0)
def andl(x):return x[0] if len(x)==1 else x[0]+' and '+x[1] if len(x)==2 else ', '.join(x[:-1])+' and '+x[-1]
def length(cm):
    i=cm/2.54
    if i>=48:
        f=i/12;w=int(f);return f'{w} feet' if f-w<.15 else f'About {w} and a half feet' if .3<f-w<.7 else f'About {round(f)} feet'
    return f'{i:.0f} inches' if i>=6 else f'{i:.1f} inches'
def eats(t):
    p=[w for k,w in(('BLOOD',"the blood of bigger fish"),('INVLVFSH','bugs, worms, snails and tiny animals'),('FSHCRCRB','fish, crayfish and frogs'),('EGGS','fish eggs'),('ALGPHYTO','algae'),('MACVASCU','water plants'),('DETRITUS','muck and dead plant bits')) if yes(t,k)]
    return None if not p or p==['fish, crayfish and frogs'] and t.get('MAXTL',0)<20 else ' '.join(w[0].upper()+w[1:]+'.' for w in p)
def spawns(t):
    m=[yes(t,k) for k in MON]
    if not any(m):return None
    i=[j for j,x in enumerate(m) if x]
    if m[0] and m[11]:
        a=11
        while m[(a-1)%12]:a-=1
        b=0
        while m[b+1]:b+=1
    else:a,b=i[0],i[-1]
    return MN[a%12]+('' if a==b else ' to '+MN[b])+', depending on where it lives.'
def home(t):
    p=[w for k,w in(('LARGERIV','big rivers'),('SMALLRIV','small rivers'),('CREEK','creeks'),('SPRGSUBT','springs'),('LACUSTRINE','lakes and ponds')) if yes(t,k)];return andl(p)[0].upper()+andl(p)[1:]+'.' if p else None
def floor(t):
    p=[w for k,w in(('MUCK','muck'),('CLAYSILT','silt'),('SAND','sand'),('GRAVEL','gravel'),('COBBLE','cobble'),('BOULDER','boulders'),('BEDROCK','flat rock'),('VEGETAT','weeds'),('LWD','downed wood')) if yes(t,k)]
    return None if not p or len(p)>5 else andl(p)[0].upper()+andl(p)[1:]+'.'
def credit(p,e):
    b0=' '.join(p['by'].split());up=re.search(r'uploaded by (.+)$',b0);by=re.sub(r'^\(c\)\s*|,? ?(some|all|no) rights reserved.*$|, no known copyright.*$|, uploaded by.*$|, osa oikeuksista.*$|, ei tunnettuja.*$','',b0).strip(' ,') or (up.group(1).strip() if up else 'shared on iNaturalist');by=re.sub(r'\s*\(public domain\)$','',by)
    lic={'cc-by':('CC BY 4.0','https://creativecommons.org/licenses/by/4.0/'),'cc-by-sa':('CC BY-SA 4.0','https://creativecommons.org/licenses/by-sa/4.0/'),'cc0':('CC0','https://creativecommons.org/publicdomain/zero/1.0/'),'pd':('public domain',None)}[p['lic']]
    return f'<a href="{e(p["page"])}">Photo: {e(by)}</a>, '+(f'<a href="{lic[1]}">{lic[0]}</a>' if lic[1] else lic[0])+'. Sized to fit.'
PAIR=dict(tail='Which catfish is it?',rays='Blue catfish or channel catfish?',lip='Flathead or bullhead?',jaw='Largemouth or smallmouth?',side='Smallmouth or spotted bass?',flat='Crappie or sunfish?',spines='White crappie or black crappie?',mouth='Bluegill or green sunfish?',flap='Bluegill, redear or longear?',fins='White bass or white perch?',stripes='White bass or wiper?',build='Wiper or striped bass?',blotch='Walleye, sauger or saugeye?')
NOTE2=dict(side=('smallmouth-bass','spotted-bass'),mouth=('green-sunfish',),fins=('white-perch',))
def idpage(page,A,e):
    """The whole key on one page, for people who search "what fish did I catch" and for anybody with no signal."""
    def card(a):
        to=a[4];fish=to[0]=='=';n=CK.FISH[to[1:]]['n'].lower() if fish else '';an='an ' if n[:1] in 'aeiou' and n else 'a '
        say=f"That's {an}<u>{n}</u>." if fish else f'Go to <u>{PAIR[to][0].lower()+PAIR[to][1:] if to!="tail" else PAIR[to]}</u>'
        return f'<a href="{to[1:]+".html" if fish else "#"+to}"><img src="../{a[2]}" alt="{e(a[3])}" loading="lazy" width="760" height="380"><b>{e(a[0])}</b><span>{e(a[1])+". " if a[1] else ""}{say}</span></a>'
    fam=''.join(f'<a href="{"#"+a[4] if a[4]!="else" else "./"}"><img src="../{a[2]}" alt="" width="480" height="240"><b>{e(a[0])}</b><span>{e(a[1])}</span></a>' for a in CK.STEPS['start']['a'])
    body=''
    for k,name in PAIR.items():
        s=CK.STEPS[k];nt=''.join(f'<p>{CK.FISH[x]["x"]}</p>' for x in NOTE2.get(k,()))
        if k=='fins':nt+="<p>It's against the law to have a live white perch in Kansas or turn one loose. Kill it, then eat it or throw it in the trash.</p>"
        body+=f'<h2 id="{k}">{name}</h2><p>{e(s["q"]+("." if s["q"][-1] not in "?." else ""))}{" "+e(s["s"]) if s["s"] else ""}</p><div class="g {"three" if len(s["a"])>2 else "two"} ky">{"".join(card(a) for a in s["a"])}</div>{nt}'
    seen={};lic={'cc-by':'CC BY 4.0','cc-by-sa':'CC BY-SA 4.0','cc0':'CC0'}
    for a,l,i in CK.CRED.values():seen.setdefault((a,l),{})[i]=1
    cr='. '.join(' and '.join(A(CK.I+str(i),e(a) if j==0 else str(j+1)) for j,i in enumerate(ids))+', '+lic[l] for (a,l),ids in seen.items())
    page('fish/what-did-i-catch.html','What Fish Did I Catch? Kansas Fish Identification','Kansas fish identification with pictures. Blue or channel cat, white or black crappie, walleye, sauger or saugeye. One thing to look at for each one.',f'''<h1 class="t">What fish did I catch?</h1><p class="lead">Start with the closest one. From there it comes down to one thing you can see, count or feel.</p><p><a class="btn" href="../app/?catch">Do it one tap at a time</a></p><p class="s">That one also tells you if you can keep it at your lake.</p>
<div class="g sm lf">{fam}</div>{body}
<h2>Still stumped?</h2><p>Take a picture of its whole side and one of the fin under the tail before you let it go. Then look through {A("./","all 138 Kansas fish")}.</p>
<p class="s src">Sources: {", ".join(A(u,e(t)) for t,u in CK.SRC)}, West Virginia and Minnesota's field guides. Checked December 22, 2026. Drawings made with AI, then corrected against field guides. Photos, cropped: {cr}.</p>''','fish/what-did-i-catch.jpg',None,[('Fish of Kansas','fish/'),('What fish did I catch?','fish/what-did-i-catch.html')])
def build(G):
    MR={x['s']:x['my_read'] for x in json.load(open(G['R']+'/data/my_reads.json'))} if os.path.exists(G['R']+'/data/my_reads.json') else {}   # Ernesto's own words only. Empty until he writes them.
    page,e,A,D,R,U,DAY,NEWS=(G[k] for k in('page','e','A','D','R','U','DAY','NEWS'))
    import fish_notes as N
    PL={x['s']:x for x in json.load(open(G['R']+'/data/plates.json'))}   # only the drawings Ernesto has signed off on
    def plate(f):
        x=PL.get(f['s'])
        if not x:return ''
        pins=''.join(f'<button class="pn" data-n="{i+1}" style="left:{a}%;top:{b}%" aria-label="{i+1}. {e(t)}"><i>{i+1}</i></button>' for i,(a,b,t) in enumerate(x['p']));li=''.join(f'<li data-n="{i+1}"><i>{i+1}</i><span>{e(t)}</span></li>' for i,(a,b,t) in enumerate(x['p']))
        return f'''<h2 id="know">How do you know it's a {e(f["c"][0].lower()+f["c"][1:])}?</h2><div class="kn"><div class="pl"><img src="plates/{f["s"]}.webp" alt="Drawing of a {e(f["c"].lower())} from the side" width="1600" height="800" loading="lazy">{pins}</div><ol class="mk">{li}</ol></div><p class="s">Tap a number. This one's a drawing, made with AI and then corrected against field guides. The photo up top is a real fish.</p>'''
    TAP='''<script>document.querySelectorAll(".kn").forEach(k=>{const a=k.querySelectorAll("[data-n]");a.forEach(b=>b.onclick=()=>{const w=b.classList.contains("on");a.forEach(x=>x.classList.toggle("on",!w&&x.dataset.n===b.dataset.n))})})</script>'''
    COUNT='''<h2>Blue or channel? Count the fin.</h2><div class="g two"><figure class="ph"><a href="plates/count-blue.webp"><img src="plates/count-blue.webp" alt="Bottom fin of a blue catfish with a dot on each of its 32 rays" width="1200" height="595" loading="lazy"></a><figcaption>Blue catfish. 32 rays, and a straight edge.</figcaption></figure><figure class="ph"><a href="plates/count-channel.webp"><img src="plates/count-channel.webp" alt="Bottom fin of a channel catfish with a dot on each of its 27 rays" width="1200" height="595" loading="lazy"></a><figcaption>Channel catfish. 27 rays, and a round edge.</figcaption></figure></div><p>State law draws the line at 30. The field guides give a blue 30 to 35 rays and a channel 24 to 29. Color won't tell you. The fin will.</p>'''
    lk=G['link']
    def trio():
        c=[('walleye','Walleye','No rows of spots. One dark blotch at the back.'),('sauger','Sauger','Rows of round spots. No blotch at the back.'),('saugeye','Saugeye','Dark bars, often with a row or two of spots at the bottom.')]
        cr=' '.join(credit(by[k]['ph'],e).replace('Photo: ',n+' photo: ',1).replace('Sized to fit','Cropped') for k,n,_ in c)
        return f'''<h2 id="which">Walleye, sauger or saugeye?</h2><p>Kansas has all three. A saugeye is a cross between the other two. Stand up the front fin on its back and look.</p><div class="g three">{''.join(f'<a href="{k}.html"><img src="img/{k}-fin.webp" alt="Front back fin of a {k}" width="560" height="373" loading="lazy"><b>{n}</b><span>{t}</span></a>' for k,n,t in c)}</div>
<div class="wrap"><table class="c4"><tr><th></th><th>Walleye</th><th>Sauger</th><th>Saugeye</th></tr><tr><td>Cheek</td><td>Smooth</td><td>Rough</td><td>Rough</td></tr><tr><td>Side</td><td>Faint marks that stay up near the middle line</td><td>Dark blotches that run below it</td><td>Dark blotches that run below it</td></tr><tr><td>Tail</td><td>White tip on the bottom</td><td>No white tip</td><td>Often a white edge</td></tr></table></div>
<p class="s">These are real fish. {cr}</p>
<h3>Where they are</h3><p>Sauger belong to the big rivers, the Kansas and the Missouri. Walleye are in a lot of the big lakes, and {A("../best/walleye-lakes-in-kansas.html","these have the most")}. Saugeye go into lakes where walleye have a hard time. In the state's latest counts, these lakes had the most saugeye over 14 inches: {andl([lk('norton','Sebelius'),lk('council-grove','Council Grove'),lk('pomona','Pomona'),lk('melvern','Melvern'),lk('clinton','Clinton'),lk('kanopolis','Kanopolis')]).replace('"lakes/','"../lakes/').replace('"app/','"../app/')}.</p>
<p>Is the cross worth it? In 2021 the state started stocking Clinton with the same number of each to find out. Saugeye did better, nearly 10 to 1.</p>'''
    TRS=[('KDWP\'s walleye, sauger and saugeye poster','https://kgi.contentdm.oclc.org/digital/api/collection/p16884coll14/id/646/download'),('Minnesota DNR on the tail','https://dnr.state.mn.us/fish/walleye'),('West Virginia DNR on saugeye tails','https://wvdnr.gov/plants-animals/sportfish/sauger'),('KDWP\'s saugeye counts','https://kdwpt.ks.gov/Fishing/Where-to-Fish-in-Kansas/Fishing-Locations-Public-Waters/Fishing-in-Northwest-Kansas/Kanopolis-Reservoir'),('KDWP on Clinton','https://ksoutdoors.gov/Fishing/Where-to-Fish-in-Kansas/Fishing-Locations-Public-Waters/Region-2/Clinton-Reservoir')]
    X=json.load(open(R+'/data/fish_atlas.json'));SH=json.load(open(R+'/data/basin_shapes.json'));F=X['fish'];B=X['basins'];by={f['s']:f for f in F};O=D+'fish/';os.makedirs(O,exist_ok=True)
    # the map, once
    open(O+'basins.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SH["w"]} {SH["h"]}"><defs>'+''.join(f'<path id="b{i}" d="{SH["p"][b[0]]}"/>' for i,b in enumerate(B))+f'<path id="ks" d="{SH["ks"]}"/></defs></svg>')
    def cls(f,i):
        if i in f['nas']:return 'p'
        z=f['b'].get(str(i))
        if z:return 'a' if z[2]>=1990 else 'o'
        return 'f' if i in f['fed'] else ''
    def allb(f):return sorted(set(map(int,f['b']))|set(f['fed'])|set(f['nas']))
    tagt={'N':('n','Native'),'P':('n','Native in part, stocked in the rest'),'B':('p','People put it here'),'I':('x','Invasive')};stt={'E':'Endangered in Kansas','T':'Threatened in Kansas','S':'In need of conservation'}
    def tags(f):return f'<span class="tag {tagt[f["tag"]][0]}">{tagt[f["tag"]][1]}</span>'+(f'<span class="tag w">{stt[f["st"]]}</span>' if f['st'] else '')+(f'<span class="tag w">Federally {FED[f["s"]]}</span>' if f['s'] in FED else '')
    pic=lambda f,r='':f'<img src="{r}img/{f["s"]}-s.webp" alt="" loading="lazy" width="240" height="160">' if f['ph'] else '<i class="np">No free photo yet</i>'
    card=lambda f:f'<a href="{f["s"]}.html">{pic(f)}<b>{e(f["c"])}</b><span>{stt[f["st"]] if f["st"] else tagt[f["tag"]][1]}</span></a>'
    def note(f):
        n=N.NOTE[f['s']];return n['h'].format(n=f['n'],b=f['nb'],y0=f['y0'],y1=f['y1'],p=len(f['nas'])),n['q']
    qs=[]
    for f in F:
        s,t=f['s'],f['t'];h,q=note(f);n=N.NOTE[s];ab=allb(f);qs.append((f['c'],q))
        uses=''.join(f'<use href="basins.svg#b{i}" class="{c}"/>' for i in range(len(B)) for c in [cls(f,i)] if c)
        rec=sum(1 for i in ab if cls(f,i)=='a');old=sum(1 for i in ab if cls(f,i)=='o');put=len(f['nas']);fed=sum(1 for i in ab if cls(f,i)=='f')
        leg=[f'<span><i class="a"></i>In KU\'s jars since 1990 ({rec})</span>' if rec else '',f'<span><i class="o"></i>Only in jars from before 1990 ({old})</span>' if old else '',f'<span><i class="f"></i>In federal records, not in KU\'s jars ({fed})</span>' if fed else '',f'<span><i class="p"></i>On the federal list of places people put it ({put})</span>' if put else '']
        mp=f'<svg class="ks" viewBox="0 0 {SH["w"]} {SH["h"]}" role="img" aria-label="Map of Kansas river basins where {e(f["c"].lower())} has been recorded"><use href="basins.svg#ks" class="s"/>{uses}<use href="basins.svg#ks" class="l"/></svg><p class="leg">{"".join(leg)}</p>'
        d=f['dec'];top=max(d.values()) if d else 1;bars=''.join(f'<div><b>{d.get(str(y),0) or ""}</b><i style="height:{max(3,round(74*d.get(str(y),0)/top)) if d.get(str(y)) else 1}px"></i><u>{y if y//10%2==0 else ""}</u></div>' for y in range(1880,2030,10)) if f['n']>=8 else ''
        rows=[('Longest on record',length(t['MAXTL'])+'.' if t and yes(t,'MAXTL') else None),('Eats',eats(t) if t else None),('Spawns',spawns(t) if t else None),('Lives in',home(t) if t else None),('Bottom it uses',floor(t) if t else None),('You can keep',KEEP.get(s) and KEEP[s]+' That\'s the statewide rule, and lots of lakes are different. '+(f'<a href="../app/?fish={s}">Check it at your lake</a>.' if s in CK.FISH else '<a href="../lakes/">Look up your lake</a>.') or s in CK.FISH and CK.FISH[s]['r']=='no' and f'The state has no limit on them. A few lakes do. <a href="../app/?fish={s}">Check it at your lake</a>.')]
        if s in('blue-catfish','channel-catfish'):rows.append(('Blue or channel?','Count the rays in the fin under the tail. State law says 30 or more is a blue. Fewer than 30 is a channel.'))
        if f['st']:rows.append(('If you catch one','Let it go right away. Do that and you\'re legal.'))
        if s in LAW:rows.append(('The law','You can\'t bring one in, keep one alive or let one loose in Kansas. If you\'re not sure what\'s in your bucket, don\'t move it.'))
        facts='<table class="ft">'+''.join(f'<tr><td>{a}</td><td>{b}</td></tr>' for a,b in rows if b)+'</table>' if any(b for a,b in rows) else ''
        up=LINK.get(n['k']);upb=f'<a class="next" href="{up[0]}"><b>{up[1]}</b><span>{up[2]}</span></a>' if up else ''
        if s in('blue-catfish',):upb+='<a class="next" href="../science/milford-blue-catfish.html"><b>Where 31 tagged blue cats went</b><span>Milford Lake, July to November.</span></a>'
        if s in BEST:upb+=f'<a class="next" href="../best/{BEST[s]}-lakes-in-kansas.html"><b>Which lakes have the most?</b><span>From the state\'s own counts.</span></a>'
        src=[A(KU,'University of Kansas fish collection'),A(FT,'FishTraits, U.S. Geological Survey') if t else None,A(RNG,'USGS fish ranges') if f['fed'] else None,A(f'https://nas.er.usgs.gov/queries/FactSheet.aspx?SpeciesID={f["nasid"]}','USGS list of fish people moved') if f['nasid'] and f['nas'] else None,A(R2 if f['st']=='S' else R1,'K.A.R. 115-15-'+('2' if f['st']=='S' else '1')) if f['st'] else None,A(R14,'K.A.R. 115-25-14') if s in KEEP or s in('bluegill',) or s in CK.FISH and CK.FISH[s]['r']=='no' else None,A(R18,'K.A.R. 115-18-10') if s in LAW or s=='grass-carp' else None,A(FWS,'U.S. Fish and Wildlife Service, Kansas') if s in FED else None]+[A(N.SRC[k][1],N.SRC[k][0]) for k in n['x']]+[A(u,e(t)) for t,u in (PL[s]['x'] if s in PL else [])]+[A(u,e(t)) for t,u in (TRS if s in('walleye','sauger','saugeye') else [])]
        kin=[x for x in F if x['g']==f['g'] and x['s']!=s];kin=sorted(kin,key=lambda x:(not x['ph'],-x['n']))[:4]
        jar=f'KU has {f["n"]} jar{"s" if f["n"]!=1 else ""} of them from Kansas'+(f', the oldest from {f["y0"]} and the newest from {f["y1"]}' if f['n']>1 and f['y0']!=f['y1'] else f', from {f["y0"]}' if f['y0'] else '')+'.'
        ph=f['ph'];fig=f'<figure class="ph"><img src="img/{s}.webp" alt="{e(f["c"])}, {e(f["sci"])}" width="{ph["pw"]}" height="{ph["ph"]}"><figcaption>{credit(ph,e)}</figcaption></figure>' if ph else '<p class="np big">Nobody has shared a free photo of this one that I could find. If you\'ve got one you took, I\'d like to use it.</p>'
        body=f'''<h1 class="t">{e(f["c"])}</h1><p class="sci">{e(f["sci"])}</p><p class="tags">{tags(f)}</p>{fig}<p class="lead">{h}</p>{'<p class="s">KU is the University of Kansas. It keeps a fish collection in jars, and each number here is a jar.</p>' if 'KU' in h else ''}
<div class="ask"><b>Take this one outside</b><p>{q}</p></div>{f'<div class="ask"><b>My read</b><p>{e(MR[s])}</p></div>' if MR.get(s) else ''}
{plate(f)}{COUNT if s in('blue-catfish','channel-catfish') else ''}{trio() if s in('walleye','sauger','saugeye') else ''}
<h2>Where has it been found?</h2>{mp}<p class="s">Each shape is a river basin, not a lake or a creek. That\'s on purpose. {jar} A blank basin can mean it isn\'t there, or it can mean nobody looked.</p>
{f"<h2>When did people find it?</h2><div class=w>{bars}</div><p class=s>Jars by decade. The tall ones are mostly when crews went out looking, so read them as effort, not as a count of fish.</p>" if bars else ""}
{f"<h2>The facts</h2>{facts}" if facts else ""}{f"<h2>Keep going</h2><div class=nx>{upb}</div>" if upb else ""}
{f'<h2>More {dict(FAM)[f["g"]][0].lower()+dict(FAM)[f["g"]][1:]}</h2><div class="g sm">{"".join(card(x) for x in kin)}</div>' if kin else ""}
<p class="s src">Sources: {". ".join(x for x in src if x)}.</p><p><a class="btn q" href="./">All the fish of Kansas</a></p>'''
        sport=s in KEEP;T=f'{f["c"]} in Kansas: '+('Limit, Range Map and Facts' if sport else 'Range Map, Status and Facts' if f['st'] else 'Range Map and Facts')
        if len(T)>60:T=f'{f["c"]} in Kansas: Range Map'
        ds=re.sub('<[^>]+>','',h);dd=''
        for z in re.split(r'(?<=[.?])\s',ds):
            if len(dd)+len(z)+1>150:break
            dd=(dd+' '+z).strip()
        dd=(dd or ds[:150])
        if len(dd)<70:dd+=f' See where {f["c"].lower()} has been found in Kansas, basin by basin.'
        page(f'fish/{s}.html',T,dd,body,f'fish/img/{s}.webp' if ph else None,[{"@type":"Taxon","name":f['c'],"alternateName":f['sci'],"taxonRank":"species","url":U+f'fish/{s}.html'}|({"image":U+f'fish/img/{s}.webp'} if ph else {})],[('Fish of Kansas','fish/'),(f['c'],f'fish/{s}.html')],TAP if s in PL else '')
    # index
    data=dict(f=[[f['s'],f['c'],f['sci'],tagt[f['tag']][1] if not f['st'] else stt[f['st']],f['tag'],f['st'],1 if f['s'] in CATCH else 0,allb(f),1 if f['ph'] else 0] for f in F],b=[[b[1],b[2]] for b in B],p=[SH['p'][b[0]] for b in B],pl=list(PL),t=X['towns'],w=SH['w'],h=SH['h'],ks=SH['ks'])
    data['kp']=sorted({'../'+a[2] for s in CK.STEPS.values() for a in s['a'] if a[2].startswith('app/')})
    open(O+'data.js','w').write('const K='+json.dumps(data,separators=(',',':'),ensure_ascii=False)+';\n')
    cnt=[sum(1 for f in F if i in allb(f)) for i in range(len(B))];only=lambda i:[f for f in F if allb(f)==[i]]
    spr=next(i for i,b in enumerate(B) if b[1]=='Spring');corner=[f for f in only(spr) if f['tag']=='N'];jars=sum(f['n'] for f in F)
    fam=''.join(f'<p><b>{n}.</b> '+', '.join(A(f'{f["s"]}.html',e(f['c'])) for f in sorted((f for f in F if f['g']==g),key=lambda f:f['c']))+'.</p>' for g,n in FAM)
    story=[('blue-sucker','It can live 131 years','There may be one in the Kansas River older than the dams.'),('american-eel','From the ocean to Wilson Lake','It hatches in the Atlantic. One got as far as the Wilson dam.'),('topeka-shiner','It might be coming back','The state wants to put it back in the Kansas River basin.'),('banded-sculpin','One corner, its own fish',f'{len(corner)} native fish on this list have only been found in the far southeast corner.')]
    st=''.join(f'<a href="{s}.html"><img src="img/{s}-s.webp" alt="" loading="lazy" width="240" height="160"><b>{a}</b><span>{b}</span></a>' for s,a,b in story)
    idpage(page,A,e)
    page('fish/index.html','The Fish of Kansas: 138 Species, Mapped by River Basin',f'Type your town and see which of 138 kinds of fish have been found around it. Real photos, basin maps, state status and limits, and it works offline.',f'''<h1 class="t">The fish of Kansas</h1><p class="lead">138 kinds. Most of us could name ten. Type your town and see who lives around it.</p><p><a class="btn q" href="../app/?catch">What did I catch?</a></p>
<div class="find"><label for="q">Your town, or a fish</label><input id="q" type="search" autocomplete="off" placeholder="Emporia" enterkeyhint="search"><div id="sg"></div></div>
<p class="s">Or tap your part of the state.</p><div id="map"></div>
<div id="out" aria-live="polite"></div>
<div id="intro"><h2>Learn these first</h2><p>Eight you'll run into. Tap one and I'll show you what to look for.</p><div class="g sm lf">{"".join(f'<a href="{k}.html#know"><img src="plates/{k}-s.webp" alt="" loading="lazy" width="480" height="240"><b>{e(by[k]["c"])}</b></a>' for k in PL)}</div>
<p>Then try the hard ones. {A("what-did-i-catch.html","Every look-alike, side by side")}.</p>
<h2>Now meet these four</h2><div class="g sm">{st}</div>
<div class="one"><h2>Take it to the creek</h2><p>There's no signal down there. Save all 138 to your phone now and they'll open anywhere.</p><p><button class="btn" id="save">Save the fish to this phone</button></p><p class="s" id="sv">About 9 MB, so do it on wifi. Then add this page to your home screen.</p></div>
<h2>All 138, by family</h2><div class="fam">{fam}</div>
<h2>Where this comes from</h2><div class="col"><p>The {A(KU,"University of Kansas")} has been putting Kansas fish in jars since the 1880s. I matched {jars:,} of those jars to the river basin they came from, then added federal records and the state's own lists. The photos are real fish, shared by the people who took them.</p><p>A jar tells you a fish was there on that day. An empty basin doesn't tell you it's gone. Sometimes it only means nobody looked. So if you see something that isn't on here, that's worth telling somebody.</p><p>You'll only ever see river basins here, never the creek. Some of these fish don't have many places left.</p>
<p>A {A("https://doi.org/10.1660/0022-8443(2005)108[0032:CSONFS]2.0.CO;2","2005 review")} counted 116 native fish in Kansas and said 54 of them needed help. Today {sum(1 for f in F if f["st"])} are on the state's lists: 5 endangered, 9 threatened and 34 in need of conservation. {A("../water/dams-and-dry-rivers.html","Here's why")}.</p></div></div>
<p class="s src">Sources: {A(KU,"University of Kansas fish collection")}, CC BY 4.0. {A(FT,"FishTraits")}. {A(RNG,"USGS fish ranges")}. {A("https://nas.er.usgs.gov/","USGS Nonindigenous Aquatic Species")}. {A(R1,"K.A.R. 115-15-1")}. {A(R2,"K.A.R. 115-15-2")}. {A(R14,"K.A.R. 115-25-14")}. {A(N.SRC["GPN"][1],N.SRC["GPN"][0])}. Checked December 21, 2026.</p>''','fish/card.jpg',None,[('Fish of Kansas','fish/')],'<script src="data.js"></script><script src="fish.js"></script>')
    json.dump([dict(s=f['s'],fish=f['c'],q=N.NOTE[f['s']]['q'],my_read=MR.get(f['s'],'')) for f in F],open(R+'/data/my_reads.json','w'),ensure_ascii=False,indent=0)
    return dict(F=F,B=B,cnt=cnt,corner=corner,jars=jars,allb=allb)
