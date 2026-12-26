import csv,json,time,re,os
from concurrent.futures import ThreadPoolExecutor
import subprocess
M=[r for r in csv.DictReader(open('raw/meta.csv')) if float(r['area_m2'])/4046.86>=400];print(len(M))
def q(ids,layer):
    w="permanent_identifier IN ("+','.join(f"'{i}'" for i in ids)+")"
    for t in range(6):
        o=subprocess.run(['curl','-s','-m','120','https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer/%d/query'%layer,'--data-urlencode','where='+w,'--data-urlencode','outFields=permanent_identifier,gnis_name,gnis_id,ftype,areasqkm','--data-urlencode','returnGeometry=false','--data-urlencode','f=json'],capture_output=True,text=True).stdout
        try:
            j=json.loads(o)
            if 'features' in j:return [f['attributes'] for f in j['features']]
        except Exception:pass
        time.sleep(2+2*t)
    return None
ids=[r['site_id'].replace('nhdhr_','') for r in M];C=[ids[i:i+90] for i in range(0,len(ids),90)];N={}
def go(c):
    r=q(c,12);return r
with ThreadPoolExecutor(4) as ex:
    for k,r in enumerate(ex.map(go,C)):
        if r is None:print('fail',k);continue
        for a in r:
            a={x.lower():y for x,y in a.items()};N[a['permanent_identifier']]=a
json.dump(N,open('names.json','w'));print(len(N),'found',sum(bool((a.get('gnis_name') or '').strip()) for a in N.values()),'named')
