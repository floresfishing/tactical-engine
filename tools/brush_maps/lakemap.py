"""Brush pile maps. One lake in, out comes the full PDF, the free PDF, or a picture for the web page."""
import json,math,re,html,collections,os
from shapely.geometry import shape,box,Point
from shapely.ops import unary_union
from shapely.prepared import prep
e=html.escape;MI=69.0
W=dict(BRSH='Brush or trees',CEDR='Cedar trees',XMAS='Christmas trees',PVC='PVC or plastic',CUBE='Cubes',MOSS='MossBack',PIPE='Pipe',SPDR='Spider blocks',PALT='Pallets',STAK='Stake bed',BAMB='Bamboo or cane',ROCK='Rock or concrete',GRVL='Gravel',TIRE='Tires',STMP='Stumps or logs',SPOT="State didn't say")
AG={'Arkansas':'Arkansas Game and Fish Commission','Georgia':'Georgia Wildlife Resources Division','Kentucky':'Kentucky Department of Fish and Wildlife Resources','Tennessee':'Tennessee Wildlife Resources Agency','Oklahoma':'Oklahoma Department of Wildlife Conservation','North Carolina':'North Carolina Wildlife Resources Commission','South Carolina':'South Carolina Department of Natural Resources'}
slug=lambda l,s:re.sub(r'[^a-z0-9]+','-',(l+' '+s).lower()).strip('-')
LAKES={(a['l'],a['s']):a for a in json.load(open('lakes.json'))}
def ramps():
    D=json.load(open('ramps_raw.json'));o=[]
    tc=lambda s:re.sub(r"\b([A-Za-z])([A-Za-z']*)",lambda m:m[1].upper()+m[2].lower(),s) if s.isupper() else s
    for r in D['KY']:
        if r['Type'] in('Small Boat Only','Any Boat'):o.append((r['SiteName'] or r['NAME'],r['_x'],r['_y']))
    for r in D['GA']:
        if r['Ramp']=='Y' and r['Status']=='Open':o.append((r['Name'],r['_x'],r['_y']))
    for r in D['TN']:
        if r['Type']=='Boat Launch':o.append((r['Name'],r['_x'],r['_y']))
    for r in D['OK']:o.append((tc(r['featureName'] or ''),r['_x'],r['_y']))
    for r in D.get('AR',[]):o.append((r['fname'],r['_x'],r['_y']))
    q=[]
    for n,x,y in o:
        n=re.sub(r'\s+',' ',re.sub(r'(?i)\b(public|boat|boating|double lane|single lane)\b|\bramps?\b|\blaunch(ing)?\b|recreation area|\brec(\.|reation)? area\b|\baccess( area| site)?\b|\(.*?\)|#\s*\d+',' ',n or '')).strip(' -,.')
        n=re.sub(r'(?i)^(at|near|the) ','',n);n=re.sub(r'(?i)\b(marinia)\b','Marina',n);n=re.sub(r'(?i)^(dam site) .*',r'\1',n).replace('/',', ')
        if x and y and len(n)>3 and n.lower() not in('dock','wma','ramp','marina','site'):q.append((n[:1].upper()+n[1:],x,y))
    return q
RAMPS=ramps()
class Lake:
    def __init__(s,keys,name,where=''):
        s.where=where;s.extra='';s.name=name;s.keys=keys;s.states=[k[1] for k in keys];s.P=[]
        for k in keys:
            a=LAKES[k];s.P+=[dict(x=p[0],y=p[1],k=p[2],d=p[3],yr=y) for p,y in zip(a['pts'],a['yrs'])]
        ys=[p['y'] for p in s.P];s.C=math.cos(math.radians((min(ys)+max(ys))/2));G=[]
        for k in keys:
            f='shore/'+slug(*k)+'.json'
            if os.path.exists(f):
                for a in json.load(open(f))['features']:
                    t=a['properties'];t={x.lower():y for x,y in t.items()}
                    G.append(shape(a['geometry']).buffer(0))
        s.LK=unary_union(G) if G else None;s.wet=0
        if G:
            b=prep(s.LK.buffer(.0006));s.wet=sum(b.contains(Point(p['x'],p['y'])) for p in s.P)/len(s.P);bb=s.LK.bounds
            sx,sy=[p['x'] for p in s.P],ys;dx,dy=max(sx)-min(sx),max(sy)-min(sy);pad=.4*min(dx,dy)+.08*max(dx,dy)+.008
            s.view=(max(bb[0],min(sx)-pad),max(bb[1],min(sy)-pad),min(bb[2],max(sx)+pad),min(bb[3],max(sy)+pad))
            near=s.LK.buffer(.0022);nb=prep(near);R=[];
            for r in RAMPS:
                if s.view[0]<=r[1]<=s.view[2] and s.view[1]<=r[2]<=s.view[3] and nb.contains(Point(r[1],r[2])) and not any(math.hypot((r[1]-q[1])*s.C,r[2]-q[2])*MI<.12 for q in R):
                    R.append((re.sub(r'(?i)^(lake )?'+re.escape(re.sub(r'(?i)\blake\b','',name).strip())+r'( lake)?\s+(?=\S)|^Ouachita Lake ','',r[0]).strip() or r[0],r[1],r[2]))
            s.R=R
        else:s.R=[]
        s._sections()
    def _split(s,L,MAX=24):
        if len(L)<=MAX:return [L]
        w=(max(p['x'] for p in L)-min(p['x'] for p in L))*s.C;h=max(p['y'] for p in L)-min(p['y'] for p in L);k='x' if w>h else 'y';L=sorted(L,key=lambda p:p[k]);n=len(L);lo,hi=int(n*.25),int(n*.75)+1
        i=max(range(max(lo,1),min(hi,n)),key=lambda i:(L[i][k]-L[i-1][k])*(1-abs(i/n-.5)));return s._split(L[:i])+s._split(L[i:])
    def _sections(s):
        B=s._split(s.P);w=(max(p['x'] for p in s.P)-min(p['x'] for p in s.P))*s.C;h=max(p['y'] for p in s.P)-min(p['y'] for p in s.P);k=(lambda L:sum(p['x'] for p in L)/len(L)) if w>=h else (lambda L:-sum(p['y'] for p in L)/len(L));B.sort(key=k);n=0
        for L in B:
            L.sort(key=lambda p:(-round(p['y'],3),p['x']))
            for p in L:n+=1;p['n']=n
        s.B=B
    def frame(s,bb,w,h,pad):
        a,b,c,d=bb;cx,cy=(a+c)/2,(b+d)/2;z=min((w-2*pad)/max((c-a)*s.C,.004),(h-2*pad)/max(d-b,.004));return (lambda X:w/2+(X-cx)*s.C*z),(lambda Y:h/2-(Y-cy)*z),z,box(cx-w/2/z/s.C,cy-h/2/z,cx+w/2/z/s.C,cy+h/2/z)
    def water(s,X,Y,z,v,fill='#cfe6f3',line='#4d86a6',sw=.7):
        g=s.LK.intersection(v).simplify(.5/z);g=[g] if g.geom_type=='Polygon' else [q for q in getattr(g,'geoms',[]) if q.geom_type=='Polygon'];d=''
        for q in g:
            for r in [q.exterior,*q.interiors]:
                if len(r.coords)>3:d+='M'+'L'.join(f'{X(a):.1f} {Y(b):.1f}' for a,b in r.coords)+'Z'
        return f'<path d="{d}" fill="{fill}" fill-rule="evenodd" stroke="{line}" stroke-width="{sw}"/>'
    def scale(s,z,w,h,c='#101820'):
        m=next((m for m in (10,5,2,1,.5,.25,.1) if m/MI*z<w*.28),.1);L=m/MI*z;return f'<g transform="translate({w-14-L:.1f},{h-12})"><path d="M0 -4V0H{L:.1f}V-4" fill="none" stroke="{c}" stroke-width="1.4"/><text x="{L/2:.1f}" y="-6" text-anchor="middle" class="s" fill="{c}">{m:g} mile{"" if m<=1 else "s"}</text></g>'
    def dist(s,a,b,c,d):return math.hypot((a-c)*s.C,b-d)*MI
    def big(s,w=672,h=440,hot=None):
        a,b,c,d=s.view;asp=(d-b)/((c-a)*s.C);N=1 if asp<1.35 else 2 if asp<3 else 3
        if N==1:return s._panel(s.view,w,h,hot,list(enumerate(s.B)))
        g=8;pw=(w-g*(N-1))/N;st=(d-b)/N;o='';nm={2:('North','South'),3:('North','Middle','South')}[N]
        for j in range(N):
            hi,lo=d-st*j,d-st*(j+1);S=[(i,L) for i,L in enumerate(s.B) if lo<=sum(p['y'] for p in L)/len(L)<hi or (j==0 and sum(p['y'] for p in L)/len(L)>=hi)]
            X=[p['x'] for i,L in S for p in L];mid=((min(X)+max(X))/2) if X else (a+c)/2;half=max((max(X)-min(X))/2+.02 if X else .02,.02);o+=s._panel((mid-half,lo,mid+half,hi),pw,h,hot,S,nm[j])
        return f'<div style="display:flex;gap:{g}px">{o}</div>'
    def _panel(s,view,w,h,hot,S,name=''):
        X,Y,z,v=s.frame(view,w,h,14);o=s.water(X,Y,z,v);used=[(w-110,h-34,w,h),(0,0,60,22)] if name else [(w-150,h-34,w,h)];BX=[]
        for i,L in S:
            a,b,c,d=X(min(p['x'] for p in L))-6,Y(max(p['y'] for p in L))-6,X(max(p['x'] for p in L))+6,Y(min(p['y'] for p in L))+6;BX.append((i,(a,b,c,d)));o+=f'<rect x="{a:.1f}" y="{b:.1f}" width="{c-a:.1f}" height="{d-b:.1f}" fill="#ffd23f" fill-opacity="{.6 if hot==i else .2}" stroke="#063b5c" stroke-width="1"/>'
        rad=2.1 if len(s.P)<300 else 1.6
        for p in s.P:o+=f'<circle cx="{X(p["x"]):.1f}" cy="{Y(p["y"]):.1f}" r="{rad}" fill="#063b5c"/>'
        for r in s.R:o+=sq(X(r[1]),Y(r[2]),.75 if len(s.R)>25 else 1)
        for i,(a,b,c,d) in BX:
            t=ltr(i);bw=10+8*len(t);q=[(a,b-17),(c-bw,b-17),(a,d+1),(c-bw,d+1),(a-bw-1,b),(c+1,b),(a-bw-1,d-16),(c+1,d-16),((a+c-bw)/2,(b+d-16)/2)];q=[(m,k) for m,k in q if m>2 and k>2 and m+bw<w and k+16<h] or [(a,max(b,2))];m,k=next((g for g in q if not any(hit((g[0],g[1],g[0]+bw,g[1]+16),u) for u in used)),q[0]);used.append((m,k,m+bw,k+16));o+=f'<g class="bx"><rect x="{m:.1f}" y="{k:.1f}" width="{bw}" height="16"/><text x="{m+bw/2:.1f}" y="{k+12.4:.1f}" text-anchor="middle">{t}</text></g>'
        if name:o+=f'<rect x="0" y="0" width="{12+7.4*len(name):.0f}" height="21" fill="#fff"/><text x="7" y="15" style="font-size:13px;font-weight:800">{name}</text>'
        return f'<svg viewBox="0 0 {w:.1f} {h}" width="{w:.1f}" height="{h}">{o}{s.scale(z,w,h)}</svg>'
    def web(s,w=1200,h=800):
        """The picture for the web page. Every spot as a dot, no numbers and no GPS."""
        X,Y,z,v=s.frame(s.view,w,h,40);n=len(s.P);r=7 if n<80 else 6 if n<250 else 4.6
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}"><rect width="{w}" height="{h}" fill="#0d1430"/>{s.water(X,Y,z,v,"#1d5a86","#7db4d8",1.1)}'+''.join(f'<circle cx="{X(p["x"]):.1f}" cy="{Y(p["y"]):.1f}" r="{r}" fill="#f0c53c" stroke="#0d1430" stroke-width="1.2"/>' for p in s.P)+f'<text x="34" y="{h-34}" font-family="BC" font-weight="700" font-size="44" fill="#fdf6e6" paint-order="stroke" stroke="#0d1430" stroke-width="8" stroke-linejoin="round">{e(s.name)} brush pile map</text></svg>'
    def sec(s,i,foot):
        L=s.B[i];w=672;h=min(570,838-39*((len(L)+1)//2));bb=(min(p['x'] for p in L),min(p['y'] for p in L),max(p['x'] for p in L),max(p['y'] for p in L));X,Y,z,v=s.frame(bb,w,h,46);o=s.water(X,Y,z,v);used=[(w-150,h-34,w,h)];rr=[r for r in s.R if v.contains(Point(r[1],r[2]))]
        q=[(X(p['x']),Y(p['y'])) for p in L];used+=[(a-3.4,b-3.4,a+3.4,b+3.4) for a,b in q]+[(X(r[1])-6,Y(r[2])-6,X(r[1])+6,Y(r[2])+6) for r in rr]
        for p in s.P:
            if p not in L and v.contains(Point(p['x'],p['y'])):o+=f'<circle cx="{X(p["x"]):.1f}" cy="{Y(p["y"]):.1f}" r="2.2" fill="#8fb3c7"/>'
        lab=labels([(a,b,str(p['n']),6+6.1*len(str(p['n'])),13,'nb',(5,13,22,32,44,58,74)) for p,(a,b) in zip(L,q)],used,w,h)+labels([(X(r[1]),Y(r[2]),r[0]+' ramp',10+5.3*len(r[0]+' ramp'),13,'rp',(8,18,30)) for r in rr],used,w,h)
        o+=''.join(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="3.4" fill="#063b5c" stroke="#fff" stroke-width=".9"/>' for a,b in q)+''.join(sq(X(r[1]),Y(r[2])) for r in rr)+lab
        mx,my=sum(p['x'] for p in L)/len(L),sum(p['y'] for p in L)/len(L);near=[r for r in sorted(s.R,key=lambda r:s.dist(r[1],r[2],mx,my))[:2] if s.dist(r[1],r[2],mx,my)<15];H=(len(L)+1)//2
        row=lambda p:f'<tr><td><b>{p["n"]}</b></td><td>{W[p["k"]]}{", "+str(p["d"])+" ft" if p["d"] else ""}{", "+p["yr"] if p["yr"] else ""}</td><td><a href="https://www.google.com/maps/search/?api=1&amp;query={p["y"]:.6f},{p["x"]:.6f}">{dm(p["y"],"N","S")}<br>{dm(p["x"],"E","W")}</a></td></tr>'
        tb=''.join('<table>'+''.join(map(row,c))+'</table>' for c in (L[:H],L[H:]) if c);d=[f'{s.dist(r[1],r[2],mx,my):.1f}' for r in near]
        return f'<section><header><i>{ltr(i)}</i><div><h2>{e(s.name)}, section {ltr(i)}</h2><p>Spots {L[0]["n"]} to {L[-1]["n"]}.'+(f' Closest ramp{"s" if len(near)>1 else ""}: {e(near[0][0])}, {d[0]} miles'+(f', and {e(near[1][0])}, {d[1]}' if len(near)>1 else '')+'.' if near else '')+f'</p></div></header><svg viewBox="0 0 {w} {h}" width="{w}" height="{h}">{o}{s.scale(z,w,h)}</svg><div class="t">{tb}</div>{foot}</section>'
    def freepick(s):
        n=[(abs(len(L)-11),i) for i,L in enumerate(s.B) if 6<=len(L)<=16] or [(len(L),i) for i,L in enumerate(s.B)];return min(n)[1]
    def doc(s,free=None):
        F=''.join(f"@font-face{{font-family:Archivo;src:url(node_modules/@fontsource/archivo/files/archivo-latin-{w}-normal.woff2);font-weight:{w}}}" for w in (400,600,700,800,900));P=s.P;K=collections.Counter({'STAK':'Stake beds'}.get(p['k'],W[p['k']]) for p in P)
        kt=', '.join((f"{v} the state didn't describe" if k.startswith('State') else f'{v:,} '+(k if k.startswith(('PVC','MossBack','Christmas')) else k.lower())) for k,v in K.most_common(4));src=' and the '.join(dict.fromkeys(AG[x] for x in s.states));dep=sum(bool(p['d']) for p in P);st=s.where or ' and '.join(dict.fromkeys(s.states));hot=s.freepick() if free else None
        ff='<footer>Tap a GPS number to open it on your phone\'s map. Ramp miles are straight lines. Not for navigation.</footer>';kw='public lists' if len(set(s.states))>1 else 'public list'
        offer=f'<div class="of"><b>This free map has section {ltr(hot)}, with {len(s.B[hot])} spots.</b> The full map has all {len(P):,} spots in {len(s.B)} sections. <a href="{free}">Get it here, $9</a><br>{e(free.replace("https://",""))}<br>More free lake maps: <a href="https://floresfishing.github.io/tactical-engine/brush/">floresfishing.github.io/tactical-engine/brush</a></div>' if free else ''
        T=f'{s.name} Brush Pile Map'+(' (Free PDF)' if free else '')
        body=f'''<section><h1>{e(s.name)}<br>Brush Pile Map</h1><p class="sub">{len(P):,} public fish attractors, {st}</p>{s.big(h=470 if free else 570,hot=hot)}<div class="key"><span><svg width="12" height="12"><circle cx="6" cy="6" r="3.4" fill="#063b5c"/></svg>Brush pile</span>{'<span><svg width="14" height="14">'+sq(7,8)+'</svg>Boat ramp</span>' if s.R else ''}<span><svg width="18" height="14"><rect x="1" y="1" width="16" height="12" fill="#ffd23f" fill-opacity=".4" stroke="#063b5c"/></svg>Section{', one page each' if not free else ''}</span></div>{offer}
<div class="how"><div><h3>On your phone</h3><p>Go to {'the next page' if free else 'your section'} and tap any GPS number. It opens in your map app.</p></div><div><h3>On paper</h3><p>Print {'the next page' if free else 'only the section you are fishing'}. The map and its list are on the same page.</p></div><div><h3>On your graph</h3><p>Type a GPS number in as a new waypoint. They're in degrees and minutes. Set your graph to match.</p></div></div>
<p class="fine">Kinds: {e(kt)}. {f"{dep:,} of them came with a depth." if dep else "The state didn't list depths."} From the {src}'s {kw}, downloaded December 26, 2026. Shoreline from the U.S. Geological Survey.{s.extra}{' Ramps from public lists, so some may be missing or closed.' if s.R else ''} None of them made or approved this map. Old brush rots and some spots will be off by a cast or two, so scan before you fish. Water levels change. Not for navigation. Made with help from AI.</p></section>'''
        body+=s.sec(hot,f'<div class="of" style="margin-top:14px">This is 1 of {len(s.B)} sections. <a href="{free}">Get all {len(P):,} spots, $9</a></div>'+ff) if free else ''.join(s.sec(i,ff) for i in range(len(s.B)))
        return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{e(T)}</title><style>{F}{CSS}</style></head><body>{body}</body></html>'
hit=lambda a,b:a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
def labels(items,used,w,h):
    o=''
    for px,py,t,cw,ch,cls,rad in items:
        best=None
        for r in rad:
            for k in range(16):
                an=k*math.pi/8-math.pi/4;cx=px+math.cos(an)*(r+cw/2);cy=py+math.sin(an)*(r+ch/2);b=(cx-cw/2,cy-ch/2,cx+cw/2,cy+ch/2)
                if b[0]<3 or b[1]<3 or b[2]>w-3 or b[3]>h-3 or any(hit(b,u) for u in used):continue
                best=(cx,cy,b,r);break
            if best:break
        if not best:continue
        cx,cy,b,r=best;used.append(b)
        if r>rad[0]:o+=f'<path d="M{px:.1f} {py:.1f}L{cx:.1f} {cy:.1f}" stroke="#101820" stroke-width=".6"/>'
        o+=f'<g class="{cls}"><rect x="{b[0]:.1f}" y="{b[1]:.1f}" width="{cw:.1f}" height="{ch:.1f}" rx="2"/><text x="{cx:.1f}" y="{cy+ch*.32:.1f}" text-anchor="middle">{e(t)}</text></g>'
    return o
sq=lambda a,b,k=1:f'<path d="M{a-5*k:.1f} {b+4.5*k:.1f}h{10*k}l{-5*k} {-9.5*k}z" fill="#d9365e" stroke="#fff" stroke-width=".8"/>'
dm=lambda v,p,q:f"{p if v>=0 else q} {int(abs(v))}° {(abs(v)-int(abs(v)))*60:06.3f}'"
ltr=lambda i:chr(65+i) if i<26 else chr(64+i//26)+chr(65+i%26)
CSS='''@page{size:8.5in 11in;margin:0}*{box-sizing:border-box;margin:0}body{font:12.5px/1.35 Archivo;color:#101820;-webkit-print-color-adjust:exact}section{width:816px;height:1056px;padding:46px 72px 40px;position:relative;overflow:hidden;break-after:page}section:last-child{break-after:auto}svg{display:block;border:1.5px solid #063b5c}
h1{font:900 60px/.92 Archivo;letter-spacing:-2px}h2{font:800 25px/1.05 Archivo;letter-spacing:-.4px}.sub{font:700 18px/1.3 Archivo;margin:12px 0 16px}header{display:flex;gap:14px;align-items:center;margin-bottom:14px}header i{font:900 28px/52px Archivo;width:52px;height:52px;background:#ffd23f;text-align:center;flex:none}header p{font-size:14px;margin-top:3px}
text{font:700 10.5px Archivo;fill:#101820}.s{font-size:11px}.nb rect{fill:#ffd23f}.rp rect{fill:#fff;stroke:#d9365e;stroke-width:.8}.rp text{font-size:9.6px}.bx rect{fill:#063b5c}.bx text{fill:#fff;font-size:12px;font-weight:800}
.t{display:grid;grid-template-columns:1fr 1fr;gap:0 26px;margin-top:14px}table{border-collapse:collapse;width:100%;align-self:start}td{border-bottom:1px solid #c3ced6;padding:3px 4px 3px 0;vertical-align:middle;line-height:1.22}td:first-child{width:34px;font-size:15px}td:last-child{text-align:right;white-space:nowrap;font-weight:600;font-size:12px}a{color:#063b5c;text-decoration:none}footer{position:absolute;left:72px;right:72px;bottom:26px;font-size:11px;color:#51626e}
.how{display:grid;grid-template-columns:1fr 1fr 1fr;gap:20px;margin-top:18px}.how h3{font:800 16px/1.2 Archivo;margin-bottom:4px}.how p{font-size:13.5px}.key{display:flex;gap:22px;margin-top:10px;font-weight:600;font-size:13px;align-items:center}.key span{display:flex;gap:7px;align-items:center}.key svg{border:0}.fine{font-size:12px;margin-top:16px;color:#33434e}.of{background:#ffd23f;padding:12px 16px;margin-top:16px;font-size:15px;line-height:1.4}.of a{font-weight:800;text-decoration:underline}'''
