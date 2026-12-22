"""Three ranking posters, 1638 by 2048."""
import sys;sys.path.insert(0,'/home/claude/poster')
import make as M
from make import *
from truth import *
from more import plate,SL
PW,PH=1638,2048;S=json.load(open('/home/claude/geo/site.json'))
def base(bg=BG):
    im=Image.new('RGB',(PW,PH),bg);d=ImageDraw.Draw(im);stripes(d,PW,12);return im,d
def clear(out):
    W_=S['WATER'];R=sorted(((v[0],v[2],s) for s,v in W_.items() if s in L),key=lambda r:(-r[0],r[1]));n=len(R);im,d=base()
    x0,x1=48,PW-40;cw=(x1-x0)/n;y0=372;k=86;top=np.array((38,150,160),float);mid=np.array((74,120,78),float);low=np.array((112,78,44),float)
    px=np.asarray(im).copy()
    for i,(ft,_,s) in enumerate(R):
        t=np.clip((ft-1)/8.8,0,1)**.62;c=(mid+(top-mid)*(t-.5)*2) if t>.5 else (low+(mid-low)*t*2);xa=int(x0+i*cw)+1;xb=int(x0+(i+1)*cw)-1;ye=int(y0+ft*k);g=np.linspace(1.12,.50,ye-y0)[:,None,None];px[y0:ye,xa:xb]=np.clip(c[None,None,:]*g,0,255)
    im=Image.fromarray(px.astype(np.uint8));d=ImageDraw.Draw(im);d.line((x0,y0,x1,y0),fill=(196,230,236),width=5)
    for i,(ft,_,s) in enumerate(R):
        xc=x0+(i+.5)*cw;ye=y0+ft*k;r=cw*.46;d.ellipse((xc-r,ye-r,xc+r,ye+r),fill=(245,243,236));d.pieslice((xc-r,ye-r,xc+r,ye+r),0,90,fill=(14,18,30));d.pieslice((xc-r,ye-r,xc+r,ye+r),180,270,fill=(14,18,30))
        lab=name(s).replace('*','');v=f"{ft:.1f} ft" if ft>=3 else f"{round(ft*12)} in";f=F(27);w=int(d.textlength(lab+'  '+v,font=f))+8;t=Image.new('RGBA',(w,36),(0,0,0,0));td=ImageDraw.Draw(t);td.text((2,2),lab,font=f,fill=CREAM);td.text((2+td.textlength(lab+'  ',font=f),2),v,font=f,fill=GOLD);t=t.rotate(-90,expand=True);im.paste(t,(int(xc-t.width/2),int(ye+r+8)),t)
    d.text((44,30),'How far down can you see?',font=F(150),fill=CREAM);d.text((46,186),f'{n} Kansas lakes on a summer day, clearest to muddiest',font=F(66),fill=GOLD)
    d.text((46,272),"The state lowers a black and white disk and writes down where it disappears.",font=I(35),fill=CREAM)
    y,z,_=para(d,(700,1130),"Pretty water and good fishing {aren't the same thing.}",112,900,3);
    for i,t in enumerate(("Toronto is next to last here at a foot, and it","came in fourth of 27 lakes for crappie.","Wilson is third, and it had the best","smallmouth count. Different fish like","different water.")):d.text((704,y+22+i*50),t,font=I(37),fill=CREAM)
    d.text((46,PH-62),"The middle reading for each lake, May through September, 2005 to 2020. Kansas Department of Health and Environment. Fish counts: KDWP 2026.",font=I(21,'Medium'),fill=SOFT);logo(im,190,PW-236,PH-290);im.save(out,quality=92,subsampling=0);return R
def crappie(out):
    R=sorted(S['SAMPLE']['crp'],key=lambda r:-r[1]);n=len(R);im,d=base(SL);plate(im,'white-crappie',930,22,690);d=ImageDraw.Draw(im);d.text((46,40),'Crappie',font=F(230),fill=CREAM);d.text((50,298),f"{n} Kansas lakes, ranked by the state's count",font=F(66),fill=GOLD)
    y0=404;h=(PH-150-y0)/n;mx=R[0][1];X=560;W_=PW-X-170
    for i,r in enumerate(R):
        y=y0+i*h;nm=NAME.get(r[5],r[0]).replace('*','')
        nm={'lacygne':'La Cygne','kanopolis':'Kanopolis','webster':'Webster','sebelius':'Sebelius'}.get(r[5],nm);d.text((96,y+h/2),str(i+1),font=F(40),fill=SOFT,anchor='rm');f=fit(d,nm,48,X-130);d.text((116,y+h/2),nm,font=f,fill=CREAM,anchor='lm')
        a=X+W_*r[1]/mx;b=X+W_*r[2]/mx;d.rounded_rectangle((X,y+10,a,y+h-8),6,fill=(86,112,140));d.rounded_rectangle((X,y+10,max(b,X+8),y+h-8),6,fill=GOLD);d.text((a+14,y+h/2),f"{r[1]:.1f}",font=F(42),fill=CREAM,anchor='lm')
    yl=PH-128;xl=900;ly=1700
    d.rounded_rectangle((xl,ly,xl+44,ly+34),6,fill=(86,112,140));d.text((xl+58,ly-2),'8 inches or longer',font=I(33),fill=CREAM);d.rounded_rectangle((xl,ly+54,xl+44,ly+88),6,fill=GOLD);d.text((xl+58,ly+52),'10 inches or longer',font=I(33),fill=CREAM)
    d.text((50,PH-118),"White crappie per round of sampling, KDWP's 2026 forecast. Only lakes whose number I could check, so a missing lake isn't a bad lake.",font=I(22,'Medium'),fill=SOFT);d.text((50,PH-84),"Black crappie are counted separately. "+AI1,font=I(22,'Medium'),fill=SOFT);logo(im,110,PW-150,PH-150);im.save(out,quality=92,subsampling=0);return R
AI1="Drawing made with AI, then corrected against a field guide."
if __name__=='__main__':
    r=clear(O+'06-clarity.jpg');print(len(r),r[:3],r[-3:]);r=crappie(O+'13-crappie.jpg');print(len(r))
    s=Image.new('RGB',(1330,820),'white')
    for k,n in enumerate(('06-clarity','13-crappie')):s.paste(Image.open(O+n+'.jpg').resize((656,820),Image.LANCZOS),(k*668,0))
    s.save('/tmp/rank2.jpg',quality=92)
