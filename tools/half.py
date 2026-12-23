"""How far down each lake goes before about half of it is dry, at normal level.
   Read off the survey's own depth lines: how much of the lake is deeper than each line, then straight between the two lines either side of half.
   It has to agree with the middle depth of the app's grid within about a foot, or the lake gets no number. Writes docs/app/half.json.
   docs/app/app.js carries the same table (const HALF), and tests/test_door.py checks the two match."""
import json,os
import numpy as np
from PIL import Image
A=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/docs/app/'
HOLD=('bone-creek','cedar-creek','lake-fort-scott')      # nothing new about the March 20 lakes until that derby is over
def half(s):
    a=np.array(Image.open(A+f't-{s}.png'))[...,0].astype(float);d=np.clip((a[a>0]-20)/2,0,None)
    V=sorted({c[0] for c in json.load(open(A+f'm/{s}.json'))['con']});P=[(0,1.)]+[(v,float(((d>v).mean()+(d>=v).mean())/2)) for v in V]
    lo=[p for p in P if p[1]>=.5][-1];hi=[p for p in P if p[1]<.5];hi=hi[0] if hi else (float(d.max()),0.)
    return lo[0]+(lo[1]-.5)/(lo[1]-hi[1])*(hi[0]-lo[0]),float(np.median(d))
if __name__=='__main__':
    raw=open(A+'lakes.js',encoding='utf8').read();L=json.JSONDecoder().raw_decode(raw,raw.index('['))[0];H={}
    for x in L:
        s=x['s'];h,m=half(s)
        if s in HOLD:continue
        if abs(h-m)>1.05:print('no number for',s,round(h,1),round(m,1));continue
        H[s]=max(1,round(h))
    json.dump(H,open(A+'half.json','w'),separators=(',',':'));print(len(H),'lakes')
