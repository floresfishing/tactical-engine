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
            f=os.path.normpath(os.path.join(R if u[0]=='/' else d,u.lstrip('/').split('#')[0].split('?')[0]));assert os.path.exists(f),(p,u)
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
    assert len(lakes) >= 96
    for x in lakes:
        assert "." not in str(x.get("src", "")), x["s"]
        assert (app / f"t-{x['s']}.png").stat().st_size > 1000, x["s"]


def test_every_lake_has_the_new_map_and_a_way_back():
    """The flat map, the bottom bar and the one Back button in the app."""
    import json, pathlib
    app = pathlib.Path(__file__).resolve().parent.parent / "docs" / "app"
    raw = (app / "lakes.js").read_text()
    for x in json.JSONDecoder().raw_decode(raw, raw.index("["))[0]:
        assert (app / "m" / f"{x['s']}.webp").stat().st_size > 20000, x["s"]
        d = json.loads((app / "m" / f"{x['s']}.json").read_text())
        assert d["shore"] and d["w"] > 300 and d["h"] > 300, x["s"]
    page = (app / "index.html").read_text()
    assert page.count('<div class="hd"><button class="bk">') == 7 and 'class="x"' not in page
    for t in ("lake", "info", "catch"):
        assert f'data-t="{t}"' in page
    js = (app / "app.js").read_text()
    assert "showModal" not in js and "popstate" in js and '"map.js"' in (app / "sw.js").read_text()


def test_the_march_lakes_are_nowhere():
    """The whole site goes through tools/audit_site.py: locked lakes, broken letters, dead links, Clarity, Amazon's rules."""
    import pathlib, sys
    r = pathlib.Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(r / "tools"))
    import audit_site
    assert audit_site.audit(r / "docs") == 0


def test_the_same_bar_is_on_every_page():
    import pathlib
    docs = pathlib.Path(__file__).resolve().parent.parent / "docs"
    skip = {"app/index.html", "find.html", "work.html", "grand/index.html","embed/index.html","google8457d76409092be2.html"}
    n = 0
    for f in docs.rglob("*.html"):
        rel = f.relative_to(docs).as_posix()
        if rel in skip or rel.startswith("one-test-away/"):   # the job tests have their own look
            continue
        s = f.read_text(encoding="utf8")
        assert s.count('<nav class="tb"') == 1, rel
        for h in ("", "lakes/", "temp/", "maps/"):
            assert f'href="/{h}"' in s[s.index('<nav class="tb"'):], (rel, h)
        n += 1
    assert n > 200


def test_every_lake_has_a_map_to_save_except_the_march_ones():
    import json, pathlib, re
    from PIL import Image
    app = pathlib.Path(__file__).resolve().parent.parent / "docs" / "app"
    raw = (app / "lakes.js").read_text(encoding="utf8")
    lakes = json.JSONDecoder().raw_decode(raw, raw.index("["))[0]
    js = (app / "app.js").read_text(encoding="utf8")
    hold = set(json.loads(re.search(r"HOLD=(\[[^\]]*\])", js).group(1)))
    assert hold == set()
    for x in lakes:
        f = app / "maps" / (x["s"] + ".jpg")
        assert f.exists() != (x["s"] in hold), x["s"]
        if f.exists():
            assert Image.open(f).size == (1080, 1350), x["s"]


def test_the_maps_page_has_every_lake():
    import json, pathlib, re
    docs = pathlib.Path(__file__).resolve().parent.parent / "docs"
    raw = (docs / "app" / "lakes.js").read_text(encoding="utf8")
    lakes = json.JSONDecoder().raw_decode(raw, raw.index("["))[0]
    s = (docs / "maps" / "index.html").read_text(encoding="utf8")
    for x in lakes:
        assert f'href="../app/?lake={x["s"]}&amp;map"' in s, x["s"]
    for src in re.findall(r'<img src="([^"]+)"', s):
        assert (docs / "maps" / src).resolve().exists(), src
    assert (docs / "maps" / "card.jpg").exists()


def test_the_halfway_number_is_the_same_everywhere():
    """The clips, the app and the front page all say how far a lake drops before about half of it is dry."""
    import json, pathlib, re
    docs = pathlib.Path(__file__).resolve().parent.parent / "docs"
    half = json.loads((docs / "app" / "half.json").read_text())
    js = (docs / "app" / "app.js").read_text(encoding="utf8")
    assert json.loads(re.search(r"const HALF=(\{.*?\});", js).group(1)) == half
    for s in ("bone-creek", "cedar-creek", "lake-fort-scott"):
        assert s not in half
    # the lake pages worked it out from the survey itself, so they are the ones to match
    seen = 0
    for page in (docs / "lakes").glob("*.html"):
        m = re.search(r"Half of it is about (\d+) feet deep or less", page.read_text(encoding="utf8"))
        if m and page.stem in half:
            assert int(m.group(1)) == half[page.stem], page.stem
            seen += 1
    assert seen >= 15


def test_the_midnight_water_look_is_on_every_page_and_home_opens():
    """Ernesto, December 29, 2026, 11:43 PM: calm like a weather app. Midnight blue, frosted cards, water blue. The olive and yellow from December 27 are gone."""
    import pathlib, re
    docs = pathlib.Path(__file__).resolve().parent.parent / "docs"
    home = (docs / "index.html").read_text(encoding="utf8")
    assert "<!--home-->" in home and 'id="tdy"' in home and home.count('class="chips"') == 1 and home.index('id="hl"') < home.index('class="fnd"') < home.index('id="how"') < home.index('id="aft"') < home.index('id="out"') < home.index('class="rows"') < home.index('class="chips"')
    for u in re.findall(r'(?:href|src|srcset)="([^"#:]+?)(?:[?#][^"]*)?"', home):
        u = u.lstrip("/"); assert (docs / u / "index.html").exists() or (docs / u).is_file(), u
    css = (docs / "site.css").read_text(encoding="utf8")
    assert "linear-gradient(180deg,#06101E 0%,#0C1E35 55%,#071324 100%)" in css and "blur(18px) saturate(160%)" in css and "rgba(7,17,31,.78)" in css
    v = set()
    for f in docs.rglob("*.html"):
        if "one-test-away" in str(f) or f.name.startswith("google"):
            continue
        t = f.read_text(encoding="utf8")
        assert not re.search(r"#10110d|#1d1f18|#ffd21f|#14130a|Helvetica Neue", t, re.I), f
        v |= set(re.findall(r'site\.css([^"]*)"', t))
    assert len(v) == 1 and re.fullmatch(r"\?v=\d+", v.pop()) and not re.search(r"#10110d|#ffd21f|Helvetica", css, re.I)
    for p in ("temp", "brush"):
        t = (docs / p / "index.html").read_text(encoding="utf8"); assert 'summary>Browse all' in t and t.index("<details") < t.index('class="st"'), p


def test_the_slider_drains_every_lake_but_the_three_in_march():
    app = rd("app/app.js")
    page = rd("app/index.html")
    lake = rd("app/lake3d.js")
    assert page.count('id="wat"') == 1 and page.count('id="sl"') == 1
    ids = re.findall(r'\bid="([^"]+)"', page)
    assert len(ids) == len(set(ids)), "two things on the page share a name"
    assert "const HOLD=[]" in app
    assert 'SL.hidden=$("stp").hidden=!gl3||HOLD.includes(L.s)' in app          # no stopping at any depth on those until the derby is over
    assert "if(k>.03);else if(opt.mix" in lake                   # no fish in the last pool: that would read as a spot


def test_the_land_is_drawn_at_its_real_height():
    """He stood at Banner Creek and the hills didn't look like that: the land had been stretched along with the bottom."""
    j = rd("app/lake3d.js")
    assert "xl=1/(S*Math.sqrt(l.d[2]*43560/nl))" in j and "e[i]*xl+ex*.35" in j
    assert "Math.log(1+f/9)" not in j


def test_the_slider_says_what_it_is_for():
    """Biting at 12 feet? The edge of the water, 12 feet down, is everywhere that deep. Counted from today's level."""
    a, h = rd("app/app.js"), rd("app/index.html")
    assert "and see everywhere that deep." in a and "Everywhere on the gold line is" in a and "st.L0-st.L" in a
    assert "gold:!HOLD.includes(L.s)" in a and "function trace(m,lv)" in rd("app/lake3d.js")
    assert 'id="why"' in h and '$("why").hidden=!gl3||HOLD.includes(L.s)' in a
