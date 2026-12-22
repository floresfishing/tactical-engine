"""The run: their lake on top, one true thing under it. 1080 by 1350."""
import sys;sys.path.insert(0,'/home/claude/poster')
import make as M
from make import *
from cards import FULL
CW,CH=1080,1350;P='/home/claude/tactical-engine/docs/fish/plates/';O='/home/claude/poster/run/'
STR=((247,226,168),(241,180,72),(233,128,48),(214,72,44),(176,44,84),(112,62,146),(62,118,170),(32,58,110))
def stripes(d,w,h=11):
    for i,c in enumerate(STR):d.rectangle((round(w*i/8),0,round(w*(i+1)/8),h),fill=c)
def logo(im,z,x,y):
    lg=Image.open('/home/claude/tactical-engine/docs/logo.png').convert('RGBA');lg=lg.resize((z,round(z*lg.height/lg.width)),Image.LANCZOS);im.paste(lg,(x,y),lg)
def runs(t):
    """{gold words} in braces come out gold"""
    out=[];g=False
    for part in t.replace('{','\x00{').replace('}','}\x00').split('\x00'):
        if part.startswith('{'):out.append((part[1:-1],GOLD))
        elif part:out.append((part,CREAM))
    return out
def wrap(d,t,f,w):
    toks=[(k,c) for s,c in runs(t) for k in s.replace(' ',' \x01').split('\x01') if k];L=[[]];x=0
    for k,c in toks:
        kw=d.textlength(k.rstrip(),font=f)
        if x+kw>w and L[-1]:L.append([]);x=0
        L[-1].append((k,c));x+=d.textlength(k,font=f)
    return L
def para(d,xy,t,z,w,lines=3,gap=.98,bg=BG):
    while True:
        f=F(z);L=wrap(d,t,f,w)
        if len(L)<=lines and max(sum(d.textlength(k,font=f) for k,_ in l) for l in L)<=w+14:break
        z-=2
    x0,y=xy
    for l in L:
        x=x0
        for k,c in l:d.text((x,y),k,font=f,fill=c,stroke_width=6,stroke_fill=bg);x+=d.textlength(k,font=f)
        y+=round(z*gap)
    return y,z,len(L)
def height(d,t,z,w,lines=3,gap=.98):
    while True:
        L=wrap(d,t,F(z),w)
        if len(L)<=lines and max(sum(d.textlength(k,font=F(z)) for k,_ in l) for l in L)<=w+14:return len(L)*round(z*gap),z
        z-=2
def src(s):
    return f"Kansas Biological Survey depth map, {L[s]['d'][3]}. Land: USGS. Heights stretched." if L[s]['src']=='survey' else 'No depth survey. Shaped from the land before the dam. Heights stretched.'
def lake(s,truth,out,z=84,lines=3):
    M.W,M.H=CW,CH;cv=np.empty((CH,CW,3),np.uint8);cv[:]=BG;t0=Image.new('RGB',(8,8));td=ImageDraw.Draw(t0);hh,zz=height(td,truth,z,970,lines);ytxt=1206-hh
    top=236;M.put(cv,s,CW/2,(top+ytxt-10)/2,1060,(ytxt-10-top)*1.06,1060*(ytxt-10-top)*.60);im=Image.fromarray(cv);d=ImageDraw.Draw(im);stripes(d,CW)
    n=FULL.get(s,name(s)).replace('*','');f=fit(d,n,136,CW-110);d.text((54,30+(136-f.size)*.5),n,font=f,fill=CREAM,stroke_width=6,stroke_fill=BG);d.text((56,170),'with the water let out',font=F(54),fill=GOLD,stroke_width=5,stroke_fill=BG)
    para(d,(54,ytxt),truth,zz,970,lines);d.line((56,1232,CW-56,1232),fill=(52,62,104),width=2)
    d.text((56,1250),f"{L[s]['d'][0]} feet at the deepest. {L[s]['d'][2]:,} acres.",font=I(29),fill=CREAM);d.text((56,1294),src(s),font=I(20,'Medium'),fill=SOFT);logo(im,88,CW-88-44,1244);im.save(out,quality=90,subsampling=0)
if __name__=='__main__':
    T={'01-perry':('perry','{One good crappie hatch} can carry this lake for years.'),
       '02-melvern':('melvern','Friday, a {15 inch walleye} is a keeper here. It was 18.'),
       '03-john-redmond':('john-redmond',"{44 percent full of mud.} First in the state's blue cat count."),
       '04-tuttle-creek':('tuttle-creek',"Half full of mud. They're trying to {flush it out through the dam.}"),
       '05-milford':('milford',"Are the blue cats pushing out the channels? {We checked 639 stomachs.}"),
       '07-clinton':('clinton','Same number of walleye and saugeye went in. {Saugeye won, nearly 10 to 1.}'),
       '09-cheney':('cheney',"The lake's biggest meal comes in May. {You can barely see it.}"),
       '10-hillsdale':('hillsdale','Fifth of 27 lakes for crappie. {About 4 in 10 make the ruler.}'),
       '11-marion':('marion',"You can see down 22 inches. {It had the state's best walleye count.}"),
       '16-lake-shawnee':('lake-shawnee',"Green water and a lot of bass. {One didn't cause the other.}"),
       '17-wilson':('wilson','{About half of it is deeper than 28 feet.} You can see down almost 9.'),
       '18-big-hill':('big-hill','Here, {keeping a small bass} can help the lake.'),
       '21-fall-river':('fall-river','Half of it is 10 feet or less. {It had the heaviest white crappie the state counted.}'),
       '22-lake-fort-scott':('lake-fort-scott','You can keep two. {So how you let the rest go matters more.}'),
       '23-cedar-creek':('cedar-creek','About 180 acres here are standing trees. {So one tree tells you nothing.}'),
       '24-bone-creek':('bone-creek','You can see down 9 feet. {If you can see them, they can see you.}')}
    os.makedirs(O,exist_ok=True)
    for k,(s,t) in T.items():
        if len(sys.argv)<2 or any(a in k for a in sys.argv[1:]):lake(s,t,O+k+'.jpg');print(k)
