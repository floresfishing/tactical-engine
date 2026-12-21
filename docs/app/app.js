"use strict";
const $=i=>document.getElementById(i),store={get(k){try{return JSON.parse(localStorage.getItem(k))}catch(e){return null}},set(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};
const DIRS=["north","northeast","east","southeast","south","southwest","west","northwest"],dir=d=>DIRS[Math.round((d%360)/45)%8],cap=s=>s[0].toUpperCase()+s.slice(1),low=s=>s[0].toLowerCase()+s.slice(1);
const COL=["var(--go)","var(--mind)","var(--no)"];
let L,WX=null,day=0,hr=0,all=false,tab="wind";

/* ---------- wind and waves ----------
   A bank gets waves when wind crosses open water to reach it. fetchM() measures that water, both straight on and over a 90-degree fan, and keeps the bigger one.
   Wave height is the standard fetch-limited estimate. No forecast means no answer: nothing here defaults to calm. */
function geo(l){if(l.G)return l.G;
  const k=111320*Math.cos(l.c[0]*Math.PI/180),rings=l.r.map(e=>{let x=e[0],y=e[1];const o=[[x,y]];for(let i=2;i<e.length;i+=2){x+=e[i];y+=e[i+1];o.push([x,y])}return o.map(p=>[(p[0]/1e5-l.c[1])*k,(p[1]/1e5-l.c[0])*110540])});
  const E=[];let per=0;rings.forEach(r=>{for(let i=1;i<r.length;i++){E.push([r[i-1][0],r[i-1][1],r[i][0]-r[i-1][0],r[i][1]-r[i-1][1]]);per+=Math.hypot(r[i][0]-r[i-1][0],r[i][1]-r[i-1][1])}});
  const wet=(x,y)=>{let c=false;for(const[a,b,u,v]of E)if((b>y)!==(b+v>y)&&x<a+u*(y-b)/v)c=!c;return c};
  const step=per/420,S=[];rings.forEach(r=>{for(let i=1;i<r.length;i++){const[a,b]=r[i-1],u=r[i][0]-a,v=r[i][1]-b,n=Math.hypot(u,v),m=Math.max(1,Math.round(n/step));if(!n)continue;
    for(let j=0;j<m;j++){const x=a+u*(j+.5)/m,y=b+v*(j+.5)/m;let o=null;for(const f of[12,-12,3,-3])if(wet(x-v/n*f,y+u/n*f)){o=[x-v/n*f,y+u/n*f];break}if(o)S.push({a:[a+u*j/m,b+v*j/m],b:[a+u*(j+1)/m,b+v*(j+1)/m],p:o})}}});
  const R=l.p.map(p=>{const x=(p[2]-l.c[1])*k,y=(p[1]-l.c[0])*110540;let at=S[0],d=1e9;for(const s of S){const z=Math.hypot(s.p[0]-x,s.p[1]-y);if(z<d){d=z;at=s}}
    const out=[];for(let g=0;g<360;g+=30){const q=[at.p[0]+400*Math.sin(g*Math.PI/180),at.p[1]+400*Math.cos(g*Math.PI/180)];if(wet(...q))out.push(q)}return{n:p[0],la:p[1],lo:p[2],x,y,at:at.p,out}});
  return l.G={rings,E,S,R,c:{}}}
function ray(E,x,y,dx,dy){let t=16000;for(let i=0;i<E.length;i++){const e=E[i],d=dx*e[3]-dy*e[2];if(d<1e-9&&d>-1e-9)continue;const ax=e[0]-x,ay=e[1]-y,s=(ax*e[3]-ay*e[2])/d;if(s<=0||s>=t)continue;const u=(ax*dy-ay*dx)/d;if(u>=0&&u<=1)t=s}return t}
function fan(E,p,from,W){let s=0,w=0;for(let o=-W;o<=W;o+=15){const a=(from+o)*Math.PI/180,c=Math.cos(o*Math.PI/180);const m=ray(E,p[0],p[1],Math.sin(a),Math.cos(a));if(m>=16e3)continue;s+=m*c*c;w+=c}return w?s/w:0}
/* the wider and the straight-on reading, whichever gives bigger waves */
const fetchM=(E,p,from)=>Math.max(fan(E,p,from,45),fan(E,p,from,15));
const inches=(mph,f)=>{const u=mph*.44704;return Math.min(.0016*u*Math.sqrt(f/9.81),.243*u*u/9.81)*39.37},cls=i=>i<5?0:i<13?1:2;
function exposure(l,from){const G=geo(l),k=Math.round(from/10)*10%360;if(!G.c[k])G.c[k]={s:G.S.map(s=>fetchM(G.E,s.p,k)),r:G.R.map(r=>[fetchM(G.E,r.at,k),Math.max(...[r.at,...r.out].map(q=>fetchM(G.E,q,k)))])};return G.c[k]}
const rate=h=>h.w>=15||h.g>=22?2:h.w<10&&h.g<15?0:1;

/* ---------- forecast: National Weather Service grid ---------- */
function expand(v,f){const o={};for(const x of v.values){const[a,d]=x.validTime.split("/"),m=/P(?:(\d+)D)?(?:T(?:(\d+)H)?)?/.exec(d),n=(+m[1]||0)*24+(+m[2]||0)||1;let t=Date.parse(a);for(let i=0;i<n;i++)o[t+i*36e5]=x.value==null?null:f(x.value)}return o}
const TZ="America/Chicago",part=(t,o)=>new Intl.DateTimeFormat("en-US",{timeZone:TZ,...o}).format(t),ymd=t=>new Intl.DateTimeFormat("en-CA",{timeZone:TZ}).format(t),HH=t=>+part(t,{hour:"numeric",hourCycle:"h23"});
const ampm=h=>(h%12||12)+(h<12?" AM":" PM");
function days(p){const mph=x=>x*.621371,w=expand(p.windSpeed,mph),g=expand(p.windGust,mph),d=expand(p.windDirection,x=>x),c=expand(p.skyCover,x=>x),D={};
  for(const t of Object.keys(w).map(Number).sort((a,b)=>a-b)){const h=HH(t);if(h<6||h>18||w[t]==null||d[t]==null)continue;(D[ymd(t)]=D[ymd(t)]||[]).push({t,h,w:Math.round(w[t]),g:Math.round(Math.max(g[t]||w[t],w[t])),d:d[t],c:c[t]})}
  const today=ymd(Date.now()),late=HH(Date.now())>=18;return Object.entries(D).filter(([k,v])=>k>=today&&!(k===today&&late)&&v.length>=(k===today?1:10)).slice(0,3)}
async function j(u,h){const c=new AbortController(),t=setTimeout(()=>c.abort(),12000);try{const r=await fetch(u,{headers:h||{},signal:c.signal});if(!r.ok)throw 0;return await r.json()}finally{clearTimeout(t)}}
async function level(l){const n=Date.now(),wk=n-7*864e5;let p;
  if(l.src==="usgs")p=(await j("https://api.waterdata.usgs.gov/ogcapi/v0/collections/continuous/items?f=json&monitoring_location_id=USGS-"+l.id+"&parameter_code=62614&time=P7D&limit=1000&skipGeometry=true&properties=time,value")).features.map(f=>[Date.parse(f.properties.time),+f.properties.value]);
  else p=(await j("https://cwms-data.usace.army.mil/cwms-data/timeseries?"+new URLSearchParams({name:l.id,office:l.office,unit:"ft",begin:new Date(wk).toISOString(),end:new Date(n).toISOString(),"page-size":400}),{Accept:"application/json;version=2"})).values.filter(v=>v[1]!=null);
  p=p.filter(x=>x[1]>100).sort((a,b)=>a[0]-b[0]);const e=p[p.length-1];if(!e||n-e[0]>2*864e5)throw 0;return{off:e[1]-l.normal,week:e[1]-p[0][1]}}
const ft=x=>{x=Math.abs(x);const i=Math.round(x*12);return i<12?i+(i===1?" inch":" inches"):x.toFixed(1)+" feet"};
function showLevel(d){if(!d){$("lev").textContent=L.l?"Lake level isn't answering":"No level gauge on this lake";return}
  $("lev").textContent=(Math.abs(d.off)<.13?"Normal level":cap(ft(d.off))+(d.off>0?" high":" low"))+(Math.abs(d.week)<.13?", steady this week":(d.week>0?", up ":", down ")+ft(d.week)+" this week")}

function showWind(){
  const ok=WX&&WX.d.length;$("wx").hidden=!ok;
  if(!ok){$("v").textContent=WX===null?"Checking the wind":"No wind forecast";$("v2").textContent=WX===null?"":"I can't tell you if it's safe without it. Check weather.gov before you launch.";return}
  day=Math.min(day,WX.d.length-1);const H=WX.d[day][1],name=k=>k===ymd(Date.now())?"today":k===ymd(Date.now()+864e5)?"tomorrow":part(Date.parse(k+"T18:00:00Z"),{weekday:"long"}),nm=name(WX.d[day][0]);
  const isT=nm==="today",past=x=>isT&&x.t+36e5<=Date.now(),F=H.filter(x=>!past(x));if(!H.some(x=>x.h===hr))hr=(F[0]||H[0]).h;
  let best=[],run=[];for(const x of F){if(rate(x)===0)run.push(x);else run=[];if(run.length>best.length)best=run.slice()}
  const mild=F.filter(x=>rate(x)<2),top=F.reduce((a,b)=>b.g>a.g?b:a,F[0]);
  const peak=`Worst at ${ampm(top.h)}: ${top.w} mph, gusts ${top.g}.`;
  if(best.length>=2){$("v").textContent=best.length===F.length?`Good all day ${nm}`:`Go ${ampm(best[0].h)} to ${ampm(best[best.length-1].h+1)} ${nm}`;$("v2").textContent=peak}
  else if(mild.length>=2){$("v").textContent=`Hug the bank ${nm}`;$("v2").textContent=`Choppy ${mild.length===F.length?"all day":"from "+ampm(mild[0].h)+" to "+ampm(mild[mild.length-1].h+1)+", rougher outside that"}. ${peak}`;
    if(mild.length!==F.length&&mild[mild.length-1].h-mild[0].h+1!==mild.length)$("v2").textContent=`It comes and goes. Tap an hour to check it. ${peak}`}
  else{$("v").textContent=`Stay off the water ${nm}`;$("v2").textContent=peak}
  $("days").innerHTML=WX.d.map(([k],i)=>`<button data-i="${i}" aria-pressed="${i===day}">${cap(name(k))}</button>`).join("");
  const mx=Math.max(20,...H.map(x=>x.w));
  $("hrs").innerHTML=H.map(x=>`<button data-h="${x.h}" class="${past(x)?"past":""}" aria-pressed="${x.h===hr}" aria-label="${ampm(x.h)}, ${x.w} miles an hour"><b>${x.w}</b><i style="height:${x.w/mx*50}px;--c:${COL[rate(x)]}"></i><span>${x.h%12||12}${x.h<12?"a":"p"}</span></button>`).join("");
  hour()}
function hour(){
  const H=WX.d[day][1],x=H.find(q=>q.h===hr)||H[0],R=rate(x),G=geo(L),X=exposure(L,x.d);
  document.querySelectorAll("#hrs button").forEach(b=>b.setAttribute("aria-pressed",+b.dataset.h===x.h));
  $("arr").setAttribute("transform",`rotate(${(x.d+180)%360} 30 30)`);
  $("nw").textContent=`${ampm(x.h)}: ${x.w} mph from the ${dir(x.d)}`;
  const pw=(x.w+x.g)/2,W=X.s.map(f=>inches(pw,f)),big=Math.max(...W);
  $("nb").textContent=`Gusts ${x.g}. Biggest waves about ${Math.round(big)} inches, on the ${dir((x.d+180)%360)} side.`;
  let a=1e9,b=1e9,c=-1e9,d=-1e9;for(const[p,q]of G.rings[0]){a=Math.min(a,p);c=Math.max(c,p);b=Math.min(b,q);d=Math.max(d,q)}
  const k=Math.min(330/(c-a),370/(d-b)),w=(c-a)*k,h=(d-b)*k,ox=(360-w)/2,PX=p=>[(ox+(p[0]-a)*k).toFixed(1),(15+(d-p[1])*k).toFixed(1)];
  const path=G.rings.map(r=>"M"+r.map(p=>PX(p).join(" ")).join("L")+"Z").join("");
  const B=["","",""];let last=-1,end=null;G.S.forEach((s,i)=>{const z=cls(W[i]),p=PX(s.a),q=PX(s.b);B[z]+=(z===last&&end&&end[0]===p[0]&&end[1]===p[1]?"":"M"+p.join(" "))+"L"+q.join(" ");last=z;end=q});
  const list=G.R.map((r,i)=>({...r,at0:inches(pw,X.r[i][0]),o:inches(pw,X.r[i][1])})).sort((p,q)=>p.o-q.o||p.at0-q.at0);
  const show=all?list:list.slice(0,3);
  $("map").setAttribute("viewBox",`0 0 360 ${(h+30).toFixed(0)}`);
  $("map").innerHTML=`<path d="${path}" fill="#cfe2e8" fill-rule="evenodd"/>`+[0,1,2].map(z=>`<path d="${B[z]}" fill="none" stroke="${COL[z]}" stroke-width="${[2.5,4,6][z]}" stroke-linecap="round" stroke-linejoin="round"/>`).join("")
   +(all?"":list.slice(3).map(r=>{const p=PX([r.x,r.y]);return`<circle cx="${p[0]}" cy="${p[1]}" r="4" fill="#fff" stroke="#12231f" stroke-width="1.5"/>`}).join(""))
   +show.map((r,i)=>[r,i]).reverse().map(([r,i])=>{const p=PX([r.x,r.y]);return`<circle cx="${p[0]}" cy="${p[1]}" r="11" fill="#12231f" stroke="#fff" stroke-width="2"/><text x="${p[0]}" y="${+p[1]+4.2}" text-anchor="middle" fill="#fff">${i+1}</text>`}).join("");
  const say=i=>i<2?"flat":Math.round(i)+"-inch waves";
  $("lh").textContent=!list.length?"Launches":R===2?`Stay off at ${ampm(x.h)}. These are only the most protected.`:`Best launches at ${ampm(x.h)}`;
  $("ramps").innerHTML=list.length?show.map((r,i)=>`<li><span class="n">${i+1}</span><span><b>${r.n}</b><small>${cap(say(r.at0))} at the ramp${say(r.at0)===say(r.o)?" and just outside":", "+say(r.o)+" just outside"}</small></span><a href="https://maps.apple.com/?daddr=${r.la},${r.lo}">Drive</a></li>`).join(""):`<li style="display:block">${L.s==="bone-creek"?"One ramp, on the south side.":"Check the lake's sign for the ramp."} I don't have a pin I trust, so I'm not giving you one.</li>`;
  $("more").hidden=list.length<=3;$("more").textContent=all?"Show the best 3":`Show all ${list.length} launches`;
  const cold=S.temp<60?`Water's likely near ${S.temp}°. Dress for a swim and wear the life jacket. `:"";
  $("cap").textContent=cold+`Waves are estimated from the wind, halfway between steady and gusts, and how much open water it crosses. Look before you launch. Wind: National Weather Service${WX.at&&Date.now()-WX.at>36e5?", last loaded "+part(WX.at,{weekday:"short",hour:"numeric",minute:"2-digit"}):""}. Shorelines: USGS. Ramps: OpenStreetMap.`;
  const nw=x.w<6?"calm":x.w<15?"breeze":"hard",sk=x.c==null?S.sky:x.c>=60||x.h<=7||x.h>=17?"cloud":"sun";if(!S.mine.wind)S.wind=nw;if(!S.mine.sky&&S.sky!=="front")S.sky=sk;drawFish()}

/* ---------- fish ---------- */
const TYP=[39,41,49,58,68,78,84,84,77,65,53,43],mon=new Date().getMonth(),up=mon<6;
const S={fish:null,temp:TYP[mon],clear:"ok",wind:"breeze",sky:"sun",lev:"same",out:0,shift:0,hit:false,mine:{}},MIN={wal:2,wht:2,lmb:3,smb:3,crp:3,blg:4,chn:4,blu:4,flt:4};
const eager=(k,t)=>{const a=FISH[k].act;if(t<=a[0][0])return a[0][1];for(let i=1;i<a.length;i++)if(t<=a[i][0]){const[p,x]=a[i-1],[q,y]=a[i];return x+(y-x)*(t-p)/(q-p)}return a[a.length-1][1]};
const word=v=>v>=.8?"Eating well":v>=.55?"Willing":v>=.3?"Slow":v>=.12?"A grind":"Shut down";
function stage(k){let s=FISH[k][up?"up":"down"].find(x=>S.temp<x[0])[1];if(s==="spawn"&&mon<MIN[k])s=k==="wal"?"cold":"pre";return s}
const HEAD={cold:"cold water, winter mode",pre:"warming up, on the move",spawn:"spawning time",warm:"summer pattern",fall:"fall feeding"};
function solve(){
  const k=S.fish,f=FISH[k],st=stage(k),b=f[st],why=[],cat=f.cat,pond=!L.g,deep=b.d[0]>=14;let[a,z]=b.d;const mul=m=>{a*=m;z*=m};
  why.push([`${S.temp} degrees, ${up?"warming":"cooling"}.`,`For ${f.n.toLowerCase()} that's ${k==="wal"&&st==="pre"?"after the spawn":HEAD[st]}. ${b.s}`]);
  if(S.clear==="mud"){mul(.7);why.push(["Muddy.",cat?"Doesn't bother a catfish. It eats by smell and taste, and comes shallower.":"Fish come shallower and sit tight to cover. Go bright or loud, right on their nose."])}
  if(S.clear==="clear"){mul(1.3);why.push(["Clear.",cat?"Pushes catfish deeper in daylight. Evening is better.":"If you can see them, they can see you. Go deeper, stay back, use thinner line."])}
  if(S.wind==="calm")why.push(["No wind.",st==="spawn"?"Good now. Nests don't get beat up.":"Nothing's pushing food around, so fish hold tight to cover. Be quiet."]);
  if(S.wind==="breeze")why.push(["A breeze.",st==="spawn"&&k!=="wal"&&k!=="wht"?"Nesting fish want the calm side.":st==="cold"?"In water this cold, try the calm, sunny side first.":"Start on the bank it blows into. It stacks up food and dims the light."]);
  if(S.wind==="hard")why.push(["Blowing hard.","The windy bank may hold fish, but it's no place for a kayak. Fish the side the land blocks, or fish from shore."]);
  if(S.sky==="cloud"){a*=.8;why.push(["Low light.",cat?"Catfish roam. Fish the shallow end of your range.":"They leave cover and roam. Fish the shallow end of your range and keep moving."])}
  if(S.sky==="sun")why.push(["Sun.",st==="cold"||st==="pre"?"Your friend in cold water. Mid-afternoon on a bank that's had sun all day is your best shot.":"Puts them in the shade or deeper."]);
  if(S.sky==="front"){mul(1.15);why.push(["Cold front.","They're still there. They just quit chasing. Thickest cover, smaller bait, slow way down."])}
  if(S.lev!=="same"&&deep)why.push([S.lev==="up"?"Lake coming up.":"Lake dropping.","Matters less this deep. Don't let it change your plan."]);
  if(S.lev==="up"&&!deep){a*=.7;why.push(["Lake coming up.","Fresh water over dry ground is new food. Check the brush that just got wet first."])}
  if(S.lev==="down"&&!deep)why.push(["Lake dropping.","Fish pull off the bank so they don't get stranded. Start at the first drop."]);
  if(pond)why.push(["A pond.","When this says channel or main lake, read it as the deepest end, usually by the dam."]);
  a=Math.max(1,Math.round(a));z=Math.min(a+12,Math.max(a+3,Math.round(z)));const top=pond?12:45;z=Math.min(z,top);a=Math.min(a,z-3);
  if(S.shift){const w=Math.max(4,Math.min(10,z-a)),dn=z+4<=top;if(dn){a=z;z=Math.min(top,z+w)}else{z=a;a=Math.max(1,a-w);if(z-a<3)z=a+3}S.dir=dn?"deeper":"shallower";why.push(["Three places, nothing.",`The places probably weren't wrong. The depth was. Same places, ${S.dir}.`])}
  return{a,z,b,why,f}}
function drawFish(){
  const R=Object.keys(FISH).map(k=>[k,eager(k,S.temp)]).sort((x,y)=>y[1]-x[1]);if(!S.fish)S.fish=R[0][0];
  $("fish").innerHTML=R.map(([k,v])=>`<button data-f="${k}" aria-pressed="${k===S.fish}">${FISH[k].n}<small>${word(v)}</small></button>`).join("");
  $("clues").firstElementChild.textContent=[S.temp+"°",{mud:"muddy",ok:"stained",clear:"clear"}[S.clear],{calm:"calm",breeze:"breezy",hard:"windy"}[S.wind],{sun:"sunny",cloud:"low light",front:"after a front"}[S.sky],{up:"rising",same:"steady",down:"dropping"}[S.lev]].join(", ");
  $("tv").textContent=S.temp+"°";$("temp").value=S.temp;document.querySelectorAll("#ed .seg button").forEach(b=>b.setAttribute("aria-pressed",S[b.parentNode.dataset.k]===b.dataset.v));
  const r=solve(),n=r.f.n;$("start").textContent=`${r.a} to ${r.z} feet deep, ${/^(under|where|drifting|just|fishing)/.test(r.b.p[S.out][0])?"":"at "}${r.b.p[S.out][0]}`;
  const max=Math.max(20,Math.ceil((r.z+6)/10)*10),y=d=>22+d/max*148,m=(y(r.a)+y(r.z))/2,s=max>30?10:5;let t="";for(let d=s;d<max;d+=s)t+=`<text x="14" y="${y(d)+5}" font-size="14" fill="#dbe8ec">${d}</text><path d="M40 ${y(d)}H390" stroke="#fff" stroke-opacity=".13"/>`;
  $("w").innerHTML=`<path d="M0 22H390V170H0Z" fill="#17657f"/><path d="M40 ${y(r.a)}H390V${y(r.z)}H40Z" fill="#f2b33d" fill-opacity=".4"/>${t}<path d="M390 8V170H180C240 150 262 110 290 62S340 16 390 8Z" fill="#6d5a43"/><g transform="translate(118 ${m}) scale(.8)"><path d="M-34 0C-20-17 12-17 32 0 12 15-20 15-34 0ZM-30 0L-52-14-46 0-52 14Z" fill="#05080f"/><circle cx="20" cy="-3" r="2.4" fill="#f2b33d"/></g>`;
  $("spots").innerHTML=r.b.p.map(([x,q],i)=>`<li class="${i<S.out?"out":i===S.out?(S.hit?"hit":"now1"):""}"><span class="n">${i+1}</span><span><b>${cap(x)}</b><small>${cap(q)}</small></span></li>`).join("");
  $("bait").innerHTML=`<b>Throw</b> ${r.b.b}.`;$("q").textContent=`Fished place ${S.out+1} for 30 minutes?`;$("again").hidden=!(S.out||S.shift||S.hit);
  $("why").innerHTML=r.why.map(([x,q])=>`<p><b>${x}</b> ${q}</p>`).join("")+'<p class="q">General fish behavior, turned into a first guess. The lake gets the last word.</p>';
  const T=SAMPLE[S.fish],c=CUT[S.fish];$("sh").textContent=`Which lake has the most ${n==="Bluegill"||n==="Crappie"?n.toLowerCase():low(n)}?`;
  $("st").innerHTML=T?`<table><tr><th>Lake</th>${c.map(x=>`<th>${x}+ in</th>`).join("")}<th>Heaviest</th></tr>${T.map(x=>`<tr class="${x[0]===L.k?"me":""}"><td>${x[0]}</td>${[1,2,3].map(i=>`<td>${x[i].toFixed(1)}</td>`).join("")}<td>${x[4].toFixed(1)} lb</td></tr>`).join("")}</table><p class="q" style="margin-top:8px">Fish per round of state sampling${{wal:", walleye only",crp:", white crappie only",wht:", white bass only"}[S.fish]||""}. Twice the number is about twice the fish. KDWP 2026 forecast. A missing lake has no number I could check.</p>`:"<p>No checked numbers for this fish yet.</p>"}
const TIP='Tap one. "No bites" counts. It tells you where they aren\'t.';
function setF(o,keep){Object.assign(S,o);if(!keep){Object.assign(S,{out:0,shift:0,hit:false});$("say").textContent=TIP}drawFish()}
$("say").textContent=TIP;
$("fish").onclick=e=>{const b=e.target.closest("button");if(!b)return;const x=$("fish").scrollLeft;setF({fish:b.dataset.f});$("fish").scrollLeft=x};
$("clues").onclick=()=>{const h=$("ed").hidden=!$("ed").hidden;$("clues").setAttribute("aria-expanded",!h);$("clues").lastElementChild.textContent=h?"Change":"Done"};
$("ed").onclick=e=>{const b=e.target.closest(".seg button");if(b){const k=b.parentNode.dataset.k;S.mine[k]=1;setF({[k]:b.dataset.v})}};
$("temp").oninput=e=>{S.mine.temp=1;setF({temp:+e.target.value})};
$("none").onclick=()=>{let t;
  if(S.hit)t="They moved, or you caught the active one. Go a little deeper on the same place before you leave it.";
  else if(S.out<2){setF({out:S.out+1},1);t="One answer crossed off. Move, but keep the same bait and depth, so you know what made the difference."}
  else if(!S.shift){setF({out:0,shift:1},1);t="Three places at one depth, nothing. So the depth is off. Go back to the first place and fish it "+S.dir+"."}
  else{const k=Object.keys(FISH).sort((x,y)=>eager(y,S.temp)-eager(x,S.temp)).find(q=>q!==S.fish);t=`Three places, two depths, ruled out. Wait for the last hour of light, or switch to ${FISH[k].n.toLowerCase()}.`}
  $("say").textContent=t};
$("bump").onclick=()=>{$("say").textContent="You found them. Don't move. Change one thing about the bait: smaller first, then slower."};
$("got").onclick=()=>{setF({hit:true},1);$("say").textContent="Look around before you cast. How deep? Next to what? Which way is the wind hitting? Find another place just like it. That's a pattern."};
$("again").onclick=()=>setF({});

/* ---------- shell ---------- */
function show(t){tab=t;["wind","fish","rules"].forEach(x=>$("t-"+x).hidden=x!==t);document.querySelectorAll("nav button").forEach(b=>b.setAttribute("aria-selected",b.dataset.t===t));scrollTo(0,0);store.set("ff-tab",t)}
document.querySelector("nav").onclick=e=>{const b=e.target.closest("button");if(b)show(b.dataset.t)};
$("days").onclick=e=>{const b=e.target.closest("button");if(b){day=+b.dataset.i;hr=day?7:hr;if(!day)hr=-1;showWind()}};
$("hrs").onclick=e=>{const b=e.target.closest("button");if(b){hr=+b.dataset.h;hour()}};
$("more").onclick=()=>{all=!all;hour()};
function rules(){$("bass").innerHTML=L.b?`<b>Bass:</b> ${L.b}`:"";$("lim").innerHTML=(L.m||[]).map(x=>`<li><b>${x[0]}:</b> ${x[1]}, ${x[2]}${x[3]?`<small>${x[3]}</small>`:""}</li>`).join("")||"<li>Pick one of the eight lakes, or check the sign.</li>";$("know").innerHTML=(L.w||[]).map(x=>`<li>${x}</li>`).join("");$("know").previousElementSibling.hidden=!(L.w||[]).length}
async function pick(k){
  L=LAKES.find(x=>x.s===k)||{s:"pond",k:"A pond or another lake"};store.set("ff-lake",L.s);all=false;day=0;hr=-1;S.mine={};S.lev="same";WX=null;$("alert").hidden=true;rules();setF({});
  if(!L.g){$("lev").textContent="";$("wx").hidden=true;$("v").textContent="No wind map for this one yet";$("v2").textContent="Pick one of the eight lakes up top. The Fish tab works anywhere.";return}
  const me=L,c=store.get("ff-"+L.s)||{};$("lev").textContent="Checking the lake level";
  const lev=d=>{showLevel(d);if(d&&!S.mine.lev)setF({lev:d.week>.13?"up":d.week<-.13?"down":"same"})};
  const useWx=(p,at)=>{WX={d:days(p),at};showWind()};
  if(c.wx&&Date.now()-c.wxAt<36*36e5)useWx(c.wx,c.wxAt);else showWind();if(c.lv&&Date.now()-c.lvAt<864e5)lev(c.lv);
  if(!c.wx||Date.now()-c.wxAt>20*6e4)j("https://api.weather.gov/gridpoints/"+L.g).then(r=>{const p=r.properties,o={};for(const q of["windSpeed","windGust","windDirection","skyCover"])o[q]={values:p[q].values};store.set("ff-"+me.s,Object.assign(store.get("ff-"+me.s)||{},{wx:o,wxAt:Date.now()}));if(L===me)useWx(o,Date.now())}).catch(()=>{if(L===me&&!WX){WX={d:[]};showWind()}});
  if(L.l)level(L.l).then(d=>{store.set("ff-"+me.s,Object.assign(store.get("ff-"+me.s)||{},{lv:d,lvAt:Date.now()}));if(L===me)lev(d)}).catch(()=>{if(L===me&&!c.lv)showLevel(null)});else showLevel(null);
  j("https://api.weather.gov/alerts/active?point="+L.c.join(",")).then(r=>{const a=(r.features||[]).map(f=>f.properties).filter(p=>/wind|storm|tornado|flood|blizzard|ice|freez|cold/i.test(p.event))[0];if(L===me&&a){$("alert").textContent=`${a.event} until ${part(Date.parse(a.ends||a.expires),{weekday:"long",hour:"numeric"})}`;$("alert").hidden=false}}).catch(()=>{})}
$("lake").innerHTML=LAKES.map(x=>`<option value="${x.s}">${x.k}</option>`).join("")+'<option value="pond">A pond or another lake</option>';
const q=new URLSearchParams(location.search).get("lake"),k0=q||store.get("ff-lake")||"perry";$("lake").value=k0;if(!$("lake").value)$("lake").value="perry";$("lake").onchange=e=>pick(e.target.value);
show(["wind","fish","rules"].includes(store.get("ff-tab"))?store.get("ff-tab"):"wind");pick($("lake").value);
if("serviceWorker"in navigator&&location.protocol==="https:")navigator.serviceWorker.register("sw.js").catch(()=>{});
