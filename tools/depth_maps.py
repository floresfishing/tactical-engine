"""Flat, labeled depth map for each public lake page: docs/lakes/img/<slug>-depth-map.webp. Reads docs/app/t-<slug>.png (depth = (red-20)/2 feet at normal level)."""
import json,sys,math,numpy as np,matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt,matplotlib.patheffects as pe
from matplotlib import font_manager as fm
from matplotlib.colors import LinearSegmentedColormap,BoundaryNorm
from scipy.ndimage import zoom,gaussian_filter
from PIL import Image
ROOT=__file__.rsplit('/tools',1)[0];O=json.load(open(sys.argv[1]));fm.fontManager.addfont(sys.argv[2]);BC=fm.FontProperties(fname=sys.argv[2])
BG='#0a1820';cm=LinearSegmentedColormap.from_list('w',['#bfeaf2','#6cc3da','#2f8fbd','#1d5f9c','#163f7a','#0f2857'])
for s in sys.argv[3:]:
    l=next(x for x in O['LAKES'] if x['s']==s);t=np.array(Image.open(f'{ROOT}/docs/app/t-{s}.png'));r=t[:,:,0].astype(float);m=r>0;d=np.where(m,(r-20)/2,0)
    ys,xs=np.where(m);p=8;y0,y1,x0,x1=max(ys.min()-p,0),ys.max()+p,max(xs.min()-p,0),xs.max()+p;d=d[y0:y1,x0:x1];m=m[y0:y1,x0:x1]
    Z=4;D=gaussian_filter(zoom(d,Z,order=1),2.2);K=gaussian_filter(zoom(m.astype(float),Z,order=1),1.6);D=np.maximum(D,0);H,W=D.shape
    step=10 if l['d'][0]>=36 else 5;top=math.ceil(l['d'][0]/step)*step;lv=np.arange(0,top+step,step)
    land=min(W,H)/max(W,H);w=12;fig=plt.figure(figsize=(w,max(5,min(14,w*H/W+1.9))),facecolor=BG);h=fig.get_figheight()
    ax=fig.add_axes([.02,.02,.96,1-1.75/h]);ax.set_facecolor(BG);ax.set_aspect('equal');ax.axis('off')
    M=np.ma.masked_where(K<.5,D);ax.imshow(np.ma.masked_where(K<.5,D),cmap=cm,norm=BoundaryNorm(lv,cm.N),interpolation='nearest',origin='upper')
    ax.contour(K,[.5],colors='#e9f3f2',linewidths=1.6)
    Dm=np.where(K>=.5,D,np.nan);c=ax.contour(Dm,lv[1:-1] if len(lv)>2 else lv[1:],colors='white',linewidths=.9,alpha=.75)
    for q in ax.clabel(c,fmt=lambda v:f'{v:g}',fontsize=13,inline=True,inline_spacing=3):q.set_fontproperties(BC);q.set_size(15);q.set_path_effects([pe.withStroke(linewidth=2.5,foreground='#0f2f55')])
    ax.set_xlim(0,W);ax.set_ylim(H,0)
    ft=math.sqrt(l['d'][2]*43560/m.sum())/Z;mi=max([x for x in(.25,.5,1,2) if x*5280/ft<W*.3] or [.25]);n=mi*5280/ft
    name=l['k'] if 'Lake' in l['k'] else l['k']+' Lake'
    fig.text(.03,1-.62/h,f'{name} depth map',fontproperties=BC,size=36,color='white',va='center');fig.text(.03,1-1.1/h,f"Feet of water at normal level. "+(f"From the {l['d'][3]} Kansas Biological Survey map." if l['src']=='survey' else 'From federal maps of the valley before the dam. No published survey.')+' Not for steering.',size=14,color='#a9bac0',va='center')
    fig.text(.97,1-.62/h,'floresfishing.github.io/tactical-engine',size=12.5,color='#f2b33d',va='center',ha='right')
    # key
    for i,v in enumerate(lv[:-1]):
        a=fig.add_axes([.03+i*.047,1-1.62/h,.047,.17/h]);a.set_facecolor(cm(BoundaryNorm(lv,cm.N)(v+step/2)));a.set_xticks([]);a.set_yticks([]);[z.set_visible(False) for z in a.spines.values()]
        fig.text(.03+i*.047+.0235,1-1.53/h+.17/h*.0,f'{v}-{v+step}',size=0.1)
        fig.text(.03+i*.047,1-1.72/h,f'{v}',size=11.5,color='#d5e2e4',ha='left' if i==0 else 'center',va='top')
    fig.text(.03+(len(lv)-1)*.047,1-1.72/h,f'{lv[-1]} ft',size=11.5,color='#d5e2e4',ha='center',va='top')
    # scale and north sit where there's the least lake
    best=None
    for fx,fy in((.03,.93),(.67,.93),(.03,.12),(.67,.12)):
        a=K[int(max(0,(fy-.1)*H)):int((fy+.05)*H),int(fx*W):int(min(W,fx*W+n+W*.08))].mean()
        if best is None or a<best[0]:best=(a,fx,fy)
    X,Y=best[1]*W,best[2]*H;ax.plot([X,X+n],[Y,Y],color='white',lw=3,solid_capstyle='butt');ax.text(X+n,Y-H*.012,f'{mi:g} mile'+('s' if mi>1 else ''),color='white',ha='right',va='bottom',size=13)
    ax.annotate('N',(X+W*.012,Y-H*.05-46),(X+W*.012,Y-H*.05+6),color='white',ha='center',va='center',fontproperties=BC,size=18,arrowprops=dict(arrowstyle='-|>',color='white',lw=2))
    fig.savefig('/tmp/dm.png',dpi=100,facecolor=BG);plt.close(fig);im=Image.open('/tmp/dm.png').convert('RGB');im.save(f'{ROOT}/docs/lakes/img/{s}-depth-map.webp',quality=86,method=6);print(s,im.size,step,mi,flush=True)
