"""Takes the lakes in data/lock.py off every public page, file and list. Safe to run twice. Run it before maps_page, all_lakes, ask_page, home_page and bottom_bar.
   python3 tools/lock.py"""
import json,os,re,sys,glob
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=R+'/docs/';sys.path.insert(0,R+'/data')
from lock import LOCK,NAMES
rd=lambda p:open(D+p,encoding='utf8').read()
def wr(p,s):open(D+p,'w',encoding='utf8').write(s)
def clean(v):
    hit=lambda x:(isinstance(x,dict) and x.get('s') in LOCK) or (isinstance(x,list) and x and (x[-1] in LOCK if isinstance(x[-1],str) else False)) or (isinstance(x,list) and x and isinstance(x[0],str) and x[0] in NAMES)
    if isinstance(v,dict):return {k:clean(x) for k,x in v.items() if k not in LOCK}
    if isinstance(v,list):return [clean(x) for x in v if not hit(x)]
    return v
def data(p):
    """every JSON value after an = sign in a data file, with the locked lakes out"""
    s=rd(p);o='';i=0;dec=json.JSONDecoder()
    for m in re.finditer(r'=\s*(?=[\[{])',s):
        if m.end()<i:continue
        try:v,j=dec.raw_decode(s,m.end())
        except ValueError:continue
        c=clean(v);o+=s[i:m.end()]+(s[m.end():j] if c==v else json.dumps(c,separators=(',',':'),ensure_ascii=False));i=j
    wr(p,o+s[i:])
def rank(t):
    """table rows and the list Google reads, renumbered"""
    n=[0]
    def tab(m):
        k=[r for r in re.findall(r'<tr>.*?</tr>',m[0],re.S) if not any(f'/{s}.html' in r or f'={s}"' in r for s in LOCK)];gone=len(re.findall(r'<tr>',m[0]))-len(k);n[0]+=gone
        if not gone:return m[0]
        i=0;out=[]
        for r in k:
            if re.match(r'<tr><td>\d+\. ',r):i+=1;r=re.sub(r'<td>\d+\. ',f'<td>{i}. ',r,count=1)
            out.append(r)
        return re.match(r'<table[^>]*>',m[0])[0]+''.join(out)+'</table>'
    t=re.sub(r'<table class="n">.*?</table>',tab,t,flags=re.S)
    def ld(m):
        x=[y for y in re.findall(r'\{"@type":"ListItem","position":\d+,"name":"[^"]*"\}',m[0]) if json.loads(y)['name'] not in NAMES]
        return '"itemListElement":['+','.join(re.sub(r'"position":\d+',f'"position":{i+1}',y) for i,y in enumerate(x))+']'
    return re.sub(r'"itemListElement":\[(?:\{"@type":"ListItem","position":\d+,"name":"[^"]*"\},?)+\]',ld,t),n[0]
WAIT=' A few lakes are off this list until spring.'
def main():
    for f in('lakes','fish','places','water','dams','key'):data(f'app/{f}.js')
    p='app/fish.js';wr(p,re.sub('|'.join(rf"'{s}':\d+,?" for s in LOCK),'',rd(p)))
    p='app/sw.js';wr(p,re.sub('|'.join(f'"{s}",' for s in LOCK),'',rd(p)))
    p='app/app.js';wr(p,re.sub(r'const HOLD=\[[^\]]*\]','const HOLD=[]',rd(p)))
    for s in LOCK:
        for g in(f'app/t-{s}.png',f'app/m/{s}.*',f'app/m/{s}-w.*',f'app/cards/{s}.*',f'lakes/{s}.html',f'lakes/img/{s}.*',f'lakes/img/{s}-s.*',f'lakes/img/{s}-card.*',f'lakes/img/{s}-depth-map.*',f'drain/{s}.html',f'drain/img/{s}.*',f'drain/img/{s}-s.*',f'post/run/*-{s}*.jpg'):
            for x in glob.glob(D+g):os.remove(x)
    card=re.compile('|'.join(rf'<a href="{s}\.html"[^>]*>(?:(?!</a>).)*</a>' for s in LOCK),re.S)
    for x in glob.glob(D+'lakes/*.html')+[D+'drain/index.html']:
        q=os.path.relpath(x,D);t=rd(q);n=card.sub('',t)
        if n!=t:wr(q,n)
    for x in glob.glob(D+'drain/*.html'):
        q=os.path.relpath(x,D);wr(q,re.sub(r'wy\.hidden=\[[^\]]*\]\.includes\(m\.s\)','wy.hidden=false',rd(q)))
    for x in glob.glob(D+'best/*.html')+glob.glob(D+'science/*.html'):
        q=os.path.relpath(x,D);t,n=rank(rd(q))
        if n:
            t=t.replace("so a missing lake isn't a bad lake.","so a missing lake isn't a bad lake."+WAIT).replace("Lakes whose number I couldn't check are left out.","Lakes whose number I couldn't check are left out."+WAIT);t=re.sub(r'(first of(?: the)? )(\d+)( Kansas lakes| lakes I could check)',lambda m:m[1]+str(int(m[2])-n)+m[3],t);wr(q,t)
    p='sitemap.xml';wr(p,re.sub('|'.join(rf'<url><loc>[^<]*/(?:lakes|drain)/{s}\.html</loc>.*?</url>\n' for s in LOCK),'',rd(p)))
    p='index.html';wr(p,re.sub(r'(<td>Dirty South</td><td>).*?(</td>)',r'\1<a href="https://www.kansaskayakanglers.com/">On the club\'s page</a>\2',rd(p)))
    print('locked:',', '.join(LOCK))
if __name__=='__main__':main()
