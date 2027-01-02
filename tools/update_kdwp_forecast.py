#!/usr/bin/env python3
"""The state's new fishing forecast, turned into our fish counts. The 2026 one came out January 14. Nothing changes until you say --write.

   1. Open the forecast on ksoutdoors.gov and save the PDF, or copy its tables into a text file. The state's site blocks Claude's browser, so a person does this step.
   2. python3 tools/update_kdwp_forecast.py forecast.pdf --year 2027            shows what it read and what moved
   3. python3 tools/update_kdwp_forecast.py forecast.pdf --year 2027 --write    puts it in docs/app/lakes.js and data/kdwp_forecast_2027.json
   4. Then run near.py, home_page.py, lakelist.py, partners.py and bottom_bar.py, git checkout docs/sitemap.xml, the tests, and the audit.
      The /best/ and /lakes/ pages print the counts too. build_site.py makes those, so read the list this prints at the end.

What it needs to see: a line that names the fish, then one line per lake. LAKE NAME, then density, preferred, lunker, biggest fish, and a grade (P F G E), like
   WHITE CRAPPIE
   PARSONS CITY LAKE 41.00 18.63 5.50 2.25 G
It stops, and writes nothing, when a fish it knows is missing, when a table isn't in order, when a number can't be right, or when it meets a lake it can't name. It never guesses.
The three lakes in data/lock.py are dropped every time."""
import argparse,json,os,re,subprocess,sys
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));sys.path[:0]=[R+'/data',R+'/tools']
from lock import LOCK
import kdwp
FISH={'blu':r'blue cat(fish)?','chn':r'channel cat(fish)?','flt':r'flathead( cat(fish)?)?','blg':r'bluegill','lmb':r'largemouth( bass)?','smb':r'smallmouth( bass)?','crp':r'(white )?crappie','wht':r'white bass','wal':r'walleye'}
SKIP=r'(black crappie|saugeye|sauger|wiper|striped bass|spotted bass|redear|trout|bullhead|northern pike|hybrid)'      # tables we don't print. Their rows are left out on purpose
TOP={'blu':120,'chn':60,'flt':125,'blg':3,'lmb':15,'smb':8,'crp':5,'wht':7,'wal':15}                           # pounds. Nothing in Kansas beats these, so a bigger number is a misread
ROW=re.compile(r'^\s*([A-Z][A-Za-z.\'&() /-]+?)\s+(\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)\s+([PFGE])\w*\s*$')
def text(p):
    if p.lower().endswith('.pdf'):return subprocess.run(['pdftotext','-layout',p,'-'],capture_output=True,text=True,check=True).stdout
    return open(p,encoding='utf8').read()
def book():
    raw=open(R+'/docs/app/lakes.js',encoding='utf8').read();i=raw.index('SAMPLE=')+7;S,n=json.JSONDecoder().raw_decode(raw[i:]);return raw,i,n,S
drop=lambda s,W:' '.join(w for w in re.sub(r'[^a-z ]',' ',s.lower()).split() if w not in W)
full=lambda s:drop(s,('lake','reservoir','the'));short=lambda s:drop(s,('lake','reservoir','the','city','co','county','fishing','state','sfl'))
def names(S):
    """every way we already know to say a lake: what the state printed last year, and what we call it. The short way only counts when it can't mean two lakes"""
    P=[(k,v) for k,v in kdwp.SL.items()]+[(x,r[5]) for v in S.values() for r in v for x in(r[0],r[5].replace('-',' '))]
    raw=open(R+'/docs/app/lakes.js',encoding='utf8').read();P+=[(l['k'],l['s']) for l in json.JSONDecoder().raw_decode(raw,raw.index('['))[0]]
    P+=[('waconda','glen-elder'),('glen elder','glen-elder'),('norton','sebelius'),('keith sebelius','sebelius'),('lacygne','lacygne'),('la cygne','lacygne')]
    F={};G={}
    for k,v in P:F.setdefault(full(k),v);G.setdefault(short(k),set()).add(v)
    return lambda n:F.get(full(n)) or (next(iter(G[short(n)])) if len(G.get(short(n),()))==1 else None)
def read(t,S):
    N=names(S);NM={r[5]:r[0] for v in S.values() for r in v};out={};bad=[];cur=None
    for ln in t.splitlines():
        m=ROW.match(ln)
        if not m:
            low=ln.strip().lower()
            if 0<len(low)<70 and not re.search(r'\d{2}',low):
                if re.search(SKIP,low):cur=None
                else:
                    hit=[k for k,p in FISH.items() if re.search(r'\b'+p+r'\b',low)]
                    if len(hit)==1:cur=hit[0]
            continue
        if not cur:continue
        nm=m[1].strip();v=[float(m[i]) for i in(2,3,4,5)];s=N(nm)
        if s in LOCK or re.search(r'bone creek|fort scott|bourbon.*cedar',nm,re.I):continue
        if not s:bad.append(f"{cur}: I don't know this lake: {nm}");continue
        if not(v[0]>=v[1]>=v[2]>=0) or not 0<=v[3]<=TOP[cur]:bad.append(f"{cur}: these numbers can't be right: {ln.strip()}");continue
        if any(r[5]==s for r in out.get(cur,[])):bad.append(f'{cur}: {nm} is in there twice');continue
        out.setdefault(cur,[]).append([NM.get(s,nm.title()),*v,s])
    for k in S:
        r=out.get(k,[])
        if not r:bad.append(f'{k}: no table found');continue
        if len(r)<len(S[k])*.5:bad.append(f'{k}: only {len(r)} lakes, and last year had {len(S[k])}')
        r.sort(key=lambda x:-x[1])
    return out,bad
def main(a=None):
    p=argparse.ArgumentParser(description=__doc__.split('\n')[0]);p.add_argument('file');p.add_argument('--year',type=int,required=True);p.add_argument('--write',action='store_true');o=p.parse_args(a)
    raw,i,n,S=book();new,bad=read(text(o.file),S)
    for k in S:
        if k not in new:continue
        was={r[5]:j+1 for j,r in enumerate(S[k])};print(f"\n{k}: {len(new[k])} lakes, was {len(S[k])}")
        for j,r in enumerate(new[k][:5]):print(f"  {j+1}. {r[0]} {r[1]}  (was {was.get(r[5],'not on it')})")
        gone=sorted(set(was)-{r[5] for r in new[k]})
        if gone:print('  not on it this year:',', '.join(gone))
    if bad:print('\nStopped. Nothing was written. Fix these first:');print('\n'.join('  '+b for b in bad));return 1
    if not o.write:print('\nLooks right. Run it again with --write to use it.');return 0
    json.dump(dict(year=o.year,counts=new),open(f'{R}/data/kdwp_forecast_{o.year}.json','w',encoding='utf8'),indent=0,ensure_ascii=False)
    open(R+'/docs/app/lakes.js','w',encoding='utf8').write(raw[:i]+json.dumps(new,separators=(',',':'),ensure_ascii=False)+raw[i+n:])
    old=[os.path.relpath(os.path.join(w,f),R) for w,_,fs in os.walk(R+'/docs') for f in fs if f.endswith(('.html','.js')) and re.search(rf"state's {o.year-1} (count|forecast)",open(os.path.join(w,f),encoding='utf8').read())]
    print(f"\nWritten. These still say {o.year-1}:");print('\n'.join('  '+x for x in sorted(old)[:60]));return 0
if __name__=='__main__':sys.exit(main())
