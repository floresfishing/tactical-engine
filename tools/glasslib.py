import sys,os,json,math,hashlib,time,numpy as np,cv2,subprocess,urllib.parse
sys.path.insert(0,'/home/claude/geo');os.chdir('/home/claude/geo')
import factory_hi as F
HERE=os.path.dirname(os.path.abspath(__file__));REPO=(os.path.dirname(HERE) if os.path.exists(HERE+'/state_lakes.py') else '/home/claude/shop/site')+'/';APP=REPO+'docs/app/';C='/home/claude/.cache/gm/';q=urllib.parse.urlencode
KU=json.load(open('ku.json'));[l.__setitem__('s',F.slug(l)) for l in KU];BY={l['s']:l for l in KU}
SHORE=json.load(open('shore.json'));raw=open(APP+'lakes.js').read();LK={x['s']:x for x in json.JSONDecoder().raw_decode(raw,raw.index('['))[0]}
sys.path.insert(1,REPO+'tools');import state_lakes as SL          # the 41 the state mapped: their shoreline, their lines, their deepest spot
for _s,_m in json.load(open(REPO+'data/state_lakes.json')).items():BY[_s]=dict(s=_s,Max_dep_ft=(_m if _s in SL.OLD else _m.get('sheet') or _m)['max'],Surfarea_a=_m['acres'])
S7='https://services.kansasgis.org/arcgis7/rest/services/IMAGERY_STATEWIDE/'
PH={'naip23':'FSA_NAIP_2023_Color','naip21':'FSA_NAIP_2021_Color','naip19':'FSA_NAIP_2019_Color','hro14':'Kansas_HRO_2014_Color','ng21':'NG911_Imagery_2021','ng24':'NG911_Imagery_2024'}
def coarse(s):
    if s in SL.LAKES:return SL.ring(s)
    if s in SHORE:return SHORE[s]
    g,_=F.fetch(BY[s]);return g['G']
def bounds(s):
    r=coarse(s)[0];kx=111320*math.cos(math.radians(r[0][1]));ky=110540
    x0,x1=min(p[0] for p in r),max(p[0] for p in r);y0,y1=min(p[1] for p in r),max(p[1] for p in r);m=max((x1-x0)*kx,(y1-y0)*ky)*.13;b=(x0-m/kx,y0-m/ky,x1+m/kx,y1+m/ky);return b,(b[2]-b[0])*kx,(b[3]-b[1])*ky
def photo(s,b,W,H,src):
    f=C+f'{s}_{src}_{W}.jpg'
    if not os.path.exists(f):
        Wd=round(H*(b[2]-b[0])/(b[3]-b[1]))  # square in degrees, so the server doesn't quietly widen the box
        u=S7+PH[src]+'/ImageServer/exportImage?'+q(dict(bbox=','.join('%.7f'%x for x in b),bboxSR=4326,imageSR=4326,size=f'{Wd},{H}',format='jpg',compressionQuality=92,interpolation='RSP_BilinearInterpolation',f='image'))
        for t in range(4):
            r=subprocess.run(['curl','-s','-m','150','-o',f+'.tmp','-w','%{http_code} %{content_type}',u],capture_output=True,text=True).stdout
            if r.startswith('200 image'):cv2.imwrite(f,cv2.resize(cv2.imread(f+'.tmp'),(W,H),interpolation=cv2.INTER_AREA),[1,94]);os.remove(f+'.tmp');break
            time.sleep(2)
        else:print('photo failed',s,src,r);return None
    return cv2.imread(f)
def poly(G,b,W,H,ss=8):
    m=np.zeros((H,W),np.uint8);T=lambda R:np.round(np.array([((p[0]-b[0])/(b[2]-b[0])*W,(b[3]-p[1])/(b[3]-b[1])*H) for p in R])*ss).astype(np.int32)
    cv2.fillPoly(m,[T(R) for R in G],255,cv2.LINE_AA,int(math.log2(ss)));return m
