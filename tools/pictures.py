"""3D pictures, share cards and the two science figures."""
import json,sys,numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.ticker import FuncFormatter,NullFormatter
from PIL import Image,ImageDraw,ImageFont
R=__file__.rsplit('/tools',1)[0];sys.path.insert(0,R+'/data');import public_lakes as P
O=json.load(open(sys.argv[1]));TT=sys.argv[2];HE=sys.argv[3];BC=fm.FontProperties(fname=TT);L={l['s']:l for l in O['LAKES']};BG='#0a1820';D=R+'/docs/'
nm=lambda l:l['k'] if 'Lake' in l['k'] else l['k']+' Lake'
def card(im,big,small,out):
    im=im.convert('RGB');s=max(1200/im.width,630/im.height);im=im.resize((round(im.width*s),round(im.height*s)),3);x=(im.width-1200)//2;y=(im.height-630)//2;im=im.crop((x,y,x+1200,y+630))
    g=np.zeros((630,1200),float);yy=np.arange(630)[:,None]/630;g[:]=np.clip((yy-.42)/.4,0,.92);a=np.asarray(im).astype(float);bg=np.array([10,24,32.]);a=a*(1-g[...,None])+bg*g[...,None];im=Image.fromarray(a.astype('uint8'));d=ImageDraw.Draw(im)
    z=104
    while d.textlength(big,ImageFont.truetype(TT,z))>1090:z-=4
    d.text((54,500),big,font=ImageFont.truetype(TT,z),fill='white',anchor='ls');d.text((56,565),small,font=ImageFont.truetype(TT,42),fill='#f2b33d',anchor='ls');d.text((1146,50),'FLORES FISHING',font=ImageFont.truetype(TT,30),fill='white',anchor='rs');im.save(out,quality=84,optimize=True)
for s in P.PUBLIC:
    im=Image.open(f'{HE}/{s}.png').convert('RGB');im.save(f'{D}lakes/img/{s}.webp',quality=82,method=6);im.resize((600,400),3).save(f'{D}lakes/img/{s}-s.webp',quality=78,method=6);card(im,nm(L[s]),'Depth map, live level, limits',f'{D}lakes/img/{s}-card.jpg')
# tagged fish, five months
T=json.loads(open(D+'app/track.js').read().split('const TRACK=')[1].rstrip().rstrip(';'));t=np.array(Image.open(D+'app/t-milford.png'));r=t[:,:,0].astype(float);m=r>0;dep=np.where(m,(r-20)/2,np.nan)
from matplotlib.colors import LinearSegmentedColormap
cm=LinearSegmentedColormap.from_list('w',['#8fd3e2','#2f8fbd','#1d5f9c','#12366d']);HUE=['#5cc6f2','#ffb13d','#ff6a45'];HUE=['#ffffff','#ffb13d','#ff6a45'];MK=['o','s','^'];rng=np.random.default_rng(4)
fig,ax=plt.subplots(1,5,figsize=(15,7.4),facecolor=BG);plt.subplots_adjust(.01,.13,.99,.86,.02)
for a,k,n in zip(ax,'7 8 9 10 11'.split(),['July','August','September','October','November']):
    a.set_facecolor(BG);a.axis('off');a.imshow(dep,cmap=cm,alpha=.62);a.contour(np.where(m,1.,0.),[.5],colors='#dff1f3',linewidths=.8)
    G=[0,0,0];seen=[]
    for x,y,g in T[k]:
        G[g]+=1
        for q in range(200):
            u,v=x+rng.normal()*(3+q/40),y+rng.normal()*(3+q/40)
            if 0<=int(v)<m.shape[0] and 0<=int(u)<m.shape[1] and m[int(v),int(u)] and all((u-e)**2+(v-f)**2>16 for e,f in seen):break
        seen.append((u,v));a.scatter([u],[v],s=62,color=HUE[g],marker=MK[g],edgecolor='#0a1820',linewidth=.8,zorder=4)
    a.set_xlim(30,206);a.set_ylim(330,30);a.set_title(n,fontproperties=BC,size=27,color='white',pad=6)
for i,(g,x) in enumerate((('Spread down the lake',.18),('Stayed around the narrows',.43),('Stayed by Madison Creek',.71))):
    fig.text(x,.06,g,size=17,color='white',va='center');fig.add_artist(plt.Line2D([x-.012],[.062],marker=MK[i],color=HUE[i],markersize=11,linestyle=''))
fig.savefig('/tmp/f.png',dpi=100,facecolor=BG);im=Image.open('/tmp/f.png').convert('RGB');im.save(D+'science/img/milford-tagged-blue-catfish.webp',quality=86,method=6);card(im,'31 tagged fish, one lake','Where blue catfish went at Milford',D+'science/img/milford-card.jpg');plt.close(fig)
# phone version: July and November only
fig,ax=plt.subplots(1,2,figsize=(7.2,8.2),facecolor=BG);im5=Image.open('/tmp/f.png')
w=im5.width/5;A=im5.crop((int(.01*im5.width),0,int(.206*im5.width),650));B=im5.crop((int(.794*im5.width),0,int(.99*im5.width),650));N=Image.new('RGB',(A.width+B.width+10,650),BG);N.paste(A,(0,0));N.paste(B,(A.width+10,0));N.convert('RGB').save(D+'science/img/milford-july-november.webp',quality=86,method=6);plt.close(fig)
