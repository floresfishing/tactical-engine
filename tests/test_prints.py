"""The print page asks for what's needed, and no money or card is ever typed into this site."""
import os,re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/docs/';rd=lambda p:open(R+p,encoding='utf8').read()
def test_print_page_and_the_free_map_are_there_and_findable():
    s=rd('sitemap.xml')
    for u in('prints/','lakes/council-grove-city.html'):assert s.count('<loc>https://floresfishing.github.io/tactical-engine/'+u+'</loc>')==1
    assert 'Council Grove City Lake Depth Map' in rd('lakes/council-grove-city.html') and 'noindex' not in rd('lakes/council-grove-city.html')+rd('prints/index.html')
def test_no_card_or_password_boxes_and_no_march_lakes():
    h=rd('prints/index.html');assert not re.search(r'type="(password|tel)"|autocomplete="cc-|card number',h,re.I)
    for n in('Bone Creek','Lake Fort Scott','<option>Cedar Creek</option>'):assert n not in h
    assert 'help from AI' in h and 'Kansas Biological Survey' in h and 'CC BY 4.0' in h
