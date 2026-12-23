"""How far down each lake goes before about half of it is dry, at normal level.
   The number is the lake page's own half-depth: the survey's depth lines, the survey's acres, and scaled to the survey's average depth (data/half_depths.json).
   Checked on a lake the USGS measured again in 2024: their table puts half of Marion at 10.9 feet, this way gives 11.4.
   Don't take it off the 3D picture. The picture's outline leaves out some of the shallow edge, so it reads 2 to 4 feet too deep (Melvern 23 instead of 20).
   A lake gets no number when the picture stopped at that depth wouldn't look about half dry, or when the outline is far off the survey's acres.
   Writes docs/app/half.json and the same table into docs/app/app.js (const HALF). tests/test_door.py checks they match each other and the lake pages."""
import json,os,re
import numpy as np
from PIL import Image
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));A=R+'/docs/app/'
HOLD=('bone-creek','cedar-creek','lake-fort-scott')      # nothing new about the March 20 lakes until that derby is over
GONE={'john-redmond':'dredged since the survey'}
NEW={'marion':10.9,'council-grove':14.0}                 # USGS 2024 tables, doi.org/10.3133/sim3549
def dry(s,m):
    a=np.array(Image.open(A+f't-{s}.png'))[...,0].astype(float);d=np.clip((a[a>0]-20)/2,0,None);return float(((d<m).mean()+(d<=m).mean())/2)
if __name__=='__main__':
    raw=open(A+'lakes.js',encoding='utf8').read();L=json.JSONDecoder().raw_decode(raw,raw.index('['))[0];S=json.load(open(R+'/data/half_depths.json'));H={}
    for x in L:
        s=x['s']
        if s in HOLD:continue
        m=NEW.get(s,S[s]['half']);k=dry(s,m);why=GONE.get(s) or ('too shallow to matter' if m<3 else f'outline is {S[s]["outline"]:.2f} of the survey acres' if not .85<=S[s]['outline']<=1.15 else f'the picture is {k:.0%} dry there' if not .42<=k<=.58 else '')
        if why:print('no number for',s,round(m,1),why);continue
        H[s]=round(m)
    json.dump(H,open(A+'half.json','w'),separators=(',',':'))
    p=A+'app.js';t=open(p,encoding='utf8').read();t,n=re.subn(r'const HALF=\{.*?\};',lambda _:'const HALF='+json.dumps(H,separators=(',',':'))+';',t,count=1);assert n==1;open(p,'w',encoding='utf8').write(t);print(len(H),'lakes')
