"""The links that go under a post. /drain/ opens the app's lake list and lets the water out of the lake you pick.
/drain/<lake>.html opens one lake and drains it. Each link carries its own picture, so a pasted link shows the lake."""
import json,sys,html,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));B='https://floresfishing.github.io/tactical-engine/';e=lambda s:html.escape(s,quote=True)
def page(title,desc,url,img,go,line):
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} | Flores Fishing</title><meta name="robots" content="noindex"><meta name="description" content="{e(desc)}"><meta property="og:site_name" content="Flores Fishing"><meta property="og:type" content="website"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{B}{url}"><meta property="og:image" content="{B}{img}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image"><script>location.replace({json.dumps(go)})</script><meta http-equiv="refresh" content="1;url={e(go)}"></head><body style="margin:0;background:#0d1430;color:#fdf6e6;font:19px/1.4 system-ui,sans-serif;padding:28px"><p><a style="color:#f0a63c" href="{e(go)}">{e(line)}</a></p></body></html>
'''
def main(site):
    D=ROOT+'/docs/drain/';os.makedirs(D,exist_ok=True);L=json.load(open(site))['LAKES'];n=0
    open(D+'index.html','w').write(page('Kansas lakes with the water let out','Pick your lake and watch the water go out. 58 Kansas lakes, built from the depth surveys. Free, nothing to sign up for.','drain/','drain/img/front.jpg','../app/?dry','Pick your lake and watch the water go out'))
    for l in L:
        k,s,d=l['k'],l['s'],l['d'];open(D+s+'.html','w').write(page(f'{k} with the water let out',f'{d[0]} feet at the deepest, {d[1]} on average'+(' when it was mapped in 2007' if s=='john-redmond' else '')+'. Turn it with your finger.',f'drain/{s}.html',f'drain/img/{s}.jpg',f'../app/?lake={s}&dry',f'See {k} with the water let out'));n+=1
    return n
if __name__=='__main__':print(main(sys.argv[1]),'lake links')
