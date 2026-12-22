"""Writes docs/app/key.js: the picture key, the fish and each lake's rules. Run: python3 tools/build_key.py"""
import json,os,sys,subprocess,html
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));sys.path.insert(0,R+'/data')
sys.path.insert(1,R+'/tools');import catch_key as C
from fish_site import credit
def lakes():
    js=open(R+'/docs/app/lakes.js').read()
    return json.loads(subprocess.run(['node','-e',js+';process.stdout.write(JSON.stringify(LAKES.map(l=>({s:l.s,k:l.k,b:l.b,m:l.m}))))'],capture_output=True,text=True,check=True).stdout)
def rules():
    """lake -> rule group -> [a day, length, note]. Only what has been checked for that lake."""
    out={}
    for l in lakes():
        if not l.get('b'):continue
        d={k:list(v) for k,v in C.BASS[l['s']].items()}
        for r in l['m']:
            for g in C.ROW[r[0]]:d[g]=[r[1],r[2],r[3] if len(r)>3 else '']
        if 'crp' in d and not d['crp'][2]:d['crp'][2]=C.STATE['crp'][2]
        for g,v in C.MORE.get(l['s'],{}).items():assert g not in d;d[g]=list(v)
        out[l['s']]=d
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
    open(R+'/docs/app/key.js','w').write('/* Built by tools/build_key.py from data/catch_key.py. Marks: Missouri, Texas, West Virginia, Minnesota and Kansas field guides. Rules: K.A.R. 115-25-14 and KDWP. */\n'
      f'const KEY={J({k:dict(q=v["q"],s=v["s"],a=[list(a) for a in v["a"]]) for k,v in C.STEPS.items()})};\nconst KF={J(F)};\nconst KELSE={J(E)};\nconst KCRED={J(cr)};\nconst KSTATE={J(C.STATE)};\nconst KRULE={J(RU)};\n')
    return F,RU
if __name__=='__main__':
    F,RU=build();print(len(F),'fish,',len(C.STEPS),'questions,',len(RU),'lakes with checked rules,',os.path.getsize(R+'/docs/app/key.js')//1024,'KB')
