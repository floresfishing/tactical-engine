#!/usr/bin/env python3
"""Keeps other people's code out. Python's own library only.
   python3 tools/guard.py          puts the guest list on every page. bottom_bar.py runs it last, so you rarely need to
   python3 tools/guard.py --check  fails if a page's guest list is missing or stale, or if something was planted in the project. GitHub runs it after every push
The guest list is a Content-Security-Policy. It names the only code a page may run and the only places a page may send anything.
Our own inline code is let in by its fingerprint, so if anybody slips in even one extra line, the browser won't run it.
That also means: change the inline code on a page and you have to run bottom_bar.py after, or that code stops working."""
import base64,hashlib,os,re,subprocess,sys
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/';D=R+'docs/'
CLAR="https://www.clarity.ms https://*.clarity.ms";GOV="https://api.weather.gov https://api.waterdata.usgs.gov https://cwms-data.usace.army.mil"
MAPS="https://basemap.nationalmap.gov https://imagery.nationalmap.gov https://services.kansasgis.org"
NOCLAR={'app/index.html','find.html','embed/index.html'}      # people keep their own log in the app, so nobody else's code runs there at all
SKIP={'google8457d76409092be2.html'}
def policy(s,p):
    h=[]
    for a,b in re.findall(r'<script\b([^>]*)>(.*?)</script>',s,flags=re.S|re.I):
        if re.search(r'\bsrc\s*=',a) or re.search(r'type="[^"]*json"',a):continue
        x="'sha256-"+base64.b64encode(hashlib.sha256(b.replace('\r\n','\n').encode()).digest()).decode()+"'"
        if x not in h:h.append(x)
    c='' if p in NOCLAR else ' '+CLAR;bing='' if p in NOCLAR else ' https://c.bing.com'
    return '; '.join(["default-src 'self'",f"script-src 'self' {' '.join(h)}{c}".replace('  ',' '),"style-src 'self' 'unsafe-inline'",f"img-src 'self' data: blob: {MAPS}{c}{bing}",f"connect-src 'self' data: blob: {GOV} {MAPS} https://docs.google.com{c}","frame-src 'self' https://subscribe-forms.beehiiv.com","media-src 'self' blob:","worker-src 'self' blob:","object-src 'none'","base-uri 'self'","form-action 'self'"])
TAG=re.compile(r'<meta http-equiv="Content-Security-Policy" content="[^"]*">')
def put(s,p):
    s=TAG.sub('',s);t=f'<meta http-equiv="Content-Security-Policy" content="{policy(s,p)}">'
    m=re.search(r'<meta charset=[^>]*>',s,re.I) or re.search(r'<head\b[^>]*>',s,re.I);assert m,p
    assert '<script' not in s[:m.end()].lower(),p
    return s[:m.end()]+t+s[m.end():]
def pages():
    for w,_,fs in os.walk(D):
        for f in fs:
            p=os.path.relpath(os.path.join(w,f),D).replace(os.sep,'/')
            if f.endswith('.html') and p not in SKIP:yield p
rd=lambda p:open(p,encoding='utf8',newline='').read()
def write():
    n=0
    for p in pages():
        a=rd(D+p);b=put(a,p);n+=1
        if a!=b:open(D+p,'w',encoding='utf8',newline='').write(b)
    print(n,'pages have the guest list')
# files that AI tools and editors read or run by themselves the minute somebody opens the project. That's how the December 2026 GitHub worm spread
AGENT=re.compile(r'(^|/)(\.claude|\.cursor|\.gemini|\.vscode|\.idea|\.devcontainer|\.windsurf|\.husky|\.codex|\.kiro)(/|$)|(^|/)(claude|agents|gemini|skill|copilot-instructions)\.md$|(^|/)(\.mcp\.json|mcp\.json|\.cursorrules|\.windsurfrules|\.clinerules|package\.json|package-lock\.json|setup\.py|binding\.gyp|\.pre-commit-config\.yaml|\.gitmodules)$',re.I)
OURS={'GEMINI.md'};FLOWS={'.github/workflows/site_guardrail.yml'}
RUN=re.compile(r'\.(exe|dll|so|dylib|msi|bat|cmd|ps1|scr|vbs|jar|apk|node|wasm)$',re.I)
HID=re.compile('[\u200b\u200e\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\U000e0000-\U000e007f]')
def check():
    bad=[];F=[f for f in subprocess.run(['git','-c','safe.directory=*','ls-files','-z'],cwd=R,capture_output=True,text=True,check=True).stdout.split('\0') if f and os.path.isfile(R+f)]
    for f in F:
        if AGENT.search(f) and f not in OURS:bad.append(f'[PLANTED?] a file that AI tools run by themselves: {f}')
        if f.startswith('.github/') and f not in FLOWS:bad.append(f'[PLANTED?] a GitHub job we did not add: {f}')
        if RUN.search(f):bad.append(f'[PLANTED?] a program: {f}')
        if re.search(r'\.(py|js|html|css|md|ya?ml|json|txt|toml|xml)$',f):
            s=open(R+f,encoding='utf8',errors='replace').read();m=HID.search(s)
            if m and f!='tools/guard.py':bad.append(f'[HIDDEN] invisible characters in {f} at {m.start()}')
            if f.startswith('.github/') and re.search(r'uses:\s*[^\s@]+@(?![0-9a-f]{40}\b)',s):bad.append(f'[JOB] an outside step without a locked version: {f}')
    for p in pages():
        s=rd(D+p);m=TAG.findall(s)
        if len(m)!=1 or put(s,p)!=s:bad.append(f'[GUEST LIST] missing or stale, run tools/bottom_bar.py: docs/{p}')
        for u in re.findall(r'<script\b[^>]*\bsrc="((?:https?:)?//[^"]+)"',s):bad.append(f'[OUTSIDE CODE] docs/{p} loads {u}')
        if re.search(r'<[a-z][^>]*\son[a-z]+\s*=\s*["\']',re.sub(r'<script.*?</script>','',s,flags=re.S)) or 'href="javascript:' in s:bad.append(f'[INLINE] code inside a tag: docs/{p}')
    print(f'Guard read {len(F)} files. Problems: {len(bad)}.')
    for b in bad[:60]:print('  FAIL',b)
    return 1 if bad else 0
if __name__=='__main__':sys.exit(check() if '--check' in sys.argv else write())
