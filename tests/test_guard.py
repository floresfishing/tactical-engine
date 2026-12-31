"""Nobody else's code gets in, and nothing gets sent anywhere we didn't say."""
import os,re,subprocess,sys
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));sys.path.insert(0,R+'/tools');import guard
rd=lambda p:open(R+'/docs/'+p,encoding='utf8').read()
def test_every_page_has_a_fresh_guest_list_and_nothing_is_planted():
    r=subprocess.run([sys.executable,R+'/tools/guard.py','--check'],capture_output=True,text=True);assert r.returncode==0,r.stdout
def test_one_extra_line_of_code_makes_the_list_stale():
    s=rd('index.html');assert guard.put(s,'index.html')==s;t=s.replace('</body>','<script>x=1</script></body>');assert guard.put(t,'index.html')!=t
def test_it_knows_a_planted_file():
    for f in('.claude/settings.json','docs/.cursor/rules/a.mdc','CLAUDE.md','x/AGENTS.md','.vscode/tasks.json','package.json','.mcp.json'):assert guard.AGENT.search(f),f
    assert not guard.AGENT.search('docs/fish/index.html')
def test_nobody_elses_code_runs_in_the_app_where_the_log_is():
    c=guard.TAG.search(rd('app/index.html'))[0];s=re.search(r'script-src ([^;]*)',c)[1];assert 'http' not in s and 'unsafe' not in s and "object-src 'none'" in c
def test_the_state_license_system_is_nowhere_in_what_runs():
    for w,_,fs in os.walk(R+'/docs'):
        for f in fs:
            if f.endswith('.js'):assert not re.search(r'(?:fetch|\bj|twice)\([`"\']https?://[^/]*(?:ksoutdoors|gooutdoors)',open(os.path.join(w,f),encoding='utf8').read(),re.I),f
