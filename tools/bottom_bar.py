"""What every page shares: the bar at the bottom on a phone, and the few lines in the head (Clarity, the home screen file, the offline helper).
Run it last, after any other builder. Safe to run twice.
The 3D app is left out on purpose. People keep their own log in there, and Clarity records what's on a page."""
import os,re,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
D=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/docs/'
SKIP={'app/index.html','find.html','embed/index.html','google8457d76409092be2.html'};NOBAR={'work.html','grand/index.html'}
TABS=[('home','/','Today'),('lakes','/lakes/','Lakes'),('temp','/temp/','Water Temp'),('maps','/maps/','Maps')]   # Fish and Science are in the top row on a phone, and in the footer
def lit(p):
    a=p.split('/')[0]
    return 'home' if p=='index.html' else 'maps' if a in('maps','prints','brush','drain','under') else 'lakes' if a in('lakes','before','best','elk-city') else 'temp' if a=='temp' else ''
def bar(p):
    on=lit(p)
    return '<nav class="tb" aria-label="Get around">'+''.join(f'<a class="t-{k}" href="{h}"{" aria-current=\"page\"" if k==on else ""}>{n}</a>' for k,h,n in TABS)+'</nav>'
CLARITY='100hi7ui11d'
VER=107   # go up by one whenever docs/site.css changes, so phones drop the old copy
HEAD=f'''<script>(function(c,l,a,r,i,t,y){{c[a]=c[a]||function(){{(c[a].q=c[a].q||[]).push(arguments)}};t=l.createElement(r);t.async=1;t.src="https://www.clarity.ms/tag/"+i;y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y)}})(window,document,"clarity","script","{CLARITY}")</script>'''
def points():
    """what the pinned card on the front page needs: the middle of the lake and its gauge"""
    import json,all_lakes as A
    P=json.load(open(os.path.dirname(D[:-1])+'/data/lake_points.json'));raw=open(D+'app/lakes.js',encoding='utf8').read();K=json.JSONDecoder().raw_decode(raw,raw.index('['))[0];o={k+'.html':(A.SHOW.get(v['n'],v['n']),' and '.join(A.ST[x] for x in v['s']),dict(p=v['p'],**({'g':v['g']} if v['g'] else {}))) for k,v in P.items()};by={}
    for k in sorted(K,key=lambda k:len(k['k'])):by.setdefault(' '.join(A.norm(k['k'])),k['s'])
    for k in K:
        g=next((v['g'] for q,v in P.items() if q.startswith('temp/') and v['s']==['KS'] and by.get(' '.join(A.norm(v['n'])))==k['s']),None);nm=k['k'] if re.search(r'Lake|Reservoir|Pond|Creek\b.*\)',k['k']) else k['k']+' Lake'
        o[f"lakes/{k['s']}.html"]=(nm,'Kansas',dict(p=[round(x,3) for x in k['c']],**({'g':g} if g else {})))
    return o
def pins(s,p,PT):
    """Pin and Share, right under the name of the lake"""
    s=re.sub(r'<!--ps-->.*?<!--/ps-->','',s,flags=re.S);import json,html;e=lambda x:html.escape(x,quote=True)
    if p in PT:n,st,c=PT[p];row=f'<p class="ps" data-p="{p}" data-n="{e(n)}" data-s="{e(st)}" data-c="{e(json.dumps(c,separators=(",",":")))}"><button type="button" data-pin aria-pressed="false">Pin as my home lake</button><button type="button" data-share>Share</button></p>'
    elif p=='temp/index.html' or p.startswith('temp/crappie-spawn-'):row='<p class="ps"><button type="button" data-share>Share</button></p>'
    else:return s
    i=s.index('</h1>')+5;a=re.match(r'\s*<!--an-->.*?<!--/an-->',s[i:],re.S);i+=a.end() if a else 0;m=None if a else re.match(r'\s*<p class="lead">.*?</p>',s[i:],re.S);i+=m.end() if m else 0
    return s[:i]+'<!--ps-->'+row+'<!--/ps-->'+s[i:]
def head(s,p):
    s=re.sub(r'<!--h-->.*?<!--/h-->','',s,flags=re.S);i=s.index('</head>')
    return s[:i]+'<!--h-->'+HEAD+('' if 'rel="manifest"' in s else '<link rel="manifest" href="/manifest.json">')+'<script src="/ff.js" defer></script><!--/h-->'+s[i:]
def foot(s):
    """the gear shelf, on footers that were built before it was in tools/boxes.py"""
    s=re.sub(r'<a href="[^"]*#season">2027 season</a>','',s)          # the derbies live on the About page only (tools/season.py)
    if '<footer><div>' in s and 'href="/partners/"' not in s[s.index('<footer><div>'):]:
        i=s.index('<footer><div>');s=s[:i]+s[i:].replace('<a href="https://floresfishing.beehiiv.com">Newsletter</a>','<a href="/partners/">For shops and brands</a><a href="/data/">Free data</a><a href="https://floresfishing.beehiiv.com">Newsletter</a>',1)
    s=s.replace('<p><a class="pt" href="/about.html#partner" data-partner>Local tackle shop or guide? Partner here</a></p>','')          # Ernesto pulled the partner line January 1, 2027. Don't put it back
    if '<footer><div>' not in s or '>Everyday gear</a>' in s[s.index('<footer><div>'):]:return s
    i=s.index('<footer><div>');return s[:i]+s[i:].replace('<p>Made in Kansas','<a href="/gear.html">Everyday gear</a><p>Made in Kansas',1)
def main():
    n=0;PT=points()
    for w,_,fs in os.walk(D):
        for f in fs:
            p=os.path.relpath(os.path.join(w,f),D)
            if not f.endswith('.html') or p in SKIP:continue
            s=re.sub(r'site\.css(\?v=\d+)?"',f'site.css?v={VER}"',open(D+p,encoding='utf8').read())
            s=pins(foot(head(s,p)),p,PT)
            if p.startswith('one-test-away/') or p in NOBAR:open(D+p,'w',encoding='utf8').write(s);continue
            s=re.sub(r'\n?<nav class="tb".*?</nav>','',s,flags=re.S)
            assert '</body>' in s,p;i=s.rfind('</body>');open(D+p,'w',encoding='utf8').write(s[:i].rstrip('\n')+'\n'+bar(p)+'\n'+s[i:]);n+=1
    print(n,'pages have the bar')
    import guard;guard.write()          # last on purpose: it fingerprints the code on the finished page
if __name__=='__main__':main()
