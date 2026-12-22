/* The fish of Kansas: town and fish search, tap the map, save for offline. */
(()=>{const $=i=>document.getElementById(i),F=K.f,B=K.b,T=K.t,esc=s=>s.replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const near=i=>B[i][1].length?B[i][1].join(" and "):B[i][0];
$("map").innerHTML=`<svg class="ks tap" viewBox="0 0 ${K.w} ${K.h}" role="group" aria-label="Kansas river basins"><path d="${K.ks}" class="s"/>${K.p.map((p,i)=>`<path d="${p}" data-i="${i}" tabindex="0" role="button" aria-label="${esc("Around "+near(i))}"/>`).join("")}</svg>`;
let cur=-1,show="all";
const card=f=>`<a href="${f[0]}.html">${f[8]?`<img src="img/${f[0]}-s.webp" alt="" loading="lazy" width="240" height="160">`:'<i class="np">No free photo yet</i>'}<b>${esc(f[1])}</b><span>${f[3]}</span></a>`;
const KIND={all:["All of them",f=>1],c:["Ones you'd catch",f=>f[6]],w:["In trouble",f=>f[5]],p:["Not from here",f=>f[4]=="B"||f[4]=="I"]};
function pick(i,town,keep){cur=i;if(!keep)show="all";document.querySelectorAll("#map path[data-i]").forEach(p=>p.classList.toggle("on",+p.dataset.i===i));
 const L=F.filter(f=>f[7].includes(i)),V=L.filter(KIND[show][1]).sort((a,b)=>(b[6]-a[6])||a[1].localeCompare(b[1]));
 $("out").innerHTML=`<h2>Around ${esc(town||near(i))}</h2><p class="lead">${L.length} of the 138 have been found in this river basin.</p><p class="s">It's called the ${esc(B[i][0])}. That's everything on record, all the way back to the 1880s, so some may be gone by now.</p><p class="pills">${Object.keys(KIND).map(k=>{const n=L.filter(KIND[k][1]).length;return n?`<button data-k="${k}" class="${k==show?"on":""}">${KIND[k][0]} (${n})</button>`:""}).join("")}</p><div class="g sm">${V.map(card).join("")}</div>`;
 $("intro").hidden=true;$("out").querySelectorAll("[data-k]").forEach(b=>b.onclick=()=>{show=b.dataset.k;pick(i,town,1)});
 if(!keep){history.replaceState(null,"","?b="+i+(town?"&t="+encodeURIComponent(town):""));$("out").scrollIntoView({behavior:"smooth",block:"start"})}}
$("map").onclick=e=>{const i=e.target.dataset.i;if(i!=null){$("q").value="";$("sg").innerHTML="";pick(+i)}};
$("map").onkeydown=e=>{if((e.key=="Enter"||e.key==" ")&&e.target.dataset.i!=null){e.preventDefault();pick(+e.target.dataset.i)}};
const N=s=>s.toLowerCase().replace(/[^a-z ]/g,"");
function find(v){v=N(v).trim();if(v.length<2)return[[],[]];const t=T.filter(x=>N(x[0]).startsWith(v)).concat(T.filter(x=>!N(x[0]).startsWith(v)&&N(x[0]).includes(v))).slice(0,5),f=F.filter(x=>N(x[1]).includes(v)||N(x[2]).includes(v)).slice(0,6);return[t,f]}
$("q").oninput=()=>{const[t,f]=find($("q").value);$("sg").innerHTML=t.map(x=>`<button data-b="${x[1]}" data-t="${esc(x[0])}">Fish around <b>${esc(x[0])}</b></button>`).join("")+f.map(x=>`<a href="${x[0]}.html"><b>${esc(x[1])}</b> ${x[2]}</a>`).join("")||(N($("q").value).length>2?'<p class="s">I don\'t have that one. Try the next town over.</p>':"")};
$("q").onkeydown=e=>{if(e.key=="Enter"){const x=$("sg").querySelector("button,a");if(x){e.preventDefault();x.click()}}};
$("sg").onclick=e=>{const b=e.target.closest("button");if(b){$("q").value=b.dataset.t;$("sg").innerHTML="";$("q").blur();pick(+b.dataset.b,b.dataset.t)}};
const P=new URLSearchParams(location.search);if(P.has("b")&&B[+P.get("b")])pick(+P.get("b"),T.some(t=>t[0]==P.get("t"))?P.get("t"):P.get("n")&&P.get("n").replace(/[^\w .'-]/g,"").slice(0,40));
/* offline */
if("serviceWorker"in navigator&&window.caches){navigator.serviceWorker.register("sw.js").catch(()=>{});
 const mark=async()=>{const c=await caches.open("fish-all"),n=(await c.keys()).length;if(n>=F.length)$("sv").textContent="Saved on this phone. It opens with no signal now."};mark().catch(()=>{});
 $("save").onclick=async()=>{const b=$("save"),L=["./","data.js","fish.js","basins.svg","../site.css","../logo.webp","../favicon.png","manifest.json","../app/bc.woff2"].concat(F.flatMap(f=>[f[0]+".html"].concat(f[8]?["img/"+f[0]+".webp","img/"+f[0]+"-s.webp"]:[]))).concat(K.pl.flatMap(p=>["plates/"+p+".webp","plates/"+p+"-s.webp"]),["plates/count-blue.webp","plates/count-channel.webp","img/walleye-fin.webp","img/sauger-fin.webp","img/saugeye-fin.webp","what-did-i-catch.html"],K.kp);b.disabled=true;let n=0,bad=0;const c=await caches.open("fish-all");
  const q=L.slice(),run=async()=>{while(q.length){const u=q.shift();try{const r=await fetch(u,{cache:"no-cache"});if(r.ok)await c.put(new URL(u,location.href).href,r);else bad++}catch{bad++}n++;$("sv").textContent=`Saving ${n} of ${L.length}`}};
  await Promise.all([run(),run(),run(),run()]);$("sv").textContent=bad?`${bad} didn't save. Try again when you have a better signal.`:"Saved on this phone. It opens with no signal now. Add this page to your home screen so your phone keeps it.";b.disabled=false}}
else $("save").closest(".one").hidden=true;
})();
