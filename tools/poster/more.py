"""The other nine pictures in the run: two lakes, three lakes, four fish, three rankings."""
import sys;sys.path.insert(0,'/home/claude/poster')
import make as M
from make import *
from truth import *
SL=(21,28,33)
def new(w=CW,h=CH,bg=BG):
    M.W,M.H=w,h;cv=np.empty((h,w,3),np.uint8);cv[:]=bg;return cv
def two(out):
    cv=new();M.put(cv,'el-dorado',290,560,500,470,500*470*.62);M.put(cv,'tuttle-creek',790,560,500,470,500*470*.62);im=Image.fromarray(cv);d=ImageDraw.Draw(im);stripes(d,CW)
    para(d,(54,34),'How long does it take to grow {a 30 inch blue cat?}',104,980,2,.96)
    for cx,n,y,c in((290,'El Dorado','14 years','67 counted'),(790,'Tuttle Creek','8 years','33 counted')):
        d.text((cx,808),n,font=F(62),fill=CREAM,anchor='ma',stroke_width=6,stroke_fill=BG);d.text((cx,868),y,font=F(128),fill=GOLD,anchor='ma');d.text((cx,1018),c,font=I(30),fill=CREAM,anchor='ma')
    d.line((540,300,540,1030),fill=(52,62,104),width=2);para(d,(54,1088),'More mouths, same groceries.',92,980,1);d.line((56,1232,CW-56,1232),fill=(52,62,104),width=2)
    d.text((56,1250),"Growth: KDWP, about 14 years and as little as 8. Counts: blue cats 20 inches or",font=I(20,'Medium'),fill=SOFT);d.text((56,1278),"longer per round, KDWP 2026. Depth: Kansas Biological Survey. Land: USGS.",font=I(20,'Medium'),fill=SOFT);logo(im,88,CW-132,1244);im.save(out,quality=90,subsampling=0)
def three(out):
    cv=new();Y=(415,720,1025)
    for s,y in zip(('bone-creek','cedar-creek','lake-fort-scott'),Y):M.put(cv,s,300,y,520,292,520*292*.66)
    im=Image.fromarray(cv);d=ImageDraw.Draw(im);stripes(d,CW);d.text((54,30),'Three lakes. One Saturday.',font=F(104),fill=CREAM);d.text((56,146),'First Kansas Kayak Anglers derby of the year, March 20',font=F(46),fill=GOLD)
    for (n,a,b),y in zip((('Bone Creek','515 acres','You can see down 9 feet'),('Cedar Creek','218 acres','Mostly standing trees'),('Lake Fort Scott','344 acres','2nd of 13 for largemouth')),Y):
        d.text((590,y-96),n,font=F(74),fill=CREAM);d.text((592,y-8),a,font=I(34),fill=GOLD);d.text((592,y+38),b,font=I(34),fill=CREAM)
    d.line((56,1232,CW-56,1232),fill=(52,62,104),width=2);d.text((56,1250),'Clarity: state health department. Bass: KDWP 2026 forecast. Depth: Kansas Biological',font=I(20,'Medium'),fill=SOFT);d.text((56,1278),'Survey at Fort Scott, land before the dam at the other two. Land: USGS.',font=I(20,'Medium'),fill=SOFT);logo(im,88,CW-132,1244);im.save(out,quality=90,subsampling=0)
def plate(im,n,x,y,w,crop=None):
    """a drawing laid on the page with its edges faded out"""
    p=Image.open(P+n+'.webp').convert('RGB')
    if crop:p=p.crop(crop)
    h=round(w*p.height/p.width);p=p.resize((w,h),Image.LANCZOS);a=np.asarray(p).astype(np.float32);bg=np.array(p.getpixel((3,3)),np.float32);t=np.array(SL,np.float32)
    k=np.clip(np.abs(a-bg).max(2,keepdims=True)/26,0,1);a=a*k+t*(1-k);yy,xx=np.mgrid[0:h,0:w];e=np.clip(np.minimum(np.minimum(xx,w-1-xx),np.minimum(yy,h-1-yy))/14,0,1)[...,None];im.paste(Image.fromarray((a*e+t*(1-e)).astype(np.uint8)),(x,y));return h
AI="Drawings made with AI, then corrected against field guides."
def foot(im,d,t1,t2='',w=CW,h=CH):
    d.line((56,h-118,w-56,h-118),fill=(58,70,80),width=2);d.text((56,h-100),t1,font=I(20,'Medium'),fill=SOFT)
    if t2:d.text((56,h-72),t2,font=I(20,'Medium'),fill=SOFT)
    logo(im,88,w-132,h-106)
def trio(out):
    im=Image.new('RGB',(CW,CH),SL);d=ImageDraw.Draw(im);para(d,(54,34),"Which one's {the walleye?}",128,980,1,bg=SL);d.text((56,172),"One's a walleye, one's a sauger, one's a cross of the two.",font=I(33),fill=CREAM)
    for i,n in enumerate(('sauger','walleye','saugeye')):
        y=228+i*330;plate(im,n,190,y,780);d=ImageDraw.Draw(im);d.ellipse((56,y+140,156,y+240),fill=GOLD);d.text((106,y+188),str(i+1),font=F(84),fill=(22,26,40),anchor='mm')
    foot(im,d,'Look at the front fin on the back first. Then the bottom tip of the tail.',AI);im.save(out,quality=91,subsampling=0)
def cats(out):
    im=Image.new('RGB',(CW,CH),SL);d=ImageDraw.Draw(im);d.text((54,30),'Blue cat or channel cat?',font=F(112),fill=CREAM);d.text((56,150),"Color won't tell you. Count the bottom fin.",font=F(54),fill=GOLD)
    plate(im,'blue-catfish',150,214,780);plate(im,'channel-catfish',170,880,740)
    for x,n,a,b in((40,'count-blue','Blue: 30 rays or more','Straight edge'),(552,'count-channel','Channel: fewer than 30','Round edge')):
        p=Image.open(P+n+'.webp').convert('RGB');w=488;h=round(w*p.height/p.width);p=p.resize((w,h),Image.LANCZOS);im.paste(p,(x,588));d=ImageDraw.Draw(im);d.rectangle((x,588,x+w-1,588+h-1),outline=(96,108,122),width=2);d.text((x+w/2,588+h+8),a,font=F(44),fill=CREAM,anchor='ma',stroke_width=4,stroke_fill=SL)
    foot(im,d,'The number is Kansas law: 30 or more rays is a blue, fewer than 30 is a channel.',AI);im.save(out,quality=91,subsampling=0)
def one(n,truth,cred,out,z=96):
    im=Image.new('RGB',(CW,CH),SL);d=ImageDraw.Draw(im);plate(im,n,20,70,1040);d=ImageDraw.Draw(im);para(d,(54,690),truth,z,980,5,1.0,bg=SL);foot(im,d,cred,AI.replace('Drawings','Drawing'));im.save(out,quality=91,subsampling=0)
if __name__=='__main__':
    two(O+'15-el-dorado-tuttle.jpg');three(O+'25-three-lakes.jpg');trio(O+'08-walleye-sauger-saugeye.jpg');cats(O+'14-blue-or-channel.jpg')
    one('gizzard-shad','Kansas took {99.8 percent of the shad} out of a lake to help the bluegill and bass. Two summers later {they were right back where they started.}','Montgomery State Fishing Lake. Neely, Koch and Lynott, 2018.',O+'12-shad.jpg')
    one('bluegill',"Kansas tried a special limit to grow {bigger bluegill.} They measured it for years. It didn't work. {So they took it off.}",'Neely and others, 2024. The rule came off January 1, 2027.',O+'20-bluegill.jpg')
    s=Image.new('RGB',(6*330,412),'white')
    for k,n in enumerate(('08-walleye-sauger-saugeye','12-shad','14-blue-or-channel','15-el-dorado-tuttle','20-bluegill','25-three-lakes')):s.paste(Image.open(O+n+'.jpg').resize((324,405),Image.LANCZOS),(k*330,0))
    s.save('/tmp/more6.jpg',quality=92)
