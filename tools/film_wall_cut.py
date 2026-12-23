"""Puts the hard-cut clip together: four lakes, then four at once, twelve at once, forty eight at once, then the end words. No zooms, no flashes. python3 bang_cut.py out.mp4 | python3 bang_cut.py look 0,60,..."""
import sys,json,subprocess,os,math,numpy as np,cv2
sys.path.insert(0,'/home/claude/tactical-engine/tools')
from mapcards import *
O='/home/claude/three/bang/';W,H,F=1080,1920,30;B=24
HERO=['clinton','el-dorado','perry','milford'];FOUR=['tuttle-creek','hillsdale','melvern','lake-shawnee']
TWELVE=['marion','pomona','elk-city','big-hill','wyandotte-county','lovewell','council-grove','fall-river','kirwin','lone-star','john-redmond','toronto']
rd=lambda p:cv2.imread(O+p);ez=lambda x:(lambda x:x*x*(3-2*x))(max(0,min(1,x)))
def fit(t,z,w):
    while BC(z).getlength(t)>w:z-=1
    return BC(z)
def word(im,xy,t,f,c,sw,anchor='ls'):
    p=Image.fromarray(im[...,::-1]);ImageDraw.Draw(p).text(xy,t,font=f,fill=c,anchor=anchor,stroke_width=sw,stroke_fill=NAVY);return np.asarray(p)[...,::-1].copy()
def mask(paint):                      # words drawn once, laid on every frame
    im=Image.new('RGBA',(W,H),(0,0,0,0));paint(im,ImageDraw.Draw(im));a=np.asarray(im);return a[...,2::-1].astype('f4'),a[...,3:].astype('f4')/255
def lay(f,m):return (f*(1-m[1])+m[0]*m[1]).astype(np.uint8)
def grad(im):
    y=np.arange(H,dtype='f4');a=np.clip(1-(y-170)/330,0,1);a=(a*a*(3-2*a)*.86*255).astype(np.uint8);b=np.zeros((H,W,4),np.uint8);b[...,:3]=NAVY;b[...,3]=a[:,None];im.alpha_composite(Image.fromarray(b))
SRC='University of Kansas sonar. Heights are stretched.'
def hero_words(s):
    def paint(im,d):grad(im);d=ImageDraw.Draw(im);n=name(s);d.text((60,300),n,font=fit(n,170,940),fill=CREAM+(255,),anchor='ls',stroke_width=7,stroke_fill=NAVY+(255,));d.text((62,1541),SRC,font=IN(25),fill=SOFT+(255,),anchor='ls',stroke_width=3,stroke_fill=NAVY+(255,))
    return mask(paint)
TIDS=[l['s'] for l in json.load(open(O+'lakes.json')) if os.path.exists(O+f"tile-{l['s']}-08.jpg")]
class Tile:
    def __init__(s,k,w,h,z):
        s.f=[cv2.resize(rd(f'tile-{k}-{i:02d}.jpg'),(w,h),interpolation=cv2.INTER_AREA) for i in range(9)];n=LK[k]['k'];ft=fit(n,z,w-16);s.f=[word(x,(10,z+6),n,ft,CREAM,2) for x in s.f]
    def at(s,k):
        k=max(0,min(1,k))*8;i=min(7,int(k));u=k-i;return s.f[i] if u<.02 else cv2.addWeighted(s.f[i],1-u,s.f[i+1],u,0)
def grid(tiles,c,w,h,ks):
    f=np.zeros((H,W,3),np.uint8);f[:]=NAVY[::-1]
    for j,(t,k) in enumerate(zip(tiles,ks)):y,x=j//c*h,j%c*w;f[y:y+h,x:x+w]=t.at(k)
    return f
def end_words():
    def paint(im,d):
        L=Image.open(D+'logo.png').convert('RGBA');w=470;L=L.resize((w,round(w*L.height/L.width)),Image.LANCZOS);im.alpha_composite(L,((W-w)//2,430));d=ImageDraw.Draw(im)
        d.text((W/2,1080),'Now drain yours.',font=BC(150),fill=CREAM+(255,),anchor='ms',stroke_width=8,stroke_fill=NAVY+(255,));d.text((W/2,1188),'58 Kansas lakes in 3D. Free.',font=BC(82),fill=SUN+(255,),anchor='ms',stroke_width=6,stroke_fill=NAVY+(255,))
        d.text((W/2,1541),SRC,font=IN(25),fill=SOFT+(255,),anchor='ms',stroke_width=3,stroke_fill=NAVY+(255,))
    return mask(paint)
def frames(want=None):
    n=0;need=lambda:want is None or n in want
    for s in HERO:
        m=hero_words(s)
        for i in range(2*B if s=='clinton' else B):
            if need():yield n,lay(rd(f'hero-{s}-{i:02d}.jpg'),m)
            n+=1
    q=[[word(rd(f'four-{s}-{i:02d}.jpg'),(28,88),name(s),fit(name(s),78,480),CREAM,4) for i in range(B)] for s in FOUR] if want is None or any(5*B<=x<6*B for x in want) else None
    for i in range(B):
        if need():yield n,np.vstack([np.hstack([q[0][i],q[1][i]]),np.hstack([q[2][i],q[3][i]])])
        n+=1
    T=[Tile(s,360,480,46) for s in TWELVE]
    for i in range(B):
        if need():yield n,grid(T,3,360,480,[ez((i-1)/16)]*12)
        n+=1
    ids=sorted(TIDS,key=lambda k:LK[k]['k'])[:48];T=[Tile(s,180,240,26) for s in ids];dl=[(j//6)*1.6+abs(j%6-2.5)*.7 for j in range(48)]      # goes out from the top down
    for i in range(2*B):
        if need():yield n,grid(T,6,180,240,[ez((i-2-d)/18) for d in dl])
        n+=1
    dry=grid(T,6,180,240,[1]*48);dry=(dry*.30+np.array(NAVY[::-1])*.70).astype(np.uint8);dry=lay(dry,end_words())
    for i in range(int(2.25*B)):
        if need():yield n,dry
        n+=1
if __name__=='__main__':
    if sys.argv[1]=='look':
        w=[int(x) for x in sys.argv[2].split(',')];a=[cv2.resize(f,(360,640),interpolation=cv2.INTER_AREA) for _,f in frames(w)];cv2.imwrite('/home/claude/three/chk/bang.jpg',np.vstack([np.hstack(a[i:i+5]+[np.zeros_like(a[0])]*(5-len(a[i:i+5]))) for i in range(0,len(a),5)]))
    else:
        out=sys.argv[1];ff=subprocess.Popen(f"ffmpeg -y -loglevel error -f rawvideo -pix_fmt bgr24 -s {W}x{H} -r {F} -i - -f lavfi -i anullsrc=r=44100:cl=stereo -shortest -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p -c:a aac -b:a 96k -movflags +faststart".split()+[out+'.part.mp4'],stdin=subprocess.PIPE);k=0
        for _,f in frames():ff.stdin.write(f.tobytes());k+=1
        ff.stdin.close();assert ff.wait()==0;os.replace(out+'.part.mp4',out);print(k,'frames',round(k/F,2),'s',os.path.getsize(out)//1000,'kB')
