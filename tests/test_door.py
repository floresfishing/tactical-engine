"""The two pages he sends a company: Grand Lake, and the page about him."""
import os,re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/docs/'
rd=lambda p:open(R+p,encoding='utf8').read()
def test_only_people_with_the_link():
    m=rd('sitemap.xml')
    for p in('work.html','grand/index.html'):assert 'content="noindex"' in rd(p),p
    assert 'work.html' not in m and 'grand/' not in m
def test_no_box_meant_for_him():assert 'Your words go here' not in rd('grand/index.html')
def test_words():
    for p in('work.html','grand/index.html'):
        t=re.sub(r'<style.*?</style>|<script.*?</script>|<footer.*?</footer>|<[^>]+>',' ',rd(p),flags=re.S)
        assert not re.search('[\u2013\u2014]',t),p
        for x in('KKA','Kayak Anglers','LiveScope','sonar expert','The Attempt'):assert x not in t,(p,x)
def test_pictures_exist():
    for p in('work.html','grand/index.html'):
        d=os.path.dirname(R+p)
        for u in re.findall(r'(?:src|href)="((?!https?:|mailto:|tel:|#|data:)[^"]+)"',rd(p)):
            f=os.path.normpath(os.path.join(d,u.split('#')[0].split('?')[0]));assert os.path.exists(f),(p,u)
    assert os.path.exists(R+'grand/t-grand.png') and os.path.exists(R+'grand/grand-lake.jpg')
def test_olathe_has_its_own_name():assert 'New Olathe' not in rd('app/lakes.js') and 'Lake Olathe with the water let out' in rd('drain/new-olathe.html')


def test_every_lake_opens_its_own_picture():
    """A lake's "src" says where its level comes from. It was once read as the picture's name, and no lake drew for a day."""
    import json, pathlib, re
    app = pathlib.Path(__file__).resolve().parent.parent / "docs" / "app"
    js = (app / "lake3d.js").read_text()
    line = re.search(r"im\.src=([^;]+);", js).group(1)
    assert line == r'/\./.test(l.src||"")?l.src:"t-"+l.s+".png"'
    raw = (app / "lakes.js").read_text()
    lakes = json.JSONDecoder().raw_decode(raw, raw.index("["))[0]
    assert len(lakes) >= 58
    for x in lakes:
        assert "." not in str(x.get("src", "")), x["s"]
        assert (app / f"t-{x['s']}.png").stat().st_size > 1000, x["s"]
