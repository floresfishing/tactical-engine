"""Flat depth maps in the app's new look: a phone-shaped card to save (1080 by 1350) and the picture on each lake page.
   card(slug) -> picture. Uses docs/app/m/<slug>.webp and .json, plus a fresh airphoto so the land runs to the edges."""
import sys,os,json,math,numpy as np,cv2,glob
sys.path.insert(0,'/home/claude/geo')
from glasslib import *
from PIL import Image,ImageDraw,ImageFont
D=REPO+'docs/';BCF='/root/.fonts/BarlowCondensed-Bold.ttf';_I=glob.glob('/usr/share/fonts/opentype/inter/*')
def BC(z):return ImageFont.truetype(BCF,round(z))
def IN(z,w='Medium'):return ImageFont.truetype(next(x for x in _I if os.path.basename(x).startswith(f'Inter-{w}.')),round(z))
NAVY=(16,17,13);CREAM=(255,255,255);SUN=(255,210,31);SOFT=(196,199,214)
RAMP=[(0,(250,226,172)),(4,(243,204,128)),(7,(196,214,150)),(10,(126,203,186)),(15,(66,170,198)),(20,(44,134,192)),(25,(42,102,176)),(30,(44,76,156)),(35,(46,54,134)),(40,(47,38,112)),(46,(40,24,86))]
FULL={'cheney':'Cheney Reservoir','marion':'Marion Reservoir','john-redmond':'John Redmond Reservoir','kirwin':'Kirwin Reservoir','lovewell':'Lovewell Reservoir','chase-county-sfl':'Chase State Lake','douglas-county-sfl':'Douglas State Lake','leavenworth-county-sfl':'Leavenworth State Lake','wilson-county-sfl':'Wilson State Fishing Lake','louisburg-sfl':'Louisburg Middle Creek','polk-daniels-elk-county-sfl':'Polk Daniels Lake','atchison-county-park':'Atchison County Lake','elk-city':'Elk City Lake','lake-shawnee':'Lake Shawnee','lake-kahola':'Lake Kahola','lake-fort-scott':'Lake Fort Scott','new-olathe':'Lake Olathe','council-grove-city':'Council Grove City Lake'}
def name(s):k=LK[s]['k'];return FULL.get(s,k if 'Lake' in k or 'Reservoir' in k else k+' Lake')
def render(s,CW,CH,area,S=2,turn=None,land=.60):
    """the map alone, S times oversize. area is where the lake itself should sit."""
    m=json.load(open(APP+f'm/{s}.json'));im=cv2.imread(APP+f'm/{s}.webp');w,h=m['w']*2,m['h']*2;P=np.concatenate([np.array(p).reshape(-1,2) for p in m['shore']]);x0,y0=P.min(0);x1,y1=P.max(0);aw,ah=(area[2]-area[0])*S,(area[3]-area[1])*S
    if turn is None:turn=min(aw/(y1-y0),ah/(x1-x0))>1.18*min(aw/(x1-x0),ah/(y1-y0))
    R=np.array([[0,-1.],[1,0]]) if turn else np.eye(2)          # a quarter turn clockwise puts north on the right
    c=np.array([(x0+x1)/2,(y0+y1)/2]);sz=np.abs(R@np.array([x1-x0,y1-y0]));k=min(aw/sz[0],ah/sz[1]);o=np.array([(area[0]+area[2])/2,(area[1]+area[3])/2])*S;A=np.hstack([R*k,(o-R@c*k)[:,None]]);T=lambda p:(np.asarray(p,float).reshape(-1,2)@A[:,:2].T+A[:,2])
    W_,H_=CW*S,CH*S;Ai=np.linalg.inv(np.vstack([A,[0,0,1]]));cor=np.array([[0,0,1],[W_,0,1],[W_,H_,1],[0,H_,1]])@Ai.T;gx0,gy0=cor[:,:2].min(0);gx1,gy1=cor[:,:2].max(0)
    b,_,_=bounds(s);lon=lambda x:b[0]+x/w*(b[2]-b[0]);lat=lambda y:b[3]-y/h*(b[3]-b[1]);gb=(lon(gx0),lat(gy1),lon(gx1),lat(gy0));fw=min(2400,round((gx1-gx0)*k));fh=round(fw*(gy1-gy0)/(gx1-gx0))
    if fh>2400:fw=round(fw*2400/fh);fh=2400
    key=s+'_c%d_%d_%d_%d'%(CW,CH,area[1],turn);f=C+key+f'_hro14_{fw}.jpg'
    if not os.path.exists(f):
        photo(key,gb,fw,fh,'hro14')
    ph=cv2.imread(f);B=A@np.vstack([np.hstack([np.diag([(gx1-gx0)/fw,(gy1-gy0)/fh]),np.array([[gx0],[gy0]])]),[0,0,1]]);bgp=cv2.warpAffine(ph,B,(W_,H_),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype('f4')
    lo,hi=np.percentile(bgp,[1,99.2]);bgp=np.clip((bgp-lo)/(hi-lo),0,1)*235;y=bgp@np.array([.11,.59,.3],'f4');bgp=(bgp*.72+y[...,None]*.28)*land+np.array(NAVY[::-1],'f4')*.24
    Bm=A@np.vstack([np.hstack([np.diag([2.,2.]),np.zeros((2,1))]),[0,0,1]]);lk=cv2.warpAffine(im,Bm,(W_,H_),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).astype('f4')
    M=np.zeros((H_,W_),np.uint8);cv2.fillPoly(M,[np.round(T(p)*8).astype(np.int32) for p in m['shore']],255,cv2.LINE_AA,3);a=M.astype('f4')[...,None]/255
    glow=cv2.GaussianBlur(M,(0,0),11*S).astype('f4')[...,None]/255*.62;bgp=bgp*(1-glow)+np.array(NAVY[::-1],'f4')*glow*.75;o_=(bgp*(1-a)+lk*a).clip(0,255).astype(np.uint8)
    def L(ps,col,wd,al,shut=False):
        ov=o_.copy();cv2.polylines(ov,[np.round(T(p)*8).astype(np.int32) for p in ps],shut,col,max(1,round(wd*S)),cv2.LINE_AA,3);cv2.addWeighted(ov,al,o_,1-al,0,o_)
    L(m['shore'],NAVY[::-1],2.6,.6,True);L(m['shore'],(222,238,246),1.1,.85,True);z0=m.get('st',10);five=[p for v,p in m['con'] if v%z0];ten=[p for v,p in m['con'] if v%z0==0]
    if five:L(five,(250,246,243),.6,.42)
    if ten:L(ten,(250,246,243),1.15,.92)
    return Image.fromarray(o_[...,::-1]),m,T,k,turn
def labels(im,m,T,S,avoid=(),size=25,gap=74,every=330,top=190,low=120):
    used=list(avoid);d=ImageDraw.Draw(im);f=BC(size*S);z0=m.get('st',10)
    for v,p in sorted(m['con'],key=lambda c:(-(c[0]%z0==0),-len(c[1]))):
        if v%z0:continue
        q=T(p);s=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))]
        if s[-1]<120*S:continue
        n=max(1,int(s[-1]//(every*S)))
        for j in range(n):
            t=(j+.5)*s[-1]/n;x,y=np.interp(t,s,q[:,0]),np.interp(t,s,q[:,1])
            if any(math.hypot(x-u,y-w)<gap*S for u,w in used) or not(30*S<x<im.width-30*S and top*S<y<im.height-low*S):continue
            used.append((x,y));e=9*S;a=math.degrees(math.atan2(np.interp(t+e,s,q[:,1])-np.interp(t-e,s,q[:,1]),np.interp(t+e,s,q[:,0])-np.interp(t-e,s,q[:,0])));a=(a+90)%180-90
            w=f.getlength(str(v));tl=Image.new('RGBA',(int(w+18*S),int((size+14)*S)),(0,0,0,0));ImageDraw.Draw(tl).text((tl.width/2,tl.height/2),str(v),font=f,fill=(255,255,255,255),anchor='mm',stroke_width=round(3.4*S),stroke_fill=NAVY+(255,));tl=tl.rotate(-a,expand=True,resample=Image.BICUBIC);im.paste(tl,(int(x-tl.width/2),int(y-tl.height/2)),tl)
def ramp_bar(d,x,y,w,h,mx,S,f):
    k=min(45/mx,2.1);X=[r[0] for r in RAMP]
    for i in range(int(w)):
        t=i/w*mx*k;d.line((x+i,y,x+i,y+h),fill=tuple(int(np.interp(t,X,[r[1][c] for r in RAMP])) for c in range(3)))
    st=10 if mx>=24 else 5
    for v in range(0,int(mx)+1,st):
        if v/mx>.985:continue
        q=x+v/mx*w;d.line((q,y+h,q,y+h+6*S),fill=CREAM,width=max(1,round(1.4*S)));d.text((q,y+h+9*S),'bank' if v==0 else str(v),font=f,fill=CREAM,anchor='la' if v==0 else 'ma')
def shade(im,y0,y1,a0,a1):
    A=np.asarray(im).astype('f4');yy=np.clip((np.arange(im.height)-y0)/(y1-y0),0,1);yy=yy*yy*(3-2*yy);g=(a0+(a1-a0)*yy)[:,None,None];return Image.fromarray((A*(1-g)+np.array(NAVY,'f4')*g).astype(np.uint8))
def scale_bar(d,x,y,m,k,S,f,mx=270):
    fpx=m['ft']/2/k*S;n=[(660,'1/8 mile'),(1320,'1/4 mile'),(2640,'1/2 mile'),(5280,'1 mile'),(10560,'2 miles'),(15840,'3 miles')];v,t=[q for q in n if q[0]/fpx<=mx][-1] if any(q[0]/fpx<=mx for q in n) else (500,'500 feet');w=v/fpx*S
    for c,wd in((NAVY,6),(CREAM,2.4)):d.line((x,y-8*S,x,y,x+w,y,x+w,y-8*S),fill=c,width=round(wd*S),joint='curve')
    d.text((x,y-14*S),t,font=f,fill=CREAM,anchor='ls',stroke_width=round(2.4*S),stroke_fill=NAVY);return w
def north(d,x,y,turn,S):
    a=0 if not turn else math.pi/2;u=np.array([math.sin(a),-math.cos(a)]);v=np.array([-u[1],u[0]]);p=np.array([x,y]);r=27*S;d.ellipse((x-r,y-r,x+r,y+r),fill=NAVY,outline=CREAM,width=round(2*S));tip=p+u*17*S;d.polygon([tuple(tip),tuple(p-u*2*S+v*8*S),tuple(p-u*2*S-v*8*S)],fill=SUN);d.text(tuple(p-u*11*S),'N',font=BC(20*S),fill=CREAM,anchor='mm')
def card(s,CW=1080,CH=1350,S=2):
    im,m,T,k,turn=render(s,CW,CH,(64,212,CW-64,CH-226),S);im=shade(im,150*S,285*S,.93,0);im=shade(im,(CH-255)*S,(CH-120)*S,0,.95);labels(im,m,T,S,low=235);d=ImageDraw.Draw(im)
    for i,c in enumerate(((247,226,168),(241,180,72),(233,128,48),(214,72,44),(176,44,84),(112,62,146),(62,118,170),(32,58,110))):d.rectangle((round(CW*S*i/8),0,round(CW*S*(i+1)/8),11*S),fill=c)
    n=name(s);z=118
    while BC(z*S).getlength(n)>(CW-112)*S:z-=3
    d.text((54*S,128*S),n,font=BC(z*S),fill=CREAM,anchor='ls',stroke_width=round(1*S),stroke_fill=NAVY);d.text((56*S,176*S),('Depth in feet the day the state mapped it' if s in SL.LAKES else 'Depth in feet at normal level'),font=IN(31*S),fill=SUN,anchor='ls')
    scale_bar(d,56*S,(CH-172)*S,m,k,S,IN(24*S,'SemiBold'));north(d,(CW-84)*S,(CH-222)*S,turn,S)
    ramp_bar(d,56*S,(CH-122)*S,(CW-56-248)*S,24*S,m['mx'],S,IN(22*S,'SemiBold'));y=LK[s]['d'][3]
    d.text((56*S,(CH-28)*S),(f"State of Kansas sonar{', '+str(y) if y else ''}. " if s in SL.LAKES else 'U.S. Geological Survey sonar, summer 2024.' if y==2024 else f'University of Kansas sonar, {y}. ')+('Dredged in 2016.' if s=='john-redmond' else '' if y==2024 else 'Silt has moved in since.'),font=IN(23*S),fill=SOFT,anchor='ls')
    lg=Image.open(D+'logo.png').convert('RGBA');z=150*S;lg=lg.resize((z,round(z*lg.height/lg.width)),Image.LANCZOS);im.paste(lg,((CW-44)*S-z,(CH-22)*S-lg.height),lg);return im.resize((CW,CH),Image.LANCZOS)
if __name__=='__main__':
    O=sys.argv[1];os.makedirs(O,exist_ok=True)
    HOLD=('bone-creek','cedar-creek','lake-fort-scott')          # the March 20 lakes: no map to save until that derby is over
    for s in (sys.argv[2:] or [x for x in LK if x not in HOLD]):
        if len(sys.argv)<3 and os.path.exists(f'{O}/{s}.jpg'):continue
        card(s).save(f'{O}/{s}.jpg',quality=86,subsampling=1,progressive=True);print(s,flush=True)
