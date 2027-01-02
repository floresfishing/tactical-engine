"""The newsletter signup and the note box are where Ernesto asked for them, once each."""
import glob,os,re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/docs/';rd=lambda p:open(R+p).read()
SIGN='data-beehiiv-form="e8c8204e-b969-4e64-a59d-91cb78966f60"';NOTE='<form class="tell">'
def pages(*g):return [os.path.relpath(p,R) for x in g for p in glob.glob(R+x)]
def test_signup_is_on_the_hub_drain_lake_and_fish_pages():
    P=pages('index.html','drain/*.html','lakes/*.html','fish/*.html','water/*.html','science/*.html','best/*.html','about.html');assert len(P)>240
    for p in P:assert rd(p).count(SIGN)==1,p
def test_note_box_is_on_the_hub_drain_lake_and_catch_pages():
    for p in pages('index.html','drain/*.html','lakes/*.html')+['fish/what-did-i-catch.html']:
        h=rd(p);assert h.count(NOTE)==1 and h.count('tell.js')==1,p
        assert "Still dialing this in." in h and "what's missing, what looks off, or what would make it more useful" in h,p
    a=rd('app/catch.js');assert 'Still dialing this in.' in a and 'c==="start"' in a and '../tell.js' in rd('app/index.html') and '"../tell.js"' in rd('app/sw.js')
def test_his_address_is_not_sitting_in_the_open():
    for p in pages('*.html','*.js','*/*.html','app/*.js'):assert not re.search(r'[\w.]+@gmail\.com',rd(p)),p
def test_a_draining_lake_tells_its_page_which_lake():
    a=rd('app/app.js');assert 'parent.postMessage({ff:' in a and 'target:"_top"' in a and 'e.origin!==location.origin' in rd('drain/perry.html')
def test_a_note_goes_to_his_form_with_the_right_field_numbers():
    t=rd('tell.js');assert 'docs.google.com/forms/d/e/1FAIpQLSdDJ8_zerZGUayUtvRAv4qAaNv_2I5Va8frgKxMoI3hVfnl6w/formResponse' in t and 'formsubmit' not in t
    for n in ('entry.1737491918":t','entry.1480165440":f.elements.who','entry.920478583":document.title'):assert n in t,n

def test_catch_page_has_the_signup_right_above_the_note_box():
    a=rd('app/catch.js');assert '?SIGN+TELL:' in a and 'subscribe-forms.beehiiv.com/v3/forms/' in a and 'e8c8204e-b969-4e64-a59d-91cb78966f60' in a
    assert '.sgb:has(iframe) .btn{display:none}' in rd('app/index.html')
def test_google_can_find_everything():
    import json,re
    r=rd('robots.txt');assert set(re.findall(r'Disallow: (.*)',r))=={'/*.gpx$','/*.usr$','/*-helix.zip$'} and 'Sitemap: https://fishflores.com/sitemap.xml' in r
    g=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',rd('index.html'),re.S).group(1))['@graph'];o=[x for x in g if x['@type']=='Organization'][0]
    assert o['name']=='Flores Fishing' and 'fishflores3' in o['alternateName'] and o['areaServed']['name']=='Kansas' and len(o['sameAs'])==5
    assert [x for x in g if x['@type']=='Person'][0]['name']=='Ernesto Flores'

def test_the_lake_is_the_subject_not_ernesto():
    """He asked for this on December 23, 2026: no attention on himself. What he used to do for a living gets one line, on the About page."""
    P=pages('*.html','*/*.html')
    for p in P:
        if p in('about.html','work.html','grand/index.html'):continue
        h=rd(p);assert 'former fisheries biologist' not in h.lower() and 'used to be a fisheries' not in h and "I'm Ernesto" not in h,p
    assert 'fisheries biologist' not in rd('app/app.js') and 'fisheries biologist' not in rd('about.html')
    for p in pages('drain/*.html','lakes/*.html','fish/index.html','water/*.html','science/*.html','best/*.html'):
        h=rd(p);assert 'A free place to learn how Kansas lakes' in h[h.index('<body'):h.index('<footer')],p

def test_kka_is_always_a_link_to_them():
    import re
    for p in pages('index.html','about.html','lakes/*.html'):
        h=rd(p);b=re.sub(r'<(script|style)[^>]*>.*?</\1>','',h[h.index('<body'):],flags=re.S)
        assert b.count('Kansas Kayak Anglers')==b.count('<a href="https://www.kansaskayakanglers.com/">Kansas Kayak Anglers</a>'),p

def test_level_in_the_title_only_where_there_is_a_gauge():
    import json,re
    P=json.load(open(R+'../data/lake_points.json',encoding='utf8'))
    for k,v in P.items():
        if k.startswith('temp/'):assert ('Water Level Today' in re.search('<title>([^<]*)',rd(k+'.html'))[1])==bool(v['g']),k

def test_about_is_about_the_lakes():
    h=rd('about.html')
    for w in('No spots.','Nobody','My call goes out'):assert w not in h.split('<footer')[0].replace("Nobody's private spots",''),w
