"""One search for every lake, and live wind, clouds and level on every lake page. Run after build_site, brush_pages, temp_pages and under_pages, then run bottom_bar.py.
   python3 tools/all_lakes.py
data/lake_points.json has the middle of each lake and its USGS level gauge, if it has one. It has no spots in it."""
import urllib.parse as up,os,re,json,html
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=R+'/docs/';e=html.escape
ST=dict(AL='Alabama',AZ='Arizona',AR='Arkansas',CA='California',CO='Colorado',CT='Connecticut',DE='Delaware',FL='Florida',GA='Georgia',ID='Idaho',IL='Illinois',IN='Indiana',IA='Iowa',KS='Kansas',KY='Kentucky',LA='Louisiana',ME='Maine',MD='Maryland',MA='Massachusetts',MI='Michigan',MN='Minnesota',MS='Mississippi',MO='Missouri',MT='Montana',NE='Nebraska',NV='Nevada',NH='New Hampshire',NJ='New Jersey',NM='New Mexico',NY='New York',NC='North Carolina',ND='North Dakota',OH='Ohio',OK='Oklahoma',OR='Oregon',PA='Pennsylvania',RI='Rhode Island',SC='South Carolina',SD='South Dakota',TN='Tennessee',TX='Texas',UT='Utah',VT='Vermont',VA='Virginia',WA='Washington',WV='West Virginia',WI='Wisconsin',WY='Wyoming')
rd=lambda p:open(D+p,encoding='utf8').read()
def wr(p,s):open(D+p,'w',encoding='utf8').write(s)
def put(p,after,name,new):
    s=re.sub(rf'<!--{name}-->.*?<!--/{name}-->','',rd(p),flags=re.S);assert s.count(after)==1,(p,after,s.count(after));wr(p,s.replace(after,after+f'<!--{name}-->{new}<!--/{name}-->'))
CSS='''<style>.rn+.has{margin-top:20px}.rn{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:2px 32px;margin:20px 0 0;max-width:860px}.rn>div{border-top:3px solid var(--sun);padding:12px 0 8px}.rn b{display:block;font:700 24px/1.15 Helvetica Neue,Helvetica,Arial,sans-serif;letter-spacing:-.02em}.rn span{color:var(--mid);font-size:15.5px}.al{grid-column:1/-1;background:#b83a18;color:#fff;border-radius:4px;padding:14px 16px;margin:0 0 12px}.al p{margin:0 0 4px}.al p b,.rn .al b{display:inline;font:inherit;font-weight:700}.al a{color:#fff}.rn>.al{border:0;padding:14px 16px}.rn .ra{margin:2px 0 0;color:var(--mid);font-size:15.5px}.rn .dy{grid-column:1/-1;border:0;padding:0}.yl{max-width:760px}.yl .ch{display:block;width:100%;height:auto}.yl .ch text{fill:var(--mid);font-size:12px}.rn .dy h3{margin:14px 0 0;font-size:18px}.rn .w{background:none}.rn .w b{font-size:12px;font-weight:700;font-family:inherit;line-height:1.25}.rn .w s{display:block;height:7px;margin:3px 0 4px;border-radius:2px;box-shadow:inset 0 0 0 1px rgba(255,255,255,.16)}.has{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0 0}.has a{background:rgba(255,255,255,.1);color:#fff;text-decoration:none;font-weight:600;padding:11px 15px;border-radius:4px}</style>'''
FCSS='''<style>.fnd{max-width:620px;margin:18px 0 22px}.fnd label{display:block;font-weight:600;margin-bottom:8px}.fnd input{width:100%;box-sizing:border-box;font-size:20px;font-weight:600;line-height:1.2;font-family:inherit;color:#14130a;background:#ffffff;border:0;border-radius:4px;padding:16px 17px}.fnd input::placeholder{color:#6c6a60}.fnd a{display:block;padding:12px 2px;border-top:1px solid var(--line);text-decoration:none;color:var(--ink)}.fnd a:first-child{border:0;margin-top:6px}.fnd a b{display:block;font:700 18.4px/1.15 Helvetica Neue,Helvetica,Arial,sans-serif;letter-spacing:-.02em}.fnd small{display:block;color:var(--mid);font-size:15px;margin-top:3px}.fnd p{color:var(--mid);margin:10px 0 0}</style>'''
def box(r,label,ph='Type a lake, like Melvern'):return f'{FCSS}<div class="fnd" data-r="{r}"><label for="fl">{label}</label><input id="fl" type="search" placeholder="{ph}" autocomplete="off" enterkeyhint="go"><div aria-live="polite"></div></div><script src="{r}find.js" defer></script>'
# the same lake under two names: what the brush page calls it, then what the temperature page calls it
TWO={'DeGray Lake':'De Gray Lake','Lake Allatoona':'Allatoona Lake','Lake Harding (Bartletts Ferry)':'Bartletts Ferry Lake','Clarks Hill Lake':'J. Strom Thurmond Reservoir','Lake Nottely':'Nottely Lake','Nolin River Lake':'Nolin Lake','Harris Lake':'Shearon Harris Reservoir','Ft. Gibson Lake':'Fort Gibson Lake','Lake Tenkiller':'Tenkiller Ferry Lake','Cordell Hull Lake':'Cordell Hull Reservoir','Woods Lake':'Woods Reservoir'}
SHOW={'J. Strom Thurmond Reservoir':'Clarks Hill Lake (Strom Thurmond)','Shearon Harris Reservoir':'Harris Lake (Shearon Harris)','Bartletts Ferry Lake':'Lake Harding (Bartletts Ferry)','Allatoona Lake':'Lake Allatoona','Nottely Lake':'Lake Nottely','Nolin Lake':'Nolin River Lake','De Gray Lake':'DeGray Lake','Tenkiller Ferry Lake':'Lake Tenkiller','Fort Gibson Lake':'Fort Gibson Lake'}
UN={'kentucky-lake':('Kentucky Lake','KY'),'douglas-lake':('Douglas Lake','TN'),'cherokee-lake':('Cherokee Lake','TN'),'lake-guntersville':('Lake Guntersville','AL'),'fontana-lake':('Fontana Lake','NC'),'table-rock-lake':('Table Rock Lake','MO'),'milford-lake':('Milford Lake','KS'),'watts-bar-lake':('Watts Bar Lake','TN'),'clinton-lake':('Clinton Lake','KS'),'perry-lake':('Perry Lake','KS')}
norm=lambda s:re.sub(r'\b(lake|reservoir|city|state|fishing|county|sfl|park)\b|[^a-z ]','',s.lower()).split()
def main():
    P=json.load(open(R+'/data/lake_points.json'));K=json.loads(re.search(r'const LAKES=(\[.*?\]);?\s*(?:\n|const|$)',rd('app/lakes.js'),re.S)[1]);assert {x[:-5] for x in os.listdir(D+'under') if x.endswith('.html')}-{'index'}==set(UN)
    A=[];ks={}
    for k in K:
        nm=k['k'] if re.search(r'Lake|Reservoir|Pond|Creek\b.*\)',k['k']) else k['k']+' Lake';u=f"lakes/{k['s']}.html" if os.path.exists(D+f"lakes/{k['s']}.html") else f"app/?lake={k['s']}"
        A.append([nm,'Kansas',u,'k'])
    # Wilson is Wilson Lake, not Wilson State Lake. The plain name wins when two come out the same
    for k in sorted(K,key=lambda k:len(k['k'])):ks.setdefault(' '.join(norm(k['k'])),k['s'])
    tb={}
    for k,v in P.items():
        if k.startswith('brush/'):
            m=next((q for q,t in P.items() if q.startswith('temp/') and t['n']==TWO.get(v['n'],v['n']) and (set(t['s'])&set(v['s']) or v['n'] in TWO)),None)
            if m:
                tb[k]=m;tb.setdefault(m,k)
                if v['g']!=P[m]['g']:v['g']=P[m]['g'] or v['g'];P[m]['g']=v['g']
    n3=0
    for key,v in P.items():
        kind,sl=key.split('/');p=key+'.html';C=json.dumps(dict(p=v['p'],**({'g':v['g']} if v['g'] else {})),separators=(',',':'));t=rd(p);links=[]
        d3=ks.get(' '.join(norm(v['n']))) if v['s']==['KS'] else None
        if d3:links.append((f'../app/?lake={d3}','See it in 3D'));n3+=1
        mate=tb.get(key);b=mate if kind=='temp' else key;tm=mate if kind=='brush' else None
        if mate:links.append((f'../{mate}.html','Brush pile map' if kind=='temp' else 'Water temperature'))
        us=next((u for u,(n,q) in UN.items() if n==v['n'] and q in v['s']),None)
        if us:links.append((f'../under/{us}.html',"What's under it"))
        if not d3:links.append((f"../app/?map&at={v['p'][0]},{v['p'][1]}&n={up.quote(SHOW.get(v['n'],v['n']))}",'Photo map with GPS'))
        links.append((f'../ask/?l={(tm or key)}','Ten questions, answered'))
        has='<p class="has">'+''.join(f'<a href="{h}">{x}</a>' for h,x in links)+'</p>' if links else ''
        blk=f'''{CSS}{has if kind=='temp' else ''}<h2>Before you head out</h2><div class="rn" id="rn" data-c="{e(C)}"><div class="al" data-p="{v['p'][0]},{v['p'][1]}" hidden></div>{'<div class="lv"><b>Checking the level</b><span>Live from USGS.</span></div>' if v['g'] else ''}<div class="wn"><b>Checking the wind</b><span>From the National Weather Service.</span></div><div class="sk"><b>Checking the sky</b><span>From the National Weather Service.</span></div><div class="su" hidden><b></b><span></span></div><div class="dy"></div></div>{'<div class="yl" hidden></div>' if v['g'] and len(v['g'])>2 else ''}{has if kind=='brush' else ''}<script src="../warn.js" defer></script><script src="../now.js" defer></script>'''
        if kind=='temp':put(p,re.search(r'<p class="lead">.*?</p>',t)[0],'now',blk)
        else:put(p,re.search(r"<p class=\"s\">Every dot is.*?</p>|<p class=\"lead\">.*?</p>",t[t.index('<h1'):] if 'Every dot is' not in t else t[t.index('Every dot is')-20:])[0],'now',blk)
        if d3:continue
        if kind=='brush' and tm:continue   # the temperature page is that lake's page, and it links to the brush map
        f=('l' if v['g'] else '')+('b' if b else '')+('u' if us else '')+('t' if kind=='temp' else '')
        A.append([SHOW.get(v['n'],v['n']),'Georgia and South Carolina' if 'Thurmond' in v['n'] else ' and '.join(ST[s] for s in v['s']),p,f])
    A.sort(key=lambda x:(x[3]!='k',-len(x[3]),x[0]));N=len(A)
    wr('all.js','/* Built by tools/all_lakes.py. Every lake on the site: name, state, page, what we have. k is a Kansas lake in 3D, l a live level, b a brush pile map, u an old map, t normal water temperature. */\nwindow.ALL='+json.dumps(A,separators=(',',':'),ensure_ascii=False)+''';
/* every word has to start a word in the name or the state. Lakes that start with what you typed come first. */
window.LAKEFIND=v=>{const W=v.split(/\\s+/).filter(w=>w!=="lake"&&w!=="reservoir"),c=s=>" "+s.toLowerCase().replace(/[^a-z0-9 ]/g,"");if(!W.length)return[];return ALL.filter(x=>{const t=c(x[0]+" "+x[1]);return W.every(w=>t.includes(" "+w))}).map((x,i)=>[x,(c(x[0]).replace(" lake","").startsWith(" "+W[0])?0:c(x[0]).includes(" "+W[0])?1:2)*1e4+i]).sort((a,b)=>a[1]-b[1]).map(a=>a[0])};
window.LAKEHAS=x=>{const f=x[3];if(f==="k")return"3D, depth map, live wind and level";const a=[f.includes("l")?"Live wind and level":"Live wind"];if(f.includes("b"))a.push("brush pile map");if(f.includes("u"))a.push("old town map");if(f.includes("t"))a.push("water temperature");return a.length<2?a[0]:a.slice(0,-1).join(", ")+(a.length>2?",":"")+" and "+a[a.length-1]};
''')
    h=rd('index.html');h=re.sub(r'<label class="pick">.*?</label>','',h,flags=re.S).replace('document.getElementById("go").onchange=e=>{if(e.target.value)location.href=e.target.value};','');wr('index.html',h)
    if '<!--home-->' not in h:lead=re.search(r'<p class="lead">.*?</p>',h)[0];put('index.html',lead,'all',box('','Which lake?')+'<p style="margin:-6px 0 22px"><a class="btn" href="ask/">Is today a good day to fish?</a></p>')
    # the Kansas lake pages point at what else we have on them
    for s0 in (k['s'] for k in K):
        if not os.path.exists(D+f'lakes/{s0}.html'):continue
        q=next((k for k,v in P.items() if k.startswith('temp/') and v['s']==['KS'] and ks.get(' '.join(norm(v['n'])))==s0),None);u=next((u for u,(n,st) in UN.items() if st=='KS' and ks.get(' '.join(norm(n)))==s0),None);c=next(k['c'] for k in K if k['s']==s0);w=f'<div class="al" data-p="{c[0]},{c[1]}" hidden></div><script src="../warn.js" defer></script>';x=([(f'../{q}.html','Water temperature')] if q else [])+([(f'../under/{u}.html',"What's under it")] if u else [])
        t=rd(f'lakes/{s0}.html');put(f'lakes/{s0}.html',re.search(r'<p class="lead">.*?</p>',t,re.S)[0],'has',CSS+w+('<p class="has">'+''.join(f'<a href="{h}">{y}</a>' for h,y in x)+'</p>' if x else ''))
    w=re.search(r'<p class="why">.*?</p>',rd('lakes/index.html'),re.S)[0];put('lakes/index.html',w,'all',box('../',f'Find any of our {N:,} lakes'))
    print(N,'lakes in the search,',sum('l' in x[3] and x[3]!='k' for x in A),'outside the 3D ones with a live level,',n3,'pages point at a 3D lake')
if __name__=='__main__':main()
