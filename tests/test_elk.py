import os,re,json,sys
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/';sys.path.insert(0,R+'tools');import elk_page as E
H=open(R+'docs/elk-city/index.html',encoding='utf8').read()
def test_quiet_until_he_says_post_it():
    if E.LIVE:return
    assert 'content="noindex"' in H
    for p in('docs/index.html','docs/lakes/elk-city.html','docs/sitemap.xml','docs/lakes/index.html'):
        if os.path.exists(R+p):assert 'href="../elk-city/' not in open(R+p,encoding='utf8').read() and '/elk-city/<' not in open(R+p,encoding='utf8').read(),p
def test_his_line_is_his():
    assert E.READ=='' and 'class="read"' not in H and 'My read' not in H
def test_twelve_springs_match_the_gauge_file():
    s=E.springs();assert sorted(s)==list(range(2015,2027)) and all(len(a)==153 for a in s.values())
    assert max(s[2019])==66 and max(s[2023])<0 and max(s[2024])==38
    assert len(re.findall(r'data-y="20\d\d"',H))==12
    d=json.loads(re.search(r'const SP=(\{.*?\});',H).group(1))
    for y,(r,_) in d.items():
        a=[]
        for t in r.split():v,_,n=t.partition('x');a+=[int(v)]*int(n or 1)
        assert a==s[int(y)],y
def test_files_are_there():
    for f in('t-elk-flood.png','elk-city-lake.jpg','catfish.jpg'):assert os.path.getsize(R+'docs/elk-city/'+f)>20000
