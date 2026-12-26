"""30 years of daily surface temperature (1991 to 2020) for the big named lakes, boiled down to dates."""
import h5py,json,csv,numpy as np,sys,datetime,os
M={r['site_id']:r for r in csv.DictReader(open('raw/meta.csv'))};N=json.load(open('names.json'))
import lakes
want={k for k,r in M.items() if float(r['area_m2'])/4046.86>=400 and ((N.get(k.replace('nhdhr_',''),{}).get('gnis_name') or '').strip() or k.replace('nhdhr_','') in lakes.FIX)}
def run(f):
    h=h5py.File(f'raw/{f}.nc','r');ids=[b''.join(r).decode().strip('\x00 ') for r in h['site_id'][:]];col=np.array([i for i,s in enumerate(ids) if s in want]);t=h['time'];u=t.attrs.get('units',b'');print(f,len(ids),len(col),u,t[:2],t[-1],flush=True)
    d=h['surftemp'];nt=d.shape[1];o=np.empty((len(col),nt),np.float32)
    for a in range(0,nt,200):o[:,a:a+200]=d[:,a:a+200][col]
    np.save(f'raw/{f}.npy',o);json.dump(dict(ids=[ids[i] for i in col],t0=float(t[0]),units=u.decode() if isinstance(u,bytes) else str(u),n=nt),open(f'raw/{f}.json','w'));print(f,o.shape,float(np.nanmin(o)),float(np.nanmax(o)),flush=True)
for f in sys.argv[1:]:
    if not os.path.exists(f'raw/{f}.npy'):run(f)
