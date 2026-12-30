"""The 41 lakes from the state's own sonar maps: the numbers we print are the state's, and the picture matches them."""
import json,os,re
import numpy as np
from PIL import Image
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/';A=R+'docs/app/'
raw=open(A+'lakes.js',encoding='utf8').read();LK=json.JSONDecoder().raw_decode(raw,raw.index('['))[0];M=json.load(open(R+'data/state_lakes.json'));NEW={l['s']:l for l in LK if l.get('src')=='state'}
def test_all_41_are_in_with_every_file():
    assert set(NEW)==set(M) and len(NEW)==41 and [l['i'] for l in LK]==list(range(3,3+len(LK)))
    for s in NEW:
        for f in(f'app/t-{s}.png',f'app/m/{s}.webp',f'app/m/{s}.json',f'app/m/{s}-w.json',f'app/maps/{s}.jpg',f'app/cards/{s}.jpg',f'drain/{s}.html',f'drain/img/{s}.jpg',f'drain/img/{s}-s.webp',f'maps/img/{s}.webp'):assert os.path.getsize(R+'docs/'+f)>(20 if f.endswith('-w.json') else 100),f
def test_the_bottom_matches_the_states_own_average():
    for s,l in NEW.items():
        g=M[s].get('sheet');a=np.array(Image.open(A+f't-{s}.png'))[...,0].astype(float);mean=float(((a[a>0]-20)/2).clip(0).mean())
        if l.get('old'):assert l['d'][3]==0 and 'November 2016' in l['old'];continue      # an older survey than the printed sheet, so none of the sheet's numbers
        if not g:assert l['d'][3]==0;continue
        assert abs(g['acres']*g['mean']/g['vol']-1)<.06,s                                 # the sheet agrees with itself
        assert abs(mean-g['mean'])<1.3 and abs(M[s]['acres']-g['acres'])<max(4,.13*g['acres']),(s,mean,g)
        assert [abs(l['d'][0]-g['max'])<.51,abs(l['d'][1]-g['mean'])<.51,abs(l['d'][2]-g['acres'])<.51]==[True]*3 and str(l['d'][3])==(g['when'][-4:] or '0'),s
def test_council_grove_city_says_you_need_the_certificate():
    assert any('AIS-Certification' in w for l in LK if l['s']=='council-grove-city' for w in l['w']) and 'AIS-Certification' in open(R+'docs/lakes/council-grove-city.html',encoding='utf8').read()
def test_the_bluegill_slot_shows_up():
    k=open(A+'key.js',encoding='utf8').read();assert 'KSUN=["jewell-sfl","miami-sfl"]' in k and 'KSUN.includes(L.s)' in open(A+'catch.js',encoding='utf8').read()
    assert [s for s in NEW if any('6 to 9 inches' in w for w in NEW[s].get('w',[]))]==['jewell-sfl','miami-sfl']
    assert ['Walleye','2 a day','18 inches'] in NEW['shawnee-sfl']['m'] or any(r[1:3]==['2 a day','18 inches'] for r in NEW['shawnee-sfl']['m'] if 'alleye' in r[0])
