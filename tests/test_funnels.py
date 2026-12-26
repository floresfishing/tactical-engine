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
