import json,subprocess,urllib.parse,re,os,time,sys
from concurrent.futures import ThreadPoolExecutor
from shapely.geometry import shape,box
from shapely.ops import unary_union
from shapely import make_valid
C='''Kentucky Lake|Kentucky|-88.1,36.7|1944
Lake Barkley|Barkley|-87.95,36.8|1965
Norris Lake|Norris|-83.95,36.3|1936
Guntersville Lake|Guntersville|-86.2,34.5|1939
Douglas Lake|Douglas|-83.4,35.98|1943
Cherokee Lake|Cherokee|-83.35,36.25|1941
Watts Bar Lake|Watts Bar|-84.7,35.75|1942
Chickamauga Lake|Chickamauga|-85.1,35.3|1940
Pickwick Lake|Pickwick|-88.1,34.95|1938
Fontana Lake|Fontana|-83.7,35.43|1944
Dale Hollow Lake|Dale Hollow|-85.3,36.6|1943
Center Hill Lake|Center Hill|-85.75,36.03|1948
Lake Cumberland|Cumberland|-84.95,36.93|1950
Lake Norman|Norman|-80.93,35.55|1962
Lake Hartwell|Hartwell|-82.9,34.5|1960
Lake Keowee|Keowee|-82.9,34.8|1970
Lake Jocassee|Jocassee|-82.95,34.99|1973
Smith Mountain Lake|Smith Mountain|-79.65,37.08|1963
Raystown Lake|Raystown|-78.05,40.38|1973
Beaver Lake|Beaver|-93.95,36.32|1964
Table Rock Lake|Table Rock|-93.45,36.58|1958
Bull Shoals Lake|Bull Shoals|-92.75,36.45|1951
Norfork Lake|Norfork|-92.2,36.35|1943
Greers Ferry Lake|Greers Ferry|-92.15,35.53|1962
Lake Ouachita|Ouachita|-93.3,34.6|1952
Lake of the Ozarks|Ozarks|-92.8,38.15|1931
Truman Lake|Truman|-93.5,38.25|1977
Stockton Lake|Stockton|-93.75,37.65|1969
Tuttle Creek Lake|Tuttle Creek|-96.65,39.4|1961
Milford Lake|Milford|-96.95,39.2|1965
Perry Lake|Perry|-95.45,39.2|1966
Clinton Lake|Clinton|-95.4,38.92|1977
El Dorado Lake|El Dorado|-96.8,37.87|1980
Wilson Lake|Wilson|-98.55,38.95|1964
Lake Texoma|Texoma|-96.7,33.9|1943
Lake Eufaula OK|Eufaula|-95.45,35.25|1963
Grand Lake OK|Cherokees|-94.85,36.6|1940
Tenkiller Lake|Tenkiller|-94.95,35.7|1952
Oologah Lake|Oologah|-95.6,36.55|1963
Canyon Lake TX|Canyon|-98.25,29.88|1964
Lake Travis|Travis|-98.0,30.43|1940
Toledo Bend|Toledo Bend|-93.7,31.5|1966
Lake Conroe|Conroe|-95.6,30.45|1972
Lake Red Rock|Red Rock|-93.05,41.43|1968
Folsom Lake|Folsom|-121.1,38.75|1955
Shasta Lake|Shasta|-122.35,40.78|1943
Lake Berryessa|Berryessa|-122.23,38.58|1956
Lake Mead|Mead|-114.4,36.15|1935
Lake Lanier|Lanier|-83.95,34.28|1956
Allatoona Lake|Allatoona|-84.65,34.15|1949
Clarks Hill Lake|Thurmond|-82.35,33.8|1951
Lake Murray|Murray|-81.35,34.08|1929
Smith Lake AL|Smith|-87.1,34.03|1960
Lake Martin|Martin|-85.9,32.8|1926
Quabbin Reservoir|Quabbin|-72.33,42.38|1938
Lake Wallenpaupack|Wallenpaupack|-75.23,41.42|1925
Candlewood Lake|Candlewood|-73.45,41.5|1927'''
C=[l.split('|') for l in C.split('\n')]
def curl(u,d=None):
    for t in range(5):
        a=['curl','-sL','-m','120',u]
        for k,v in (d or {}).items():a+=['--data-urlencode',f'{k}={v}']
        if d and 'tnmaccess' in u:a.insert(1,'-G')
        try:return json.loads(subprocess.run(a,capture_output=True,text=True).stdout)
        except Exception:time.sleep(2+2*t)
    return {}
def go(c):
    n,k,p,y=c;y=int(y);sl=re.sub(r'\W+','-',n.lower());f=f'poly/{sl}.json';x0,y0=map(float,p.split(','))
    if not os.path.exists(f):
        g=box(x0-.45,y0-.35,x0+.45,y0+.35).bounds
        fs=[]
        for layer in (12,9):
            j=curl(f'https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer/{layer}/query',dict(where=f"gnis_name LIKE '%{k}%'",geometry=','.join(map(str,g)),geometryType='esriGeometryEnvelope',inSR=4326,outSR=4326,spatialRel='esriSpatialRelIntersects',returnGeometry='true',geometryPrecision=5,outFields='gnis_name,areasqkm',f='geojson'))
            fs=[q for q in j.get('features',[]) if q.get('geometry') and (q['properties'].get('areasqkm') or q['properties'].get('AREASQKM') or 0)>2]
            if fs:break
        json.dump(dict(type='FeatureCollection',features=fs),open(f,'w'))
    fs=json.load(open(f))['features']
    if not fs:return f'{n}: no shape'
    P=unary_union([make_valid(shape(q['geometry'])) for q in fs]);b=P.bounds
    h=f'tnm/{sl}.json'
    if not os.path.exists(h):
        I=[];off=0
        while 1:
            j=curl('https://tnmaccess.nationalmap.gov/api/v1/products',dict(datasets='Historical Topographic Maps',bbox=','.join(f'{v:.4f}' for v in b),max=200,offset=off))
            it=j.get('items',[]);I+=it;off+=200
            if len(it)<200 or off>1400:break
        if I:json.dump(I,open(h,'w'))
    if not os.path.exists(h):return f'{n}: no list'
    R=[]
    for i in json.load(open(h)):
        m=re.search(r'1:(\d+)-scale.*?for (.*?) (\d{4})$',i['title']);bb=i['boundingBox']
        if m and int(m[3])<=y:R.append((int(m[1]),int(m[3]),m[2],box(bb['minX'],bb['minY'],bb['maxX'],bb['maxY'])))
    o=[]
    for s,lab in ((24000,'24k'),(31680,'31k'),(62500,'62k')):
        q=[r for r in R if r[0]<=s]
        o.append(f"{lab} {100*unary_union([r[3] for r in q]).intersection(P).area/P.area if q else 0:.0f}%"+(f" ({min(r[1] for r in q)}-{max(r[1] for r in q)})" if q else ''))
    km=sum((q['properties'].get('areasqkm') or q['properties'].get('AREASQKM')) for q in fs)
    return f'{n:20s} {km:6.0f} km2 {len(fs)} | '+' | '.join(o)
if __name__=='__main__':
    with ThreadPoolExecutor(2) as ex:
        for r in ex.map(go,C):print(r,flush=True)
