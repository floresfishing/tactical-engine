"""Puts each lake's limits on the app's lake list, from data/state_limits.py. Run: python3 tools/limits.py site.json
Lakes with a public page keep their own hand-written lines. The other 34 get theirs from the state's two lists. Three lakes are on neither list and get none."""
import json,os,re,subprocess,sys
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));sys.path.insert(0,R+'/data')
import state_limits as S
from public_lakes import PUBLIC,ZEB
NAMES={'crp':'Crappie','wip':'Wiper','str':'Striped bass','blu':'Blue catfish','chn':'Channel catfish','flt':'Flathead'}
def length(l):
    if l=='-':return 'no length limit'
    if l=='1at30':return 'only 1 at 30 inches or longer'
    if l=='28-40':return 'release 28 to 40 inches, only 1 over 40'
    m=re.match(r'(\d+)-(\d+)$',l);return f'slot {m[1]} {m[2]}' if m else f'{l} inches'
def row(s,g):
    """[a day, length, note] for one fish at one lake"""
    c,l,n=S.rule(s)[g];t=length(l)
    if s=='melvern' and g in('wal','sgr','sge'):t+=S.MELVERN
    return [f'{c} a day',t,n]
def bass(s):
    r={g:row(s,g)[:2] for g in('lmb','smb','spb')};st=['5 a day','15 inches'];W={'lmb':'Largemouth','smb':'Smallmouth','spb':'Spotted bass'}
    m=re.match(r'slot (\d+) (\d+)',r['lmb'][1])
    more=[g for g in('smb','spb') if r[g]!=st]
    if m:o=f"Largemouth from {m[1]} to {m[2]} inches go back. You can keep {r['lmb'][0]} that are shorter or longer than that."
    elif r['lmb']==st and not more:return 'Keep 5 a day, 15 inches or longer.'
    else:
        same=[g for g in more if r[g]==r['lmb']];more=[g for g in more if g not in same]
        who=' and '.join(['Largemouth']+[{'smb':'smallmouth','spb':'spotted bass'}[g] for g in same])
        o=f"{who}: keep {r['lmb'][0]}, {r['lmb'][1]} or longer."
    return o+''.join(f" {W[g]}: {r[g][0]}, {r[g][1]}." for g in more)
def rows(s):
    b=S.book(s);n=S.table(s)[1];has=[g for g in S.GROUPS if g in b or g in n];o=[]
    if 'crp' in has:o.append(['Crappie']+row(s,'crp'))
    w=[g for g in('wal','sgr','sge') if g in has];done=[]
    for g in w:
        if g in done:continue
        same=[x for x in w if row(s,x)==row(s,g)];done+=same;nm=[{'wal':'walleye','sgr':'sauger','sge':'saugeye'}[x] for x in same]
        t=nm[0] if len(nm)==1 else ' and '.join(nm) if len(nm)==2 else ', '.join(nm);o.append([t[0].upper()+t[1:]]+row(s,g))
    for g in('wip','str','blu','chn','flt'):
        if g in has:o.append([NAMES[g]]+row(s,g))
    return [x if x[3] else x[:3] for x in o]
def notes(s):
    w=[]
    if s in S.CERT:w.append("You need the state's invasive species certificate to fish or boat here. It's free and takes about five minutes at ksoutdoors.gov/AIS-Certification.")
    if s in S.SUNFISH:w.append(S.SUNSAY)
    if s in S.DRY:w.append('The state says this one goes dry sometimes. Check that it has water before you drive.')
    if s in S.POSTED:w.append("The state fish hatchery uses this water. Read the posted notice there for what you can and can't do.")
    if s in S.FEE:w.append('A local fee may apply here, on top of your state license.')
    if s in S.INSPECT:w.append("The state's rule book says your boat has to be inspected here. Call before you haul.")
    if s in S.ZEBRA:w.append(ZEB)
    return w
def put(l):
    s=l['s']
    if s in PUBLIC:return l
    for k in('b','m','w'):l.pop(k,None)
    if s in S.NEITHER:return l
    l['b']=bass(s);l['m']=rows(s)
    if notes(s):l['w']=notes(s)
    return l
def main(p):
    O=json.load(open(p));O['LAKES']=[put(l) for l in O['LAKES']];f=R+'/docs/app/lakes.js';t=open(f).read()
    A=json.loads(subprocess.run(['node','-e',t+';process.stdout.write(JSON.stringify(LAKES))'],capture_output=True,text=True,check=True).stdout)
    H={l['s']:l for l in O['LAKES']}
    for l in A:
        put(l)
        if l['s'] in PUBLIC:l['b'],l['m']=PUB[l['s']];H[l['s']]['b'],H[l['s']]['m']=PUB[l['s']]
    a=t.index('const LAKES=');b=t.index('];',a)+1
    t=t[:a]+'const LAKES='+json.dumps(A,separators=(',',':'),ensure_ascii=False)+t[b:]
    open(f,'w').write(t);json.dump(O,open(p,'w'),ensure_ascii=False);return A
# lakes with a page of their own: the lines people read there. tests/test_limits.py holds each one to the state's lists.
PUBF=R+'/data/public_limits.json'
PUB=json.load(open(PUBF))
if __name__=='__main__':
    A=main(sys.argv[1]);print(sum('b' in l for l in A),'lakes with limits,',[l['s'] for l in A if 'b' not in l],'on neither list')
