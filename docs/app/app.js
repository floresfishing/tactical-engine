"use strict";
const $=i=>document.getElementById(i),store={get(k){try{return JSON.parse(localStorage.getItem(k))}catch(e){return null}},set(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};
const DIRS=["north","northeast","east","southeast","south","southwest","west","northwest"],dir=d=>DIRS[Math.round((d%360)/45)%8],cap=s=>s[0].toUpperCase()+s.slice(1),low=s=>s[0].toLowerCase()+s.slice(1);
const COL=["var(--go)","var(--mind)","var(--no)"],ans=(id,t)=>{$(id).querySelector("summary b").textContent=t},body=(id,h)=>{$(id).querySelector(".in").innerHTML=h};
let L,WX=null,LV=null,day=0;
const OFF=()=>LV?LV.off:0;      // depths move with the lake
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
  p=p.filter(x=>x[1]>100).sort((a,b)=>a[0]-b[0]);const e=p[p.length-1];if(!e||n-e[0]>2*864e5)throw 0;return{off:e[1]-l.normal,week:e[1]-p[0][1],at:e[0]}}
const ft=x=>{x=Math.abs(x);const i=Math.round(x*12);return i<12?i+(i===1?" inch":" inches"):x.toFixed(1)+" feet"};

/* ---------- lake level ---------- */
function showLevel(st){
  if(LV){const o=Math.abs(LV.off)<.13?"Right at normal":cap(ft(LV.off))+(LV.off>0?" high":" low"),w=Math.abs(LV.week)<.13?"steady":(LV.week>0?"up ":"down ")+ft(LV.week)+" this week";ans("level",o+", "+w);
    body("level",`<p>${(L.l.normal+LV.off).toFixed(1)} feet above sea level. Normal is ${L.l.normal.toFixed(1)}.</p><p><b>For fishing:</b> ${LV.week>.13?"Rising water pulls fish shallow, into whatever just got covered.":LV.week<-.13?"Falling water pulls fish off the bank, to the first drop.":"Steady water means fish have settled. What worked last trip should still work."}</p><p class="s">${L.l.src==="usgs"?"U.S. Geological Survey":"Army Corps of Engineers"} gauge, read ${part(LV.at,{weekday:"short",hour:"numeric",minute:"2-digit"})}.</p>`)}
  else if(!L.l){ans("level","No public gauge here");body("level",`<p>Nobody posts a live level for this lake. Call the ${L.t[0]}.</p>`+tel())}
  else{ans("level",st==="fail"?"The gauge isn't answering":"Checking the gauge");body("level",st==="fail"?"<p>Try again in a bit, or call the lake office.</p>"+tel():"")}}
const tel=()=>`<a class="tel" href="tel:${L.t[1].replace(/\D/g,"")}">Call ${L.t[1]}</a>`;

/* ---------- wind ---------- */
function showWind(){
  if(!WX||!WX.d.length){ans("windy",WX?"No forecast right now":"Checking the forecast");body("windy",WX?"<p>I can't tell you if it's safe without one. Check weather.gov before you launch.</p>":"");return}
  day=Math.min(day,WX.d.length-1);const now=Date.now(),name=k=>k===ymd(now)?"today":k===ymd(now+864e5)?"tomorrow":part(Date.parse(k+"T18:00:00Z"),{weekday:"long"});
  const sum=i=>{const[k,H]=WX.d[i],nm=name(k),F=H.filter(x=>x.t+36e5>now),run=t=>{let b=[],r=[];for(const x of F){if(t(x))r.push(x);else r=[];if(r.length>b.length)b=r.slice()}return b};
    const g=run(x=>rate(x)===0),m=run(x=>rate(x)<2),sp=b=>`${ampm(b[0].h)} to ${ampm(b[b.length-1].h+1)}`;
    return g.length>=2?(g.length===F.length?`Good all day ${nm}`:`Good ${sp(g)} ${nm}`):m.length>=2?(m.length===F.length?`Choppy all day ${nm}. Hug the bank`:m[m.length-1]===F[F.length-1]?`Yes, until ${ampm(m[0].h)} ${nm}. Then choppy`:m[0]===F[0]?`Choppy until ${ampm(m[m.length-1].h+1)} ${nm}. Then stay off`:`Choppy ${sp(m)} ${nm}. Stay off the rest`):`Yes. Stay off ${nm}`};
  ans("windy",sum(0));
  const H=WX.d[day][1],mx=Math.max(20,...H.map(x=>x.g)),top=H.reduce((a,b)=>b.g>a.g?b:a),mid=H[Math.floor(H.length/2)];
  body("windy",`<div class="seg" id="days">${WX.d.map(([k],i)=>`<button data-i="${i}" aria-pressed="${i===day}">${cap(name(k))}</button>`).join("")}</div>${day?`<p style="margin:12px 0 0"><b>${sum(day)}.</b></p>`:""}
  <div class="hrs" role="img" aria-label="Wind by hour. ${H.map(x=>ampm(x.h)+" "+x.w).join(", ")}">${H.map(x=>`<div class="${x.t+36e5<=now?"past":""}"><b>${x.w}</b><i style="height:${Math.max(4,x.w/mx*70)}px;background:${COL[rate(x)]}"></i>${x.h%12||12}${x.h<12?"a":"p"}</div>`).join("")}</div>
  <div class="key"><span><i style="background:var(--go)"></i>Good</span><span><i style="background:var(--mind)"></i>Hug the bank</span><span><i style="background:var(--no)"></i>Stay off</span></div>
  <p>Mostly from the ${dir(mid.d)}. Strongest at ${ampm(top.h)}: ${top.w} mph, gusts ${top.g}.</p><p class="s">Good is under 10 mph with gusts under 15. Stay off starts at 15, or gusts of 22.${S.temp<60?" Water this cold is dangerous fast. Wear the life jacket.":""} National Weather Service${WX.at&&now-WX.at>36e5?", loaded "+part(WX.at,{weekday:"short",hour:"numeric"}):""}.</p>`);
  const n=WX.d[0][1].filter(x=>x.t+36e5>now)[0]||WX.d[0][1][0];if(!S.mine.wind)S.wind=n.w<6?"calm":n.w<15?"breeze":"hard";if(!S.mine.sky&&S.sky!=="front"&&n.c!=null)S.sky=n.c>=60||n.h<=7||n.h>=17?"cloud":"sun";drawFish()}

/* ---------- depth map ----------
   Each lake is a small gray picture: value 0 is land, else (feet x 2) + 20 at normal level. Today's level is added on top. */
const maps={};
function depth(){const s=L.s;if(!L.z)return Promise.resolve(null);return maps[s]=maps[s]||new Promise((ok,no)=>{const i=new Image;i.onload=()=>{const c=document.createElement("canvas");c.width=i.width;c.height=i.height;const x=c.getContext("2d",{willReadFrequently:true});x.drawImage(i,0,0);const d=x.getImageData(0,0,i.width,i.height).data,o=new Float32Array(i.width*i.height);for(let j=0;j<o.length;j++)o[j]=d[j*4]?(d[j*4]-20)/2:-99;ok({w:i.width,h:i.height,o})};i.onerror=()=>{delete maps[s];no()};i.src="d-"+s+".png"})}
async function paint(cv,out,a,z){
  const me=L,m=await depth().catch(()=>null);if(me!==L)return 0;if(!m){cv.hidden=true;return 0}
  cv.hidden=false;cv.width=m.w;cv.height=m.h;const box=Math.min(innerWidth,560)-36,k=Math.min(box/m.w,(m.h>m.w?400:330)/m.h);cv.style.width=Math.round(m.w*k)+"px";
  const x=cv.getContext("2d"),im=x.createImageData(m.w,m.h),D=im.data,off=OFF(),top=L.d[0];let wet=0,hit=0;
  for(let i=0;i<m.o.length;i++){const v=m.o[i];if(v<0)continue;const f=v+off;let r=255,g=255,b=255,al=255;
    if(f<=0){r=226;g=216;b=200}else{wet++;const t=Math.min(1,f/top);r=205-195*t;g=230-180*t;b=238-158*t;if(a!=null){if(f>=a&&f<=z){hit++;r=242;g=170;b=40}else{r=r*.55+150*.45;g=g*.55+175*.45;b=b*.55+185*.45}}}
    D[i*4]=r;D[i*4+1]=g;D[i*4+2]=b;D[i*4+3]=al}
  x.putImageData(im,0,0);
  cv.onclick=e=>{const q=cv.getBoundingClientRect(),px=Math.floor((e.clientX-q.left)/q.width*m.w),py=Math.floor((e.clientY-q.top)/q.height*m.h),v=m.o[py*m.w+px];
    x.putImageData(im,0,0);if(v===undefined||v<0){out.textContent="That's land. Tap the water.";return}x.beginPath();x.arc(px,py,6,0,7);x.lineWidth=2.5;x.strokeStyle="#fff";x.stroke();x.beginPath();x.arc(px,py,8,0,7);x.lineWidth=1.5;x.strokeStyle="#05080f";x.stroke();const f=v+off;out.textContent=f<=0?"Likely dry at today's level":`About ${Math.round(f)} ${Math.round(f)===1?"foot":"feet"} deep there today`};
  return wet?hit/wet:0}
function showDeep(){
  if(!L.d){ans("deep","No survey I could find");body("deep",`<p>It covers ${L.a}. I couldn't find a published depth survey, so I won't guess.</p>`);return}
  const[mx,av,ac,yr]=L.d;ans("deep",`${mx} feet at the deepest, ${av} on average`);
  body("deep",`<canvas id="cd"></canvas><p class="tap s" id="td">Tap the lake for the depth</p><div class="scale"><span>Shallow</span><i></i><span>${mx} ft</span></div><p>${ac.toLocaleString()} acres at normal level.${LV&&Math.abs(LV.off)>=.5?` The map is set to today's level, ${ft(LV.off)} ${LV.off>0?"high":"low"}.`:""}</p><p class="s">Surveyed in ${yr} by the Kansas Biological Survey at KU. I filled in between their depth lines. Silt has moved since then, so don't steer by it.</p>`);
  if($("deep").open)paint($("cd"),$("td"))}

/* ---------- fish ---------- */
const TYP=[39,41,49,58,68,78,84,84,77,65,53,43],mon=new Date().getMonth(),up=mon<6;
const S={fish:null,temp:TYP[mon],clear:"ok",wind:"breeze",sky:"sun",lev:"same",out:0,shift:0,hit:false,mine:{}},MIN={wal:2,wht:2,lmb:3,smb:3,crp:3,blg:4,chn:4,blu:4,flt:4};
const eager=(k,t)=>{const a=FISH[k].act;if(t<=a[0][0])return a[0][1];for(let i=1;i<a.length;i++)if(t<=a[i][0]){const[p,x]=a[i-1],[q,y]=a[i];return x+(y-x)*(t-p)/(q-p)}return a[a.length-1][1]};
const word=v=>v>=.8?"Eating well":v>=.55?"Willing":v>=.3?"Slow":v>=.12?"A grind":"Shut down";
function stage(k){let s=FISH[k][up?"up":"down"].find(x=>S.temp<x[0])[1];if(s==="spawn"&&mon<MIN[k])s=k==="wal"?"cold":"pre";return s}
const HEAD={cold:"cold water, winter mode",pre:"warming up, on the move",spawn:"spawning time",warm:"summer pattern",fall:"fall feeding"};
function solve(){
  const k=S.fish,f=FISH[k],st=stage(k),b=f[st],why=[],cat=f.cat,deep=b.d[0]>=14;let[a,z]=b.d;const mul=m=>{a*=m;z*=m};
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
  a=Math.max(1,Math.round(a));z=Math.min(a+12,Math.max(a+3,Math.round(z)));const top=L.d?Math.min(45,Math.round(L.d[0]+OFF())):40;z=Math.min(z,top);a=Math.min(a,z-3);
  if(S.shift){const w=Math.max(4,Math.min(10,z-a)),dn=z+4<=top;if(dn){a=z;z=Math.min(top,z+w)}else{z=a;a=Math.max(1,a-w);if(z-a<3)z=a+3}S.dir=dn?"deeper":"shallower";why.push(["Three places, nothing.",`The places probably weren't wrong. The depth was. Same places, ${S.dir}.`])}
  return{a,z,b,why,f}}

const here=()=>L.f.map(k=>[k,eager(k,S.temp)]).sort((x,y)=>y[1]-x[1]);
function drawFish(){
  const R=here();if(!S.fish||!L.f.includes(S.fish))S.fish=R[0][0];
  const good=R.filter(x=>x[1]>=.55);
  ans("biting",good.length?FISH[good[0][0]].n+(good[1]?", then "+low(FISH[good[1][0]].n):""):`Slow all around. ${FISH[R[0][0]].n} is your best shot`);
  body("biting",R.map(([k,v])=>{const T=SAMPLE[k],i=T?T.findIndex(x=>x[0]===L.k):-1;return`<button class="fishrow" data-f="${k}"><span><b>${FISH[k].n}</b><small>${word(v)}${i>=0&&T.length>2?i?`. Number ${i+1} of ${T.length} derby lakes`:`. Number 1 of ${T.length} derby lakes`:""}</small></span><i><i style="width:${Math.max(3,v*100)}%"></i></i></button>`}).join("")+`<p class="s" style="margin-top:12px">Longer bar, easier bite in ${S.temp}° water. This is how each fish acts at this temperature, not a dock report. Tap one to see where. Counts: KDWP 2026 sampling.</p>`);
  $("fish").innerHTML=R.map(([k])=>`<button data-f="${k}" aria-pressed="${k===S.fish}">${FISH[k].n}</button>`).join("");
  $("tv").textContent=S.temp+"°";$("temp").value=S.temp;ans("wtemp",S.mine.temp?`${S.temp}°, your reading`:`Usually near ${S.temp}° in ${NAMES[mon]}`);
  document.querySelectorAll("#ed .seg button").forEach(b=>b.setAttribute("aria-pressed",S[b.parentNode.dataset.k]===b.dataset.v));
  const r=solve(),n=r.f.n;ans("where",`${n}: ${r.a} to ${r.z} feet deep`);
  $("spots").innerHTML=r.b.p.map(([x,q],i)=>`<li class="${i<S.out?"out":i===S.out?(S.hit?"hit":"now"):""}"><span class="n">${i+1}</span><span><b>${cap(x)}</b><small>${cap(q)}</small></span></li>`).join("");
  $("bait").innerHTML=`<b>Throw</b> ${r.b.b}.`;$("q").textContent=`Fished place ${S.out+1} for 30 minutes?`;$("again").hidden=!(S.out||S.shift||S.hit);
  $("why").innerHTML=r.why.map(([x,q])=>`<p><b>${x}</b> ${q}</p>`).join("")+'<p class="s">General fish behavior, turned into a first guess. The lake gets the last word.</p>';
  const T=SAMPLE[S.fish],c=CUT[S.fish];$("sh").textContent="Which derby lake has the most?";
  $("st").innerHTML=T?`<table><tr><th>${n}</th>${c.map(x=>`<th>${x}+ in</th>`).join("")}<th>Heaviest</th></tr>${T.map(x=>`<tr class="${x[0]===L.k?"me":""}"><td>${x[0]}</td>${[1,2,3].map(i=>`<td>${x[i].toFixed(1)}</td>`).join("")}<td>${x[4].toFixed(1)} lb</td></tr>`).join("")}</table><p class="s" style="margin-top:8px">Fish per round of state sampling${{wal:", walleye only",crp:", white crappie only",wht:", white bass only"}[S.fish]||""}. Twice the number is about twice the fish. A missing lake has no number I could check.</p>`:"<p>No checked numbers for this fish yet.</p>";
  if($("where").open){$("tw").textContent=L.z?"":"No depth map for this lake yet";paint($("cw"),$("tw"),r.a,r.z).then(p=>{if(L.z)$("tw").textContent=p?`Gold is ${r.a} to ${r.z} feet deep today, about ${Math.max(1,Math.round(p*100))}% of the lake`:"The depth map didn't load"})}}
const NAMES=["January","February","March","April","May","June","July","August","September","October","November","December"];
const TIP='"No bites" counts. It tells you where they aren\'t.';
function setF(o,keep){Object.assign(S,o);if(!keep){Object.assign(S,{out:0,shift:0,hit:false});$("say").textContent=TIP}drawFish()}
$("say").textContent=TIP;
$("biting").onclick=e=>{const b=e.target.closest("[data-f]");if(!b)return;S.fish=b.dataset.f;setF({});$("biting").open=false;$("where").open=true;$("where").scrollIntoView()};
$("fish").onclick=e=>{const b=e.target.closest("button");if(!b)return;const x=$("fish").scrollLeft;setF({fish:b.dataset.f});$("fish").scrollLeft=x};
$("ed").onclick=e=>{const b=e.target.closest(".seg button");if(b){const k=b.parentNode.dataset.k;S.mine[k]=1;setF({[k]:b.dataset.v})}};
$("temp").oninput=e=>{S.mine.temp=1;setF({temp:+e.target.value})};
$("none").onclick=()=>{let t;
  if(S.hit)t="They moved, or you caught the active one. Go a little deeper on the same place before you leave it.";
  else if(S.out<2){setF({out:S.out+1},1);t="One answer crossed off. Move, but keep the same bait and depth, so you know what made the difference."}
  else if(!S.shift){setF({out:0,shift:1},1);t="Three places at one depth, nothing. So the depth is off. Go back to the first place and fish it "+S.dir+". The gold on the map moved."}
  else{const k=here().map(x=>x[0]).find(q=>q!==S.fish);t=`Three places, two depths, ruled out. Wait for the last hour of light, or switch to ${FISH[k].n.toLowerCase()}.`}
  $("say").textContent=t};
$("bump").onclick=()=>{$("say").textContent="You found them. Don't move. Change one thing about the bait: smaller first, then slower."};
$("got").onclick=()=>{setF({hit:true},1);$("say").textContent="Look around before you cast. How deep? Next to what? Which way is the wind hitting? Find another place just like it. That's a pattern."};
$("again").onclick=()=>setF({});

/* ---------- the plain ones ---------- */
function facts(){
  ans("keep",L.b.split(/(?<=[.])\s/)[0].replace(/^Keep/,"Bass: keep").replace(/^Largemouth and smallmouth: keep/,"Bass: keep").replace(/\.$/,""));
  body("keep",`<p><b>Bass:</b> ${L.b}</p><ul class="r">${L.m.map(x=>`<li><b>${x[0]}:</b> ${x[1]}, ${x[2]}${x[3]?`<small>${x[3]}</small>`:""}</li>`).join("")}</ul><p class="s">Checked December 21, 2026. The sign at the ramp and <a href="https://ksoutdoors.gov/Fishing/Fishing-Regulations">KDWP's rules</a> win.</p>`);
  const corps=/^Corps/.test(L.t[0]);
  ans("ramps","Call before you haul");body("ramps",`<p>Ramps close for low water, floods and repairs, and nobody posts it live in one place I trust. The ${L.t[0]} will know.</p>${tel()}${corps?'<p>You can also check the <a href="https://corpslakes.erdc.dren.mil/visitors/status.cfm?state=KS">Corps list of open and closed areas</a>.</p>':""}${L.w.length?`<ul class="r">${L.w.map(x=>`<li>${x}</li>`).join("")}</ul>`:""}`);
  const m=mon+1,inS=m>=4&&m<=10;
  ans("swim",inS?"Check today's algae list first":"Algae testing starts again April 1");
  body("swim",`<p>${L.sw||`I couldn't confirm a public beach here. Ask the ${L.t[0]}.`}</p><p>The state tests for blue-green algae April through October. ${inS?"":"It's off season now, so nobody is checking. "}If the water looks like spilled paint or pea soup, stay out and keep dogs out.</p><p><a href="https://www.kdhe.ks.gov/hab">See the state's current list</a>, or call:</p><a class="tel" href="tel:8554225253">855-422-5253</a>`);
  ans("camp",L.cp?"Yes. Book on Recreation.gov":corps?"Yes. The lake office can tell you what's open":"Ask first");
  body("camp",L.cp?`<p><a href="${L.cp}">See campgrounds and open sites</a>.</p><p>Off season, some loops close and some go first come, first served. The office will know.</p>`+tel():corps?"<p>Campgrounds open and close with the season.</p>"+tel():`<p>I couldn't confirm the camping rules here. The ${L.t[0]} can tell you.</p>`+tel())}

/* ---------- shell ---------- */
document.addEventListener("toggle",e=>{const d=e.target;if(!d.open)return;if(d.id==="where")drawFish();if(d.id==="deep")showDeep()},true);
$("windy").addEventListener("click",e=>{const b=e.target.closest("#days button");if(b){day=+b.dataset.i;showWind()}});
function pick(k){
  L=LAKES.find(x=>x.s===k)||LAKES[7];$("lake").value=L.s;store.set("ff-lake",L.s);day=0;WX=null;LV=null;$("alert").hidden=true;
  Object.assign(S,{mine:S.mine.temp?{temp:1}:{},lev:"same",fish:null});facts();showLevel();showWind();showDeep();setF({});
  const me=L,c=store.get("ff2-"+L.s)||{},save=o=>store.set("ff2-"+me.s,Object.assign(store.get("ff2-"+me.s)||{},o));
  const lev=d=>{LV=d;if(!S.mine.lev)S.lev=d.week>.13?"up":d.week<-.13?"down":"same";showLevel();showDeep();drawFish()},useWx=(p,at)=>{WX={d:days(p),at};showWind()};
  if(c.wx&&Date.now()-c.wxAt<36*36e5)useWx(c.wx,c.wxAt);if(c.lv&&Date.now()-c.lv.at<864e5)lev(c.lv);
  if(!c.wx||Date.now()-c.wxAt>20*6e4)j("https://api.weather.gov/gridpoints/"+L.g).then(r=>{const p=r.properties,o={};for(const q of["windSpeed","windGust","windDirection","skyCover"])o[q]={values:p[q].values};save({wx:o,wxAt:Date.now()});if(L===me)useWx(o,Date.now())}).catch(()=>{if(L===me&&!WX){WX={d:[]};showWind()}});
  if(L.l)level(L.l).then(d=>{save({lv:d});if(L===me)lev(d)}).catch(()=>{if(L===me&&!LV)showLevel("fail")});
  j("https://api.weather.gov/alerts/active?point="+L.c.join(",")).then(r=>{const a=(r.features||[]).map(f=>f.properties).filter(p=>/wind|storm|tornado|flood|blizzard|ice|freez|cold/i.test(p.event))[0];if(L===me&&a){$("alert").textContent=`${a.event} until ${part(Date.parse(a.ends||a.expires),{weekday:"long",hour:"numeric"})}`;$("alert").hidden=false}}).catch(()=>{})}
$("lake").innerHTML=LAKES.map(x=>`<option value="${x.s}">${x.k}${x.s==="cedar-creek"?" (Bourbon Co.)":""}</option>`).join("");$("lake").onchange=e=>pick(e.target.value);
pick(new URLSearchParams(location.search).get("lake")||store.get("ff-lake")||"perry");
const h=location.hash.slice(1);if(h&&$(h)&&$(h).matches(".qa"))$(h).open=true;
if("serviceWorker"in navigator&&location.protocol==="https:")navigator.serviceWorker.register("sw.js").catch(()=>{});
