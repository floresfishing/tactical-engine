"""Every lake in the app has a link that drains it, a picture for the link and a picture to send."""
import json,os,re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/';T=open(R+'docs/app/lakes.js').read();L=json.JSONDecoder().raw_decode(T[T.index('const LAKES=')+12:])[0]
def test_every_lake_has_its_link_and_pictures():
    for l in L:
        s=l['s'];h=open(f'{R}docs/drain/{s}.html').read()
        assert f'../app/?lake={s}&amp;dry' in h and f'"../app/?lake={s}&dry"' in h
        assert f'/drain/img/{s}.jpg' in h and os.path.getsize(f'{R}docs/drain/img/{s}.jpg')>15000 and os.path.getsize(f'{R}docs/app/cards/{s}.jpg')>40000
        assert f"{l['d'][0]} feet at the deepest" in h
def test_the_front_link_opens_the_list():
    h=open(R+'docs/drain/index.html').read();assert '"../app/?dry"' in h and os.path.exists(R+'docs/drain/img/front.jpg')
def test_these_pages_stay_out_of_search():
    assert 'drain/' not in open(R+'docs/sitemap.xml').read()
    for f in os.listdir(R+'docs/drain'):
        if f.endswith('.html'):assert 'content="noindex"' in open(R+'docs/drain/'+f).read()
def test_no_page_promises_every_lake():
    for f in os.listdir(R+'docs/drain'):
        if f.endswith('.html'):assert not re.search(r'\b(every|all) (Kansas )?lakes?\b',open(R+'docs/drain/'+f).read(),re.I)
