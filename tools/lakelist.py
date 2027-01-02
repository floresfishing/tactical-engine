"""The one list of Kansas lakes. The Maps, Lakes and "Let the water out" pages all print it, so a lake looks the same everywhere.
Before January 1, 2027 each page had its own: small squares, A to Z, so Anthony City Lake came before Milford.
rows(page) gives the list. docs/lakelist.js sorts it, searches it and opens a row. With no code running, every row is still a plain link.
Numbers: docs/app/lakes.js (survey), data/atlas96.json (tools/atlas_data.py)."""
import html,json,os,re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=R+'/docs/';e=lambda s:html.escape(str(s),quote=True)
NAME={'miola':'Lake Miola','wabaunsee-county':'Lake Wabaunsee','atchison-county-park':'Atchison County Lake','augusta-santa-fe':'Santa Fe Lake','new-yates-center':'Yates Center City Lake','idle-hour-east':'Idle Hour Lake East','idle-hour-west':'Idle Hour Lake West','sedan-city-north':'Sedan City Lake North','sedan-city-south':'Sedan City Lake South','louisburg-sfl':'Middle Creek State Lake','stone-park':'Stone Park Lake','vets-park':'Vets Park Lake','cedar-creek-garnett':'Cedar Creek (Garnett)'}
def lakes():
    raw=open(D+'app/lakes.js',encoding='utf8').read();L=json.JSONDecoder().raw_decode(raw,raw.index('['))[0];X=json.load(open(R+'/data/atlas96.json'));o=[]
    for l in L:
        s=l['s'];d=l['d'];k=l['k'];n=NAME.get(s) or (k if re.search(r'lake|pond|reservoir|\)',k,re.I) else k+' Lake')
        o.append(dict(s=s,n=n,k=k,co=l['co'],near=l.get('near') or '',ft=d[0],avg=d[1],ac=d[2],yr=d[3],p=[round(x,4) for x in l['c']],pg=1 if l.get('pg') else 0,by='KDWP' if l['src']=='state' else 'KU',**X[s]))
    return sorted(o,key=lambda x:-x['ac'])
COL=['#f3cc80','#a5cf9c','#42aac6','#2a66b0','#3b3394'];BIN=['under 5','5 to 10','10 to 20','20 to 30','over 30']
def mix(m):return '<i class="mx" aria-hidden="true">'+''.join(f'<i style="width:{w}%;background:{c}"></i>' for w,c in zip(m,COL) if w)+'</i>'
def key():return '<p class="mk2">Feet deep '+''.join(f'<span><i style="background:{c}"></i>{b}</span>' for b,c in zip(BIN,COL))+'</p>'
acres=lambda a:f'{a:,} acre'+('' if a==1 else 's')
def rows(page='maps',first='big'):
    """page: where a plain tap goes. maps opens the depth map, lakes the lake's own page, drain the one you drain"""
    L=lakes()
    if first=='deep':L.sort(key=lambda l:-l['ft'])
    go={'maps':lambda l:f'../app/?lake={l["s"]}&amp;map','lakes':lambda l:f'{l["s"]}.html' if l['pg'] else f'../app/?lake={l["s"]}','drain':lambda l:f'{l["s"]}.html'}[page];im=('' if page=='maps' else '../maps/')
    out=''.join(f'<li data-s="{l["s"]}" data-q="{e((l["n"]+" "+l["k"]+" "+l["co"]+" "+l["near"]).lower())}" data-v="{l["ac"]},{l["ft"]},{-1 if l["bank"] is None else l["bank"]},{l["p"][0]},{l["p"][1]},{l["pg"]},{l["avg"]},{l["yr"]}"{" class=x" if i>11 else ""}><a href="{go(l)}"><img src="{im}img/{l["s"]}.webp" alt="" width="72" height="72"{"" if i<6 else " loading=lazy"}><span><b>{e(l["n"])}</b><small>{e(l["co"])}, <u>{acres(l["ac"])}</u></small>{mix(l["mix"])}</span><em>{l["ft"]}<small>ft</small></em></a></li>' for i,l in enumerate(L))
    sort=[('big','Biggest'),('deep','Deepest'),('bank','Deep bank'),('near','Near me')]
    return f'''<div class="ll" id="ll" data-page="{page}"><p class="pick sm" role="group" aria-label="Sort the lakes">{"".join(f'<button type="button" data-o="{k}" aria-pressed="{"true" if k==first else "false"}">{t}</button>' for k,t in sort)}</p><p class="s" id="lln" aria-live="polite">{len(L)} lakes, {"biggest" if first=="big" else "deepest"} first.</p>{key()}<ul>{out}</ul><p class="go"><button type="button" class="btn q" id="llm" hidden>Show all {len(L)}</button></p><p id="no" hidden>That one isn't in here. It needs a depth survey I can get to before I'll draw it.</p></div><script src="../lakelist.js" defer></script>'''
FIND='<div class="find"><input id="q" type="search" autocomplete="off" placeholder="Type a lake, town or county" aria-label="Type a lake, town or county" enterkeyhint="search"></div>'

def main():
    """put the list on the two pages other builders make. Run after them, before bottom_bar.py"""
    n=len(lakes());p=D+'lakes/index.html';h=open(p,encoding='utf8').read()
    b=f'<!--ll--><h1>Kansas lakes</h1><p class="lead">Tap one for its depth map, when to launch, what you can keep, and what lives in it.</p><p class="has"><a href="../maps/">See them on a map</a><a href="../best/">Which lake has the most?</a></p>{rows("lakes")}<!--/ll-->'
    i=h.index('<!--ll-->') if '<!--ll-->' in h else h.index('<h1>Kansas lakes');j=h.index('<!--/ll-->')+10 if '<!--/ll-->' in h else h.index('<section class="sg"',i);open(p,'w',encoding='utf8').write(h[:i]+b+h[j:])
    p=D+'drain/index.html';h=open(p,encoding='utf8').read()
    b=f'<!--ll--><p class="has"><a href="../maps/">See them on a map</a></p>{FIND}{rows("drain","deep")}<!--/ll-->'
    i=h.index('<!--ll-->') if '<!--ll-->' in h else h.index('<div class="find">');j=h.index('<!--/ll-->')+10 if '<!--/ll-->' in h else h.index('<p class="s">The number is',i);h=h[:i]+b+h[j:]
    h=re.sub(r'<script>document\.getElementById\("q"\)\.oninput.*?</script>','',h,flags=re.S);open(p,'w',encoding='utf8').write(h);print(n,'lakes in the list on /lakes/ and /drain/')
if __name__=='__main__':main()
