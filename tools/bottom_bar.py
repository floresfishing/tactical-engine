"""The bar at the bottom of every page on a phone, same spot and same look as the app's. Run it last, after any other builder. Safe to run twice."""
import os,re,sys
D=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/docs/'
SKIP={'app/index.html','find.html','work.html','grand/index.html','google8457d76409092be2.html'}
TABS=[('home','./','Home'),('lakes','lakes/','Lakes'),('maps','maps/','Maps'),('fish','fish/','Fish'),('science','science/','Science')]
def lit(p):
    a=p.split('/')[0]
    return 'home' if p=='index.html' else 'maps' if a in('maps','prints') else 'lakes' if a in('lakes','drain','before','best','elk-city') else 'fish' if a=='fish' else 'science' if a in('science','water') else ''
def bar(p):
    r='../'*p.count('/');on=lit(p)
    return '<nav class="tb" aria-label="Get around">'+''.join(f'<a class="t-{k}" href="{(r+h).replace(".././","../") if r else h}"{" aria-current=\"page\"" if k==on else ""}>{n}</a>' for k,h,n in TABS)+'</nav>'
def main():
    n=0
    for w,_,fs in os.walk(D):
        for f in fs:
            p=os.path.relpath(os.path.join(w,f),D)
            if not f.endswith('.html') or p in SKIP or p.startswith('one-test-away/'):continue
            s=open(D+p,encoding='utf8').read();s=re.sub(r'\n?<nav class="tb".*?</nav>','',s,flags=re.S)
            assert '</body>' in s,p;i=s.rfind('</body>');open(D+p,'w',encoding='utf8').write(s[:i].rstrip('\n')+'\n'+bar(p)+'\n'+s[i:]);n+=1
    print(n,'pages have the bar')
if __name__=='__main__':main()
