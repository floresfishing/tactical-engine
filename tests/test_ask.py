"""The ten questions page: ten of them, each one answered without a signal, sources on the ones that need it, and the derby lakes keep their temperatures to themselves."""
import re,json,os
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/docs/'
rd=lambda p:open(R+p,encoding='utf8').read()
H=rd('ask/index.html');P=json.loads(re.search(r'window\.PTS=(\{.*\});',rd('ask/pts.js'))[1])
def test_ten_questions_each_with_an_answer():
    q=re.findall(r'<section class="qa" id="([a-z]+)"><h2>(.*?)</h2><p class="big"[^>]*>(.*?)</p>',H);assert len(q)==10 and all(a and b for _,a,b in q)
    for i,_,_ in q:assert f'href="#{i}"' in H
def test_every_lake_in_the_search_can_be_asked_about():
    A=json.loads(re.search(r'window\.ALL=(\[.*?\]);\n',rd('all.js'),re.S)[1]);assert {x[2] for x in A}==set(P)
def test_derby_lakes_have_no_temperatures_here():
    for s in('bone-creek','cedar-creek','lake-fort-scott'):assert f'lakes/{s}.html' not in P
    assert sum(len(v)==4 and re.fullmatch(r'\d\d-\d\d',v[3]) is not None for v in P.values())>1000
def test_claims_carry_a_source_and_nothing_is_for_sale():
    for i in('today','throw','quiet','spawn','rain','baro','color'):
        s=H[H.index(f'id="{i}"'):];s=s[:s.index('</section>')];assert 'class=src' in s,i
    assert not re.search(r'gumroad|affiliate|\$\d',H.split('<footer>')[0],re.I) and '\u2014' not in H
def test_the_pressure_math_is_right():
    # one inch of fresh water is 249.09 pascals, one inch of mercury is 3386.39, so a foot of water is about 0.88 on the barometer
    assert round(12*249.09/3386.39,2)==.88 and '0.88' in H and '249.09' in rd('ask/ask.js')
