import poster,cfg,sys,subprocess,time,traceback
W=sys.argv[1:]
for c in cfg.LAKES:
    if W and c['slug'] not in W:continue
    t=time.time()
    try:r=poster.make(c);print(c['slug'],r[1]//1024,'KB',c['years'],round(r[2]['cover'],3),len(r[2]['used']),round(time.time()-t),flush=True)
    except Exception:print(c['slug'],'ERR',traceback.format_exc()[-300:],flush=True);continue
    subprocess.run(['pdftoppm','-r','30','-png','-singlefile',r[0],'out/t-'+c['slug']])
