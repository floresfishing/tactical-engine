"""The last pass over the finished pages, right before bottom_bar.py. Safe to run twice.   python3 tools/polish.py
 - long A to Z lists fold up by state (/temp/ and /brush/)
 - a short straight answer right under the title, for people and for the search engines that answer out loud: 18 Kansas lake pages and the five crappie states people find us for
 - the picture facts Google asked for on December 27 (creator, copyright, license, license page) on the ten "under the lake" maps
 - links to graph files say nofollow. GitHub's hosting can't send a noindex for a file, so docs/robots.txt keeps crawlers off them too
 - a link that sits on its own line gets a thumb-sized target
It never touches a title, a description, a canonical or the sitemap. Every number in an answer is read off the page's own data, so it can't drift from the rest of the page."""
import html,json,os,re,sys
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=R+'/docs/';sys.path[:0]=[R+'/data',R+'/tools']
import lakelist
rd=lambda p:open(D+p,encoding='utf8').read()
MON=dict(Jan='January',Feb='February',Mar='March',Apr='April',May='May',Jun='June',Jul='July',Aug='August',Sep='September',Oct='October',Nov='November',Dec='December')
long=lambda d:MON[d[:3]]+d[3:]
words=lambda s:len(re.sub(r'<[^>]+>','',s).split())
def answer(s,t):
    """put it right under the title"""
    n=words(t);assert 40<=n<=60,(n,t)
    s=re.sub(r'<!--an-->.*?<!--/an-->','',s,flags=re.S);i=s.index('</h1>')+5
    return s[:i]+f'<!--an--><p class="an">{t}</p><!--/an-->'+s[i:]
def state(p,nm):
    s=rd(p);R0=re.findall(r'<tr><td><a [^>]*href="[^"]+">([^<]+)</a></td><td>([^<]+)</td><td><b>([^<]+)</b></td><td>([^<]+)</td></tr>',s);assert len(R0)>10,p
    key=lambda d:(list(MON).index(d[:3]),int(d[4:]));R0=[r for r in R0 if r[2][:3] in MON];R0.sort(key=lambda r:key(r[2]));a,z=R0[0],R0[-1];q=R0[len(R0)//4],R0[len(R0)*3//4]
    return answer(s,f"In {nm}, crappie normally spawn as the water climbs through the low 60s. On most of the {len(R0)} big lakes listed here, it gets to 60 between {long(q[0][2])} and {long(q[1][2])}. {html.escape(html.unescape(a[0]))} is usually first, around {long(a[2])}. {html.escape(html.unescape(z[0]))} is usually last, around {long(z[2])}.")
def lake(l,A):
    p=f"lakes/{l['s']}.html";s=rd(p);n=re.search(r'<h1[^>]*>(.*?)</h1>',s)[1]
    res=dict(re.findall(r'"?([a-z-]+)"?:\[[KT],"[A-Z]+",([\d.]+)',rd('res.js')));res['cheney']='1421.6';t=A.get(l['s'],'');d=re.search(r'class="cd" data-d60="(\d\d)-(\d\d)"',rd(t)) if t else None
    T=[f"{n} is a {l['ac']:,} acre lake in {l['co']}, Kansas.",f"It's {l['ft']} feet deep at the deepest spot and {l['avg']} on average."]
    if l['s'] in res:T.append(f"Normal level is {float(res[l['s']]):,.1f} feet above sea level.".replace('.0 feet',' feet'))
    if d:T.append(f"The water normally warms up to 60 degrees around {list(MON.values())[int(d[1])-1]} {int(d[2])}.")
    if l['bank'] is not None:T.append(f"About {l['bank']}% of the bank has 10 feet of water close enough to cast to." if l['bank']>1 else "Almost none of the bank has 10 feet of water close enough to cast to.")
    if words(' '.join(T))<40:T.append(f"Those depths come from a sonar survey in {l['yr']}, so silt has filled in some of it since.")
    if words(' '.join(T))<40:T.append("This page has the limits, the wind and a depth map.")
    while words(' '.join(T))>60:T.pop()
    s=answer(s,' '.join(T))
    for f in('res.js','launch.js','brief.js'):
        if f'src="../{f}"' not in s:s=s.replace('<script src="../lake.js" defer>',f'<script src="../{f}" defer></script><script src="../lake.js" defer>')
    return p,s
def folds(s):
    def one(m):
        n=m[3].count('<li');return f'<details class="st"><summary><h3>{m[1]}</h3><span>{n} lake{"" if n==1 else "s"}</span></summary>{m[2]}{m[3]}</ul></details>'
    return re.sub(r'<section class="st"><h3>([^<]+)</h3>(<ul class="bpl">)(.*?)</ul></section>',one,s,flags=re.S)
LIC='https://fishflores.com/about.html#pictures'
USE='<!--use--><h2 id="pictures">Using the maps and pictures</h2><p>Share them, free. Say they came from Flores Fishing. The old maps underneath some of them are the U.S. Geological Survey\'s, and those belong to everybody. Want one for something bigger? Write to me.</p><!--/use-->'
def images(s):
    def one(m):
        o=json.loads(m[0]);o.update(creator={"@type":"Organization","name":"Flores Fishing","url":"https://fishflores.com/"},creditText="Flores Fishing",copyrightNotice="Flores Fishing. Old map: U.S. Geological Survey, public domain",license=LIC,acquireLicensePage=LIC)
        return json.dumps(o,separators=(',',':'),ensure_ascii=False)
    return re.sub(r'\{"@type":"ImageObject"(?:[^{}]|\{[^{}]*\})*\}',one,s)
def main():
    W={};A={}
    for a in json.loads(re.search(r'window\.ALL=(\[\[.*?\]\]);',rd('all.js'))[1]):
        if a[3]=='k' and a[4]:A[re.search(r'([^/=]+?)(?:\.html)?$',a[2])[1]]=a[4]
    for st in('texas','missouri','oklahoma','tennessee','kansas'):W[f'temp/crappie-spawn-{st}.html']=state(f'temp/crappie-spawn-{st}.html',st.title())
    n=0
    for l in lakelist.lakes():
        if l['pg']:p,s=lake(l,A);W[p]=s;n+=1
    for p in('temp/index.html','brush/index.html'):W[p]=folds(rd(p))
    s=re.sub(r'<!--use-->.*?<!--/use-->','',rd('about.html'),flags=re.S);i=s.index('<h2>What gets counted');W['about.html']=s[:i]+USE+s[i:]
    k=0
    for w,_,fs in os.walk(D):
        for f in fs:
            p=os.path.relpath(os.path.join(w,f),D).replace(os.sep,'/')
            if not f.endswith('.html') or p.startswith(('app/','one-test-away/','embed/','google')) or p in('find.html','work.html'):continue
            a=rd(p);b=W.pop(p,a)
            if p.startswith('under/'):b=images(b)
            b=re.sub(r'(<a )(href="[^"]+\.(?:gpx|usr|zip)")(?! rel=)',r'\1\2 rel="nofollow"',b)
            b=re.sub(r'(<(?:p|td|li|dd)(?: [^>]*)?>)<a (?!class)([^>]*>)((?:(?!</?a\b).)*?</a>\.?</(?:p|td|li|dd)>)',r'\1<a class="so" \2\3',b)
            if a!=b:open(D+p,'w',encoding='utf8').write(b);k+=1
    open(D+'robots.txt','w').write('User-agent: *\nAllow: /\n# Files for a fish finder, not pages to read\nDisallow: /*.gpx$\nDisallow: /*.usr$\nDisallow: /*-helix.zip$\n\nSitemap: https://fishflores.com/sitemap.xml\n')
    print(n,'lake answers, 5 state answers,',k,'pages touched')
if __name__=='__main__':main()
