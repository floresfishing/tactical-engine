import cfg,subprocess,os,shutil
from PIL import Image
for c in cfg.LAKES:
    s=c['slug'];t=c['title'];shutil.copy(f'out/{s}.pdf',f'ship/{t} Then and Now 24x36.pdf')
    subprocess.run(['pdftoppm','-r','150','-png','-singlefile',f'out/{s}.pdf','/tmp/j']);im=Image.open('/tmp/j.png').convert('RGB')
    for q in range(86,40,-6):
        f=f'ship/{t} Then and Now 12x18.jpg';im.save(f,quality=q,dpi=(300,300),optimize=False)
        if os.path.getsize(f)<3.5e6:break
    im.resize((1200,1800),Image.LANCZOS).save(f'out/w-{s}.png');print(t,im.size,q,os.path.getsize(f)//1024,'KB')
