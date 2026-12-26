"""Then and now pictures for the free pages: the same crop with and without the lake."""
import pikepdf,json,subprocess,cfg,zoom,os,re
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
O='web/';os.makedirs(O,exist_ok=True)
def dry(s):
    d=pikepdf.open(f'out/{s}.pdf');p=d.pages[0];b=p.obj.Contents.read_bytes();i=b.find(b' W* n');a=b.rfind(b'\nq ',0,i);a=a if a>0 else b.rfind(b'q ',0,i)
    z=re.compile(rb' RG \.9 w 1 j .*? S\n',re.S).search(b,i);assert z,(s,'no shoreline');new=b[:a+1]+b[z.end():]
    p.obj.Contents=d.make_stream(new);f=f'/tmp/dry-{s}.pdf';d.save(f);return f
def at(s,fx,fy):
    a,b,c,d=json.load(open(f'out/{s}.json'))['box'];return a+fx*(c-a),d-fy*(d-b)
def crop(pdf,s,xy,w,h,dpi):
    x0,y0,x1,y1=json.load(open(f'out/{s}.json'))['box'];x,y=xy;px=(.9+(x-x0)/(x1-x0)*22.2)*dpi;py=(.9+(y1-y)/(y1-y0)*31.6)*dpi
    px=min(max(px,.95*dpi+w/2),23.05*dpi-w/2);py=min(max(py,.95*dpi+h/2),32.45*dpi-h/2)
    subprocess.run(['pdftoppm','-r',str(dpi),'-x',str(int(px-w/2)),'-y',str(int(py-h/2)),'-W',str(w),'-H',str(h),'-png','-singlefile',pdf,'/tmp/wc'],check=True);return Image.open('/tmp/wc.png').convert('RGB')
SPOT={'kentucky-lake':(.61,.49)}
if __name__=='__main__':
    for c in cfg.LAKES:
        s=c['slug'];xy=at(s,*SPOT[s]) if s in SPOT else zoom.spot(c);f=dry(s)
        crop(f'out/{s}.pdf',s,xy,1440,1200,165).save(O+s+'-now.webp',quality=80,method=5);crop(f,s,xy,1440,1200,165).save(O+s+'-then.webp',quality=80,method=5)
        Image.open(f'out/w-{s}.png').convert('RGB').resize((900,1350),Image.LANCZOS).save(O+s+'.webp',quality=80,method=5);print(s,[os.path.getsize(O+s+k+'.webp')//1024 for k in('-then','-now','')],flush=True)
