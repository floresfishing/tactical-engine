"""What every page shares: the bar at the bottom on a phone, and the few lines in the head (Clarity, the home screen file, the offline helper).
Run it last, after any other builder. Safe to run twice.
The 3D app is left out on purpose. People keep their own log in there, and Clarity records what's on a page."""
import os,re,sys
D=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/docs/'
SKIP={'app/index.html','find.html','google8457d76409092be2.html'};NOBAR={'work.html','grand/index.html'}
TABS=[('home','/','Home'),('lakes','/lakes/','Lakes'),('maps','/maps/','Maps'),('fish','/fish/','Fish'),('science','/science/','Science')]
def lit(p):
    a=p.split('/')[0]
    return 'home' if p=='index.html' else 'maps' if a in('maps','prints') else 'lakes' if a in('lakes','drain','before','best','elk-city') else 'fish' if a=='fish' else 'science' if a in('science','water') else ''
def bar(p):
    on=lit(p)
    return '<nav class="tb" aria-label="Get around">'+''.join(f'<a class="t-{k}" href="{h}"{" aria-current=\"page\"" if k==on else ""}>{n}</a>' for k,h,n in TABS)+'</nav>'
CLARITY='100hi7ui11d'
HEAD=f'''<script>(function(c,l,a,r,i,t,y){{c[a]=c[a]||function(){{(c[a].q=c[a].q||[]).push(arguments)}};t=l.createElement(r);t.async=1;t.src="https://www.clarity.ms/tag/"+i;y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y)}})(window,document,"clarity","script","{CLARITY}")</script>'''
def head(s,p):
    s=re.sub(r'<!--h-->.*?<!--/h-->','',s,flags=re.S);i=s.index('</head>')
    return s[:i]+'<!--h-->'+HEAD+('' if 'rel="manifest"' in s else '<link rel="manifest" href="/manifest.json">')+'<script src="/ff.js" defer></script><!--/h-->'+s[i:]
def foot(s):
    """the gear shelf and the partner line, on footers that were built before those two were in tools/boxes.py"""
    if '<footer><div>' not in s or 'data-partner' in s:return s
    i=s.index('<footer><div>');f=s[i:];f=re.sub(r'(<a href="([^"]*)#season">)',r'<a href="\2gear.html">Everyday gear</a>\1',f,count=1) if '#season' in f else f.replace('<p>Made in Kansas','<a href="/gear.html">Everyday gear</a><p>Made in Kansas',1)
    return s[:i]+f.replace('</p></div></footer>','</p><p><a class="pt" href="/about.html#partner" data-partner>Local tackle shop or guide? Partner here</a></p></div></footer>',1)
def main():
    n=0
    for w,_,fs in os.walk(D):
        for f in fs:
            p=os.path.relpath(os.path.join(w,f),D)
            if not f.endswith('.html') or p in SKIP:continue
            s=foot(head(open(D+p,encoding='utf8').read(),p))
            if p.startswith('one-test-away/') or p in NOBAR:open(D+p,'w',encoding='utf8').write(s);continue
            s=re.sub(r'\n?<nav class="tb".*?</nav>','',s,flags=re.S)
            assert '</body>' in s,p;i=s.rfind('</body>');open(D+p,'w',encoding='utf8').write(s[:i].rstrip('\n')+'\n'+bar(p)+'\n'+s[i:]);n+=1
    print(n,'pages have the bar')
if __name__=='__main__':main()
