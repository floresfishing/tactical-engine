"""Shoreline for each lake from the USGS. Saved once in shore/."""
import json,subprocess,urllib.parse,re,os,sys
from concurrent.futures import ThreadPoolExecutor
L=[x for x in json.load(open('lakes.json')) if x['n']>=25]
def slug(x):return re.sub(r'[^a-z0-9]+','-',(x['l']+' '+x['s']).lower()).strip('-')
def one(x):
    f='shore/'+slug(x)+'.json'
    if os.path.exists(f):return x['l'],'have'
    xs=[p[0] for p in x['pts']];ys=[p[1] for p in x['pts']];g=f'{min(xs)-.01},{min(ys)-.01},{max(xs)+.01},{max(ys)+.01}'
    # only shapes that hold spots: ask by the spots themselves so rivers and ponds nearby stay out
    pts=json.dumps(dict(points=[[p[0],p[1]] for p in x['pts']][::max(1,x['n']//90)],spatialReference=dict(wkid=4326)))
    out=[]
    for layer in (12,9):
        for _ in range(2):
            r=subprocess.run(['curl','-sL','-m','150','https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer/%d/query'%layer,'--data-urlencode','geometry='+pts,'-d','geometryType=esriGeometryMultipoint&inSR=4326&outSR=4326&spatialRel=esriSpatialRelIntersects&where=1%3D1&returnGeometry=true&geometryPrecision=5&f=geojson&distance=60&units=esriSRUnit_Meter','--data-urlencode','outFields=*'],capture_output=True,text=True).stdout
            try:
                j=json.loads(r)
                if 'features' in j:out+=j['features'];break
            except Exception:pass
        if out and layer==12:break
    if out:json.dump(dict(type='FeatureCollection',features=out),open(f,'w'))
    return x['l'],x['s'],len(out)
if __name__=='__main__':
    with ThreadPoolExecutor(5) as ex:
        for r in ex.map(one,L):print(*r,flush=True)
