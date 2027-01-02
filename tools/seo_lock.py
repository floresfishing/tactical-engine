#!/usr/bin/env python3
"""Nothing Google sees moves until the January 13, 2027 look at the numbers: every address, title, description, canonical and the sitemap.
   python3 tools/seo_lock.py --save    take the snapshot (data/seo_lock.json). Done January 1, 2027 at commit 96f9e33c. Don't redo it to make a failure go away
   python3 tools/seo_lock.py           compare. tools/audit_site.py runs this too, and it stops caring after UNTIL
New pages are fine as long as they say noindex. Builders that stamp today's date on the sitemap trip this on purpose: run `git checkout docs/sitemap.xml` after them."""
import datetime,hashlib,json,os,re,sys
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/';D=R+'docs/';F=R+'data/seo_lock.json';UNTIL=datetime.date(2027,1,14)
def one(s):
    g=lambda p:(re.search(p,s,re.S|re.I) or [None,''])[1]
    return hashlib.sha256('\n'.join([g(r'<title>(.*?)</title>'),g(r'<meta name="description" content="([^"]*)"'),g(r'<link rel="canonical" href="([^"]*)"'),'noindex' if re.search(r'name="robots"[^>]*noindex',s) else '']).encode()).hexdigest()[:16]
def now():
    P={}
    for w,_,fs in os.walk(D):
        for f in fs:
            if f.endswith('.html'):p=os.path.relpath(os.path.join(w,f),D).replace(os.sep,'/');P[p]=one(open(D+p,encoding='utf8').read())
    return dict(pages=P,sitemap=hashlib.sha256(open(D+'sitemap.xml','rb').read()).hexdigest())
def problems(today=None):
    if (today or datetime.date.today())>=UNTIL or not os.path.exists(F):return []
    a=json.load(open(F));b=now();o=[]
    if a['sitemap']!=b['sitemap']:o.append('[SEO LOCK] sitemap.xml changed. Run git checkout docs/sitemap.xml')
    for p,h in a['pages'].items():
        if p not in b['pages']:o.append(f'[SEO LOCK] this page is gone: {p}')
        elif b['pages'][p]!=h:o.append(f'[SEO LOCK] title, description, canonical or robots changed: {p}')
    for p in set(b['pages'])-set(a['pages']):
        if 'noindex' not in open(D+p,encoding='utf8').read():o.append(f'[SEO LOCK] a new page Google can list: {p}')
    return o
if __name__=='__main__':
    if '--save' in sys.argv:
        x=now();json.dump(x,open(F,'w'),indent=0,sort_keys=True);print(len(x['pages']),'pages locked')
    else:
        o=problems();print('\n'.join(o) or 'Nothing Google sees has moved.');sys.exit(bool(o))
