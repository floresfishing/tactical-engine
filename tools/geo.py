"""Where every lake map sits on the earth, so a tap on it is a real GPS point. Pulls each shoreline again, works out the same box glassmaps.py drew in, and checks the drawn shoreline lands on it.
Writes docs/app/geo.js. Run it by itself: python3 tools/geo.py [lake ...]"""
import json,re,math,subprocess,urllib.parse,hashlib,os,time,sys,numpy as np
from concurrent.futures import ThreadPoolExecutor
import os;R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/';q=urllib.parse.urlencode
src=open(R+'tools/factory.py').read()
HAVE={'Wilson Lake':'wilson','Perry Lake':'perry','Milford Lake':'milford','Melvern Lake':'melvern','Big Hill Lake':'big-hill','Fort Scott City Lake':'lake-fort-scott'}
exec(re.search(r'def slug\(l\):.*?\n(?=def )',src,re.S)[0]);exec(re.search(r'def get\(u.*?\n(?=q=)',src,re.S)[0]);os.makedirs('/tmp/geo',exist_ok=True);os.chdir('/tmp/geo');os.makedirs('cache',exist_ok=True)
KU=json.load(open(R+'tools/ku.json'));BY={slug(l):l for l in KU};S=json.load(open(R+'tools/shore.json'))
raw=open(R+'docs/app/lakes.js').read();LK=json.JSONDecoder().raw_decode(raw,raw.index('['))[0]
sys.path.insert(0,R+'tools');import state_lakes as SL
ONLY=sys.argv[1:]          # name some lakes to redo just those and keep the rest
LK=[x for x in LK if not ONLY or x['s'] in ONLY]
b0=re.search(r"    d=\.05 if.*?    r=best\[1\]\[0\]",src,re.S)[0]
exec('def ring(l):\n'+b0.replace("    r=best[1][0]","    return best[1],best[2]"))
def one(x):
    s=x['s']
    try:
        if s in SL.LAKES:return s,SL.ring(s),'the state\'s own shoreline'
        if s in S:return s,S[s],'shore.json'
        r=ring(BY[s]);return s,r[0],r[1]
    except Exception as e:return s,None,repr(e)
with ThreadPoolExecutor(5) as ex:O={s:(g,n) for s,g,n in ex.map(one,LK)}
out=json.loads(re.search(r'const GEO=(\{.*\});',open(R+'docs/app/geo.js').read())[1]) if ONLY else {}
for x in LK:
    s=x['s'];g,n=O[s]
    if not g:print('NO',s,n);continue
    r=g[0];kx=111320*math.cos(math.radians(r[0][1]));ky=110540;X=[p[0] for p in r];Y=[p[1] for p in r];m=max((max(X)-min(X))*kx,(max(Y)-min(Y))*ky)*.13
    b=(min(X)-m/kx,min(Y)-m/ky,max(X)+m/kx,max(Y)+m/ky);d=json.load(open(R+f'docs/app/m/{s}.json'));ft=(b[2]-b[0])*kx*3.281/d['w']
    asp=((b[2]-b[0])*kx)/((b[3]-b[1])*ky)/(d['w']/d['h'])
    # does the map's own shoreline land on the shoreline we just pulled?
    a=max(d['shore'],key=len);P=np.array(a).reshape(-1,2);lo=b[0]+P[:,0]/(2*d['w'])*(b[2]-b[0]);la=b[3]-P[:,1]/(2*d['h'])*(b[3]-b[1]);M=np.stack([lo*kx,la*ky],1)*3.281
    seg=np.array([(p[0]*kx,p[1]*ky) for h in g for p in h])*3.281;A=[];B=[]
    for h in g:
        q_=np.array([(p[0]*kx,p[1]*ky) for p in h])*3.281;A.append(q_);B.append(np.roll(q_,-1,0))
    A=np.vstack(A);B=np.vstack(B);D=B-A;LL=(D*D).sum(1)+1e-9;e=[]
    for p in M[::max(1,len(M)//250)]:
        t=np.clip(((p-A)*D).sum(1)/LL,0,1);e.append(np.hypot(*(p-A-D*t[:,None]).T).min())
    off=float(np.median(e));p95=float(np.percentile(e,95));out[s]=[round(v,6) for v in b];bad=abs(ft/d['ft']-1)>.01 or abs(asp-1)>.02 or off>4*d['ft']
    print(f"{'BAD' if bad else 'ok '} {s:30} {str(n)[:28]:28} px {d['ft']} ft vs {ft:.2f} aspect {asp:.3f} shoreline off {off:.0f} ft, 95% {p95:.0f}")
HOLD=('bone-creek','cedar-creek','lake-fort-scott')      # nothing new about the March 20 lakes until that derby is over
open(R+'docs/app/geo.js','w').write('/* Where each flat map sits on the earth: west, south, east, north. Built and checked by tools/geo.py. The March 20 derby lakes stay out until that derby is over. */\nconst GEO='+json.dumps({s:b for s,b in out.items() if s not in HOLD},separators=(',',':'))+';\n');print(len(out))
