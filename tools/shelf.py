"""The quiet ways the site pays for itself, all in one place.
/gear.html, the crappie cards on /temp/, the 28 state pages and /brush/, the whole set on Gumroad, and the free email. Then it tidies the brush page titles.
   python3 tools/shelf.py       after temp_pages, brush_pages and home_page, before bottom_bar.py. Safe to run twice."""
import html,os,re,sys,glob
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=R+'/docs/';sys.path[:0]=[R+'/data',R+'/tools']
import boxes
from gear import SHELF,AMAZON_TAG
e=lambda s:html.escape(s,quote=True);B='https://fishflores.com/';ALL47='https://fishflores3.gumroad.com/l/first-to-60'
rd=lambda p:open(D+p,encoding='utf8').read()
def wr(p,s):open(D+p,'w',encoding='utf8').write(s)
def link(l,quiet=False):
    k,u,t=l
    if k=='a':return f'<a class="btn{" q" if quiet else ""}" href="https://www.amazon.com/dp/{u}?tag={AMAZON_TAG}" target="_blank" rel="sponsored noopener" data-track="amazon" data-asin="{u}">{e(t)}</a>'
    return f'<a class="btn q" href="{e(u)}" target="_blank" rel="noopener" data-track="store">{e(t)}</a>'
def card(i,only=False):return f'<div class="gc"><h3>{e(i["name"])}</h3><p>{e(i["why"])}</p>'+(f'<p><b>My read.</b> {e(i["read"])}</p>' if i['read'] else '')+'<p class="gl">'+''.join(link(l,only) for l in i['links'] if not only or l[0]=='a')+'</p></div>'
DIS='Some links below are paid affiliate links. As an Amazon Associate I earn from qualifying purchases.'
SEVEN=[i for i in SHELF[0][3] if any(l[0]=='a' for l in i['links'])];assert len(SEVEN)==7
CARDS=f'<div id="tackle"><h2>Everyday crappie staples</h2><p class="s">{DIS}</p><p>Plain, simple tackle for spring crappie. I haven\'t used every one of these.</p><div class="gs">{"".join(card(i,True) for i in SEVEN)}</div><p><a href="/gear.html">See the full everyday gear shelf</a></p></div>'
SET=f'<div class="gc set"><h3>Want every state at once?</h3><p>All 47 state books and the spreadsheet with 3,881 lakes, in one download. Pay what you want. Zero is fine.</p><p class="gl"><a class="btn q" href="{ALL47}" target="_blank" rel="noopener" data-track="gumroad">Get the whole set</a></p></div>'
MAIL=f'<section class="sg"><h2>Know when something changes</h2><p>The site is for today. The email is for what changed: limits, water levels, and what the fish are about to do. Free.</p><a class="btn q" href="{boxes.BEE}" target="_blank" rel="noopener" data-track="beehiiv">Get the free email</a></section>'
SLOT='<!-- One sponsor card can go right here someday. A Kansas shop or guide, in plain words, marked as a sponsor. It never changes what a page says.\n<div class="gc"><p class="s">Sponsor</p><h3>Shop name</h3><p>One line about them.</p><p class="gl"><a class="btn q" href="https://" rel="sponsored noopener" data-track="sponsor">Visit them</a></p></div> -->'
def put(s,name,at,new,after=False):
    s=re.sub(rf'<!--{name}-->.*?<!--/{name}-->','',s,flags=re.S);assert s.count(at)==1,(name,at,s.count(at));n=f'<!--{name}-->{new}<!--/{name}-->'
    return s.replace(at,at+n if after else n+at)
def gear():
    T='Everyday Fishing Gear: Crappie, Bass and Kayak Basics';DS='A short list of plain, simple gear for crappie, bass and kayak fishing, and why each one works. Nothing fancy.'
    body=f'''<p class="eb">Everyday gear</p><h1 class="t">Plain gear that works</h1><p class="s">Some links on this page are paid affiliate links. If you buy through one, Flores Fishing may earn a small commission at no extra cost to you. It doesn't change what goes on this list. As an Amazon Associate I earn from qualifying purchases.</p>
<p class="lead">Basic gear for crappie and bass from the bank or a kayak. It leans cheap and simple. Prices and stock move, so check the store.</p><p>I haven't used every item on here.</p>
<ul class="chips">{''.join(f'<li><a href="#{k}">{e(t)}</a></li>' for k,t,_,_ in SHELF)}</ul>
{''.join(f'<section id="{k}"><h2>{e(t)}</h2>'+(f'<p>{n}</p>' if n else '')+f'<div class="gs">{"".join(card(i) for i in I)}</div></section>' for k,t,n,I in SHELF)}
<p class="s" style="margin-top:34px">Links last checked December 28, 2026.</p>{MAIL}'''
    wr('gear.html',f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(T)}</title><meta name="description" content="{e(DS)}"><link rel="canonical" href="{B}gear.html"><meta name="robots" content="index,follow,max-image-preview:large"><meta name="theme-color" content="#06101E">
<meta property="og:site_name" content="Flores Fishing"><meta property="og:type" content="website"><meta property="og:title" content="{e(T)}"><meta property="og:description" content="{e(DS)}"><meta property="og:url" content="{B}gear.html"><meta property="og:image" content="{B}share.jpg"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="favicon.png"><link rel="apple-touch-icon" href="icon-180.png"><link rel="stylesheet" href="site.css"></head><body>
<nav class="nav" aria-label="Main"><a class="b" href="./"><img src="logo.webp" alt="" width="52" height="52">Flores Fishing</a><a href="lakes/">Lakes</a><a href="fish/">Fish</a><a href="water/">Water</a><a href="science/">Science</a><a href="about.html">About</a></nav><main>{body}</main>
{boxes.FOOT('')}</body></html>
''')
AB=dict(Arkansas='AR',Georgia='GA',Kentucky='KY',Oklahoma='OK',Tennessee='TN',**{'North Carolina':'NC','South Carolina':'SC'})
def brush_title(nm,st,n):
    """the longest one that fits in the 60 letters Google shows"""
    a=AB.get(st,st);return next((t for t in(f'{nm} Brush Pile Map, {st}: {n} Free GPS Spots',f'{nm} Brush Pile Map ({a}): {n} Free GPS Spots',f'{nm} Brush Pile Map ({a}): {n} Spots',f'{nm} Brush Pile Map, {a}') if len(t)<=60),f'{nm} Brush Map, {a}')
def main():
    gear()
    p='temp/index.html';s=rd(p);s=put(s,'set','<h2>Print it or sort it</h2>',SET);a='</section>\n<details class="all">';assert s.count(a)==1;s=re.sub(r'<!--shelf-->.*?<!--/shelf-->','',s,flags=re.S);s=s.replace(a,f'<!--shelf-->{CARDS}<!--/shelf-->'+a);s=put(s,'mail','</main>',SLOT+boxes.SIGN()+boxes.ASK('Missing your lake or your state?',"Tell me which one. If the numbers are out there, I'll look.",'Email or name, only if you want','../'));wr(p,s)
    for f in glob.glob(D+'temp/*.html'):
        p=os.path.relpath(f,D)
        if p=='temp/index.html':continue
        s=rd(p)
        if '/crappie-spawn-' in p:s=put(s,'shelf','<h2>What moves the date</h2>',SET+CARDS)
        wr(p,put(s,'mail','</main>',MAIL))
    for f in glob.glob(D+'brush/*.html'):
        p=os.path.relpath(f,D);s=re.sub(r'<style>\.all\{max-width:700px.*?</style>','',rd(p),flags=re.S).replace('class="find" id="q"','class="fi" id="q"').replace('Pay what you want, and $0 is fine.','Pay what you want. Zero is fine.').replace('href="https://fishflores3.gumroad.com/l/brush-pile-files"','href="https://fishflores3.gumroad.com/l/brush-pile-files" data-track="gumroad"').replace('data-track="gumroad" data-track="gumroad"','data-track="gumroad"')
        m=re.search(r'<title>(.*?) Brush Pile Map, ([A-Z][A-Za-z ]+): ([\d,]+) Fish Attractors[^<]*</title>',s)
        if m:
            old=re.search('<title>(.*?)</title>',s)[1];new=e(brush_title(html.unescape(m[1]),m[2],m[3]));s=s.replace(f'<title>{old}</title>',f'<title>{new}</title>').replace(f'property="og:title" content="{old}"',f'property="og:title" content="{new}"')
        if p=='brush/index.html':
            if '<details class="all">' not in s:
                m=re.search(r'<h2>(All \d+ lakes)</h2>(.*?)(<h2 id="sm">.*?</section>)\s*(?=<p id="no")',s,re.S);s=s.replace(m[0],f'<details class="all"><summary>Browse all {len(re.findall(chr(60)+"li>",m[2])):,} lakes A–Z</summary>{m[2]}</details><details class="all"><summary>343 smaller lakes, files only</summary>{m[3]}</details>\n')
            s=s.replace('<main><h1','<main><p class="eb">Brush pile maps</p><h1')
            s=re.sub(r'Brush pile and fish attractor maps for (\d+) lakes in Arkansas[^"]*?GPS spots\.',r'Brush pile and fish attractor maps for \1 lakes in AR, GA, KY, NC, OK, SC and TN. Free PDFs with GPS spots. No sign up.',s)
            s=re.sub(r'<!--shelf-->.*?<!--/shelf-->','',s,flags=re.S);i=s.index('</section>',s.index('<section id="lib">'));s=s[:i]+f'<!--shelf-->{CARDS}<!--/shelf-->'+s[i:];s=put(s,'mail','</main>',boxes.SIGN()+boxes.ASK('Missing your lake or your state?',"Tell me which one. If the state put the spots out for everybody, I'll look.",'Email or name, only if you want','../'))
        else:s=put(s,'mail','</main>',MAIL)
        wr(p,s)
    print('gear page, 7 cards on',2+len(glob.glob(D+'temp/crappie-spawn-*.html')),'pages, email on every temperature and brush page')
if __name__=='__main__':main()
