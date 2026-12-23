import laspy,numpy as np,time
t=time.time()
with laspy.open('mb.laz') as f:
    h=f.header;print(h.point_count,h.version,h.point_format.id,h.mins,h.maxs,h.scales);c=h.parse_crs();print(c.name if c else None, c.to_epsg() if c else None, [a.unit_name for a in c.axis_info] if c else None)
    x0,y0,_=h.mins;x1,y1,_=h.maxs;res=20*(3.28084 if x1-x0>150000 else 1);W=int((x1-x0)/res)+1;H=int((y1-y0)/res)+1;print('grid',W,H,res)
    s=np.zeros(W*H);n=np.zeros(W*H)
    for p in f.chunk_iterator(4_000_000):
        i=((np.asarray(p.x)-x0)/res).astype(np.int64)+((y1-np.asarray(p.y))/res).astype(np.int64)*W;z=np.asarray(p.z)
        s+=np.bincount(i,z,W*H);n+=np.bincount(i,minlength=W*H)
g=np.where(n>0,s/np.maximum(n,1),np.nan).reshape(H,W).astype(np.float32);np.save('g20.npy',g);np.save('meta.npy',np.array([x0,y1,res,W,H]));print('z',np.nanmin(g),np.nanpercentile(g,[1,50,99]),np.nanmax(g),'cells',np.isfinite(g).sum(),round(time.time()-t),'s')
