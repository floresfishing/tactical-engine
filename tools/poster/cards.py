"""One close-up per lake, for answering people who name theirs."""
import sys;sys.path.insert(0,'/home/claude/poster')
from make import *
CW,CH=1080,1350
def card(s,out):
    global W,H
    import make as M
    M.W,M.H=CW,CH;cv=np.empty((CH,CW,3),np.uint8);cv[:]=BG
    M.put(cv,s,CW/2,700,1064,860,1064*860*.62)
    im=Image.fromarray(cv);d=ImageDraw.Draw(im)
    for i,c in enumerate(((247,226,168),(241,180,72),(233,128,48),(214,72,44),(176,44,84),(112,62,146),(62,118,170),(32,58,110))):d.rectangle((round(CW*i/8),0,round(CW*(i+1)/8),11),fill=c)
    n=FULL.get(s,name(s)).replace('*','');f=fit(d,n,150,CW-110);d.text((54,34+(150-f.size)*.5),n,font=f,fill=CREAM,stroke_width=6,stroke_fill=BG);d.text((56,190),'with the water let out',font=F(62),fill=GOLD,stroke_width=5,stroke_fill=BG)
    mx,av,ac,yr=L[s]['d'];x=56
    for big,small in((f'{mx} ft','at the deepest'),(f'{av} ft','on average'),(f'{ac:,}','acres')):
        d.text((x,1142),big,font=F(84),fill=CREAM,stroke_width=5,stroke_fill=BG);w1=d.textlength(big,font=F(84));d.text((x+2,1232),small,font=I(28,'Medium'),fill=SOFT);x+=max(w1,d.textlength(small,font=I(28,'Medium')))+54
    t=f'Kansas Biological Survey depth map, {yr}. Land: USGS. Heights stretched.' if L[s]['src']=='survey' else 'No depth survey. Shaped from the land before the dam. Heights stretched.';t='Kansas Biological Survey depth map, 2007. Dredged in 2016. Heights stretched.' if s=='john-redmond' else t;d.text((57,1294),t,font=I(21,'Medium'),fill=SOFT)
    lg=Image.open('/home/claude/tactical-engine/docs/logo.png').convert('RGBA');z=196;lg=lg.resize((z,round(z*lg.height/lg.width)),Image.LANCZOS);im.paste(lg,(CW-z-40,CH-z-34),lg)
    im.save(out,quality=88,subsampling=0)
FULL={'wilson-county-sfl':'Wilson State Fishing Lake','leavenworth-county-sfl':'Leavenworth State Lake','chase-county-sfl':'Chase State Lake','douglas-county-sfl':'Douglas State Lake','louisburg-sfl':'Louisburg Middle Creek','council-grove-city':'Council Grove City Lake','winfield-city':'Winfield City Lake','gardner-city':'Gardner City Lake','madison-city':'Madison City Lake','herington-city':'Herington City Lake','sedan-city-south':'Sedan City South Lake','augusta-city':'Augusta City Lake','augusta-santa-fe':'Augusta Santa Fe Lake','severy-city':'Severy City Lake','atchison-county-park':'Atchison County Park Lake','wyandotte-county':'Wyandotte County Lake','elk-city':'Elk City Lake','moline-reservoir':'Moline Reservoir','pleasanton-reservoir':'Pleasanton Reservoir','strowbridge-reservoir':'Strowbridge Reservoir','yates-center-reservoir':'Yates Center Reservoir','eureka':'Eureka Lake','cedar-creek-garnett':'Cedar Creek at Garnett'}
if __name__=='__main__':
    O='/home/claude/poster/cards/';os.makedirs(O,exist_ok=True)
    for s in(sys.argv[1].split(',') if len(sys.argv)>1 else ORD):card(s,O+s+'.jpg')
