"""The live map on the front page: where the big Kansas lakes sit on it, which forecast square and gauge each one has, and where the real water thermometers are.
Nothing here is a reading. docs/live.js gets those when somebody opens the page. home_page.py calls board().
Forecast squares: api.weather.gov/points, December 31, 2026. Gauges: USGS and the Army Corps. State outline: data/basin_shapes.json.
Normal levels: the ones the app uses. Cedar Bluff 2,144 (Bureau of Reclamation, usbr.gov/projects). Kanopolis 1,463 (top of the multipurpose pool).
The Corps' own "Top of Conservation" says 1,041 for John Redmond and 1,421.6 for Cheney. The sonar files say 1,039 and 1,420.7, which is what the site used to print. Checked December 31, 2026.
Kirwin, Webster, Lovewell and Glen Elder are the Bureau's lakes, but the Corps posts their levels hourly under its Omaha office (NWDM). Found January 1, 2027. Norton's level isn't in there, so it gets wind and no level."""
import json,math,os,re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=R+'/docs/'
CW=lambda c,n:dict(src='cwms',id=c+'.Elev.Inst.1Hour.0.Best-NWK',office='NWDM',normal=n)
MORE=[('cedar-bluff','Cedar Bluff',[38.786,-99.778],'DDC/86,85',dict(src='usgs',id='06861500',normal=2144),'temp/cedar-bluff-reservoir.html'),('kanopolis','Kanopolis',[38.633,-97.998],'ICT/39,77',dict(src='usgs',id='06865000',normal=1463),'temp/kanopolis-lake.html'),
 ('glen-elder','Glen Elder',[39.491,-98.373],'GID/65,19',CW('GLEL',1455.6),'temp/waconda-lake.html'),('sebelius','Norton (Sebelius)',[39.797,-99.953],'GLD/117,70',0,'temp/keith-sebelius-lake.html'),('webster','Webster',[39.4125,-99.445],'GID/28,16',CW('WEBR',1892.45),'lakes/'),('lacygne','La Cygne',[38.362,-94.655],'EAX/41,17',0,'temp/la-cygne-lake.html')]
GRID={'kirwin':'GID/38,27','lovewell':'GID/76,37'};LEV={'kirwin':CW('KIRN',1729.25),'lovewell':CW('LOVL',1582.6)}
# streams and lakes only. The other sensors in the feed are wells and city creeks
THERM=[('07144790','Cheney Lake',37.726,-97.794,1),('06877600','Smoky Hill River at Enterprise',38.906,-97.118),('07170000','Elk River near Elk City',37.264,-95.902),('06892518','Kansas River near Lake Quivira',39.046,-94.789),('06856600','Republican River at Clay Center',39.356,-97.128),('06888990','Kansas River at Topeka',39.072,-95.716),('06865500','Smoky Hill River below Kanopolis Lake',38.611,-97.953),('07182390','Neosho River at Neosho Rapids',38.368,-96.0),('07182510','Neosho River at Burlington',38.194,-95.735),('07144100','Little Arkansas River near Sedgwick',37.883,-97.424),('07179330','Neosho River above Council Grove Lake',38.729,-96.573),('06892350','Kansas River at De Soto',38.983,-94.965),('07144780','North Fork Ninnescah above Cheney Lake',37.862,-98.014),('07143672','Little Arkansas River near Halstead',38.029,-97.541),('06818000','Missouri River at St. Joseph',39.753,-94.857),('06882510','Big Blue River at Marysville',39.842,-96.662),('06887000','Big Blue River near Manhattan',39.237,-96.571),('06887500','Kansas River at Wamego',39.198,-96.306),('06879150','Kansas River near Ogden',39.09,-96.713)]
xy=lambda la,lo:((lo+102.05)*134.0,(40.003-la)*171.0)   # the outline is 1000 across, and the state's southeast corner lands on 996,514
def spread(P,gap=57,box=(250,16,980,502)):
    """circles that sit on top of each other can't be read or tapped. Push them apart, and keep each one as close to home as it can get"""
    Q=[list(p) for p in P]
    for _ in range(900):
        for i,a in enumerate(Q):a[0]+=(P[i][0]-a[0])*.03;a[1]+=(P[i][1]-a[1])*.03
        for i,a in enumerate(Q):
            for b in Q[i+1:]:
                dx,dy=b[0]-a[0],b[1]-a[1];d=math.hypot(dx,dy) or .01
                if d<gap:
                    k=(gap-d)/2/d;a[0]-=dx*k;a[1]-=dy*k;b[0]+=dx*k;b[1]+=dy*k
        for a in Q:a[0]=min(max(a[0],box[0]),box[2]);a[1]=min(max(a[1],box[1]),box[3])
    return Q
def lakes():
    raw=open(D+'app/lakes.js',encoding='utf8').read();L=json.JSONDecoder().raw_decode(raw,raw.index('['))[0]
    B=[(l['s'],l['k'],l['c'],GRID.get(l['s'],l['g']),l.get('l') or LEV.get(l['s'],0),f"lakes/{l['s']}.html" if l.get('pg') else 'lakes/') for l in L if l.get('l') or l['s'] in GRID]
    return sorted(B+MORE,key=lambda b:b[1])
def board():
    B=lakes();P=[xy(*b[2]) for b in B];Q=spread(P);T=[xy(t[2],t[3]) for t in THERM];U=spread(T);r=lambda p:[round(p[0]),round(p[1])]
    data=dict(lakes=[dict(s=b[0],n=b[1],g=b[3],a=r(P[i]),b=r(Q[i]),**({'l':b[4]} if b[4] else {})) for i,b in enumerate(B)],therm=[dict(id=t[0],n=t[1],p=[t[2],t[3]],a=r(T[i]),b=r(U[i]),**({'lk':1} if len(t)>4 else {})) for i,t in enumerate(THERM)])
    ks=json.load(open(R+'/data/basin_shapes.json'))['ks'];towns=''.join(f'<text x="{x:.0f}" y="{y:.0f}">{n}</text>' for n,(x,y) in[(n,xy(a,b)) for n,a,b in(('Wichita',37.62,-97.2),('Salina',38.87,-97.62),('Hays',38.93,-99.3))])
    rows=''.join(f'<a href="{b[5]}" data-s="{b[0]}"><i></i><b>{b[1]}</b><span></span></a>' for b in B)
    return f'''<section id="lv" class="lvb"><h2>Kansas lakes right now</h2><p class="pick sm" id="lvm"><button type="button" data-v="wind" aria-pressed="true">Wind</button><button type="button" data-v="level" aria-pressed="false">Lake level</button><button type="button" data-v="water" aria-pressed="false">Water temp</button></p>
<p class="say" aria-live="polite">Checking the lakes</p><svg viewBox="215 -16 795 545" role="img" aria-label="Map of the big Kansas lakes. The list under it says the same thing."><defs><linearGradient id="lvf"><stop offset="0" stop-color="#000"/><stop offset=".12" stop-color="#fff"/></linearGradient><mask id="lvk"><rect x="215" y="-16" width="795" height="545" fill="url(#lvf)"/></mask></defs><path class="st" mask="url(#lvk)" d="{ks}"/><g class="tw">{towns}</g><g class="dots"></g></svg>
<div class="hr"><label for="lvh">Right now</label><input id="lvh" type="range" min="0" max="47" value="0" step="1"><button type="button" class="calm" hidden></button></div>
<div class="lvl">{rows}</div><p class="go"><button type="button" class="btn q" id="lva" hidden></button></p><p class="s nt"></p></section><script>window.FFW={json.dumps(data,separators=(',',':'))}</script><script src="live.js" defer></script>'''
if __name__=='__main__':print(len(board()),'characters,',len(lakes()),'lakes')
