"""Then and now: the old valley in ink, today's lake on top."""
import sheets as S,inks as I,relief,cv2,numpy as np,io,os,base64,pikepdf,re,json,sys
from PIL import Image
from pikepdf import Name,Dictionary,Array,Stream
from shapely.geometry import box,Polygon
from pyproj import Transformer
from playwright.sync_api import sync_playwright
Image.MAX_IMAGE_PIXELS=None
MW,MH,ML,MT=22.2,31.6,.9,.9   # map window on a 24x36 page, inches
FD='/home/claude/spots/node_modules/@fontsource/'
ff=lambda p:base64.b64encode(open(FD+p,'rb').read()).decode()
CSS=''.join(f"@font-face{{font-family:{n};font-weight:{w};src:url(data:font/woff2;base64,{ff(p)})}}" for n,w,p in(('C',400,'libre-caslon-display/files/libre-caslon-display-latin-400-normal.woff2'),('B',500,'barlow-condensed/files/barlow-condensed-latin-500-normal.woff2'),('B',600,'barlow-condensed/files/barlow-condensed-latin-600-normal.woff2')))
rgb=lambda h:' '.join(f'{int(h[i:i+2],16)/255:.3f}' for i in(1,3,5))
PAPER,LAND,INK,CREEK,ROAD='#f1e8d4','#f8f1e2','#2b2622','#6d97a6','#b4472d'
LAKE,RIVER,PALE,WCREEK,WROAD='#1a5470','#0f3d55','#fbeecf','#5d9cb5','#ffb869'
def g4(m):
    b=io.BytesIO();Image.fromarray((~m).astype(np.uint8)*255).convert('1').save(b,'TIFF',compression='group4',tiffinfo={278:m.shape[0]});im=Image.open(io.BytesIO(b.getvalue()))
    o,c=im.tag_v2[273],im.tag_v2[279];assert len(o)==1;return b.getvalue()[o[0]:o[0]+c[0]],im.tag_v2.get(262)
def soft(z,cell):
    lo,hi=.2,2.6
    for _ in range(7):
        m=(lo+hi)/2;v=relief.shade(z[::3,::3],cell*3,m);lo,hi=(lo,m) if np.percentile(v,6)<.70 else (m,hi)
    return np.clip(relief.shade(z,cell,m),.58,1.1)
def rings(g):
    for p in (g.geoms if hasattr(g,'geoms') else [g]):
        if isinstance(p,Polygon):
            yield p.exterior
            yield from p.interiors
def make(c):
    sc=c['scale'];w,h=MW*.0254*sc,MH*.0254*sc
    o,got,tr,C,P,used=S.mosaic(c['lake'],c['before'],(*c['at'],w,h),avoid=c.get('avoid',()),ymin=c.get('from',0));H,W=got.shape
    yrs=sorted({u[1] for u in used});c['years']=yrs;c['sub']='The valley as it was mapped '+(f'in {yrs[0]}' if len(yrs)==1 else f'in {yrs[0]} and {yrs[1]}' if len(yrs)==2 else f'between {yrs[0]} and {yrs[-1]}')+', with today’s water on top'
    k,b,r=I.split(o,'Tennessee' not in c['src'])
    if c.get('hatch'):
        q=o.astype(np.int32);k[(q[...,2]-q[...,0]>2)&(q.max(2)>48)]=0;del q
    K=I.tidy(k,22 if c.get('hatch') else 5 if 'Tennessee' in c['src'] else 11);B=I.tidy(b,8);R=I.roads(r,'Tennessee' in c['src']);wt=I.water(o,c.get('wet',-6));del o,k,b,r
    wt=cv2.morphologyEx((wt|K).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8));e=np.ones((17,17),np.uint8);big=cv2.erode(cv2.morphologyEx(wt&~cv2.erode(K.astype(np.uint8),np.ones((2,2),np.uint8))|K.astype(np.uint8),cv2.MORPH_OPEN,e),np.ones((1,1),np.uint8))
    nn,lb,stt,_=cv2.connectedComponentsWithStats(big,connectivity=8);kp=stt[:,4]>=(c.get('river') or 2600);kp[0]=False;fill=cv2.morphologyEx(kp[lb].astype(np.uint8),cv2.MORPH_CLOSE,np.ones((15,15),np.uint8))>0;B=I.longs(I.unhatch(B,c['hatch']),95) if c.get('hatch') else B;line=B&~fill
    if c.get('river')==0:line=B&~(cv2.erode(fill.astype(np.uint8),np.ones((9,9),np.uint8))>0);fill=np.zeros_like(fill)
    z=relief.elev(C,tr,W,H,f'tif/z-{c["slug"]}-{tr.c:.0f}-{tr.f:.0f}-{W}.npy');sh=soft(z,tr.a*4)
    fr=box(tr.c,tr.f+tr.e*H,tr.c+tr.a*W,tr.f);L=P.buffer(3).buffer(-3).simplify(1.5).intersection(fr);sx,sy=MW*72/W,MH*72/H;ox,oy=ML*72,(36-MT)*72
    X=lambda x,y:(ox+(x-tr.c)/tr.a*sx,oy-(y-tr.f)/tr.e*sy)
    path='\n'.join('%.2f %.2f m '%X(*q.coords[0])+' '.join('%.2f %.2f l'%X(*p) for p in q.coords[1:])+' h' for q in rings(L))
    d=pikepdf.new();res=Dictionary(XObject=Dictionary(),ExtGState=Dictionary(M=Dictionary(BM=Name.Multiply)))
    for n,m in(('K',K),('F',fill),('B',line),('R',R)):
        s,ph=g4(m);res.XObject[Name('/'+n)]=d.make_indirect(Stream(d,s,Type=Name.XObject,Subtype=Name.Image,Width=W,Height=H,ImageMask=True,BitsPerComponent=1,Interpolate=True,Filter=Name.CCITTFaxDecode,DecodeParms=Dictionary(K=-1,Columns=W,Rows=H,BlackIs1=False),Decode=Array([1,0])))
    j=io.BytesIO();Image.fromarray(np.clip(255*np.clip(sh,0,1),0,255).astype(np.uint8)).save(j,'JPEG',quality=c.get('q',62));res.XObject.S=d.make_indirect(Stream(d,j.getvalue(),Type=Name.XObject,Subtype=Name.Image,Width=sh.shape[1],Height=sh.shape[0],ColorSpace=Name.DeviceGray,BitsPerComponent=8,Filter=Name.DCTDecode,Interpolate=True))
    fx=f'{ox:.2f} {oy-MH*72:.2f} {MW*72:.2f} {MH*72:.2f} re'
    put=lambda n,col:f'q {rgb(col)} rg {MW*72:.3f} 0 0 {MH*72:.3f} {ox:.2f} {oy-MH*72:.2f} cm /{n} Do Q\n'
    old=put('F',CREEK)+put('B',CREEK)+put('R',ROAD)+put('K',INK)
    base=f'{rgb(PAPER)} rg 0 0 1728 2592 re f {rgb(LAND)} rg {fx} f\nq /M gs {MW*72:.3f} 0 0 {MH*72:.3f} {ox:.2f} {oy-MH*72:.2f} cm /S Do Q\n'
    c['riv']=float((fill[::8,::8]).mean())
    st=base+old+f'q {path} W* n {rgb(LAKE)} rg {fx} f\n'+put('F',RIVER)+put('B',WCREEK)+put('R',WROAD)+put('K',PALE)+f'Q\n{rgb("#0d3548")} RG .9 w 1 j {path} S\n'
    inside=dict(box=[tr.c,tr.f+tr.e*H,tr.c+tr.a*W,tr.f],epsg=C.to_epsg(),used=used,cover=float((got>0).mean()))
    # degree marks round the frame
    TT=Transformer.from_crs(C,4326,always_xy=True);TI=Transformer.from_crs(4326,C,always_xy=True);tk=''
    def dm(v,a,b):s=b if v<0 else a;v=abs(v);return f'{s} {int(v+1e-9)}°{round((v-int(v+1e-9))*60):02d}′'
    x0,y0=TT.transform(tr.c,tr.f+tr.e*H);x1,y1=TT.transform(tr.c+tr.a*W,tr.f);st_=c.get('tick',2)/60
    for v in np.arange(np.ceil(x0/st_)*st_,x1,st_):
        for top in(1,0):
            yy=(tr.f if top else tr.f+tr.e*H);px=(TI.transform(v,TT.transform(tr.c+tr.a*W/2,yy)[1])[0]-tr.c)/tr.a/W*MW
            if .5<px<MW-.5:tk+=f'<i class="{"t" if top else "b"}" style="left:{ML+px:.3f}in">{dm(v,"E","W")}</i>'
    for v in np.arange(np.ceil(y0/st_)*st_,y1,st_):
        for lf in(1,0):
            xx=(tr.c if lf else tr.c+tr.a*W);py=(tr.f-TI.transform(TT.transform(xx,tr.f+tr.e*H/2)[0],v)[1])/-tr.e/H*MH
            if .5<py<MH-.5:tk+=f'<i class="{"l" if lf else "r"}" style="top:{MT+py:.3f}in">{dm(v,"N","S")}</i>'
    mi=1609.344/sc/.0254
    y=MT+MH;rv=f'<div><b style="background:{RIVER}"></b>The old river</div>' if c['riv']>.004 else ''
    ht=f'''<meta charset=utf8><style>{CSS}@page{{size:24in 36in;margin:0}}*{{box-sizing:border-box;margin:0}}body{{width:24in;height:36in;position:relative;color:{INK};font:500 19pt/1.28 B;overflow:hidden}}
.f{{position:absolute;left:{ML}in;top:{MT}in;width:{MW}in;height:{MH}in;outline:1.6pt solid {INK};outline-offset:0}}.g{{position:absolute;left:{ML-.09}in;top:{MT-.09}in;width:{MW+.18}in;height:{MH+.18}in;border:.6pt solid {INK}}}
i{{position:absolute;font:500 11.5pt/1 B;letter-spacing:.04em;white-space:nowrap}}i.t{{top:{MT-.31}in;transform:translateX(-50%)}}i.b{{top:{y+.16}in;transform:translateX(-50%)}}i.l{{left:{ML-.31}in;transform:translate(0,-50%) rotate(-90deg);transform-origin:center;width:.16in;display:flex;justify-content:center}}i.r{{left:{ML+MW+.15}in;transform:translate(0,-50%) rotate(-90deg);width:.16in;display:flex;justify-content:center}}
h1{{position:absolute;left:{ML-.06}in;top:{y+.52}in;font:400 {c.get("ts",136)}pt/1 C;letter-spacing:-.012em;white-space:nowrap}}.s{{position:absolute;left:{ML}in;top:{y+2.6}in;font:600 25pt/1.2 B;letter-spacing:.01em}}
.k{{position:absolute;right:{ML}in;top:{y+.82}in;width:5.15in}}.k div{{display:flex;align-items:center;gap:.2in;margin-bottom:.13in;font:500 20pt/1.15 B}}.k b{{flex:none;width:.9in;height:.42in;border:.8pt solid {INK};display:block}}.c{{font:500 11.5pt/1.3 B;opacity:.8;margin-top:.17in}}
.bar{{position:absolute;right:{ML+5.6}in;top:{y+.86}in;font:500 15pt/1 B;text-align:left}}.bar u{{display:block;width:{mi:.3f}in;height:.1in;border:1pt solid {INK};border-top:0;margin-top:.07in}}</style>
<div class=f></div><div class=g></div>{tk}<h1>{c['title']}</h1><p class=s>{c['sub']}</p><p class=bar>1 mile<u></u></p>
<div class=k><div><b style="background:linear-gradient({PALE},{PALE}) center/100% 2.2pt no-repeat {LAKE}"></b>Under the lake today</div><div><b style="background:linear-gradient({INK},{INK}) center/100% 2.2pt no-repeat {LAND}"></b>Still dry land</div>{rv}
<p class=c>{c['src']} Today's shoreline: USGS. Not for navigation. Made by Flores Fishing.</p></div>'''
    os.makedirs('out',exist_ok=True);ov=f'out/{c["slug"]}-ov.pdf'
    with sync_playwright() as p:
        br=p.chromium.launch();q=br.new_page();q.set_content(ht);q.wait_for_timeout(500);q.pdf(path=ov,width='24in',height='36in',print_background=True,page_ranges='1');br.close()
    pg=d.add_blank_page(page_size=(1728,2592));pg.obj.Resources=res;pg.obj.Contents=d.make_stream(st.encode())
    0 and (pikepdf.Page(Dictionary(Type=Name.Page,MediaBox=Array([0,0,1728,2592]),Resources=res,Contents=d.make_stream(st.encode()))))
    od=pikepdf.open(ov);d.pages[0].add_overlay(od.pages[0])
    with d.open_metadata() as m:m['dc:title']=c['title']+', then and now';m['dc:creator']=['Flores Fishing']
    f=f'out/{c["slug"]}.pdf';d.save(f,compress_streams=True,object_stream_mode=pikepdf.ObjectStreamMode.generate);os.remove(ov)
    inside['years']=yrs;json.dump(inside,open(f'out/{c["slug"]}.json','w'));return f,os.path.getsize(f),inside
