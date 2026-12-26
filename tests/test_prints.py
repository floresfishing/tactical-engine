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

def test_every_lake_for_sale_has_one_buy_card_and_its_pictures():
    for s,l in(('council-grove-city','council-grove-city-lake'),('clinton','clinton-lake')):
        u='https://fishflores3.gumroad.com/l/'+l
        assert rd(f'lakes/{s}.html').count(u)==1 and u in rd('prints/index.html')
        for x in('files','s'):assert os.path.exists(R+f'prints/img/{s}-{x}.webp')
    for s in('bone-creek','cedar-creek','lake-fort-scott'):
        p=R+f'lakes/{s}.html';assert not os.path.exists(p) or 'gumroad' not in open(p,encoding='utf8').read()
