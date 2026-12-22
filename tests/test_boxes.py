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
