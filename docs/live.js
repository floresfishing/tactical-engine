/* The live map on the front page. Every number on it is somebody's instrument or the Weather Service's forecast, picked up when you open the page.
   Wind: National Weather Service, hour by hour for two days. Levels: USGS and the Army Corps. Water: real thermometers USGS keeps in rivers and in Cheney Lake.
   It asks about the lakes on the map, so nothing about you goes anywhere. Lakes and gauges come from tools/live.py. */
(()=>{const B=document.getElementById("lv"),F=window.FFW;if(!B||!F)return;
const $=s=>B.querySelector(s),L=F.lakes,T=F.therm,by=Object.fromEntries(L.map(l=>[l.s,l])),HR=36e5,NS="http://www.w3.org/2000/svg",KEY="ff.wind";
const cl=e=>{if(typeof window.clarity==="function")try{window.clarity("event",e)}catch(_){}};
const j=async(u,h)=>{const c=new AbortController,t=setTimeout(()=>c.abort(),15000);try{const r=await fetch(u,{signal:c.signal,headers:h||{}});if(!r.ok)throw 0;return await r.json()}finally{clearTimeout(t)}};
const twice=(u,h)=>j(u,h).catch(()=>new Promise(k=>setTimeout(k,1200)).then(()=>j(u,h)));
let M="wind",H=0,all=false;const W={},V={},C={},done={};
const top=()=>Math.floor(Date.now()/HR)*HR,at=(s,h)=>{const v=W[s]&&W[s][top()+h*HR];return v===undefined?null:v};
const col=w=>w>=15?"#ef6a45":w<10?"#4fb477":"#F6CB4B",ft=x=>{const i=Math.round(Math.abs(x)*12);return i<12?i+(i===1?" inch":" inches"):Math.abs(x).toFixed(1)+" feet"};
const KT=(t,o)=>new Date(t).toLocaleString("en-US",{timeZone:"America/Chicago",...o}),day=t=>KT(t,{year:"numeric",month:"numeric",day:"numeric"});
const when=h=>{if(!h)return"Right now";const t=top()+h*HR,d=day(t);return(d===day(Date.now())?"Today":d===day(Date.now()+864e5)?"Tomorrow":KT(t,{weekday:"long"}))+", "+KT(t,{hour:"numeric"})};

/* what each view shows: [id, circle color, short number, row words, sort] */
function rows(){
  if(M==="wind")return L.map(l=>{const w=at(l.s,H);return w==null?null:{k:l,c:col(w),t:""+w,w:w?w+" mph":"No wind",o:w}}).filter(Boolean).sort((a,b)=>a.o-b.o||a.k.n.localeCompare(b.k.n));
  if(M==="level")return L.filter(l=>V[l.s]!=null).map(l=>{const d=V[l.s],n=Math.abs(d)<.5;return{k:l,c:n?"#9FB2C8":d>0?"#38BDF8":"#F5B942",t:Math.abs(d)<.05?"0":(d>0?"+":"\u2212")+(Math.abs(d)>=9.95?Math.round(Math.abs(d)):Math.abs(d).toFixed(1)),w:Math.abs(d)<.13?"Normal":ft(d)+(d>0?" high":" low"),o:-d}}).sort((a,b)=>a.o-b.o);
  return T.filter(t=>C[t.id]).map(t=>{const f=C[t.id].f;return{k:t,c:f<45?"#7fb6ea":f<60?"#7ecbba":f<72?"#4fb477":f<84?"#F6CB4B":"#ef6a45",t:Math.round(f)+"\u00b0",w:Math.round(f)+"\u00b0 at "+KT(C[t.id].t,{hour:"numeric",minute:"2-digit"}),o:-f}}).sort((a,b)=>a.o-b.o)}

function say(R){if(!R.length)return done[M]?M==="wind"?"The Weather Service isn't answering. Check weather.gov before you go.":"The gauges aren't answering. Try again in a bit.":"Checking the lakes";
  if(M==="wind"){const n=R.filter(r=>r.o<10).length,b=R[0],z=R[R.length-1],e=R.filter(r=>r.o===b.o).length;return b.o>=15?"It's rough everywhere. The least windy is "+b.k.n+" at "+b.o+" mph.":(e>2?e+" lakes have "+(b.o?"just "+b.o+" mph of wind":"no wind")+". ":b.k.n+" is the calmest, "+(b.o?b.o+" mph":"no wind")+". ")+(n===R.length?"Every one of them is under 10.":n?n+" of "+R.length+" are under 10.":"None are under 10.")+(z.o>=15?" "+z.k.n+" has the most at "+z.o+".":"")}
  if(M==="level"){const n=R.filter(r=>Math.abs(r.o)<=1).length,z=R[R.length-1],h=R[0];return n+" of "+R.length+" are within a foot of normal."+(h.o<-1?" "+h.k.n+" is the highest, "+h.w+".":"")+(z.o>1?" "+z.k.n+" is the lowest, "+z.w+".":"")}
  const c=R.find(r=>r.k.lk),z=R[R.length-1];return(c?"Cheney Lake measured "+Math.round(-c.o)+"\u00b0. ":"")+"The rivers run from "+Math.round(-z.o)+"\u00b0 to "+Math.round(-(R.find(r=>!r.k.lk)||z).o)+"\u00b0."}
const NOTE={wind:"The number is steady wind in mph, and gusts run higher. Green is under 10, yellow is 10 to 14, red is 15 and up. National Weather Service.",level:"Feet above or below normal, and some lakes are held high or low on purpose part of the year. "+(L.length-L.filter(l=>l.l).length)+" of these lakes have no gauge I can read, so they're left off. USGS and the Army Corps.",water:"These are real thermometers in the water, read today. Cheney is the only lake here that has one, and the rest are in rivers. A river warms up and cools off faster than a lake. USGS."};

function draw(){const R=rows(),g=$(".dots");g.textContent="";
  for(const r of R){const e=document.createElementNS(NS,"g"),[ax,ay]=r.k.a,[bx,by2]=r.k.b;e.setAttribute("class","d");if(r.k.s)e.dataset.s=r.k.s;
    e.innerHTML=(Math.hypot(ax-bx,ay-by2)>9?`<line x1="${ax}" y1="${ay}" x2="${bx}" y2="${by2}"/><circle class="p" cx="${ax}" cy="${ay}" r="4"/>`:"")+`<circle cx="${bx}" cy="${by2}" r="27" fill="${r.c}"/><text x="${bx}" y="${by2+9}"${r.t.length>3?' class="l"':""}>${r.t}</text>`;const t=document.createElementNS(NS,"title");t.textContent=r.k.n+", "+r.w;e.append(t);g.append(e)}
  $(".say").textContent=say(R);$(".nt").textContent=NOTE[M];$(".hr").hidden=M!=="wind";B.dataset.m=M;
  const box=$(".lvl");box.textContent="";R.forEach((r,i)=>{const a=document.createElement(r.k.s?"a":"div");if(r.k.s){a.href="?lake="+r.k.s;a.dataset.s=r.k.s}a.innerHTML="<i></i><b></b><span></span>";a.firstChild.style.background=r.c;a.children[1].textContent=r.k.n;a.children[2].textContent=r.w;a.hidden=!all&&i>4;box.append(a)});
  const m=$("#lva");m.hidden=R.length<6;m.textContent=all?"Show fewer":"Show all "+R.length;$("label").textContent=when(H);$("#lvh").setAttribute("aria-valuetext",when(H));
  if(M==="wind"&&done.wind)best()}

/* the calmest daylight hour in the next two days, across all of them */
function best(){let b=null;const v=l=>l.reduce((a,x)=>a+x,0)/l.length,avg=h=>{const x=L.map(l=>at(l.s,h)).filter(q=>q!=null);return x.length>9?v(x):99},c=$(".calm");
  for(let h=0;h<48;h++){const k=+KT(top()+h*HR,{hour:"numeric",hourCycle:"h23"});if(k<8||k>16)continue;const a=avg(h);if(a<98&&(!b||a<b.a-.4))b={a,h}}
  c.hidden=!b||b.h===H||avg(H)-b.a<1;if(!c.hidden){c.textContent="Calmest daylight: "+(b.h?when(b.h):"right now");c.onclick=()=>{H=b.h;$("#lvh").value=H;draw()}}}

async function wind(){let q=[];try{const s=JSON.parse(sessionStorage.getItem(KEY)||"null");if(s&&Date.now()-s.t<18e5)Object.assign(W,s.W)}catch(_){}
  q=L.filter(l=>!W[l.s]);if(q.length&&q.length<L.length||!q.length)draw();let n=0;
  const one=async()=>{for(let l;l=q.shift();){try{const P=(await twice("https://api.weather.gov/gridpoints/"+l.g+"/forecast/hourly")).properties.periods,o={};for(const p of P.slice(0,60))o[Date.parse(p.startTime)]=Math.max(...(String(p.windSpeed).match(/\d+/g)||[0]).map(Number));W[l.s]=o}catch(_){}if(++n%5===0&&M==="wind")draw()}};
  await Promise.all([1,2,3,4,5,6].map(one));done.wind=1;try{sessionStorage.setItem(KEY,JSON.stringify({t:Date.now(),W}))}catch(_){}draw()}
const near=p=>"https://api.waterdata.usgs.gov/ogcapi/v1/collections/latest-continuous/items?f=json&limit=1000&parameter_code="+p+"&bbox=-102.1,36.9,-94.5,40.1&properties=monitoring_location_id,time,value";
const fresh=(f,h)=>{const t=Date.parse(f.properties.time),v=parseFloat(f.properties.value);return Date.now()-t<h*HR&&v===v?[f.properties.monitoring_location_id.slice(5),v,t]:null};
let gotL,gotC;const level=()=>gotL=gotL||(async()=>{const put=(l,v)=>{if(Math.abs(v-l.l.normal)<60)V[l.s]=v-l.l.normal};
  await Promise.all([twice(near("62614")).then(d=>{const m=Object.fromEntries(d.features.map(f=>fresh(f,48)).filter(Boolean));for(const l of L)if(l.l&&l.l.src==="usgs"&&m[l.l.id]!=null)put(l,m[l.l.id])}).catch(()=>{}),
    ...L.filter(l=>l.l&&l.l.src==="cwms").map(l=>twice("https://cwms-data.usace.army.mil/cwms-data/timeseries?"+new URLSearchParams({name:l.l.id,office:l.l.office,unit:"ft",begin:new Date(Date.now()-48*HR).toISOString(),end:new Date().toISOString(),"page-size":100}),{Accept:"application/json;version=2"}).then(d=>{const p=d.values.filter(v=>v[1]!=null&&v[1]>100).pop();if(p)put(l,p[1])}).catch(()=>{}))]);done.level=1;if(M==="level")draw()})();
const water=()=>gotC=gotC||twice(near("00010")).then(d=>{for(const f of d.features){const r=fresh(f,24);if(r&&r[1]>-1.5&&r[1]<40)C[r[0]]={f:Math.max(32,r[1]*1.8+32),t:r[2]}}}).catch(()=>{}).then(()=>{done.water=1;if(M==="water")draw()});

$("#lvm").addEventListener("click",e=>{const b=e.target.closest("button");if(!b)return;M=b.dataset.v;all=false;$("#lvm").querySelectorAll("button").forEach(x=>x.setAttribute("aria-pressed",x===b));cl("live_"+M);if(M==="level")level();if(M==="water")water();draw()});
$("#lvh").addEventListener("input",e=>{H=+e.target.value;draw()});$("#lvh").addEventListener("change",()=>cl("live_hour"));$("#lva").onclick=()=>{all=!all;draw()};
B.addEventListener("click",e=>{const d=e.target.closest("[data-s]");if(!d||e.ctrlKey||e.metaKey)return;e.preventDefault();cl("live_lake");dispatchEvent(new CustomEvent("ff:lake",{detail:d.dataset.s}))});
draw();if("IntersectionObserver"in window){const o=new IntersectionObserver(x=>{if(x.some(y=>y.isIntersecting)){o.disconnect();wind()}},{rootMargin:"300px"});o.observe(B)}else wind()})();
