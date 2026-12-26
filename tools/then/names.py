"""Places the government's name file puts under today's lake."""
import json,sheets as S,os,sys
from survey import curl
from shapely import contains_xy
G='https://carto.nationalmap.gov/arcgis/rest/services/geonames/MapServer'
def names(n):
    f=f'out/n-{S.slug(n)}.json'
    if os.path.exists(f):return json.load(open(f))
    P=S.lake(n);b=P.bounds;R=[]
    for l in (3,4,5,7,10,12,13,14):
        off=0
        while 1:
            j=curl(f'{G}/{l}/query',dict(where='1=1',geometry=','.join(f'{v:.5f}' for v in b),geometryType='esriGeometryEnvelope',inSR=4326,outSR=4326,outFields='gaz_name,gaz_featureclass,state_alpha,county_name',returnGeometry='true',resultOffset=off,resultRecordCount=1000,f='json'))
            F=j.get('features',[])
            for q in F:
                a=q['attributes'];g=q.get('geometry') or {};pt=g['points'][0] if g.get('points') else (g.get('x'),g.get('y'))
                if pt[0] and contains_xy(P,pt[0],pt[1]):R.append([a['gaz_name'],a['gaz_featureclass'],a['state_alpha'],a['county_name'],round(pt[0],5),round(pt[1],5)])
            off+=len(F)
            if not j.get('exceededTransferLimit') or not F:break
    R=[list(t) for t in sorted({tuple(r) for r in R})];json.dump(R,open(f,'w'));return R
if __name__=='__main__':
    for n in sys.argv[1:]:
        R=names(n);print('==',n,len(R));print('  ',[f'{r[0]} ({r[1][:9]})' for r in R if r[1] in('Populated Place','Civil','Locale') or 'historical' in r[0]][:40])
