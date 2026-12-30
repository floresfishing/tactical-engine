"""What you can keep: every line in the app and on a lake page has to match the state's two lists (data/state_limits.py)."""
import json,os,re,subprocess,sys
R=os.path.dirname(os.path.abspath(__file__))
while not os.path.isdir(R+'/docs'):R=os.path.dirname(R)
sys.path[:0]=[R+'/data',R+'/tools']
import state_limits as S,limits as T,catch_key as C
from public_lakes import PUBLIC
from lock import LOCK
PUBLIC=[s for s in PUBLIC if s not in LOCK]
def js(f,names):
    s=open(f'{R}/docs/app/{f}').read();return json.loads(subprocess.run(['node','-e',s+f';process.stdout.write(JSON.stringify([{names}]))'],capture_output=True,text=True,check=True).stdout)
TAB={k:v for k,v in S.TABLE.items() if k not in LOCK}
LAKES,=js('lakes.js','LAKES');KRULE,KSTATE=js('key.js','KRULE,KSTATE');BY={l['s']:l for l in LAKES}
def test_every_lake_is_on_the_lists_or_says_it_is_not():
    assert set(BY)==(set(S.TABLE)|set(S.NEITHER))-set(LOCK) and len(BY)==96
    for s in S.NEITHER:assert 'b' not in BY[s] and s not in KRULE
    for s in set(S.TABLE)-set(LOCK):assert BY[s]['b'] and BY[s]['m'],s
def test_the_two_lists_only_differ_where_we_say_so():
    assert {s:S.differ(s) for s in S.TABLE if S.differ(s)}=={'bone-creek':['lmb','sge'],'garnett-north':['smb'],'shawnee-sfl':['wal'],'sterling-city':['sge'],'lovewell':['crp']}
def big(l):return 0 if l=='-' or 'at' in l else int(l.split('-')[-1])
def test_a_rule_is_never_looser_than_either_list():
    for s in S.TABLE:
        t,b=S.table(s)[0],S.book(s)
        for g,(c,l,n) in S.rule(s).items():
            for L in(t,b):
                if g in L:assert c<=L[g][0] and big(l)>=big(L[g][1]),(s,g)
def test_the_rows_people_read():
    for s in TAB:
        seen=set()
        for r in BY[s]['m']:
            for g in C.ROW[r[0]]:
                w=T.row(s,g);assert r[1:3]==w[:2],(s,r,w);seen.add(g)
                if w[2]:assert len(r)>3 or g=='lmb',(s,r)
        for g in S.table(s)[1]-{'lmb','smb','spb'}:assert g in seen,(s,g,'is on the state table and not on ours')
def test_the_bass_line():
    for s in TAB:
        b=BY[s]['b'];ln=T.row(s,'lmb');rows={g:r for r in BY[s]['m'] for g in C.ROW[r[0]]}
        assert ln[0] in b,(s,b)
        for n in re.findall(r'\d+',ln[1]):assert n in re.findall(r'\d+',b),(s,b,ln)
        for g,w in(('smb','mallmouth'),('spb','potted')):
            r=T.row(s,g)
            if r[:2]!=C.STATE[g][:2] and g not in rows:
                assert w in b and r[0] in b,(s,g,b)
                for n in re.findall(r'\d+',r[1]):assert n in re.findall(r'\d+',b),(s,g,b)
        if s not in PUBLIC:assert b==T.bass(s)
def test_the_app_card_uses_the_same_rules():
    for s in TAB:
        for g in S.GROUPS:
            w=T.row(s,g);k=KRULE[s].get(g) or KSTATE[g];assert k[:2]==w[:2],(s,g)
            if w[2]:assert k[2]==w[2]
def test_no_dead_state_links():
    bad=re.compile(r'https://(?:www\.)?ksoutdoors\.gov/(?:Fishing/|content/)|ksoutdoors\.com|kdwpt\.ks\.gov')
    for d,_,fs in os.walk(R+'/docs'):
        for f in fs:
            if f.endswith(('.html','.js','.xml')):assert not bad.search(open(os.path.join(d,f),encoding='utf8').read()),f

def test_no_rank_is_bigger_than_the_list_it_is_on():
    """December 29, 2026: three lakes came off and the app said Wilson was number 57 of 54."""
    W,S=js('water.js','WATER')[0],js('lakes.js','SAMPLE')[0];n=len(W);assert all(v[2]<=n and v[3]<=n for v in W.values())
    import glob
    for p in glob.glob(f'{R}/docs/lakes/*.html'):
        t=open(p,encoding='utf8').read();assert not re.search(r'\b(?:of|all|the) 57\b',t),p
        for a,b in re.findall(r'number (\d+) of (\d+)',t)+re.findall(r'<td>(\d+) of (\d+)</td>',t):assert int(a)<=int(b) and int(b) in{n}|{len(v) for v in S.values()},(p,a,b)
def test_wyandotte_says_the_county_permit_is_gone_in_2027():
    t=open(f'{R}/docs/lakes/wyandotte-county.html',encoding='utf8').read();assert 'Starting January 1, 2027' in t and 'You need a local permit' not in t and any('Starting January 1, 2027' in w for w in BY['wyandotte-county']['w'])
