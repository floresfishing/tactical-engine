"""One picture: 58 Kansas lakes with the water let out, deepest to shallowest. Lake pictures come out of the app (drain2.py)."""
import json,os,sys,math,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
D='/home/claude/drained/';W,H=1638,2048
L={l['s']:l for l in json.load(open('/home/claude/geo/site.json'))['LAKES']}
K={k['Name']:k['Max_dep_ft'] for k in json.load(open('/home/claude/geo/ku.json'))}
TIE={'tuttle-creek':57.7,'big-hill':57.5,'hillsdale':47.0,'new-olathe':46.9,'council-grove-city':41,'cheney':40.35,'winfield-city':40.3,'gardner-city':40.0,'wabaunsee-county':39.5,'wilson-county-sfl':38.5,'pomona':38,'pony-creek':37.7,'lone-star':37.5,'new-yates-center':37,'banner-creek':36.6,'chase-county-sfl':36.4,'douglas-county-sfl':35.7,'elk-city':35.02,'bone-creek':35.01,'council-grove':35.0,'madison-city':34.9,'lake-kahola':33,'cedar-creek-garnett':32.6,'miola':28.8,'pleasanton-reservoir':28.3,'eureka':27.5,'centralia':27.4,'strowbridge-reservoir':27,'fall-river':25.1,'toronto':24.9,'parsons':22.5,'sedan-city-south':21.6,'polk-daniels-elk-county-sfl':21.2,'yates-center-reservoir':20.6,'severy-city':15.3,'rock-creek':14.9,'herington-city':11.9,'john-redmond':11.7}
ORD=sorted(L,key=lambda s:-TIE.get(s,L[s]['d'][0]))
NAME={'elk-city':'Elk City','council-grove-city':'Council Grove City','winfield-city':'Winfield City','gardner-city':'Gardner City','wabaunsee-county':'Lake Wabaunsee','wilson-county-sfl':'Wilson County','leavenworth-county-sfl':'Leavenworth County','wyandotte-county':'Wyandotte County','chase-county-sfl':'Chase County','douglas-county-sfl':'Douglas County','madison-city':'Madison City','louisburg-sfl':'Middle Creek','cedar-creek-garnett':'Cedar Creek, Garnett','cedar-creek':'Cedar Creek*','bone-creek':'Bone Creek*','miola':'Lake Miola','eureka':'Eureka City','pleasanton-reservoir':'Pleasanton','strowbridge-reservoir':'Strowbridge','herington-reservoir':'Herington Reservoir','herington-city':'Herington City','sedan-city-south':'Sedan City South','yates-center-reservoir':'Yates Center','moline-reservoir':'Moline','augusta-city':'Augusta City','augusta-santa-fe':'Augusta Santa Fe','severy-city':'Severy City','atchison-county-park':'Atchison Co. Park','parsons':'Lake Parsons','pony-creek':'Pony Creek'}
name=lambda s:NAME.get(s,L[s]['k'])
F=lambda z:ImageFont.truetype('/tmp/bc.ttf',z);I=lambda z,w='SemiBold':ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{w}.otf',z)
BG=(12,18,46);CREAM=(250,243,226);GOLD=(246,181,64);SOFT=(188,196,220)
def art(s):
    p=D+s+'.png'
    if not os.path.exists(p):return None
    a=cv2.imread(p)[...,::-1];bg=a[2,2].astype(np.int16);d=np.abs(a.astype(np.int16)-bg).max(2)
    m=cv2.GaussianBlur((d>16).astype(np.uint8)*255,(0,0),2)>127;y,x=np.where(m);b=(x.min(),y.min(),x.max()+1,y.max()+1);return a[b[1]:b[3],b[0]:b[2]],m[b[1]:b[3],b[0]:b[2]].sum(),bg
def tone(a):
    """the empty lake is the bright part, the land around it sits back. Nothing is redrawn."""
    h=cv2.cvtColor(a,cv2.COLOR_RGB2HSV).astype(np.float32);H_,S_,V_=h[...,0],h[...,1],h[...,2]
    g=np.clip((H_-26)/8,0,1)*np.clip((80-H_)/6,0,1)*np.clip((S_-46)/30,0,1);g=cv2.GaussianBlur(g,(0,0),.7)   # 1 on grass, 0 on lakebed
    V2=V_*(1.24-.44*g);S2=S_*(1.12-.10*g);H2=H_+5*g-2.0*(1-g)*(H_<30)
    return cv2.cvtColor(np.clip(np.dstack([H2,S2,V2]),0,255).astype(np.uint8),cv2.COLOR_HSV2RGB)
def put(cv,s,cx,cy,bw,bh,area):
    r=art(s)
    if r is None:return
    a,m,bg=r;h,w=a.shape[:2];k=min(math.sqrt(area/m),bw/w,bh/h);z=(max(1,round(w*k)),max(1,round(h*k)));q=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC
    dist=np.abs(a.astype(np.int16)-bg).max(2).astype(np.float32);al=cv2.resize(np.clip((dist-3)/16,0,1),z,interpolation=q)[...,None];al2=cv2.resize(np.clip((dist-14)/70,0,1),z,interpolation=q)[...,None];a=cv2.resize(a,z,interpolation=q);a=a*(1-al2)+tone(a).astype(np.float32)*al2
    h,w=a.shape[:2];x=int(round(cx-w/2));y=int(round(cy-h/2));x0,y0=max(0,x),max(0,y);x1,y1=min(W,x+w),min(H,y+h);sl=(slice(y0-y,y1-y),slice(x0-x,x1-x));u=cv[y0:y1,x0:x1].astype(np.float32)
    cv[y0:y1,x0:x1]=np.maximum(u,u*(1-al[sl])+a[sl]*al[sl]).astype(np.uint8)
def fit(d,t,z,w):
    while z>12 and d.textlength(t,font=F(z))>w:z-=1
    return F(z)
def shade(d,xy,t,f,c,an='ma'):
    d.text(xy,t,font=f,fill=c,anchor=an,stroke_width=max(2,f.size//11),stroke_fill=BG)
def main(out):
    cv=np.empty((H,W,3),np.uint8);cv[:]=BG;top=280;rows=[(346,[ORD[0],ORD[1],ORD[2],ORD[3]],[1.62,.86,.86,.86],56,1.0),(264,ORD[4:10],[1]*6,38,1.0)]+[(181,ORD[10+8*i:18+8*i],[1]*8,29,1.0) for i in range(6)]
    M=26;lab=[];y=top
    for h,ids,wt,z,_ in rows:
        tw=sum(wt);x=M;tx=z*1.02+z*.92+8
        for s,w in zip(ids,wt):
            cw=(W-2*M)*w/tw;ah=h-tx;big=z>50;put(cv,s,x+cw/2,y+ah/2+(9 if big else 4),cw*(1.0 if big else 1.05),ah*(1.03 if big else 1.10),cw*ah*.72);lab.append((s,x+cw/2,y+ah+2,cw,z));x+=cw
        y+=h
    im=Image.fromarray(cv);d=ImageDraw.Draw(im)
    for s,cx,ty,cw,z in lab:
        f=fit(d,name(s),z,cw-12);shade(d,(cx,ty+(z-f.size)*.6),name(s),f,CREAM);shade(d,(cx,ty+z*.98),f"{L[s]['d'][0]} ft",F(round(z*.92)),GOLD)
    # the stripes off the logo
    for i,c in enumerate(((247,226,168),(241,180,72),(233,128,48),(214,72,44),(176,44,84),(112,62,146),(62,118,170),(32,58,110))):d.rectangle((round(W*i/8),0,round(W*(i+1)/8),11),fill=c)
    lg=Image.open('/home/claude/tactical-engine/docs/logo.png').convert('RGBA');z=232;lg=lg.resize((z,round(z*lg.height/lg.width)),Image.LANCZOS);im.paste(lg,(W-z-30,24),lg)
    d.text((44,24),'58 Kansas lakes',font=F(150),fill=CREAM);d.text((44,24+128),'with the water let out',font=F(104),fill=GOLD)
    d.text((46+d.textlength('with the water let out',font=F(104))+34,24+128+27),'Deepest to shallowest.',font=I(36),fill=CREAM);d.text((46+d.textlength('with the water let out',font=F(104))+34,24+128+72),'Find yours.',font=I(36),fill=CREAM)
    t="Depths: Kansas Biological Survey, University of Kansas, mostly 2006 to 2013. Land: USGS. Heights are stretched so you can see them.";d.text((W/2,H-52),t,font=I(20,'Medium'),fill=SOFT,anchor='ma')
    d.text((W/2,H-27),'*No depth survey. Shaped from the land as it was before the dam.',font=I(20,'Medium'),fill=SOFT,anchor='ma')
    im.save(out,quality=93,subsampling=0);return im
if __name__=='__main__':
    im=main(sys.argv[1] if len(sys.argv)>1 else '/home/claude/poster/58.jpg');im.resize((820,1025),Image.LANCZOS).save('/tmp/p1.png');im.resize((400,500),Image.LANCZOS).save('/tmp/p0.png');print(ORD)
