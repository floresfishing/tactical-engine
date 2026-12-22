"""Link pictures, 1200 by 630: what Facebook and Messages show when somebody pastes a lake's link."""
import sys;sys.path.insert(0,'/home/claude/poster')
import make as M
from make import *
from cards import FULL
WW,WH=1200,630
def stripes(d,w):
    for i,c in enumerate(((247,226,168),(241,180,72),(233,128,48),(214,72,44),(176,44,84),(112,62,146),(62,118,170),(32,58,110))):d.rectangle((round(w*i/8),0,round(w*(i+1)/8),9),fill=c)
def wide(s,out):
    M.W,M.H=WW,WH;cv=np.empty((WH,WW,3),np.uint8);cv[:]=BG;M.put(cv,s,820,322,740,590,740*590*.60)
    im=Image.fromarray(cv);d=ImageDraw.Draw(im);stripes(d,WW);n=FULL.get(s,name(s)).replace('*','')
    # the name goes on one line, or two when it's long
    ws=n.split();ln=[n]
    if d.textlength(n,font=F(112))>470 and len(ws)>1:
        k=min(range(1,len(ws)),key=lambda k:max(d.textlength(' '.join(ws[:k]),font=F(112)),d.textlength(' '.join(ws[k:]),font=F(112))));ln=[' '.join(ws[:k]),' '.join(ws[k:])]
    z=112
    while max(d.textlength(t,font=F(z)) for t in ln)>470:z-=2
    y=70
    for t in ln:d.text((48,y),t,font=F(z),fill=CREAM,stroke_width=6,stroke_fill=BG);y+=round(z*.96)
    d.text((50,y+16),'with the water let out',font=F(48),fill=GOLD,stroke_width=5,stroke_fill=BG);d.text((50,y+84),f"{L[s]['d'][0]} ft at the deepest"+(' in 2007' if s=='john-redmond' else ''),font=I(27,'Medium'),fill=SOFT,stroke_width=4,stroke_fill=BG)
    lg=Image.open('/home/claude/tactical-engine/docs/logo.png').convert('RGBA');z=128;lg=lg.resize((z,round(z*lg.height/lg.width)),Image.LANCZOS);im.paste(lg,(44,WH-z-34),lg);im.save(out,quality=82,optimize=True,progressive=True)
def front(out):
    M.W,M.H=WW,WH;cv=np.empty((WH,WW,3),np.uint8);cv[:]=BG;M.put(cv,'wilson',600,300,1180,430,1180*430*.62)
    im=Image.fromarray(cv);d=ImageDraw.Draw(im);stripes(d,WW);d.text((WW/2,WH-122),'Pick your lake. Watch the water go out.',font=F(66),fill=CREAM,anchor='ma',stroke_width=6,stroke_fill=BG);im.save(out,quality=86,optimize=True,progressive=True)
if __name__=='__main__':
    O='/home/claude/tactical-engine/docs/drain/img/';os.makedirs(O,exist_ok=True);front(O+'front.jpg')
    for s in ORD:wide(s,O+s+'.jpg')
