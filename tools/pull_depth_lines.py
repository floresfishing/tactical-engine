import json,subprocess,urllib.parse,collections,math
def get(u):
    r=subprocess.run(['curl','-s','-m','120','-w','\n%{http_code}',u],capture_output=True,text=True).stdout;b,_,c=r.rpartition('\n');return c,b
B='https://services.kars.geoplatform.ku.edu/arcgis/rest/services/WaterResources/'
q=dict(where="1=1",outFields='*',returnGeometry='true',outSR=4326,f='json')
c,b=get(B+'PhysicalLakeData/MapServer/0/query?'+urllib.parse.urlencode(q))
for f in json.loads(b)['features']:
    a=f['attributes']
    if any(w in a['Name'].lower() for w in('milford','perry','wilson','melvern','big hill','fort scott','bone','cedar creek','bourbon')):print(a['Name'],a['County'],a['Survey_yea'],a['Surfarea_a'],a['Max_dep_ft'],a['Elev_ft'])
G=json.load(open('shore.json'));out={}
for k in ('lake-fort-scott','milford','wilson','melvern','big-hill','perry','bone-creek','cedar-creek'):
    r=G[k][0];lo=[p[0] for p in r];la=[p[1] for p in r]
    F=[]
    for d in range(0,95,5):
        q=dict(geometry=f'{min(lo)},{min(la)},{max(lo)},{max(la)}',geometryType='esriGeometryEnvelope',inSR=4326,spatialRel='esriSpatialRelIntersects',where=f'CONTOUR={d}',outFields='CONTOUR,FID',returnGeometry='true',maxAllowableOffset='0.0002' if len(r)>500 else '0.00004',outSR=4326,f='json')
        c,b=get(B+'BathymetryContour/MapServer/0/query?'+urllib.parse.urlencode(q))
        try:j=json.loads(b)
        except Exception:print(k,d,c,b[:100]);continue
        if 'error' in j:print(k,d,j['error']);break
        if j.get('exceededTransferLimit'):print('LIMIT',k,d)
        F+=[{'properties':{'CONTOUR':d},'geometry':{'type':'M','coordinates':f['geometry']['paths']}} for f in j.get('features',[]) if f.get('geometry')]
    lv=collections.defaultdict(list)
    for f in F:
        g=f['geometry']
        if not g:continue
        for l in ([g['coordinates']] if g['type']=='LineString' else g['coordinates']):lv[f['properties']['CONTOUR']].append(l)
    op=lambda L:sum(math.hypot(l[0][0]-l[-1][0],l[0][1]-l[-1][1])>1e-6 for l in L)
    print(k,'lines',len(F),{d:(len(L),op(L),sum(len(l) for l in L)) for d,L in sorted(lv.items())})
    out[k]={str(d):L for d,L in lv.items()}
json.dump(out,open('depth.json','w'))
