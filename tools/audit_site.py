#!/usr/bin/env python3
"""Checks the whole site before it goes out. Runs here and on GitHub after every push. Python's own library only.
   python3 tools/audit_site.py docs
It FAILS the build on:
  the three March 20 lakes showing up anywhere a visitor can reach (list in data/lock.py)
  letters saved wrong, like a degree sign with a stray character in front of it
  links or pictures on our own pages that go nowhere, and old /tactical-engine/ paths
  Clarity missing, doubled or broken, or any code that hands it a person
  Amazon links without our tag, without the disclosure above them, with a price on the page, or inside a PDF
  a job title in public words
  anything Google sees moving before January 14, 2027 (tools/seo_lock.py)
  the old USGS addresses, which shut off in 2027
  a page in /preview/ that Google could list
  an answer box that isn't 40 to 60 words, or a picture in our image data with no owner, license or source
  a piece of the phone install, the home lake locker or the lake briefing gone missing
It WARNS on long titles and descriptions, and pictures with no description."""
import json,os,re,sys,zlib
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote,urlsplit
sys.path[:0]=[str(Path(__file__).resolve().parent.parent/'data'),str(Path(__file__).resolve().parent)]
from lock import LOCK
TAG='floresfishing-20';CLARITY='100hi7ui11d'
OPEN=re.compile(r'cedar[- ]creek[- ]?\(?(?:lake )?\(?garnett\)?|cedar[- ]creek[- ]reservoir(?:-texas|","Texas)|Cedar Creek access|cedar[- ]creek[- ]reservoir(?:-alabama|","Alabama)',re.I)   # Garnett's lake, the one in Texas, and a river access by De Soto. Different water, so they stay up
HARD=re.compile(r'bone[- ]creek|lake[- ]fort[- ]scott|fort scott (?:city )?lake',re.I)
CEDAR=re.compile(r'cedar[- ]creek',re.I)
KANSAS=re.compile(r'^(index\.html|all\.js|sitemap\.xml|llms\.txt|(app|ask|best|drain|lakes|maps|prints|science|before|post)/)')   # other states have their own Cedar Creeks, and so do fish records
BAD=re.compile('\u00c2[\u0080-\u00bf]|\u00c3[\u0080-\u00bf]|\u00e2\u20ac|\u00ef\u00bb\u00bf|\ufeff|\ufffd')
TITLE=re.compile(r'(former|used to be a|i am a|i\'m a) (fish(?:eries)? )?biologist',re.I)
DEADGAUGE=re.compile(r'waterservices\.usgs\.gov|ogcapi/v0')
# what has to be in each file for the phone parts to work. Take one of these out and it breaks without any error
PARTS={'ff.js':['install_sheet_open','install_prompt_accepted','install_inapp_copy','display-mode:standalone','ff.locker','beforeinstallprompt'],'sw.js':['ff-pinned-v1','site-'],'app/sw.js':['ff-'],'today.js':['Saved offline'],'res.js':['cwms-data.usace.army.mil','ogcapi/v1'],'brief.js':['toBlob'],'index.html':['id="ins"','res.js','brief.js'],'robots.txt':['Disallow: /*.gpx$']}
def parts(root):
    for f,w in PARTS.items():
        t=(root/f).read_text(encoding='utf-8') if (root/f).exists() else ''
        for x in w:
            if x not in t:yield f'[PHONE PARTS] {x!r} is gone from {f}'
    a=(root/'app/sw.js').read_text(encoding='utf-8') if (root/'app/sw.js').exists() else ''
    if not re.search(r'\^ff-\\d\+\$',a):yield '[PHONE PARTS] the app cleans up more than its own saved files, and that would empty the home lake locker'
    v=set()
    for f in root.rglob('*.html'):v|=set(re.findall(r'site\.css\?v=(\d+)',f.read_text(encoding='utf-8',errors='replace')))
    c=re.search(r'"site-(\d+)"',(root/'sw.js').read_text(encoding='utf-8')) if (root/'sw.js').exists() else None
    if len(v)!=1 or not c or c[1] not in v:yield f'[PHONE PARTS] pages ask for site.css {sorted(v)} and the saved copy is {c and c[1]}. Set VER in tools/bottom_bar.py and the number in docs/sw.js to match'
def pics(j):
    if isinstance(j,dict):
        if j.get('@type')=='ImageObject' and ('license' in j or 'acquireLicensePage' in j):yield j
        for v in j.values():yield from pics(v)
    elif isinstance(j,list):
        for v in j:yield from pics(v)
class Page(HTMLParser):
    def __init__(s):super().__init__();s.t=False;s.title='';s.desc='';s.noalt=0;s.refs=[];s.robots=''
    def handle_starttag(s,tag,a):
        a=dict(a)
        if tag=='title':s.t=True
        if tag=='meta' and (a.get('name') or '').lower()=='description':s.desc=(a.get('content') or '').strip()
        if tag=='meta' and (a.get('name') or '').lower()=='robots':s.robots=a.get('content') or ''
        if tag=='img' and 'alt' not in a:s.noalt+=1
        for k in('href','src','poster'):
            if a.get(k):s.refs.append(a[k])
    def handle_endtag(s,tag):
        if tag=='title':s.t=False
    def handle_data(s,d):
        if s.t:s.title+=d
def audit(root):
    err=[];warn=[];n=0;have={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    for f in sorted(have):
        low=OPEN.sub('',f)
        if any(s in low for s in LOCK) and not re.match(r'(temp|brush|fish)/',f):err.append(f'[LOCK] a file for a locked lake is up: {f}')
        if f.endswith('.pdf'):
            b=(root/f).read_bytes()
            if b'amazon.com' in b or b'amzn.to' in b or any(b'amazon.com' in z(x) for x in re.findall(rb'stream\r?\n(.*?)endstream',b,re.S)[:400]):err.append(f'[AMAZON] a link inside a PDF: {f}')
            continue
        if not f.endswith(('.html','.js','.json','.xml','.txt')):continue
        raw=(root/f).read_text(encoding='utf-8',errors='replace');t=OPEN.sub('',raw)
        for m in (HARD.search(t),CEDAR.search(t) if KANSAS.match(f) else None):
            if m:err.append(f'[LOCK] "{m[0]}" in {f}: ...{t[max(0,m.start()-40):m.end()+30]!r}')
        if BAD.search(raw):err.append(f'[LETTERS] saved wrong: {f}: {raw[max(0,BAD.search(raw).start()-20):][:50]!r}')
        if '"/tactical-engine/' in raw or 'floresfishing.github.io' in raw:err.append(f'[OLD ADDRESS] in {f}')
        if DEADGAUGE.search(raw):err.append(f'[OLD GAUGE] {DEADGAUGE.search(raw)[0]} in {f}. Use api.waterdata.usgs.gov/ogcapi/v1')
        if re.search(r'clarity\(\s*["\']identify',raw):err.append(f'[PRIVACY] clarity identify in {f}')
        if not f.endswith('.html'):continue
        n+=1;p=Page();p.feed(raw)
        if f.startswith('google'):continue
        c=len(re.findall(r'clarity\.ms/tag/',raw))
        if f in('app/index.html','find.html','embed/index.html'):
            if c:err.append(f'[PRIVACY] Clarity is in {f}')
        elif c!=1 or f'"{CLARITY}")' not in raw or raw.find('clarity.ms/tag/')>raw.find('</head>'):err.append(f'[CLARITY] missing, doubled or broken in {f} ({c})')
        if f.startswith('preview/') and 'noindex' not in p.robots:err.append(f'[PREVIEW] Google could list this test page: {f}')
        for x in re.findall(r'<p class="an">(.*?)</p>',raw,re.S):
            w=len(re.sub(r'<[^>]+>','',x).split())
            if not 40<=w<=60:err.append(f'[ANSWER] {w} words in the answer box: {f}')
        if f.startswith('under/') and f!='under/index.html':
            I=[i for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>',raw,re.S) for i in pics(json.loads(x))]
            if not I:err.append(f'[IMAGE DATA] no image data on {f}')
            for i in I:
                for k in('creator','creditText','copyrightNotice','license','acquireLicensePage'):
                    if not i.get(k):err.append(f'[IMAGE DATA] no {k} in {f}')
        if TITLE.search(raw) and 'noindex' not in p.robots:err.append(f'[TITLE] {TITLE.search(raw)[0]!r} in {f}')
        az=[r for r in p.refs if 'amazon.' in urlsplit(r).netloc or 'amzn.' in urlsplit(r).netloc]
        for r in az:
            if not re.fullmatch(rf'https://www\.amazon\.com/dp/[A-Z0-9]{{10}}\?tag={TAG}',r):err.append(f'[AMAZON] odd link in {f}: {r}')
        if az:
            i=raw.find('amazon.com/dp/')
            for w in('As an Amazon Associate I earn from qualifying purchases','affiliate links'):
                if not 0<=raw.find(w)<i:err.append(f'[AMAZON] no disclosure above the first link in {f}')
            if re.search(r'\$\s?\d',re.sub(r'<(script|style).*?</\1>','',raw,flags=re.S)):err.append(f'[AMAZON] a price on a page with Amazon links: {f}')
            if f.startswith('app/'):err.append(f'[AMAZON] link inside the app: {f}')
        for r in p.refs:
            u=urlsplit(r)
            if u.scheme or u.netloc or not u.path:continue
            q=os.path.normpath(os.path.join('' if u.path.startswith('/') else os.path.dirname(f),unquote(u.path).lstrip('/')));q='' if q=='.' else q
            if q not in have and (q+'/index.html').lstrip('/') not in have:err.append(f'[DEAD LINK] {f} -> {r}')
        if f.startswith(('temp/','brush/')):
            if not p.title or len(p.title)>60:warn.append(f'[SEO] title is {len(p.title)} long: {f}')
            if not p.desc or len(p.desc)>155:warn.append(f'[SEO] description is {len(p.desc)} long: {f}')
        if p.noalt:warn.append(f'[IMG] {p.noalt} with no alt: {f}')
    err+=list(parts(root))
    if root.resolve()==(Path(__file__).resolve().parent.parent/'docs'):
        import seo_lock;err+=seo_lock.problems()
    print(f'Checked {n} pages and {len(have)} files. Fails: {len(err)}. Warnings: {len(warn)}.')
    for w in warn[:15]:print('  WARN',w)
    if len(warn)>15:print(f'  and {len(warn)-15} more warnings')
    for x in err[:80]:print('  FAIL',x)
    if len(err)>80:print(f'  and {len(err)-80} more')
    return 1 if err else 0
def z(b):
    try:return zlib.decompress(b)
    except zlib.error:return b''
if __name__=='__main__':sys.exit(audit(Path(sys.argv[1] if len(sys.argv)>1 else 'docs')))
