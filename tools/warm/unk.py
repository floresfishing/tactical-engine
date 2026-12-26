import csv,json,subprocess,math,time
from concurrent.futures import ThreadPoolExecutor
from shapely.geometry import shape,Point
N=json.load(open('names.json'));S=[(f['properties']['STUSAB'],shape(f['geometry'])) for f in json.load(open('states.json'))['features']]
U=[]
for r in csv.DictReader(open('raw/meta.csv')):
    a=float(r['area_m2'])/4046.86;i=r['site_id'].replace('nhdhr_','')
    if a<1500 or (N.get(i,{}).get('gnis_name') or '').strip() or N.get(i,{}).get('ftype') in(361,466,493):continue
    p=Point(float(r['lake_lon_deg']),float(r['lake_lat_deg']));st=[s for s,g in S if g.contains(p)]
    if st:U.append((round(a),p.y,p.x,i,st[0]))
U.sort(reverse=True)
def q(u):
    a,y,x,i,st=u;r=max(.02,.75*math.sqrt(a*4046.86)/111000);R=set()
    for l in (7,13):
        o=subprocess.run(['curl','-s','-m','60',f'https://carto.nationalmap.gov/arcgis/rest/services/geonames/MapServer/{l}/query','-G','--data-urlencode',f'geometry={x-r*1.2},{y-r},{x+r*1.2},{y+r}','-d','geometryType=esriGeometryEnvelope&inSR=4326&outFields=gaz_name,gaz_featureclass&returnGeometry=false&f=json'],capture_output=True,text=True).stdout
        try:R|={(f['attributes']['gaz_name'],f['attributes']['gaz_featureclass'][:4]) for f in json.loads(o).get('features',[]) if f['attributes']['gaz_featureclass'] in('Reservoir','Lake','Bay')}
        except Exception:R.add(('ERR','')) 
    return u,sorted(R,key=lambda t:(t[1]!='Rese',t[0]))[:9]
with ThreadPoolExecutor(5) as ex:
    for u,c in ex.map(q,U):print(u[0],u[4],round(u[1],2),round(u[2],2),u[3],[n+('*' if k=='Rese' else '') for n,k in c])
