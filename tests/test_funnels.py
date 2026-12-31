import json
"""The free pages lead to the right thing, and nothing on them is greedy."""
import os,re,glob
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/docs/';rd=lambda p:open(p,encoding='utf8').read()
def test_every_spot_is_free_on_its_lake_page():
    F=[f for f in glob.glob(R+'brush/*.html') if os.path.basename(f) not in('index.html','how-to-load.html')];assert len(F)==121
    for f in F:
        s=rd(f);n=int(re.search(r'(\d[\d,]*) public spots',s)[1].replace(',',''));b=os.path.basename(f)[:-5]
        assert rd(R+f'brush/free/{b}.gpx').count('<wpt ')==n==s.count('google.com/maps/search/'),f
        assert all(os.path.getsize(R+f'brush/free/{b}{k}')>50 for k in('.usr','-helix.zip')) and s.count('/l/brush-pile-files')==1 and 'Zero is fine' in s and '/l/brush-pile-maps' not in s and 'brush pile map</h1>' in s,f
    G=glob.glob(R+'brush/free/*.gpx');assert len(G)==464 and sum(rd(g).count('<wpt ') for g in G)==14592
    h=rd(R+'brush/index.html');assert all(h.count(f'free/{os.path.basename(g)}')==1 or os.path.exists(R+'brush/'+os.path.basename(g)[:-4]+'.html') for g in G)
def test_held_states_are_not_there():
    for f in glob.glob(R+'brush/*.html'):assert not re.search(r'Missouri|Texas|Kansas\.|, KS',re.sub(r'<footer>.*','',rd(f),flags=re.S)),f
def test_practice_tests_have_ten_questions_and_stay_off_the_fishing_pages():
    F=[f for f in glob.glob(R+'one-test-away/*.html') if not f.endswith('index.html')];assert len(F)==12
    for f in F:
        s=rd(f);assert s.count('class="q"')==10 and s.count(' data-y>')==10 and '/l/one-test-away' in s and 'None of them are real test questions' in s,f
        assert 'site.css' not in s and 'Flores' not in s,f
    for f in ('index.html','lakes/index.html','brush/index.html','about.html'):assert 'one-test-away' not in rd(R+f)
def test_no_address_twice_in_the_sitemap():
    u=re.findall('<loc>(.*?)</loc>',rd(R+'sitemap.xml'));assert len(u)==len(set(u))
def test_the_ten_free_maps_are_whole_and_linked():
    F=glob.glob(R+'brush/pdf/*.pdf');assert len(F)==10;h=rd(R+'brush/index.html')
    for f in F:assert 300_000<os.path.getsize(f)<3_500_000 and h.count('pdf/'+os.path.basename(f))==1,f
    assert 'href="brush/"' in rd(R+'index.html')
def test_temperature_pages_say_what_they_are():
    F=[f for f in glob.glob(R+'temp/*.html') if not f.endswith('index.html')];assert len(F)>1100
    for f in F:
        s=rd(f);assert ('gumroad' in s)==('crappie-spawn' in f) and re.search(r'\.\./books/[a-z-]+\.pdf',s) and 'computer model' in s and "didn't make or approve" in s,f
        if 'crappie-spawn' not in f:assert "isn't a live reading" in s,f
    for f in F:assert not re.search(r'Bone Creek|Fort Scott',rd(f)),f
def test_under_pages_have_both_maps():
    F=[f for f in glob.glob(R+'under/*.html') if not f.endswith('index.html')];assert len(F)==10
    for f in F:
        n=os.path.basename(f)[:-5];assert 'gumroad' not in rd(f) and all(os.path.exists(R+f'under/img/{n}{k}.webp') for k in('','-then','-now')),f
def test_home_page_links_to_all_three():
    h=rd(R+'index.html');assert all(f'href="{x}/"' in h for x in('temp','brush','under'))
def test_one_search_finds_every_lake():
    A=json.loads(re.search(r'window\.ALL=(\[\[.*?\]\]);',rd(R+'all.js'))[1]);assert len(A)>1200 and sum(x[3]=='k' for x in A)==96
    assert len({(x[0],x[1]) for x in A})==len(A) and len({x[2] for x in A})==len(A)
    for x in A:
        f=x[2].split('?')[0];assert os.path.exists(R+f+('index.html' if f.endswith('/') else '')),x
        if x[3]!='k':assert 'id="rn"' in rd(R+x[2]) and '../now.js' in rd(R+x[2]),x
    for f in('index.html','lakes/index.html'):assert rd(R+f).count('class="fnd"')==1 and ('today.js' if f=='index.html' else 'find.js') in rd(R+f)
def test_top_links_go_to_the_same_lake():
    assert '../brush/' not in rd(R+'temp/lake-murray-oklahoma.html') and '../brush/lake-murray.html' in rd(R+'temp/lake-murray-south-carolina.html')
    assert '../under/' not in rd(R+'temp/douglas-lake-michigan.html') and '../under/douglas-lake.html' in rd(R+'temp/douglas-lake-tennessee.html')
def test_the_lake_list_has_no_spots_and_no_march_lakes():
    s=rd(R+'../data/lake_points.json');assert not re.search(r'Bone Creek|Fort Scott|Cedar Creek Lake.{0,20}KS',s);assert all(len(str(q).split('.')[-1])<=3 for v in json.loads(s).values() for q in v['p'])
def test_the_money_stays_quiet():
    """December 26 he said no buy boxes. December 29 he said yes to one free-or-tip card and seven crappie cards, on the crappie state pages, /temp/ and /brush/ only. The lake pages stay clean."""
    for f in glob.glob(R+'**/*.html',recursive=True):
        p=os.path.relpath(f,R)
        if p.startswith('one-test-away/'):continue
        s=rd(f);money=p in('temp/index.html','brush/index.html') or p.startswith('temp/crappie-spawn-');assert s.count('gumroad.com/l/')<=1 and 'class="sale"><h2' not in s,f
        assert ('amazon.com/dp/' in s)==(money or p=='gear.html'),f
        if money:assert len(set(re.findall(r'data-asin="(\w+)"',s)))==7==s.count('data-track="amazon"') and s.index('I earn from qualifying purchases')<s.index('amazon.com/dp/'),f
def test_the_state_books_are_free_and_all_there():
    B={os.path.basename(x) for x in glob.glob(R+'books/*')};assert len(B)==48 and 'every-lake.xlsx' in B and 'south-carolina.pdf' in B
    for f in glob.glob(R+'temp/*.html'):
        for b in re.findall(r'\.\./books/([a-z.-]+)"',rd(f)):assert b in B,(f,b)
def test_every_lake_page_checks_for_weather_warnings():
    for f in glob.glob(R+'lakes/*.html')+glob.glob(R+'temp/lake-*.html'):
        if f.endswith('index.html'):continue
        s=rd(f);assert 'class="al" data-p="' in s and 'warn.js' in s,f
