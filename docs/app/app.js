"use strict";
const $=i=>document.getElementById(i),store={get(k){try{return JSON.parse(localStorage.getItem(k))}catch(e){return null}},set(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};
const DIRS=["north","northeast","east","southeast","south","southwest","west","northwest"],dir=d=>DIRS[Math.round((d%360)/45)%8],cap=s=>s[0].toUpperCase()+s.slice(1),low=s=>s[0].toLowerCase()+s.slice(1),clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const COL=["#4fb477","#f2b33d","#ef6a45"],rate=h=>h.w>=15||h.g>=22?2:h.w<10&&h.g<15?0:1;
let L,WX=null,LV=null,gl3=false,doy=null,playing=0,RB=null;
const OFF=()=>LV?LV.off:0,CAP=()=>Math.min(45,Math.round(L.d[0]+OFF()));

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
const dayOf=e=>Math.round((Date.parse(e)-Date.parse(e.slice(0,4)+"-01-01"))/864e5),md=e=>MO[+e.slice(5,7)-1].slice(0,3)+" "+ +e.slice(8);
const ft=x=>{x=Math.abs(x);const i=Math.round(x*12);return i<12?i+(i===1?" inch":" inches"):x.toFixed(1)+" feet"};
const tel=()=>L.t?`<a class="btn" href="tel:${L.t[1].replace(/\D/g,"")}">Call ${L.t[1]}</a>`:"",who=()=>L.t?"the "+L.t[0]:"KDWP";

/* ---------- fish logic ---------- */
const TYP=[39,41,49,58,68,78,84,84,77,65,53,43],NOW=new Date(),mon=NOW.getMonth(),DOY=Math.floor((NOW-new Date(NOW.getFullYear(),0,1))/864e5),MO=["January","February","March","April","May","June","July","August","September","October","November","December"];
const tempAt=d=>{const x=d/365*12-.5,i=Math.floor(x),f=x-i;return TYP[(i+12)%12]*(1-f)+TYP[(i+13)%12]*f},monAt=d=>clamp(Math.floor(d/365*12),0,11);
const S={fish:null,temp:Math.round(tempAt(DOY)),clear:"ok",wind:"breeze",sky:"sun",lev:"same",out:0,shift:0,hit:false,say:"",mine:{}},MIN={wal:2,wht:2,lmb:3,smb:3,crp:3,blg:4,chn:4,blu:4,flt:4};
const eager=(k,t)=>{const a=FISH[k].act;if(t<=a[0][0])return a[0][1];for(let i=1;i<a.length;i++)if(t<=a[i][0]){const[p,x]=a[i-1],[q,y]=a[i];return x+(y-x)*(t-p)/(q-p)}return a[a.length-1][1]};
const word=v=>v>=.8?"Eating well":v>=.55?"Willing":v>=.3?"Slow":v>=.12?"A grind":"Shut down";
function stageAt(k,t,m){let s=FISH[k][m<6?"up":"down"].find(x=>t<x[0])[1];if(s==="spawn"&&m<MIN[k])s=k==="wal"?"cold":"pre";return s}
const HEAD={cold:"cold water, winter mode",pre:"warming up, on the move",spawn:"spawning time",warm:"summer pattern",fall:"fall feeding"};
function solve(){
  const k=S.fish,f=FISH[k],st=stageAt(k,S.temp,mon),b=f[st],why=[],cat=f.cat,deep=b.d[0]>=14;let[a,z]=b.d;const mul=m=>{a*=m;z*=m};
  why.push([`${S.temp} degrees, ${mon<6?"warming":"cooling"}.`,`For ${f.n.toLowerCase()} that's ${k==="wal"&&st==="pre"?"after the spawn":HEAD[st]}. ${b.s}`]);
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
  a=Math.max(1,Math.round(a));z=Math.min(a+12,Math.max(a+3,Math.round(z)));const top=CAP();z=Math.min(z,top);a=Math.min(a,z-3);
  if(S.shift){const w=Math.max(4,Math.min(10,z-a)),dn=z+4<=top;if(dn){a=z;z=Math.min(top,z+w)}else{z=a;a=Math.max(1,a-w);if(z-a<3)z=a+3}S.dir=dn?"deeper":"shallower";why.push(["Three places, nothing.",`The places probably weren't wrong. The depth was. Same places, ${S.dir}.`])}
  return{a,z,b,why,f}}


const here=t=>L.f.map(k=>[k,eager(k,t)]).sort((x,y)=>y[1]-x[1]);
/* 3D fish: body height, thickness, back color, belly color */
const BODY={lmb:[.25,.13,[.09,.13,.05],[.70,.72,.48]],smb:[.25,.13,[.17,.12,.05],[.66,.58,.36]],crp:[.37,.09,[.12,.15,.15],[.80,.84,.82]],blg:[.42,.10,[.07,.12,.16],[.85,.50,.14]],wal:[.17,.12,[.20,.17,.05],[.84,.78,.50]],wht:[.31,.11,[.20,.25,.27],[.92,.95,.94]],chn:[.17,.15,[.12,.14,.13],[.72,.72,.64]],blu:[.21,.16,[.13,.19,.25],[.82,.86,.88]],flt:[.16,.18,[.20,.15,.06],[.70,.60,.34]]};

/* ---------- the year: where this fish sits every week, at this lake ---------- */
function year(){const k=S.fish,c=CAP(),raw=[];for(let i=0;i<74;i++){const d=(i%73)*5,t=tempAt(d),st=stageAt(k,t,monAt(d));let[a,z]=FISH[k][st].d;z=Math.min(z,c);a=Math.min(a,z-3);raw.push([a,z,st,t])}
  RB=raw.map((r,i)=>{let a=0,z=0,w=0;for(let q=-3;q<=3;q++){const s=raw[((i+q)%73+73)%73],g=4-Math.abs(q);a+=s[0]*g;z+=s[1]*g;w+=g}return[a/w,z/w,r[2],r[3]]})}
const at=d=>{const x=clamp(d/5,0,72.99),i=Math.floor(x),f=x-i,p=RB[i],q=RB[i+1];return[p[0]*(1-f)+q[0]*f,p[1]*(1-f)+q[1]*f,(f<.5?p:q)[2],tempAt(d)]};
function ribbon(){const W=360,H=74,mx=Math.max(24,Math.ceil(Math.max(...RB.map(r=>r[1]))/10)*10),X=i=>i/73*W,Y=f=>4+f/mx*(H-22),up=RB.map((r,i)=>X(i).toFixed(1)+" "+Y(r[0]).toFixed(1)),dn=RB.map((r,i)=>X(i).toFixed(1)+" "+Y(r[1]).toFixed(1)).reverse(),n=(DOY/365*W).toFixed(1);
  $("rb").innerHTML=`<path d="M0 4H${W}" stroke="#7fb4c0" stroke-opacity=".6"/><path d="M${up.join("L")}L${dn.join("L")}Z" fill="#f2b33d"/><path d="M${n} 4V${H-16}" stroke="#fff" stroke-opacity=".5" stroke-dasharray="2 3"/>`+[..."JFMAMJJASOND"].map((m,i)=>`<text x="${(i+.5)*W/12}" y="${H-2}" text-anchor="middle" fill="${i===mon?"#fff":"#8fa3ab"}" font-weight="${i===mon?700:400}" font-size="12">${m}</text>`).join("")+`<g id="ph"><path d="M0 0V${H-16}" stroke="#fff" stroke-width="2"/><circle r="5" fill="#fff"/></g>`;tell()}
const SAY={cold:"in cold water",pre:"moving up",spawn:"spawning",warm:"in summer mode",fall:"feeding up for winter"};
function tell(){const now=doy===null,d=now?DOY:doy,k=S.fish,f=FISH[k],r=at(d);let a,z,st;if(now){const s=solve();a=s.a;z=s.z;st=stageAt(k,S.temp,mon)}else{a=Math.max(1,Math.round(r[0]));z=Math.round(r[1]);st=r[2]}
  const m=monAt(d),dd=L.e&&!now&&Math.abs(d-L.ed)<1.5,w=now?"Today":dd?"Derby day, "+md(L.e):["Early","Mid","Late"][Math.min(2,Math.floor((d/365*12-m)*3))]+" "+MO[m];$("ph").setAttribute("transform",`translate(${(d/365*360).toFixed(1)} 0)`);$("rail").setAttribute("aria-valuenow",Math.round(d));$("rail").setAttribute("aria-valuetext",`${w}, ${a} to ${z} feet`);
  $("when").textContent=w;$("depth").textContent=`${a} to ${z} feet deep`;$("why1").textContent=`${f.n}, ${k==="wal"&&st==="pre"?"done spawning":SAY[st]}. ${now&&S.mine.temp?"":"Usually "}${Math.round(now?S.temp:r[3])}° water.`;$("why2").textContent=f[st].s;const tw=now?S.temp:r[3];document.querySelectorAll("#fish button").forEach(b=>{const w=word(eager(b.dataset.f,tw)),e=b.lastElementChild;if(e.textContent!==w)e.textContent=w});$("today").hidden=now;$("derby").hidden=!L.e||dd;
  if(gl3)Lake3D.set({a,z,doy:d,sun:sun(now?new Date:new Date(NOW.getFullYear(),0,1+Math.floor(d),12,40))})}
/* where the sun really is: x east, y up, z south */
function sun(t){const r=Math.PI/180,D=t/864e5+2440587.5-2451545,g=(357.529+.98560028*D)*r,q=280.459+.98564736*D,l=(q+1.915*Math.sin(g)+.02*Math.sin(2*g))*r,e=23.43*r,ra=Math.atan2(Math.cos(e)*Math.sin(l),Math.cos(l)),dc=Math.asin(Math.sin(e)*Math.sin(l)),H=((18.697374558+24.06570982441908*D)%24*15+L.c[1])*r-ra,p=L.c[0]*r;return[-Math.cos(dc)*Math.sin(H),Math.sin(p)*Math.sin(dc)+Math.cos(p)*Math.cos(dc)*Math.cos(H),-(Math.sin(dc)*Math.cos(p)-Math.cos(dc)*Math.sin(p)*Math.cos(H))]}

/* ---------- top of screen ---------- */
function status(){
  $("lv").textContent=LV?(Math.abs(LV.off)<.13?"Normal level":cap(ft(LV.off))+(LV.off>0?" high":" low"))+(Math.abs(LV.week)<.13?", holding":LV.week>0?", rising":", falling"):"";
  const n=WX&&WX.now;$("wd").hidden=!n;if(n){$("mph").textContent=n.w;$("wd").style.setProperty("--c",COL[rate(n)]);$("wd").setAttribute("aria-label",`Wind ${n.w} miles an hour from the ${dir(n.d)}, gusts ${n.g}. ${["Good for a kayak","Hug the bank","Stay off in a kayak"][rate(n)]}. Opens lake details`);if(gl3)Lake3D.set({wind:n.d,mph:n.w})}}

/* ---------- sheets ---------- */
function how(){const r=solve(),f=r.f,T=SAMPLE[S.fish],c=CUT[S.fish];
  $("how").querySelector(".in").innerHTML=`<h2>${f.n} at ${L.k}, today</h2><ol class="lst">${r.b.p.map(([x,q],i)=>`<li class="${i<S.out?"out":i===S.out?(S.hit?"hit":"now"):""}"><span class="n">${i+1}</span><span><b>${cap(x)}</b><small>${cap(q)}</small></span></li>`).join("")}</ol><p><b>Throw</b> ${r.b.b}.</p>
  <div class="do"><b>Fished place ${S.out+1} for 30 minutes?</b><div class="seg"><button data-r="none">No bites</button><button data-r="bump">Bites, no fish</button><button data-r="got">Caught one</button></div><p aria-live="polite">${S.say}</p></div>
  <h3>What do you see out there?</h3>${[["Your bait disappears at","clear",[["mud","Under a foot"],["ok","1 to 3 feet"],["clear","Deeper"]]],["Wind","wind",[["calm","Calm"],["breeze","Breezy"],["hard","Hard"]]],["Sky","sky",[["sun","Sunny"],["cloud","Low light"],["front","After a front"]]],["Lake level","lev",[["up","Rising"],["same","Steady"],["down","Falling"]]]].map(([t,k,o])=>`<div class="l">${t}</div><div class="seg" data-k="${k}">${o.map(([v,n])=>`<button data-v="${v}" aria-pressed="${S[k]===v}">${n}</button>`).join("")}</div>`).join("")}
  <label class="l" for="temp">Water temperature <span id="tv">${S.temp}°</span></label><input type="range" id="temp" min="34" max="90" value="${S.temp}">
  <h3>Why ${r.a} to ${r.z} feet</h3>${r.why.map(([x,q])=>`<p><b>${x}</b> ${q}</p>`).join("")}
  ${T?(()=>{const m=mine(S.fish),top=T.slice(0,8),row=(x,i)=>`<tr class="${x[5]===L.s?"me":""}"><td>${i+1}. ${x[0]}</td>${[1,2,3].map(q=>`<td>${x[q].toFixed(1)}</td>`).join("")}<td>${x[4].toFixed(1)} lb</td></tr>`;return`<h3>Best lakes in Kansas for ${low(f.n)}</h3><table><tr><th>Lake</th>${c.map(x=>`<th>${x}+ in</th>`).join("")}<th>Heaviest</th></tr>${top.map(row).join("")}${m&&m.i>7?row(m.r,m.i):""}</table><p class="s">Fish per round of state sampling${{wal:", walleye only",crp:", white crappie only",wht:", white bass only"}[S.fish]||""}, from KDWP's 2026 forecast. ${m?"More fish on the lake above means more in the state's count.":`I don't have a count I trust for ${L.k}, so the number of fish on the lake is just for show.`} A lake that's missing has no number I could check.</p>`})():""}
  <p class="s">The fish on screen show the depth to start at. They aren't sonar, and nobody saw them there. This is general fish behavior turned into a first guess. The lake gets the last word.</p>`}
const RULES='<p class="s">Checked December 21, 2026. The sign at the ramp and <a href="https://ksoutdoors.gov/Fishing/Fishing-Regulations">KDWP\'s rules</a> win.</p>',limRow=x=>`<li><b>${x[0]}:</b> ${x[1]}, ${x[2]}${x[3]?`<small>${x[3]}</small>`:""}</li>`;
const keepHtml=()=>L.b?`<p><b>Bass:</b> ${L.b}</p><ul class="r">${L.m.map(limRow).join("")}</ul>${RULES}`:'<p>I haven\'t checked this lake\'s limits by hand yet, and I won\'t guess on a rule that can cost you a ticket.</p><p><a class="btn" href="https://ksoutdoors.gov/Fishing/Fishing-Regulations">KDWP\'s rules</a></p>';
function lake(){const m=mon+1,inS=m>=4&&m<=10,corps=!!L.t&&/^Corps/.test(L.t[0]);
  $("about").innerHTML=`<h2>${L.k}</h2><p class="s">${L.co}. ${L.d[2].toLocaleString()} acres. ${L.d[0]} feet at the deepest, ${L.d[1]} on average.</p><h3>Wind</h3>${WX&&WX.d.length?WX.d.map(([k,H])=>`<div class="day"><span>${k===ymd(Date.now())?"Today":part(Date.parse(k+"T18:00:00Z"),{weekday:"long"})}</span><div class="hrs" role="img" aria-label="${H.map(x=>ampm(x.h)+" "+x.w).join(", ")}">${H.map(x=>`<div><b>${x.w}</b><i style="height:${Math.max(4,x.w*1.5)}px;background:${COL[rate(x)]}"></i>${x.h%3===0?`${x.h%12||12}${x.h<12?"a":"p"}`:"&nbsp;"}</div>`).join("")}</div></div>`).join("")+`<p class="s"><i class="k" style="background:${COL[0]}"></i>Good in a kayak <i class="k" style="background:${COL[1]}"></i>Hug the bank <i class="k" style="background:${COL[2]}"></i>Stay off. Miles an hour, National Weather Service. Red starts at 15, or gusts of 22.</p>`:"<p>The forecast isn't loading. Check weather.gov before you launch.</p>"}
  <h3>Keep</h3>${keepHtml()}
  <h3>Level</h3><p>${LV?`${(L.l.normal+LV.off).toFixed(1)} feet. Normal is ${L.l.normal.toFixed(1)}. ${Math.abs(LV.week)<.13?"Holding steady.":(LV.week>0?"Up ":"Down ")+ft(LV.week)+" in a week."}`:L.l?"The gauge isn't answering right now.":"Nobody posts a live level for this lake."}</p>
  <h3>Ramps, camping, open or closed</h3>${L.t?`<p>Ask the ${L.t[0]}.</p>`:"<p>I don't have a number I trust for this lake yet. Check who runs it and whether it's open to the public before you go.</p>"}${tel()}${L.cp?`<p><a href="${L.cp}">Campgrounds on Recreation.gov</a></p>`:""}${corps?'<p><a href="https://corpslakes.erdc.dren.mil/visitors/status.cfm?state=KS">Corps list of open and closed areas</a></p>':""}
  <h3>Swimming and algae</h3><p>${L.sw?L.sw.replace(/^Yes\. /,""):"I couldn't confirm a public beach here."} The state checks for blue-green algae April through October${inS?"":", so nobody is checking now"}. <a href="https://www.kdhe.ks.gov/hab">Current list</a>, or call 855-422-5253.</p>${L.w&&L.w.length?`<h3>Good to know</h3><ul class="r">${L.w.map(x=>`<li>${x}</li>`).join("")}</ul>`:""}
  <h3>Where this bottom comes from</h3><p>${L.src==="predam"?"I couldn't find a published depth survey of this lake. This is the valley the way federal maps had it before the dam flooded it. I tested the same method at Big Hill, where there is a survey, and a typical spot was off by about 3 feet.":`The Kansas Biological Survey at KU mapped it in ${L.d[3]}. I smoothed between their depth lines.`} ${L.l?"Depths move with today's lake level. ":""}Silt has filled some of it since. The height is stretched so you can see it. Don't steer by it.</p><p class="s">Land: USGS. ${L.l?`Level: ${L.l.src==="cwms"?"Army Corps of Engineers":"USGS"}. `:""}${L.d[2].toLocaleString()} acres.</p>`}

/* ---------- actions ---------- */
function chips(){const R=here(S.temp);if(!S.fish||!L.f.includes(S.fish))S.fish=R[0][0];$("fish").innerHTML=R.map(([k,v])=>`<button data-f="${k}" aria-pressed="${k===S.fish}">${FISH[k].n.replace(/ and (saugeye|wiper)/,"").replace(" catfish"," cat")}<small>${word(v)}</small></button>`).join("")}
const mine=k=>{const T=SAMPLE[k]||[],i=T.findIndex(x=>x[5]===L.s);return i<0?null:{r:T[i],i,n:T.length,sh:T[i][1]/T[0][1]}};
function body3(){const b=BODY[S.fish],m=mine(S.fish);if(gl3){Lake3D.fish([b[0],b[1],0],[b[2],b[3]]);Lake3D.count(m?Math.round(12+100*Math.sqrt(m.sh)):50)}}
function setF(o,keep){Object.assign(S,o);if(!keep)Object.assign(S,{out:0,shift:0,hit:false,say:""});year();ribbon();if($("how").open)how()}
$("fish").onclick=e=>{const b=e.target.closest("button");if(!b)return;const x=$("fish").scrollLeft;S.fish=b.dataset.f;chips();$("fish").scrollLeft=x;body3();setF({});if(!gl3)flat()};
$("how").onclick=e=>{if(e.target===$("how"))return $("how").close();const b=e.target.closest("button");if(!b)return;if(b.dataset.v){const k=b.parentNode.dataset.k;S.mine[k]=1;return setF({[k]:b.dataset.v})}const r=b.dataset.r;if(!r)return;
  if(r==="bump")setF({say:"You found them. Don't move. Change one thing about the bait: smaller first, then slower."},1);
  else if(r==="got")setF({hit:true,say:"Look around before you cast. How deep? Next to what? Which way is the wind hitting? Find another place just like it. That's a pattern."},1);
  else if(S.hit)setF({say:"They moved, or you caught the active one. Go a little deeper on the same place before you leave it."},1);
  else if(S.out<2)setF({out:S.out+1,say:"One answer crossed off. Move, but keep the same bait and depth, so you know what made the difference."},1);
  else if(!S.shift){setF({out:0,shift:1},1);setF({say:`Three places at one depth, nothing. So the depth is off. Go back to the first place and fish it ${S.dir}. The gold moved on the lake.`},1)}
  else setF({say:`Three places, two depths, ruled out. Wait for the last hour of light, or switch to ${low(FISH[here(S.temp).map(x=>x[0]).find(q=>q!==S.fish)].n)}.`},1)};
$("how").addEventListener("input",e=>{if(e.target.id==="temp"){S.temp=+e.target.value;S.mine.temp=1;$("tv").textContent=S.temp+"°";chips();tell()}});$("how").addEventListener("change",e=>{if(e.target.id==="temp")setF({})});
$("info").onclick=e=>{if(e.target===$("info"))$("info").close()};
const sheet=(id,f)=>{stop();if(doy!==null)scrub(null);f();$(id).showModal();$(id).querySelector(".in").scrollTop=0};$("bh").onclick=()=>sheet("how",how);$("bi").onclick=()=>sheet("info",()=>{lake();$("aq").value="";ask("");setTimeout(()=>$("aq").blur())});$("wd").onclick=()=>sheet("info",()=>{lake();$("aq").value="Too windy?";ask("Too windy?");setTimeout(()=>$("aq").blur())});document.querySelectorAll(".x").forEach(b=>b.onclick=()=>b.closest("dialog").close());
function scrub(d){doy=d===null?null:clamp(d,0,364.9);tell()}
const rail=$("rail"),drag=e=>{const r=rail.getBoundingClientRect();scrub((e.clientX-r.left)/r.width*365)};
rail.addEventListener("pointerdown",e=>{stop();rail.setPointerCapture(e.pointerId);drag(e);rail.onpointermove=drag});for(const n of["pointerup","pointercancel"])rail.addEventListener(n,()=>rail.onpointermove=null);
rail.addEventListener("keydown",e=>{const s={ArrowRight:7,ArrowUp:7,ArrowLeft:-7,ArrowDown:-7}[e.key];if(s){e.preventDefault();stop();scrub((doy===null?DOY:doy)+s)}});
$("derby").onclick=()=>{stop();if(!["lmb","smb"].includes(S.fish)){S.fish="lmb";chips();body3();setF({});const b=$("fish").querySelector("[aria-pressed=true]");b&&b.scrollIntoView({inline:"center",block:"nearest"})}const a=doy===null?DOY:doy,b=L.ed,t=performance.now(),go=n=>{const k=Math.min(1,(n-t)/1100),e=k*k*(3-2*k);scrub(a+(b-a)*e);playing=k<1?requestAnimationFrame(go):0};playing=requestAnimationFrame(go)};
$("today").onclick=()=>{stop();scrub(null)};
function stop(){if(playing){cancelAnimationFrame(playing);playing=0;$("play").setAttribute("aria-label","Play the year");$("play").classList.remove("on")}}
$("play").onclick=()=>{if(playing)return stop();$("play").classList.add("on");$("play").setAttribute("aria-label","Pause");let d=doy===null||doy>360?0:doy,l=performance.now();const go=n=>{d+=Math.min(.1,(n-l)/1000)*24;l=n;if(d>=364.5){stop();return scrub(null)}scrub(d);playing=requestAnimationFrame(go)};playing=requestAnimationFrame(go)};
$("dr").onclick=()=>{const v=!Lake3D.draining;Lake3D.drain(v);$("dr").textContent=v?"Fill it":"Drain it"};

/* ---------- shell ---------- */
function lay(){if(!gl3)return;const p=$("panel").getBoundingClientRect(),t=$("top").getBoundingClientRect();Lake3D.free.top=t.bottom+4;Lake3D.free.bottom=innerWidth>=900?40:innerHeight-p.top+6}
async function pick(k){
  stop();L=LAKES.find(x=>x.s===k)||LAKES.find(x=>x.s==="perry");$("nm").textContent=L.k;$("nm").style.setProperty("--n",L.k.length);document.title=L.k+" · Flores Fishing";$("derby").hidden=!L.e;if(L.e){L.ed=dayOf(L.e);$("derby").textContent="Derby day, "+md(L.e)}try{history.replaceState(null,"","?lake="+L.s)}catch(e){}store.set("ff-lake",L.s);WX=null;LV=null;doy=null;$("alert").hidden=true;Object.assign(S,{mine:S.mine.temp?{temp:1}:{},lev:"same",out:0,shift:0,hit:false,say:""});
  const me=L,c=store.get("ff2-"+L.s)||{},save=o=>store.set("ff2-"+me.s,Object.assign(store.get("ff2-"+me.s)||{},o));
  const lev=d=>{LV=d;if(!S.mine.lev)S.lev=d.week>.13?"up":d.week<-.13?"down":"same";if(gl3)Lake3D.set({L:d.off});status();year();ribbon()};
  const useWx=(p,at)=>{WX={d:days(p),at};const mph=x=>x*.621371,t=Math.floor(Date.now()/36e5)*36e5,g=(q,f)=>expand(p[q],f)[t],w=g("windSpeed",mph),d=g("windDirection",x=>x);WX.now=w==null||d==null?null:{w:Math.round(w),g:Math.round(Math.max(g("windGust",mph)||w,w)),d,c:g("skyCover",x=>x)};
    const n=WX.now,h=HH(Date.now());if(n){if(!S.mine.wind)S.wind=n.w<6?"calm":n.w<15?"breeze":"hard";if(!S.mine.sky&&n.c!=null)S.sky=n.c>=60||h<=7||h>=17?"cloud":"sun"}status();ribbon()};
  chips();body3();year();$("dr").textContent="Drain it";
  if(c.lv&&Date.now()-c.lv.at<864e5)lev(c.lv);if(c.wx&&Date.now()-c.wxAt<36*36e5)useWx(c.wx,c.wxAt);status();ribbon();lay();
  if(gl3){const s=solve(),n=WX&&WX.now;try{await Lake3D.show(L,{a:s.a,z:s.z,L:OFF(),doy:DOY,wind:n?n.d:200,mph:n?n.w:8,sun:sun(new Date)})}catch(e){console.error(e.message)}if(L!==me)return}else flat();
  if(!c.wx||Date.now()-c.wxAt>20*6e4)j("https://api.weather.gov/gridpoints/"+L.g).then(r=>{const p=r.properties,o={};for(const q of["windSpeed","windGust","windDirection","skyCover"])o[q]={values:p[q].values};save({wx:o,wxAt:Date.now()});if(L===me)useWx(o,Date.now())}).catch(()=>{});
  if(L.l)level(L.l).then(d=>{save({lv:d});if(L===me)lev(d)}).catch(()=>{});
  j("https://api.weather.gov/alerts/active?point="+L.c.join(",")).then(r=>{const a=(r.features||[]).map(f=>f.properties).filter(p=>/wind|storm|tornado|flood|blizzard|ice|freez|cold/i.test(p.event))[0];if(L===me&&a){$("alert").textContent=`${a.event} until ${part(Date.parse(a.ends||a.expires),{weekday:"long",hour:"numeric"})}`;$("alert").hidden=false}}).catch(()=>{})}
/* no 3D on this phone: a plain shaded map */
function flat(){const i=new Image;i.onload=()=>{const c=$("c"),x=c.getContext("2d");c.width=i.width;c.height=i.height;c.style.objectFit="contain";x.drawImage(i,0,0);const m=x.getImageData(0,0,i.width,i.height),d=m.data,s=solve();for(let q=0;q<d.length;q+=4){let v=[10,24,32];if(d[q]){const f=(d[q]-20)/2+OFF(),t=Math.min(1,f/L.d[0]);v=f>=s.a&&f<=s.z?[242,179,61]:[70-55*t,140-95*t,155-85*t]}d[q]=v[0];d[q+1]=v[1];d[q+2]=v[2]}x.putImageData(m,0,0)};i.src="t-"+L.s+".png"}
/* pick a lake: derby lakes first, then the most searched in Kansas */
function finder(q){q=q.toLowerCase().trim();const hit=LAKES.filter(x=>!q||(x.k+" "+x.co+" "+(x.near||"")).toLowerCase().includes(q)),row=x=>`<button data-s="${x.s}"${x===L?' aria-current="true"':""}><i style="background-position:${-x.i%8*64}px ${-(x.i>>3)*64}px"></i><span><b>${x.k}</b><small>${x.e?"Derby "+md(x.e)+", ":""}${x.co}</small></span></button>`,D=hit.filter(x=>x.e),O=hit.filter(x=>!x.e);
  $("lks").innerHTML=(D.length?(q?"":"<h3>2027 KKA derby lakes</h3>")+D.map(row).join(""):"")+(O.length?(q?"":"<h3>Most searched in Kansas</h3>")+O.map(row).join(""):"")||"<p>That one isn't in here yet. It needs a published depth survey before I'll draw it.</p>"}
$("pickb").onclick=()=>{stop();$("lq").value="";finder("");$("lakes").showModal();$("lakes").querySelector(".in").scrollTop=0;$("lq").blur()};$("lq").oninput=e=>finder(e.target.value);$("lks").onclick=e=>{const b=e.target.closest("button");if(b){$("lakes").close();pick(b.dataset.s)}};$("lakes").onclick=e=>{if(e.target===$("lakes"))$("lakes").close()};
try{gl3=Lake3D.init($("c"))}catch(e){gl3=false;console.error(e.message)}$("dr").hidden=!gl3;
if(gl3){Lake3D.onView((yaw,s)=>{const y=yaw*180/Math.PI;$("ar").style.transform=`rotate(${s.wind+180-y}deg)`;$("cn").style.transform=`rotate(${-y}deg)`});
  Lake3D.onPin((x,y,d)=>{const p=$("pin");if(x===null){p.hidden=true;return}p.hidden=false;p.style.transform=`translate(${x}px,${y}px) translate(-50%,-100%)`;const t=d<=0?"Dry today":Math.round(d)+" ft";if(p.firstChild.textContent!==t)p.firstChild.textContent=t})}
addEventListener("resize",()=>{lay();if(gl3)Lake3D.refit()});setInterval(()=>{if(doy===null)tell()},6e4);
/* ---------- ask it anything ---------- */
const KW=[["keep",/limit|keep|regulation|rule|creel|how many can|length|legal/],["temp",/temp|how cold|how warm|degrees/],["level",/level|elevation|pool|full|how high|how low|release|gauge/],["wind",/wind|weather|kayak|forecast|safe to (?:go|launch|paddle)/],["swim",/swim|algae|beach|bloom/],["camp",/camp|cabin|rv\b|tent|stay/],["ramps",/ramp|launch|dock|marina|open|closed/],["mussel",/mussel|milfoil|invasive/],["size",/how big|acres|size/],["deep",/deep|depth|map|bottom/],["biting",/biting|bite|report|what fish|species|fishing/]];
const FK=[["smb",/smallmouth|smallie/],["wht",/white bass|wiper|sand ?bass|striper/],["crp",/crappie/],["wal",/walleye|saugeye|sauger/],["blu",/blue ?cat|blues?\b/],["flt",/flathead/],["chn",/channel|catfish|\bcats?\b/],["blg",/bluegill|sunfish|perch/],["lmb",/bass|largemouth/]];
function windSay(){if(!WX||!WX.d.length)return[WX?"No forecast right now":"Checking the forecast","<p>I can't tell you if it's safe without one. Check weather.gov before you launch.</p>"];const now=Date.now(),nm=k=>k===ymd(now)?"today":k===ymd(now+864e5)?"tomorrow":part(Date.parse(k+"T18:00:00Z"),{weekday:"long"}),say=([k,H])=>{const n=nm(k),F=H.filter(x=>x.t+36e5>now),run=t=>{let b=[],r=[];for(const x of F){if(t(x))r.push(x);else r=[];if(r.length>b.length)b=r.slice()}return b},g=run(x=>rate(x)===0),m=run(x=>rate(x)<2),sp=b=>`${ampm(b[0].h)} to ${ampm(b[b.length-1].h+1)}`;return g.length>=2?(g.length===F.length?`Good all day ${n}`:`Good ${sp(g)} ${n}`):m.length>=2?(m.length===F.length?`Choppy all day ${n}. Hug the bank`:m[m.length-1]===F[F.length-1]?`Yes, until ${ampm(m[0].h)} ${n}. Then choppy`:m[0]===F[0]?`Choppy until ${ampm(m[m.length-1].h+1)} ${n}. Then stay off`:`Choppy ${sp(m)} ${n}. Stay off the rest`):`Yes. Stay off ${n}`};
  const A=WX.d.map(say);return[A[0],A.slice(1).map(x=>`<p>${x}.</p>`).join("")+`<p class="s">For a kayak. Good is under 10 mph with gusts under 15. Stay off starts at 15, or gusts of 22.${tempAt(DOY)<60?" Water this cold is dangerous fast. Wear the life jacket.":""} Hour by hour is below.</p>`]}
const ANS={wind:windSay,
level:()=>LV?[`${Math.abs(LV.off)<.13?"Right at normal":cap(ft(LV.off))+(LV.off>0?" high":" low")}, ${Math.abs(LV.week)<.13?"steady":(LV.week>0?"up ":"down ")+ft(LV.week)+" this week"}`,`<p>${LV.week>.13?"Rising water pulls fish shallow, into whatever just got covered.":LV.week<-.13?"Falling water pulls fish off the bank, to the first drop.":"Steady water means fish have settled. What worked last trip should still work."}</p><p class="s">${(L.l.normal+LV.off).toFixed(1)} feet above sea level. Read ${part(LV.at,{weekday:"short",hour:"numeric",minute:"2-digit"})}.</p>`]:L.l?["The gauge isn't answering","<p>Try again in a minute.</p>"]:["No public gauge here","<p>Nobody posts a live level for this lake that I could find.</p>"],
temp:()=>[S.mine.temp?`${S.temp}°, your reading`:`Usually near ${Math.round(tempAt(DOY))}° this time of year`,`<p>I couldn't find a live water thermometer on this lake that's open to the public. Got your own reading? Set it under "How to catch them" and the fish move to match.</p>`],
keep:k=>{const W={smb:/smallmouth/i,crp:/crappie/i,wal:/walleye|saugeye|sauger/i,wht:/white bass|wiper|striped/i,chn:/channel/i,blu:/blue/i,flt:/flathead/i},h=L.b&&k&&W[k]?L.m.filter(x=>W[k].test(x[0])):[];return h.length?[h.map(x=>`${x[0]}: ${x[1]}, ${x[2]}`).join(". "),`${h.map(x=>x[3]?`<p>${x[3]}</p>`:"").join("")}${RULES}`]:L.b?[L.b.split(/(?<=[.])\s/)[0].replace(/^Keep/,"Bass: keep").replace(/^Largemouth and smallmouth: keep/,"Bass: keep").replace(/\.$/,""),`<ul class="r">${L.m.map(limRow).join("")}</ul>${RULES}`]:["Check KDWP before you keep one",keepHtml()]},
deep:()=>[`${L.d[0]} feet at the deepest, ${L.d[1]} on average`,"<p>Close this and tap anywhere on the lake to read the depth right there.</p>"],
size:()=>[`${L.d[2].toLocaleString()} acres`,"<p>At normal level.</p>"],
ramps:()=>["Call before you haul",`<p>Ramps close for low water, floods and repairs, and nobody posts it live in one place I trust. ${cap(who())} will know.</p>${tel()}`],
swim:()=>{const m=mon+1,s=m>=4&&m<=10;return[s?"Check today's algae list first":"Algae testing starts again April 1",`<p>${L.sw||"I couldn't confirm a public beach here."}</p><p>If the water looks like spilled paint or pea soup, stay out and keep dogs out.</p><p><a class="btn" href="https://www.kdhe.ks.gov/hab">State algae list</a></p>`]},
camp:()=>L.cp?["Yes. Book on Recreation.gov",`<p><a class="btn" href="${L.cp}">See open sites</a></p>`]:["Ask first",`<p>I couldn't confirm the camping rules here.</p>${tel()}`],
mussel:()=>{const w=(L.w||[]).filter(x=>/mussel|milfoil/i.test(x));return[w.length?"Yes. Clean, drain, dry":"None in my notes for this lake",`<p>${w.join(" ")||"That's not proof there aren't any. Clean, drain and dry every time."}</p>`]},
biting:()=>{const R=here(S.temp);return[`${FISH[R[0][0]].n}, then ${low(FISH[R[1][0]].n)}`,R.map(([k,v])=>`<button class="fr" data-f="${k}"><span><b>${FISH[k].n}</b><small>${word(v)}</small></span><i><i style="width:${Math.max(3,v*100)}%"></i></i></button>`).join("")+`<p class="s">Longer bar, easier bite in ${S.temp}° water. That's how each fish acts at this temperature, not a dock report. Tap one to see it on the lake.</p>`]}};
function ask(q){const t=q.toLowerCase().trim(),f=(FK.find(x=>x[1].test(t))||[])[0],k=(KW.find(x=>x[1].test(t))||[])[0];$("sug").hidden=!!t;$("ans").hidden=!t;if(!t)return;let r;
  if(f&&(!k||k==="biting"||k==="deep")){if(!L.f.includes(f))r=[`${FISH[f].n}? Not in my notes for ${L.k}`,"<p>That's not proof there aren't any.</p>"];else{const m=mine(f);r=[`${FISH[f].n}: ${low(word(eager(f,S.temp)))} right now`,`<p>${FISH[f][stageAt(f,S.temp,mon)].s}</p>${m?`<p>${L.k} is number ${m.i+1} of ${m.n} Kansas lakes I could check for these.</p>`:""}<p><button class="btn" data-f="${f}">Show me on the lake</button></p>`]}}
  else r=k?ANS[k](f):["I don't have that one yet","<p>Try the bite, a fish, limits, level, wind, depth, swimming or camping.</p>"];
  $("ans").innerHTML=`<h2>${r[0]}</h2>${r[1]}`}
$("aq").oninput=e=>ask(e.target.value);$("askf").onsubmit=e=>{e.preventDefault();$("aq").blur()};
$("sug").onclick=e=>{const b=e.target.closest("button");if(b){$("aq").value=b.textContent;ask(b.textContent)}};
$("ans").onclick=e=>{const b=e.target.closest("[data-f]");if(b){$("info").close();S.fish=b.dataset.f;chips();body3();setF({});tell()}};
pick(new URLSearchParams(location.search).get("lake")||store.get("ff-lake")||"perry");
if("serviceWorker"in navigator&&location.protocol==="https:")navigator.serviceWorker.register("sw.js").catch(()=>{});
