"""The app's "What did I catch?" key: no dead ends, no missing pictures, no rule that disagrees with the lake lists, no drawing that isn't approved."""
import json,os,re,subprocess,sys
R=os.path.dirname(os.path.abspath(__file__))
while not os.path.isdir(R+'/docs'):R=os.path.dirname(R)
sys.path[:0]=[R+'/data',R+'/tools']
import catch_key as C
def js(f,names):
    s=open(f'{R}/docs/app/{f}').read();return json.loads(subprocess.run(['node','-e',s+f';process.stdout.write(JSON.stringify([{names}]))'],capture_output=True,text=True,check=True).stdout)
KEY,KF,KRULE,KSTATE,KCRED=js('key.js','KEY,KF,KRULE,KSTATE,KCRED');LAKES,=js('lakes.js','LAKES')
def test_every_answer_goes_somewhere_and_every_fish_is_reached():
    seen,todo=set(),['start']
    while todo:
        for a in KEY[todo.pop()]['a']:
            if a[4]=='else':continue
            if a[4][0]=='=':assert a[4][1:] in KF;seen.add(a[4][1:])
            else:todo.append(a[4])
    assert seen==set(KF)
def test_pictures_exist_and_photos_are_credited():
    for k in KEY.values():
        for a in k['a']:
            assert os.path.exists(f'{R}/docs/{a[2]}'),a[2]
            n=a[2].split('/')[-1][:-5]
            if a[2].startswith('app/key/') and n in C.CRED:assert KCRED[n][2].startswith('https://www.inaturalist.org/photos/')
    for s,f in KF.items():assert os.path.exists(f'{R}/docs/fish/'+('plates/' if 'p' in f else 'img/')+s+'.webp') and os.path.exists(f'{R}/docs/fish/{s}.html')
def test_only_approved_drawings():
    ok={p['s'] for p in json.load(open(R+'/data/plates.json'))}
    assert {s for s,f in KF.items() if 'p' in f}<=ok
    for f in os.listdir(R+'/docs/fish/plates'):
        s=f.replace('-s.webp','').replace('.webp','');assert s in ok or s in('count-blue','count-channel'),f
def test_rules_match_the_lake_lists():
    for l in LAKES:
        if not l.get('b'):assert l['s'] not in KRULE;continue
        for r in l['m']:
            for g in C.ROW[r[0]]:assert KRULE[l['s']][g][:2]==r[1:3],(l['s'],g)
        nums=set(re.findall(r'\d+',l['b']+' '.join(' '.join(map(str,r)) for r in l['m'])))
        for g in('lmb','smb','spb'):
            if g in KRULE[l['s']] and g not in C.MORE.get(l['s'],{}):
                for v in re.findall(r'\d+',KRULE[l['s']][g][0]+KRULE[l['s']][g][1]):assert v in nums,(l['s'],g,v)
def test_statewide_rows_match_the_fish_pages():
    import fish_site as F
    for s,f in C.FISH.items():
        if f['r'] in('no','law'):assert s not in F.KEEP;continue
        d,l,_=C.STATE[f['r']];t=F.KEEP[s] if s!='wiper' else F.KEEP.get('wiper',F.KEEP['striped-bass'])
        assert t.startswith(d.split()[0]+' a day'),(s,t);assert ('inches' in t)==(l!='no length limit'),(s,t,l)
def test_words():
    t=open(R+'/data/catch_key.py').read()
    for bad in('hotspot','honey hole','waypoint','guarantee','—'):assert bad not in t.lower()
