"""Writes docs/app/key.js: the picture key, the fish and each lake's rules. Run: python3 tools/build_key.py"""
import json,os,sys,html
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));sys.path.insert(0,R+'/data')
sys.path.insert(1,R+'/tools');import catch_key as C,state_limits as S,limits as T
from fish_site import credit
def rules():
    """lake -> fish -> [a day, length, note], only where a lake differs from the statewide rule. A lake that isn't here is on neither of the state's lists."""
    out={}
    for s in S.TABLE:
        d={}
        for g in S.GROUPS:
            r=T.row(s,g)
            if r[:2]==C.STATE[g][:2] and not r[2]:continue
            if g=='crp' and not r[2]:r[2]=C.STATE['crp'][2]
            d[g]=r
        out[s]=d
    return out
def data():
    pins={p['s']:p['p'] for p in json.load(open(R+'/data/plates.json'))}
    at={x['s']:x for x in json.load(open(R+'/data/fish_atlas.json'))['fish']};F={}
    for s,f in C.FISH.items():
        x=dict(n=f['n'],r=f['r'])
        if f.get('k'):x['k']=f['k']
        if s in pins:x['p']=pins[s]
        else:x['m']=f['m'];x['c']=credit(at[s]['ph'],lambda v:html.escape(str(v),quote=True))
        if f.get('x'):x['x']=f['x']
        F[s]=x
    E=[[s,at[s]['c']] for s in C.ELSE];assert all(at[s]['ph'] for s in C.ELSE)
    cr={k:[a,{'cc-by':'CC BY 4.0','cc-by-sa':'CC BY-SA 4.0','cc0':'CC0'}[l],C.I+str(i)] for k,(a,l,i) in C.CRED.items()}
    return F,E,cr,rules()
def build():
    F,E,cr,RU=data();J=lambda x:json.dumps(x,separators=(',',':'),ensure_ascii=False)
    for s in C.STEPS.values():
        for a in s['a']:
            assert os.path.exists(R+'/docs/'+a[2]),a[2]
            assert a[4]=='else' or (a[4][0]=='=' and a[4][1:] in F) or a[4] in C.STEPS,a[4]
    open(R+'/docs/app/key.js','w').write('/* Built by tools/build_key.py from data/catch_key.py. Marks: Missouri, Texas, West Virginia, Minnesota and Kansas field guides. Rules: K.A.R. 115-25-14, the Kansas special limits table and 2026 rule book. */\n'
      f'const KEY={J({k:dict(q=v["q"],s=v["s"],a=[list(a) for a in v["a"]]) for k,v in C.STEPS.items()})};\nconst KF={J(F)};\nconst KELSE={J(E)};\nconst KCRED={J(cr)};\nconst KSTATE={J(C.STATE)};\nconst KRULE={J(RU)};\nconst KSUN={J(sorted(S.SUNFISH))};\n')
    return F,RU
if __name__=='__main__':
    F,RU=build();print(len(F),'fish,',len(C.STEPS),'questions,',len(RU),'lakes on the state lists,',os.path.getsize(R+'/docs/app/key.js')//1024,'KB')
