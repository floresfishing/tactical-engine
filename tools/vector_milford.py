"""A test, not a feature: Milford's bottom as a vector map in one small file (PMTiles), drawn by MapLibre. The page is /preview/milford-vector.html. It says noindex and nothing links to it.
The 3D lakes and the depth maps don't use any of this. What it buys: a line at any depth you want, sharp at every zoom, and a file a phone could keep.
   pip install pmtiles mapbox-vector-tile shapely contourpy     then     python3 tools/vector_milford.py
Depths come from the same survey picture the 3D lake uses (docs/app/t-milford.png, half a foot to a step), at normal level. The shoreline is the survey's own."""
import json,math,os,re
import numpy as np
from PIL import Image
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));A=R+'/docs/app/';O=R+'/docs/preview/';Z0,Z1,EXT=9,14,4096
def main():
    import contourpy,mapbox_vector_tile as mvt
    from scipy.ndimage import gaussian_filter,distance_transform_edt
    from shapely.geometry import LineString,Polygon,box,mapping
    from shapely.ops import unary_union
    from shapely.strtree import STRtree
    from pmtiles.writer import Writer
    from pmtiles.tile import Compression,TileType,zxy_to_tileid
    import gzip
    W,S,E,N=json.loads(re.search(r'"milford":(\[[^\]]+\])',open(A+'geo.js').read())[1]);m=json.load(open(A+'m/milford.json'))
    a=np.array(Image.open(A+'t-milford.png'))[...,0].astype(float);wet=a>0;z=np.where(wet,np.clip((a-20)/2,0,None),0);i=distance_transform_edt(~wet,return_distances=False,return_indices=True);z=z[tuple(i)];k=3
    z=np.kron(z,np.ones((k,k)));z=gaussian_filter(z,k*.75);h,w=z.shape;X=W+(np.arange(w)+.5)/w*(E-W);Y=N-(np.arange(h)+.5)/h*(N-S)
    merc=lambda la:math.degrees(math.log(math.tan(math.pi/4+math.radians(la)/2)))      # work in web map units so the tiles line up
    Ym=np.array([merc(y) for y in Y]);pt=lambda x,y:(W+x/(m['w']*2)*(E-W),merc(N-y/(m['h']*2)*(N-S)))
    rings=sorted((Polygon([pt(x,y) for x,y in zip(r[::2],r[1::2])]).buffer(0) for r in m['shore'] if len(r)>7),key=lambda p:-p.area);lake=rings[0]
    for r in rings[1:]:lake=lake.difference(r) if lake.contains(r.representative_point()) else lake.union(r)
    g=contourpy.contour_generator(X,Ym,z,fill_type='OuterOffset');F=dict(depth=[],line=[],shore=[(lake.boundary,{})]);top=int(z[np.kron(wet,np.ones((k,k)))>0].max())
    for d in range(0,top+1,2):
        P,Of=g.filled(d,d+2);poly=[Polygon(p[o[0]:o[1]],[p[o[q]:o[q+1]] for q in range(1,len(o)-1)]).buffer(0) for p,o in zip(P,Of)];u=unary_union(poly).intersection(lake)
        if not u.is_empty:F['depth'].append((u,dict(d=d)))
        if d:
            for l in g.lines(d):
                q=LineString(l).intersection(lake) if len(l)>3 else None
                if q is not None and not q.is_empty and q.length>.0012:F['line'].append((q,dict(d=d)))
    n=0
    with open(O+'milford.pmtiles','wb') as f:
        w=Writer(f);T=[]
        for zz in range(Z0,Z1+1):
            q=2**zz;tx=lambda lo:int((lo+180)/360*q);ty=lambda ym:int((180-ym)/360*q)
            for x in range(tx(W),tx(E)+1):
                for y in range(ty(merc(N)),ty(merc(S))+1):T.append((zxy_to_tileid(zz,x,y),zz,x,y))
        for tid,zz,x,y in sorted(T):
            q=360/2**zz;b=(x*q-180,180-(y+1)*q,(x+1)*q-180,180-y*q);pad=q*64/EXT;clip=box(b[0]-pad,b[1]-pad,b[2]+pad,b[3]+pad);tol=q/EXT*(1.5 if zz<Z1 else .7);L=[]
            for name,fs in F.items():
                out=[]
                for geo,pr in fs:
                    c=geo.intersection(clip)
                    if c.is_empty:continue
                    c=c.simplify(tol)
                    if c.is_empty:continue
                    out.append(dict(geometry=c,properties=pr))
                if out:L.append(dict(name=name,features=out))
            if not L:continue
            w.write_tile(tid,gzip.compress(mvt.encode(L,default_options=dict(quantize_bounds=b,extents=EXT))));n+=1
        e7=lambda v:int(v*1e7)
        w.finalize(dict(tile_type=TileType.MVT,tile_compression=Compression.GZIP,min_zoom=Z0,max_zoom=Z1,min_lon_e7=e7(W),min_lat_e7=e7(S),max_lon_e7=e7(E),max_lat_e7=e7(N),center_zoom=11,center_lon_e7=e7((W+E)/2),center_lat_e7=e7((S+N)/2)),dict(name='Milford Lake depths, test',attribution='Kansas Biological Survey, University of Kansas',vector_layers=[dict(id=i,fields=dict(d='Number') if i!='shore' else {}) for i in F]))
    print(n,'tiles,',os.path.getsize(O+'milford.pmtiles')//1024,'KB, lines every 2 feet down to',top);page(top,[W,S,E,N])
def page(top,box):
    open(O+'milford-vector.html','w',encoding='utf8').write(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>Milford vector map, a test | Flores Fishing</title><meta name="description" content="A test page. Milford Lake's depth lines as a vector map."><meta name="robots" content="noindex,nofollow"><meta name="theme-color" content="#06101E"><link rel="icon" href="../favicon.png"><link rel="stylesheet" href="lib/maplibre-gl.css"><link rel="stylesheet" href="../site.css"><style>.vm main{{max-width:900px}}#vm{{height:58vh;height:58svh;min-height:380px;margin:0 -16px;background:#0B2038;border-block:1px solid var(--line)}}.vs{{display:grid;grid-template-columns:auto 1fr auto;gap:12px;align-items:center;margin:14px 0 6px}}.vs input{{width:100%;height:48px;accent-color:#F6CB4B}}.vs button{{min-width:64px}}#vd{{font:600 22px/1.25 var(--f);margin:14px 0 0}}.maplibregl-ctrl-group{{background:rgba(12,24,42,.88)!important;border:1px solid rgba(255,255,255,.16)}}.maplibregl-ctrl-group button{{width:44px!important;height:44px!important}}.maplibregl-ctrl-icon{{filter:invert(1)}}.maplibregl-ctrl-attrib{{background:rgba(6,16,30,.7)!important;color:#C7D2DF}}</style></head><body class="vm">
<nav class="nav" aria-label="Main"><a class="b" href="../"><img src="../logo.webp" alt="" width="40" height="40">Flores Fishing</a><a href="../lakes/">Lakes</a><a href="../fish/">Fish</a><a href="../water/">Water</a><a href="../science/">Science</a><a href="../about.html">About</a></nav>
<main><p class="eb">A test page</p><h1>Milford, every 2 feet</h1><div id="vm" role="application" aria-label="Milford Lake depth map you can zoom"></div><p id="vd" aria-live="polite">Loading the lines</p><div class="vs"><button type="button" class="btn q" data-f="-2" aria-label="2 feet shallower">&minus;2 ft</button><input id="vr" type="range" min="2" max="{top//2*2}" step="2" value="12" aria-label="Which depth line to light up"><button type="button" class="btn q" data-f="2" aria-label="2 feet deeper">+2 ft</button></div><p class="s">Slide to a depth and the gold line goes everywhere on the lake that deep, at normal level. Tap the water to read it. The University of Kansas ran the sonar in 2009, and silt has moved in since. Don't steer by it.</p><p class="has"><a href="../lakes/milford.html">The real Milford page</a></p></main><script src="lib/pmtiles.js"></script><script type="module" src="milford-vector.js"></script>
</body></html>
''')
if __name__=='__main__':main()
