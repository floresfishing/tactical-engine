"""Nothing's for sale on the fishing pages. The maps are free (Ernesto, December 27, 2026)."""
import glob,os,re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/docs/';rd=lambda p:open(R+p,encoding='utf8').read()
def test_the_free_map_is_there_and_the_old_print_page_sends_you_to_the_maps():
    s=rd('sitemap.xml');assert '/prints/' not in s and s.count('<loc>https://floresfishing.github.io/tactical-engine/lakes/council-grove-city.html</loc>')==1
    h=rd('prints/index.html');assert 'url=../maps/' in h and 'noindex' in h
def test_no_map_has_a_price_on_it_anywhere():
    for f in glob.glob(R+'**/*.html',recursive=True)+glob.glob(R+'**/*.js',recursive=True):
        if '/one-test-away/' in f:continue
        s=open(f,encoding='utf8').read();assert not re.search(r'href="[^"]*prints/',s),f
        for u in re.findall(r'gumroad\.com/l/([a-z0-9-]+)',s):assert u=='brush-pile-files' and '$0 is fine' in s,f
        assert not re.search(r'print file|on your wall|\$15\b|\$59\b',s),f
