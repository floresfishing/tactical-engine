import json,csv,re,numpy as np,datetime as D,collections,os
from shapely.geometry import shape,Point
from shapely.strtree import STRtree
M={r['site_id']:r for r in csv.DictReader(open('raw/meta.csv'))};N=json.load(open('names.json'))
S=[(f['properties']['STUSAB'],f['properties']['NAME'],shape(f['geometry'])) for f in json.load(open('states.json'))['features']];T=STRtree([s[2] for s in S])
TH=(45,50,55,60,65,70,75,80);FL=(75,70,65,60,55,50,45)
def dates(F,days):
    """F: lakes x days in F, 1991-2020."""
    out={};yr=np.array([d.year for d in days]);doy=np.array([d.timetuple().tm_yday for d in days])
    k=np.ones(5)/5;G=np.apply_along_axis(lambda v:np.convolve(v,k,'same'),1,F)
    up={t:np.full((len(F),30),np.nan) for t in TH};dn={t:np.full((len(F),30),np.nan) for t in FL}
    for y in range(1991,2021):
        a=G[:,yr==y]
        for t in TH:
            m=a[:,:235]>=t;h=m.any(1);up[t][h,y-1991]=m[h].argmax(1)+1
        for t in FL:
            m=a[:,213:]<t;h=m.any(1)&((a[:,150:245]>=t).any(1));dn[t][h,y-1991]=m[h].argmax(1)+214
    cl=np.stack([F[:,doy==d].mean(1) for d in range(1,366)],1);w=np.ones(15)/15;cl=np.stack([np.convolve(np.r_[c[-7:],c,c[:7]],w,'valid') for c in cl])
    lo=np.stack([np.percentile(F[:,(abs(doy-d)<=3)],10,1) for d in range(1,366,1)],1);hi=np.stack([np.percentile(F[:,(abs(doy-d)<=3)],90,1) for d in range(1,366,1)],1)
    return up,dn,cl,lo,hi
def go(f):
    I=json.load(open(f'raw/{f}.json'));A=np.load(f'raw/{f}.npy');d0=D.date(1970,1,1)+D.timedelta(int(I['t0']));days=[d0+D.timedelta(i) for i in range(I['n'])];q=np.array([1991<=d.year<=2020 for d in days]);F=A[:,q]*1.8+32;dd=[d for d,k in zip(days,q) if k];up,dn,cl,lo,hi=dates(F,dd);R=[]
    qs=lambda v:(None if np.isfinite(v).sum()<27 else [int(round(x)) for x in np.nanpercentile(v,[50,10,90])])
    for i,s in enumerate(I['ids']):
        m=M[s];x,y=float(m['lake_lon_deg']),float(m['lake_lat_deg']);p=Point(x,y);h=[S[k] for k in T.query(p) if S[k][2].contains(p)] or [S[T.nearest(p)]]
        R.append(dict(id=s,name=(N.get(s.replace('nhdhr_',''),{}).get('gnis_name') or '').strip(),st=h[0][0],state=h[0][1],ac=round(float(m['area_m2'])/4046.86),x=round(x,4),y=round(y,4),ele=round(float(m['elevation_m'])*3.2808) if m['elevation_m'] not in('NA','') else None,obs=int(m['num_obs']),up={t:qs(up[t][i]) for t in TH},dn={t:qs(dn[t][i]) for t in FL},cl=[round(float(v),1) for v in cl[i]],lo=[round(float(v),1) for v in lo[i]],hi=[round(float(v),1) for v in hi[i]]))
    return R
if __name__=='__main__':
    import sys
    for f in sys.argv[1:]:
        R=go(f);json.dump(R,open(f'raw/{f}-stats.json','w'));print(f,len(R))
