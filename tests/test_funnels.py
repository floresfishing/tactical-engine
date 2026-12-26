"""The free pages lead to the right thing, and the paid list never lands in this public repo."""
import os,re,glob
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/docs/';rd=lambda p:open(p,encoding='utf8').read()
def test_brush_pages_give_a_sample_and_never_the_whole_list():
    F=[f for f in glob.glob(R+'brush/*.html') if os.path.basename(f) not in('index.html','how-to-load.html')];assert len(F)==121
    for f in F:
        s=rd(f);n=int(re.search(r'(\d[\d,]*) public spots',s)[1].replace(',',''));k=rd(R+'brush/free/'+os.path.basename(f)[:-5]+'.gpx').count('<wpt ')
        assert 3<=k<=10 and k<n and s.count('/l/brush-pile-files')==1 and 'brush pile map</h1>' in s,f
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
def test_the_ten_free_maps_are_short_and_linked():
    F=glob.glob(R+'brush/pdf/*.pdf');assert len(F)==10;h=rd(R+'brush/index.html')
    for f in F:assert os.path.getsize(f)<600_000 and h.count('pdf/'+os.path.basename(f))==1,f
    assert 'href="brush/"' in rd(R+'index.html')
def test_temperature_pages_say_what_they_are():
    F=[f for f in glob.glob(R+'temp/*.html') if not f.endswith('index.html')];assert len(F)>1100
    for f in F:
        s=rd(f);assert s.count('/l/first-to-60')==1 and 'computer model' in s and "didn't make or approve" in s,f
        if 'crappie-spawn' not in f:assert "isn't a live reading" in s,f
    for f in F:assert not re.search(r'Bone Creek|Fort Scott',rd(f)),f
def test_under_pages_have_both_maps():
    F=[f for f in glob.glob(R+'under/*.html') if not f.endswith('index.html')];assert len(F)==10
    for f in F:
        n=os.path.basename(f)[:-5];assert rd(f).count('/l/town-under-the-lake')==1 and all(os.path.exists(R+f'under/img/{n}{k}.webp') for k in('','-then','-now')),f
def test_home_page_links_to_all_three():
    h=rd(R+'index.html');assert all(f'href="{x}/"' in h for x in('temp','brush','under'))
