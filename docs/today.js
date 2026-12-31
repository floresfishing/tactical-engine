/* The front page. Where can I fish near me, how far is the walk, what's it like out there, what lives in it, and where I'd start.
   Your town and your picks stay on this phone. A rounded spot goes to the National Weather Service for the forecast, and nowhere else.
   Lakes and places are built by tools/near.py. Weather: National Weather Service. Levels: USGS and the Army Corps. */
if(location.hash==="#season")location.replace("about.html#season");
(()=>{const B=document.getElementById("td");if(!B)return;
const $=(s,r=B)=>r.querySelector(s),esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"})[c]),KEY="ff.today",OUT=$("#out"),I=$("#fl"),SUG=$(".fnd>div");
const cl=e=>{if(typeof window.clarity==="function")try{window.clarity("event",e)}catch(_){}};
let S={h:"bank",f:""};try{S={...S,...JSON.parse(localStorage.getItem(KEY)||"{}")}}catch(_){}
const keep=()=>{try{localStorage.setItem(KEY,JSON.stringify(S))}catch(_){}};
const js=u=>new Promise((ok,no)=>{const e=document.createElement("script");e.src=u;e.onload=ok;e.onerror=no;document.head.append(e)});
let ready;const load=()=>ready=ready||Promise.all(["all.js","ask/pts.js","near.js","app/lakes.js","app/fish.js"].map(js)).then(()=>{index()}).catch(e=>{ready=null;throw e});
const j=async(u,h)=>{const c=new AbortController,t=setTimeout(()=>c.abort(),15000);try{const r=await fetch(u,{signal:c.signal,headers:h||{}});if(!r.ok)throw 0;return await r.json()}finally{clearTimeout(t)}};
const miles=(a,b)=>{const r=Math.PI/180,x=Math.sin((b[0]-a[0])*r/2)**2+Math.cos(a[0]*r)*Math.cos(b[0]*r)*Math.sin((b[1]-a[1])*r/2)**2;return 7918*Math.asin(Math.sqrt(x))};
const nth=n=>n+(n%100>10&&n%100<14?"th":["th","st","nd","rd"][n%10]||"th"),list=a=>a.length<3?a.join(" and "):a.slice(0,-1).join(", ")+", and "+a[a.length-1],cap=s=>s[0].toUpperCase()+s.slice(1);

/* every place, once: [name, where, kind, acres, lat, lon, note, 3D lake, page, count] in Kansas, and every lake we have a page for everywhere else */
let P=[],K={};const KIND=["Big reservoir","State fishing lake","Town or county water","Town or county water","River access","Pond"];
function index(){K=Object.fromEntries(LAKES.map(l=>[l.s,l]));
  P=NEAR.places.map(r=>({n:r[0]+(r[7]&&!/lake|reservoir/i.test(r[0])?" Lake":""),w:r[1],k:r[2],a:r[3],p:[r[4],r[5]],o:r[6],s:r[7]||"",u:r[8]||"",c:r[7]||r[9]||"",ks:1}));
  for(const s of NEAR.off){const l=K[s];P.push({n:l.k+(/lake|pond/i.test(l.k)?"":" Lake"),w:l.co,k:3,a:l.d[2],p:l.c,o:"",s,u:"",c:s,ks:1,off:1})}
  const have=new Set(P.map(x=>x.u));for(const x of ALL){const q=PTS[x[2]];if(x[1]==="Kansas"&&(x[3]==="k"||have.has(x[2]))||!q)continue;P.push({n:x[0],w:x[1],k:0,a:0,p:q,o:"",s:"",u:x[2],c:"",ks:x[1]==="Kansas"?1:0,f:x[3]})}}

/* what somebody's after, in the state's codes */
const AFT={"":0,crp:["crp"],cat:["blu","chn","flt"],wal:["wal"],bass:["lmb","smb"],wht:["wht"]},CN={lmb:"Largemouth",smb:"Smallmouth",crp:"White crappie",blg:"Bluegill",wal:"Walleye",wht:"White bass",chn:"Channel cats",blu:"Blue cats",flt:"Flatheads"};
const ranks=(c,only)=>c?Object.entries(SAMPLE).filter(([k])=>!only||only.includes(k)).map(([k,v])=>{const i=v.findIndex(r=>r[5]===c);return i<0?0:{k,i:i+1,n:v.length,r:v[i]}}).filter(Boolean).sort((a,b)=>a.i/a.n-b.i/b.n):[];
const has=(x,f)=>!f||(x.s?K[x.s].f.some(k=>AFT[f].includes(k)):x.c?ranks(x.c,AFT[f]).length>0:!x.ks);
const feet=f=>f<40?"right at the water":f<900?"about "+Math.round(f/10)*10+" feet from it":"about "+(f/5280).toFixed(1)+" miles from it";

function lead(x){if(S.f){const r=ranks(x.c,AFT[S.f])[0];if(r)return`${CN[r.k]}: ${nth(r.i)} of ${r.n} lakes in the state's count`;if(x.ks)return"They're in here. No count I trust"}
  const w=x.s&&NEAR.walk[x.s];if(!x.ks)return[x.w,x.f.includes("b")?"brush spots mapped":""].filter(Boolean).join(", ");
  if(S.h==="boat"){if(w&&w[5])return w[5]===1?"One boat ramp on the map":"More than one boat ramp on the map"}else if(w&&w[0]!=null)return"Park "+feet(w[0]);
  return[KIND[x.k],x.w,x.a?x.a.toLocaleString("en-US")+(x.a===1?" acre":" acres"):""].filter(Boolean).join(", ")}

/* normal water temperature: 37 numbers, one every ten days, from the closest lake if this one has none */
const key=x=>x.u||(x.s?(K[x.s].pg?"lakes/"+x.s+".html":"app/?lake="+x.s):"");
const temps=x=>{const own=PTS[key(x)];if(own&&own[2])return{t:own[2],me:1};let b=null,bd=61;for(const y of ALL){const p=PTS[y[2]];if(!p||!p[2])continue;const d=miles(x.p,p);if(d<bd){bd=d;b=y}}return b?{t:PTS[b[2]][2],n:b[0]}:null};
const deg=(t,d)=>{const i=Math.min(35.999,d/10),k=Math.floor(i);return t.charCodeAt(k)+(t.charCodeAt(k+1)-t.charCodeAt(k))*(i-k)},doy=()=>{const d=new Date;return Math.floor((Date.UTC(d.getFullYear(),d.getMonth(),d.getDate())-Date.UTC(d.getFullYear(),0,1))/864e5)};
const hits=(t,v)=>{for(let d=1;d<230;d++)if(deg(t,d)>=v&&deg(t,d-1)<v)return new Date(Date.UTC(2027,0,1)+d*864e5).toLocaleDateString("en-US",{timeZone:"UTC",month:"long",day:"numeric"});return""};
const pace=w=>w<50?"Slow way down and let it sit.":w<60?"It's cool, so work it slower than you want to.":w<80?"Fish are moving. You can cover water.":"It's hot, so go early, go late, or go deeper.";
const crappie=(T,w)=>{const d=hits(T.t,60),m=new Date().getMonth();return w>=70?"":m>9||m<2?`Crappie are on brush right now.${d?` The water normally gets to 60 around ${d}, and that's when they've moved up shallow.`:""}`:w<60&&d&&m<6?`It normally gets to 60 around ${d}. That's about when crappie spawn.`:""};
const BAIT={crp:"a minnow or a small jig under a bobber",chn:"cut bait or nightcrawlers on the bottom",blu:"fresh cut bait on the bottom",flt:"live bait on the bottom",wal:"a jig and a minnow, or a crankbait",lmb:"a soft plastic, and go quieter if it gets fished hard",smb:"a soft plastic or a small crankbait around rock",wht:"something small and shiny that looks like a young shad",blg:"a small piece of worm under a bobber"};

/* the forecast, in the Weather Service's own words. One trip per spot */
const WX={},DIR={N:"north",S:"south",E:"east",W:"west"},dir=w=>w?w.length>2?DIR[w[1]]+DIR[w[2]]:[...w].map(c=>DIR[c]).join(""):"",mph=p=>Math.max(...(String(p.windSpeed).match(/\d+/g)||[0]).map(Number));
const wx=p=>{const k=p[0].toFixed(2)+","+p[1].toFixed(2);return WX[k]=WX[k]||(async()=>{const pt=(await j("https://api.weather.gov/points/"+k)).properties,H=(await j(pt.forecastHourly)).properties.periods.filter(q=>Date.parse(q.endTime)>Date.now()),n=H[0],h=q=>+q.startTime.slice(11,13),su=pt.astronomicalData||{};
  let D=H.filter(q=>q.startTime.slice(0,10)===n.startTime.slice(0,10)&&h(q)>=6&&h(q)<=19),tag="The rest of today";if(D.length<3){const t=H.find(q=>q.startTime.slice(0,10)!==n.startTime.slice(0,10));D=H.filter(q=>q.startTime.slice(0,10)===t.startTime.slice(0,10)&&h(q)>=6&&h(q)<=19);tag=new Date(t.startTime.slice(0,10)+"T18:00:00Z").toLocaleDateString("en-US",{weekday:"long",timeZone:"UTC"})}
  const hr=q=>(h(q)%12||12)+(h(q)<12?" AM":" PM"),lo=D.reduce((a,b)=>mph(b)<mph(a)?b:a),mx=D.reduce((a,b)=>mph(b)>mph(a)?b:a),r=Math.max(...D.map(q=>(q.probabilityOfPrecipitation||{}).value||0)),st=D.some(q=>/thunder/i.test(q.shortForecast)),wet=D.some(q=>/snow|sleet|ice|freez/i.test(q.shortForecast)),mid=D[D.length>>1];
  return{t:n.temperature,sky:n.shortForecast,w:mph(n),d:dir(n.windDirection),sunset:su.sunset?new Date(su.sunset).toLocaleTimeString("en-US",{timeZone:pt.timeZone,hour:"numeric",minute:"2-digit"}):"",
    day:`<b>${tag}:</b> ${esc(mid.shortForecast.toLowerCase())}, ${Math.min(...D.map(q=>q.temperature))} to ${Math.max(...D.map(q=>q.temperature))}°. ${mph(lo)===mph(mx)?`Wind around ${mph(mx)}`:`Wind ${mph(lo)} to ${mph(mx)}, lightest around ${hr(lo)}`}. ${st?`Lightning is possible, ${r}% chance. If you hear thunder, get off the water.`:r<15?"Rain isn't likely.":`${r}% chance of ${wet?"snow or ice":"rain"}.`}`}})().catch(e=>{delete WX[k];throw e})};
const feel=w=>S.h==="boat"?w>=15?"Too much for a kayak.":w<10?"Good for a kayak.":"Choppy for a kayak. Hug the bank.":w>=15?"Find a bank with the wind at your back.":w<10?"Easy casting.":"Breezy. Put it at your back.";
async function level(l){const n=Date.now(),wk=n-7*864e5;let p;if(l.src==="usgs")p=(await j("https://api.waterdata.usgs.gov/ogcapi/v0/collections/continuous/items?f=json&monitoring_location_id=USGS-"+l.id+"&parameter_code=62614&time=P7D&limit=1000&skipGeometry=true&properties=time,value")).features.map(f=>[Date.parse(f.properties.time),+f.properties.value]);
  else p=(await j("https://cwms-data.usace.army.mil/cwms-data/timeseries?"+new URLSearchParams({name:l.id,office:l.office,unit:"ft",begin:new Date(wk).toISOString(),end:new Date(n).toISOString(),"page-size":400}),{Accept:"application/json;version=2"})).values.filter(v=>v[1]!=null);
  p=p.filter(x=>x[1]>100).sort((a,b)=>a[0]-b[0]);const e=p[p.length-1];if(!e||n-e[0]>2*864e5)throw 0;return{off:e[1]-l.normal,week:e[1]-p[0][1]}}
const ft=x=>{x=Math.abs(x);const i=Math.round(x*12);return i<12?i+(i===1?" inch":" inches"):x.toFixed(1)+" feet"};

/* the top line: what it's like where you are */
async function around(){const W=S.w,e=$("#ar");if(!W||!e)return;const T=temps({p:W.p}),w=T&&Math.round(deg(T.t,doy()));
  const water=T?`<p>The water's normally about <b>${w}°</b> around here right now. ${pace(w)}${S.f==="crp"?" "+crappie(T,w):""}</p><details class="why"><summary>Why water temperature matters</summary><p>A fish runs at the temperature of the water it's in. Cold slows it down, so it eats less and won't chase much. As it warms up, fish move and feed more, until it gets too hot. This is what's normal for the date, not a live reading.</p>${S.h==="boat"&&w<60?"<p>Water this cold can kill you, even on a nice day. Wear the life jacket.</p>":""}</details>`:"";
  e.innerHTML=`<p class="big">Checking the sky</p>${water}`;
  try{const x=await wx(W.p);if(S.w!==W)return;$(".big",e).textContent=`${x.t}° and ${x.sky.toLowerCase()}. ${x.w?`Wind ${x.w} out of the ${x.d}.`:"No wind."} ${feel(x.w)}`;$(".big",e).insertAdjacentHTML("afterend",`<p>${x.day}</p>`)}catch(_){if(S.w===W)$(".big",e).textContent="The forecast isn't answering. Check weather.gov before you go."}}

/* one lake, all of it */
const url=x=>"https://fishflores.com/"+(x.s?"?lake="+x.s:x.u?"?at="+x.u.replace(".html",""):"?at="+x.p[0].toFixed(3)+","+x.p[1].toFixed(3));
function open(d,x){const b=$(".in",d);if(b.dataset.on)return;b.dataset.on=1;cl("lake_opened");const l=K[x.s],T=temps(x),w=T&&Math.round(deg(T.t,doy())),walk=x.s&&NEAR.walk[x.s],top=ranks(x.c),pick=S.f&&ranks(x.c,AFT[S.f])[0]||S.f&&{k:(l&&l.f.find(k=>AFT[S.f].includes(k)))||AFT[S.f][0]}||top.find(r=>!l||l.f.includes(r.k))||l&&{k:l.f.includes("crp")?"crp":l.f[0]},st=x.s&&NEAR.story[x.s],h=x.s&&NEAR.half[x.s],go=(a,q)=>`https://www.google.com/maps/dir/?api=1&destination=${a},${q}`;
  const by=walk&&walk[0]!=null?`<p>${walk[0]<40?"You can park right at the water.":`Park here and it's about ${Math.round(walk[0]/10)*10} feet to the water.`}${walk[4]>=.2?` About ${walk[4]} miles of bank is a short walk from parking, three or four minutes.`:""}${walk[5]?` ${walk[5]===1?"One boat ramp is":"Boat ramps are"} on the map too.`:""}</p><p class="go"><a class="btn" href="${go(walk[1],walk[2])}">Take me to that parking</a><a class="btn q" href="app/?lake=${x.s}&map">See the walk on the map</a></p>`
    :x.off?"<p>This one isn't on the state's public fishing list, so ask who's allowed before you go.</p>":`<p>${x.ks?"I haven't got the walk measured here.":"I only have walks measured in Kansas so far."} Check who's allowed and where to park before you haul anything out there.</p><p class="go"><a class="btn" href="${go(x.p[0],x.p[1])}">Directions</a>${x.s?`<a class="btn q" href="app/?lake=${x.s}&map">Look at it on the map</a>`:""}</p>`;
  b.innerHTML=`<div class="wx"><div class="sk"><b>Checking</b><span>The sky</span></div><div class="wn"><b>Checking</b><span>The wind</span></div>${T?`<div><b>${w}°</b><span>Water, normal for today${T.me?"":" near here"}</span></div>`:""}${l&&l.l?'<div class="lv"><b>Checking</b><span>Lake level</span></div>':""}</div><p class="dl"></p><p class="go"><button class="btn" type="button" data-send>Text it to a buddy</button></p>
${l?`<h3>How deep is it?</h3><div class="dp"><a href="app/?lake=${x.s}&map"><img src="maps/img/${x.s}.webp" alt="Depth map of ${esc(x.n)}" width="320" height="320" loading="lazy"></a><div><p><b>${l.d[0]} feet</b> at the deepest, ${l.d[1]} on average.${h?` Half of it is ${h} feet deep or less.`:""}</p><p class="s">Mapped in ${l.d[3]||"a year the state didn't post"}.</p></div></div><p class="go"><a class="btn q" href="app/?lake=${x.s}&map">Open the depths</a><a class="btn q" href="drain/${x.s}.html">Let the water out</a></p>`:""}
${l||top.length?`<h3>What lives here</h3><p>${l?cap(list(l.f.map(k=>FISH[k].n.toLowerCase())))+".":""}${top.length?` ${CN[top[0].k]} is where it ranks best: ${nth(top[0].i)} of ${top[0].n} lakes in the state's 2026 count.`.replace(/^( )(.*) is where/,(m,a,c)=>a+c+(/s$/.test(c)&&c!=="White bass"?" are":" is")+" where"):""}</p>${l&&x.s in BASIN?`<p><a href="fish/?b=${BASIN[x.s]}&n=${encodeURIComponent(l.k)}">Every fish found around here</a></p>`:""}`:""}
${pick?`<h3>A good first guess</h3><p><b>${FISH[pick.k].n}:</b> ${BAIT[pick.k]}.${w?" "+pace(w):""}${pick.k==="crp"&&T?" "+crappie(T,w):""}</p><p>${EATS[pick.k]}</p><p class="s">That comes from what they eat and how warm the water is. Where they are today is yours to find.</p>`:""}
<h3>Getting to the water</h3>${by}
${st?`<h3>${esc(st[0])}</h3><p>${esc(st[1])}</p>`:""}${x.s&&NEAR.under[x.s]?`<p><a href="${NEAR.under[x.s]}">What's under it, from before the dam</a></p>`:""}
${x.o||l&&l.w?`<h3>Before you go</h3>${l&&l.w?l.w.map(t=>`<p>${esc(t)}</p>`).join(""):""}${x.o&&!(l&&l.w&&/^Invasive species/.test(x.o))?`<p>${esc(x.o)}</p>`:""}`:""}
${key(x)?`<p class="go"><a class="btn q" href="${l?(l.pg?"lakes/"+x.s+".html":"app/?lake="+x.s):x.u}">${l?"Limits and the rest":"More on this lake"}</a></p>`:""}`;
  const q=c=>$(c,b);let say="";
  wx(x.p).then(v=>{q(".sk b").textContent=v.t+"°";q(".sk span").textContent=v.sky;q(".wn b").textContent=v.w?v.w+" mph":"No wind";q(".wn span").textContent=(v.w?"Out of the "+v.d+". ":"")+feel(v.w);q(".dl").innerHTML=v.day+(v.sunset?` Sunset is about ${v.sunset}.`:"");say=` ${v.t}° and ${v.sky.toLowerCase()}, ${v.w?`wind ${v.w} out of the ${v.d}`:"no wind"}.`}).catch(()=>{q(".sk").hidden=q(".wn").hidden=true;q(".dl").textContent="The forecast isn't answering. Check weather.gov before you go."});
  if(l&&l.l)level(l.l).then(v=>{q(".lv b").textContent=Math.abs(v.off)<.13?"Normal":cap(ft(v.off))+(v.off>0?" high":" low");q(".lv span").textContent="Lake level. "+(Math.abs(v.week)<.13?"Holding steady.":(v.week>0?"Up ":"Down ")+ft(v.week)+" this week.")}).catch(()=>{q(".lv").hidden=true});
  q("[data-send]").onclick=async e=>{const t=`${x.n}.${say} You in?`,u=url(x);cl("lake_sent");try{if(navigator.share)await navigator.share({text:t,url:u});else{await navigator.clipboard.writeText(t+" "+u);e.target.textContent="Copied. Paste it in a text"}}catch(z){if(!z||z.name!=="AbortError")e.target.textContent="Couldn't open your messages"}}}
const card=(x,d,t)=>{const e=document.createElement("details");e.className="lks";e.innerHTML=`<summary><b>${esc(x.n)}</b><i>${d==null?"":d<1?"under a mile":Math.round(d)+(Math.round(d)===1?" mile":" miles")}</i><small>${esc(t||lead(x))}</small></summary><div class="in"></div>`;e.addEventListener("toggle",()=>{if(e.open)open(e,x)});return e};

let more=0;const marks=()=>{document.querySelectorAll("#how button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.v===S.h));document.querySelectorAll("#aft button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.v===S.f))};
function show(){const W=S.w;marks();if(!W)return;
  const N=P.filter(x=>!x.off&&has(x,S.f)&&(S.h!=="boat"||x.s||x.u||x.k===4||x.a>=20)).map(x=>[miles(W.p,x.p),x]).filter(x=>x[0]<150).sort((a,b)=>a[0]-b[0]),n=5+more;
  OUT.innerHTML=`<h2>${esc(W.n)}</h2><div id="ar" class="arn"></div><h2>Closest places to fish</h2><p class="s">Straight line miles, so the drive is longer.${N.slice(0,n).some(x=>x[1].ks)?" Places come from the state's public fishing list. The sign at the lake wins.":""}</p>`;
  const w=document.createElement("div");w.className="lkl";for(const[d,x]of N.slice(0,n))w.append(card(x,d));OUT.append(w);if(!N.length)w.innerHTML="<p>Nothing within 150 miles yet. Try a lake by name.</p>";
  if(N.length>n){const b=document.createElement("button");b.className="btn q";b.type="button";b.textContent="Show me more";b.onclick=()=>{more+=5;show()};OUT.append(b)}
  /* the little stuff is always closest, so the real lakes get their own list, with the best thing about each one */
  const got=new Set(N.slice(0,n).map(x=>x[1])),V=S.f?[]:N.filter(([d,x])=>d<90&&!got.has(x)&&(x.c||x.u)&&(x.a>=100||!x.ks)).slice(0,5);if(V.length){OUT.insertAdjacentHTML("beforeend","<h2>Worth the drive</h2>");const v=document.createElement("div");v.className="lkl";for(const[d,x]of V){const t=ranks(x.c)[0];v.append(card(x,d,t&&t.i/t.n<=.34?`${CN[t.k]}: ${nth(t.i)} of ${t.n} lakes in the state's count`:""))}OUT.append(v)}around()}
const go=(n,p)=>{S.w={n,p:[+p[0].toFixed(2),+p[1].toFixed(2)]};more=0;keep();SUG.innerHTML="";I.value="";I.blur();show();cl("place_set");OUT.scrollIntoView({behavior:matchMedia("(prefers-reduced-motion:reduce)").matches?"auto":"smooth",block:"start"})};
/* one lake by itself, from the search or from a buddy's text */
function one(x){OUT.innerHTML="";const w=document.createElement("div");w.className="lkl";const e=card(x);w.append(e);OUT.append(w);if(x.p){const b=document.createElement("button");b.className="btn q";b.type="button";b.textContent="What else is close";b.onclick=()=>go("Around "+x.n,x.p);OUT.append(b)}SUG.innerHTML="";I.value="";e.open=true}

/* the box takes a town or a lake */
const clean=v=>v.toLowerCase().replace(/[^a-z0-9 ]/g,"").trim();let hit=[];
const look=()=>{const v=clean(I.value);if(v.length<2){SUG.innerHTML="";return}load().then(()=>{if(v!==clean(I.value))return;const T=NEAR.towns.filter(t=>clean(t[0]).startsWith(v)).slice(0,3),W=v.split(" ").filter(w=>w!=="lake"&&w!=="reservoir"),c=x=>" "+clean(x.n+" "+x.w+(x.ks?" kansas":"")),L=W.length?P.filter(x=>x.k!==4&&W.every(w=>c(x).includes(" "+w))).sort((a,b)=>(c(b).startsWith(" "+W[0])-c(a).startsWith(" "+W[0]))||(!!b.s-!!a.s)||b.ks-a.ks):[];
  hit=[...T.map(t=>({t})),...L.slice(0,7).map(x=>({x}))];SUG.innerHTML=hit.map((h,i)=>h.t?`<button type="button" data-i="${i}"><b>${esc(h.t[0])}</b><small>Places to fish around town</small></button>`:`<button type="button" data-i="${i}"><b>${esc(h.x.n)}</b><small>${esc([h.x.w,h.x.ks&&h.x.w!=="Kansas"?"Kansas":""].filter(Boolean).join(", "))}</small></button>`).join("")||"<p>Nothing by that name. Try a Kansas town, or one word of the lake, like Melvern.</p>"}).catch(()=>{SUG.innerHTML="<p>The list didn't load. Check your signal and try again.</p>"})};
I.addEventListener("focus",()=>load().catch(()=>{}));I.addEventListener("input",look);I.addEventListener("keydown",e=>{if(e.key==="Enter"){e.preventDefault();const b=$("button",SUG);if(b)b.click()}});
SUG.addEventListener("click",e=>{const b=e.target.closest("[data-i]");if(!b)return;const h=hit[b.dataset.i];h.t?go("Around "+h.t[0],h.t.slice(1)):one(h.x)});
$("#me").onclick=e=>{const b=e.currentTarget,o=b.textContent;if(!navigator.geolocation){b.textContent="This browser won't share it. Type your town";return}b.textContent="Finding you";navigator.geolocation.getCurrentPosition(p=>{b.textContent=o;load().then(()=>go("Around you",[p.coords.latitude,p.coords.longitude])).catch(()=>{b.textContent="The list didn't load. Try again"})},()=>{b.textContent="Couldn't get it. Type your town"},{maximumAge:6e5,timeout:12e3})};
B.addEventListener("click",e=>{const b=e.target.closest(".pick button");if(!b)return;S[b.parentNode.id==="how"?"h":"f"]=b.dataset.v;more=0;keep();marks();if(S.w)load().then(show).catch(()=>{})});
/* the ones already on the page */
OUT.querySelectorAll("details[data-s]").forEach(d=>d.addEventListener("toggle",()=>{if(d.open)load().then(()=>open(d,P.find(x=>x.s===d.dataset.s))).catch(()=>{$(".in",d).innerHTML="<p>That didn't load. Check your signal and try again.</p>"})}));
marks();const Q=new URLSearchParams(location.search),L=Q.get("lake"),A=Q.get("at");
if(L||A)load().then(()=>{const g=/^(-?\d+\.\d+),(-?\d+\.\d+)$/.exec(A||""),x=L?P.find(y=>y.s===L):g?P.map(y=>[miles(y.p,[+g[1],+g[2]]),y]).sort((a,b)=>a[0]-b[0]).filter(y=>y[0]<1).map(y=>y[1])[0]:P.find(y=>y.u===A+".html");if(x){one(x);OUT.scrollIntoView({block:"start"})}}).catch(()=>{});
else if(S.w)load().then(show).catch(()=>{})})();
