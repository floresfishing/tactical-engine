"""Every picture of a lake on the site, from the app's own 3D and map. Run tools/shots.py first.
   python3 tools/newpics.py <folder of shots> [slug,slug]
   Makes docs/lakes/img (picture, small, link card, flat map), docs/drain/img (link card, small) and docs/app/cards (the one people send)."""
import sys,os,re,json
SH=os.path.abspath(sys.argv[1]);ONLY=sys.argv[2].split(',') if len(sys.argv)>2 and sys.argv[2] else None
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from mapcards import *
sys.path.insert(0,REPO+'data')
import public_lakes as P
STR=((247,226,168),(241,180,72),(233,128,48),(214,72,44),(176,44,84),(112,62,146),(62,118,170),(32,58,110))
HOLD=('bone-creek','cedar-creek','lake-fort-scott')

def stripes(d,w,h=11):
    for i,c in enumerate(STR):d.rectangle((round(w*i/8),0,round(w*(i+1)/8),h),fill=c)

def cut(p):
    """the lake and its land, cut out of the shot, with how see-through each bit is"""
    a=cv2.imread(p)[...,::-1];bg=a[2:8,2:8].reshape(-1,3).mean(0)
    d=np.abs(a.astype('f4')-bg).max(2);m=cv2.morphologyEx((d>9).astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
    ys,xs=np.where(m);y0,y1,x0,x1=max(0,ys.min()-6),ys.max()+7,max(0,xs.min()-6),xs.max()+7
    H,W=d.shape;yy,xx=np.mgrid[0:H,0:W];e=np.clip(np.minimum(np.minimum(xx,W-1-xx),np.minimum(yy,H-1-yy))/34,0,1);e=e*e*(3-2*e)      # land that runs off the shot fades out instead of ending in a straight line
    return a[y0:y1,x0:x1],(np.clip(d/14,0,1)*e)[y0:y1,x0:x1]

def put(cv,c,cx,cy,bw,bh):
    a,al=c;h,w=al.shape;k=min(bw/w,bh/h);z=(max(1,round(w*k)),max(1,round(h*k)));q=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC
    a=cv2.resize(a,z,interpolation=q).astype('f4');al=cv2.resize(al,z,interpolation=q)[...,None]
    x,y=round(cx-z[0]/2),round(cy-z[1]/2);s=cv[y:y+z[1],x:x+z[0]].astype('f4')
    cv[y:y+z[1],x:x+z[0]]=(s*(1-al)+a*al).clip(0,255).astype(np.uint8)

def logo(im,z,x,y):
    lg=Image.open(D+'logo.png').convert('RGBA');lg=lg.resize((z,round(z*lg.height/lg.width)),Image.LANCZOS);im.paste(lg,(x,y-lg.height),lg)

def lines(d,n,z,w,least=58):
    ws=n.split();ln=[n]
    if d.textlength(n,font=BC(z))>w and len(ws)>1:
        k=min(range(1,len(ws)),key=lambda k:max(d.textlength(' '.join(ws[:k]),font=BC(z)),d.textlength(' '.join(ws[k:]),font=BC(z))))
        ln=[' '.join(ws[:k]),' '.join(ws[k:])]
    while z>least and max(d.textlength(t,font=BC(z)) for t in ln)>w:z-=2
    return ln,z

def wide(s,c,sub,small,out,q=84):
    cv=np.empty((630,1200,3),np.uint8);cv[:]=NAVY;put(cv,c,822,324,730,584)
    im=Image.fromarray(cv);d=ImageDraw.Draw(im);stripes(d,1200,9);ln,z=lines(d,name(s),112,452);y=66
    for t in ln:d.text((48,y),t,font=BC(z),fill=CREAM,stroke_width=6,stroke_fill=NAVY);y+=round(z*.96)
    d.text((50,y+16),sub,font=BC(48),fill=SUN,stroke_width=5,stroke_fill=NAVY)
    d.text((50,y+84),small,font=IN(27),fill=SOFT,stroke_width=4,stroke_fill=NAVY)
    logo(im,128,44,630-34);im.save(out,quality=q,optimize=True,progressive=True)

def send(s,c,out):
    cv=np.empty((1350,1080,3),np.uint8);cv[:]=NAVY;put(cv,c,540,680,1040,850)
    im=Image.fromarray(cv);d=ImageDraw.Draw(im);stripes(d,1080);n=name(s);z=118
    while BC(z).getlength(n)>972:z-=3
    d.text((54,128),n,font=BC(z),fill=CREAM,anchor='ls',stroke_width=5,stroke_fill=NAVY)
    d.text((56,192),'with the water let out',font=BC(56),fill=SUN,anchor='ls',stroke_width=5,stroke_fill=NAVY)
    mx,av,ac,yr=LK[s]['d'];x=56
    for b,t in((f'{av} feet','deep on average'),(f'{ac:,}','acres')):
        d.text((x,1206),b,font=BC(80),fill=CREAM,anchor='ls',stroke_width=5,stroke_fill=NAVY)
        d.text((x+2,1250),t,font=IN(28),fill=SOFT,anchor='ls');x+=max(BC(80).getlength(b),IN(28).getlength(t))+56
    t='U.S. Geological Survey sonar, 2024. The bottom is stretched.' if yr==2024 else f'University of Kansas sonar, {yr}. The bottom is stretched.' if LK[s]['src']=='survey' else 'No depth survey. Shaped from old federal maps. The bottom is stretched.'
    if s in SL.LAKES:t=f"State of Kansas sonar{', '+str(y) if (y:=LK[s]['d'][3]) else ''}. The bottom is stretched so you can see it."
    if s=='john-redmond':t='University of Kansas sonar, 2007. Dredged in 2016. The bottom is stretched.'
    d.text((57,1322),t,font=IN(23),fill=SOFT,anchor='ls');logo(im,160,1080-44-160,1350-26);im.save(out,quality=88,subsampling=0)

def mapwide(s,big,sub,small,out,q=86,box=(600,56,1150,574)):
    """link card with the depth map running under the words"""
    S=2;im,m,T,k,_=render(s,1200,630,box,S,turn=False,land=.62);labels(im,m,T,S,size=21,gap=64,every=300,top=20,low=20);A=np.asarray(im).astype('f4')
    g=np.clip((640*S-np.arange(im.width))/(330*S),0,1);g=(g*g*(3-2*g)*.96)[None,:,None];im=Image.fromarray((A*(1-g)+np.array(NAVY,'f4')*g).astype(np.uint8)).resize((1200,630),Image.LANCZOS)
    d=ImageDraw.Draw(im);stripes(d,1200,9);ln,z=lines(d,big,112,500);y=66
    for t in ln:d.text((48,y),t,font=BC(z),fill=CREAM,stroke_width=5,stroke_fill=NAVY);y+=round(z*.96)
    d.text((50,y+18),sub,font=BC(48),fill=SUN,stroke_width=5,stroke_fill=NAVY);d.text((50,y+88),small,font=IN(27),fill=CREAM,stroke_width=4,stroke_fill=NAVY);logo(im,128,44,630-34);im.save(out,quality=q,optimize=True,progressive=True)

def flat(s,out,CW=1200):
    """the flat map on the lake's page: north up, as tall as the lake needs"""
    m=json.load(open(APP+f'm/{s}.json'));Q=np.concatenate([np.array(p).reshape(-1,2) for p in m['shore']]);w,h=Q.max(0)-Q.min(0)
    bh=min(1130,max(430,(CW-140)*h/w));CH=round(bh+70+150);S=2
    im,m,T,k,_=render(s,CW,CH,(70,70,CW-70,70+bh),S,turn=False);im=shade(im,(CH-190)*S,(CH-70)*S,0,.93);labels(im,m,T,S,size=27,top=40,low=125);d=ImageDraw.Draw(im)
    scale_bar(d,56*S,(CH-108)*S,m,k,S,IN(24*S,'SemiBold'));north(d,(CW-66)*S,(CH-122)*S,False,S)
    ramp_bar(d,56*S,(CH-70)*S,(CW-112)*S,22*S,m['mx'],S,IN(22*S,'SemiBold'))
    im=im.resize((CW,CH),Image.LANCZOS);im.save(out,quality=84,method=6);return CH

def doors():
    """the link cards for the front page and the maps page"""
    mapwide('clinton','See the lake before you fish it','99 Kansas lakes. Free.','Depth, level, wind and limits',D+'share.jpg')
    mapwide('el-dorado','Kansas lake depth maps','99 lakes. Free.','Find yours and save it',D+'maps/card.jpg')
    # 12 feet let out, with the gold line: python3 tools/shots.py <folder> clinton 12
    cv=np.empty((630,1200,3),np.uint8);cv[:]=NAVY;put(cv,cut(f'{SH}/clinton-12.png'),600,272,1160,500);im=Image.fromarray(cv);d=ImageDraw.Draw(im);stripes(d,1200,9)
    d.text((600,592),'Biting at 12 feet? See everywhere that deep.',font=BC(66),fill=CREAM,anchor='ms',stroke_width=6,stroke_fill=NAVY);im.save(D+'drain/img/front.jpg',quality=86,optimize=True,progressive=True)
    cv=np.empty((600,960,3),np.uint8);cv[:]=NAVY;put(cv,cut(f'{SH}/wilson-dry.png'),480,300,940,560);Image.fromarray(cv).save(D+'work/wilson.jpg',quality=88)      # the page about Ernesto
if __name__=='__main__':
    if ONLY==['doors']:doors();sys.exit()
    for s in ONLY or list(LK):
        fu,dr=f'{SH}/{s}-full.png',f'{SH}/{s}-dry.png'
        if not(os.path.exists(fu) and os.path.exists(dr)):print('no shot',s);continue
        c=cut(dr);av=LK[s]['d'][1]
        wide(s,c,'with the water let out',f'{av} feet deep on average',D+f'drain/img/{s}.jpg');send(s,c,D+f'app/cards/{s}.jpg')
        q=np.empty((300,300,3),np.uint8);q[:]=NAVY;put(q,c,150,150,292,292);Image.fromarray(q).save(D+f'drain/img/{s}-s.webp',quality=80,method=6)
        if s in P.PUBLIC:
            f=Image.open(fu).convert('RGB').resize((1200,800),Image.LANCZOS);f.save(D+f'lakes/img/{s}.webp',quality=82,method=6)
            f.resize((600,400),Image.LANCZOS).save(D+f'lakes/img/{s}-s.webp',quality=78,method=6)
            ac=f'{LK[s]["d"][2]:,} acres'
            if s in HOLD:wide(s,cut(fu),'Level, wind and limits',ac,D+f'lakes/img/{s}-card.jpg')
            else:
                mapwide(s,name(s),'Depth map, level, limits',ac,D+f'lakes/img/{s}-card.jpg')
                CH=flat(s,D+f'lakes/img/{s}-depth-map.webp');p=D+f'lakes/{s}.html';h=open(p,encoding='utf8').read()
                h2,n=re.subn(rf'(<img src="img/{s}-depth-map\.webp"[^>]*?width=")\d+(" height=")\d+(")',rf'\g<1>1200\g<2>{CH}\g<3>',h)
                assert n==1,(s,n);open(p,'w',encoding='utf8').write(h2)
        print(s,flush=True)
