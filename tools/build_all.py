"""Writes docs/app/lakes.js and thumbs.png for every lake that passed the check."""
import json,re,subprocess,sys,math,numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
sys.path.insert(0,'/home/claude/geo')
from kdwp import rows
R='/home/claude/tactical-engine/';A=R+'docs/app/'
src=open('mk2.py').read();ns={};exec(src.split("o=[]")[0],ns)          # the eight hand-checked derby lakes
D,T,KU,FISH,C,SW,CP,fix=(ns[k] for k in('D','T','KU','FISH','C','SW','CP','fix'))
DERBY={'bone-creek':'2027-03-20','cedar-creek':'2027-03-20','lake-fort-scott':'2027-03-20','milford':'2027-04-24','wilson':'2027-05-22','melvern':'2027-07-31','big-hill':'2027-08-28','perry':'2027-09-25'}
CTY={'bone-creek':'Crawford','cedar-creek':'Bourbon','lake-fort-scott':'Bourbon'}
F=json.load(open('factory.json'));ku={l['s']:l for l in F['ku']}
USGS={'clinton':'06891478','pomona':'06912490','hillsdale':'06914995','cheney':'07144790','tuttle-creek':'06886900','kanopolis':'06865000'}
SWT={'el-dorado':'ELDR','toronto':'TORO','fall-river':'FALL','elk-city':'ELKC','council-grove':'COUN','marion':'MARI','john-redmond':'JOHN'}
PH={'elk-city':['Corps office for Elk City','620-336-2741'],'fall-river':['Corps office at Fall River','620-658-4445'],'hillsdale':['Corps office at Hillsdale','913-783-4366']}
def nice(n):
    n=n.replace('Polk Daniels Lake (Elk Co. SFL)','Polk Daniels').replace('Louisburg SFL','Louisburg Middle Creek').replace('Wyandotte Co. Lake','Wyandotte County').replace('Wabaunsee Co. Lake','Wabaunsee').replace('Atchison Co. Park Lake','Atchison County Park')
    n=re.sub(r' Co\. SFL( #\d)?',r' State Lake\1',n);n=n.replace(' SFL',' State Lake').replace('Augusta Santa Fe','Santa Fe').replace('Cedar Creek Lake','Cedar Creek (Garnett)').replace('Mission Lake','Mission')
    return n if n.startswith('Lake') or 'State Lake' in n or 'City' in n or 'Reservoir' in n else re.sub(r' Lake$','',n)
def grid(c):
    for t in range(4):
        try:
            p=json.loads(subprocess.run(['curl','-s','-m','30','-A','floresfishing-lakes/1.0','https://api.weather.gov/points/%.4f,%.4f'%tuple(c)],capture_output=True,text=True).stdout)['properties'];return f"{p['gridId']}/{p['gridX']},{p['gridY']}"
        except Exception:pass
o=[]
for s in DERBY:
    x=D[s];m=T[s];q=ku.get(s);l=dict(k={'lake-fort-scott':'Lake Fort Scott'}.get(s,x['name'].replace(' Lake','')),s=s,co=(CTY.get(s) or q['County'].title().split(',')[-1])+' County',near=x['near'],g=x['grid'],c=[x['lat'],x['lon']],b=x['bassline'],m=x['limits'],f=FISH[s].split(),t=C[s],e=DERBY[s],w=[fix(w) for w in x['know'] if 'office' not in w and 'algae' not in w and 'limits come from' not in w],d=KU[s],ax=m['ax'],src=m['src'],st=5 if s in('big-hill','lake-fort-scott') else 10)
    if x['level']:l['l']=x['level']
    if s in SW:l['sw']=SW[s]
    if s in CP:l['cp']=CP[s]
    o.append(l)
S=rows();have={r[0] for v in S.values() for r in v};bad=[]
for l0 in F['ku']:
    s=l0['s'];m=F['done'].get(s)
    if s in DERBY or not m or s=='boy-scout':continue      # Boy Scout Lake is private
    miss=abs(m['mean']-m['ku'])
    if miss>max(2.5,m['ku']*.22) or m['top']<l0['Max_dep_ft']*.45:bad.append((l0['Name'],m['mean'],m['ku'],m['top'],l0['Max_dep_ft']));continue
    sp=[k for k in S if any(r[0]==s for r in S[k])]
    if s in('pomona','clinton','kanopolis','council-grove') and 'wal' not in sp:sp.append('wal')      # KDWP lists saugeye here
    f=sorted(set(sp)|{'lmb','crp','chn','blg'},key=['lmb','smb','crp','blg','wal','wht','chn','blu','flt'].index)
    l=dict(k=nice(l0['Name']),s=s,co=' and '.join(l0['County'].title().split(','))+' County',c=[round(l0['lat'],4),round(l0['lon'],4)],f=f,d=[max(round(l0['Max_dep_ft']),m['top']),round(m['ku']),round(l0['Surfarea_a']),l0['Survey_yea']],ax=m['ax'],src='survey',st=10 if l0['Max_dep_ft']>=45 else 5)
    if not sp:l['u']=1
    if s in USGS:l['l']=dict(src='usgs',id=USGS[s],normal=l0['Elev_ft'])
    if s in SWT:l['l']=dict(src='cwms',id=SWT[s]+'.Elev.Inst.1Hour.0.Ccp-Rev',office='SWT',normal=l0['Elev_ft'])
    if s in PH:l['t']=PH[s]
    o.append(l)
with ThreadPoolExecutor(6) as ex:
    for l,g in zip(o,ex.map(lambda l:l.get('g') or grid(l['c']),o)):l['g']=g
print('left out:',bad);print('no weather grid:',[l['k'] for l in o if not l['g']]);o=[l for l in o if l['g']]
W=Image.new('RGBA',(8*128,math.ceil(len(o)/8)*128),(0,0,0,0))
for i,l in enumerate(o):
    l['i']=i;a=np.asarray(Image.open(A+f"t-{l['s']}.png"))[...,0].astype(float);k=a>0;d=np.clip((a-20)/2,0,None)/max(l['d'][0],1);im=np.zeros((*a.shape,4),np.uint8)
    t=np.clip(d,0,1)[...,None];im[...,:3]=(1-t)*np.array([126,205,214])+t*np.array([22,78,120]);im[...,3]=k*255
    ys,xs=np.where(k);im=Image.fromarray(im[ys.min():ys.max()+1,xs.min():xs.max()+1]);im.thumbnail((112,112),Image.LANCZOS);W.paste(im,(i%8*128+(128-im.width)//2,i//8*128+(128-im.height)//2))
W.quantize(128,method=Image.FASTOCTREE).save(A+'thumbs.png',optimize=True)
nm={l['s']:l['k'] for l in o};nm.update({'glen-elder':'Waconda (Glen Elder)','cedar-bluff':'Cedar Bluff','sebelius':'Sebelius','lacygne':'La Cygne','wolf-creek':'Wolf Creek','webster':'Webster','mound-city':'Mound City'})
old=json.loads(subprocess.run(['node','-e',"const s=require('fs').readFileSync('sample_old.js','utf8');eval(s+';console.log(JSON.stringify(SAMPLE))')"],capture_output=True,text=True).stdout);key={l['k']:l['s'] for l in o}
SM={}
for sp in ['lmb','smb','crp','blg','wal','wht','chn','blu','flt']:
    L={r[0]:[nm.get(r[0],r[1]),*r[2:6],r[0]] for r in S.get(sp,[])}
    for r in old.get(sp,[]):
        sl=key[r[0]]
        if sl in L:assert abs(L[sl][1]-r[1])<.02,(sp,r,L[sl])
        else:L[sl]=[*r,sl]
    SM[sp]=sorted(L.values(),key=lambda r:-r[1])
open(A+'lakes.js','w').write('/* Built by script. Depths: Kansas Biological Survey, University of Kansas. Land: USGS. Fish counts and rules: KDWP. */\nconst LAKES='+json.dumps(o,separators=(',',':'),ensure_ascii=False)+';\nconst SAMPLE='+json.dumps(SM,separators=(',',':'),ensure_ascii=False)+';\n')
print(len(o),'lakes;',sum('l' in l for l in o),'live gauges;',{k:len(v) for k,v in SM.items()})
print([l['k'] for l in o])
