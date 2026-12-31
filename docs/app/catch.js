/* What did I catch? A picture key: one question at a time, the way a field biologist does it. It ends on the fish, the marks to check, and whether you can keep it at this lake.
   Questions, fish and rules live in key.js. Nothing is saved and nothing asks where you are. */
const Catch=(()=>{const $=i=>document.getElementById(i),box=()=>$("catch").querySelector(".in"),a=n=>(/^[aeiou]/i.test(n)?"an ":"a ")+low(n);
let path=[],wait=null;
/* a rule row is [how many a day, length, note] */
const len=l=>({"no length limit":"any length"})[l]||l.replace(/^(\d+) inches/,"$1 inches or longer").replace(/^only 1 at /,"and only 1 of them ").replace(/^only 1 over/,"and only 1 of them over");
function verdict([d,l,n]){let m;const s=x=>`<p>${x}${n?" "+n:""}</p>`;
  if(m=/^slot (\d+) (\d+)$/.exec(l))return[`Not if it's ${m[1]} to ${m[2]} inches`,s(`That size goes back. You can keep ${d}, shorter or longer than that.`)];
  if(m=/^release (\d+) to (\d+) inches, only 1 over (\d+)$/.exec(l))return[`Not if it's ${m[1]} to ${m[2]} inches`,s(`That size goes back. You can keep ${d}, and only 1 of them over ${m[3]}.`)];
  if(m=/^only 1 (at|over) (.+)$/.exec(l))return[`Yes. Only 1 can be ${m[1]==="at"?m[2]:"over "+m[2]}`,s(cap(d)+".")];
  if(m=/^(\d+) inches(.*)$/.exec(l))return[`Yes, if it's ${m[1]} inches or longer`,s(`${cap(d)}${m[2]}.`)];
  return["Yes, any length",s(cap(d)+".")]}
function keep(f){const g=f.r,R=KRULE[L.s],S=KSTATE[g],sign=`<p class="s">${R?`Checked December ${L.src==="state"?28:22}, 2026. `:""}The sign at the ramp and ${LAW} win.</p>`;
  if(g==="law")return["Don't let it go",`<p>It's against the law to have a live one in Kansas or turn one loose. Kill it, then eat it or throw it in the trash.</p><p>If the state doesn't list them in this lake, they want to hear from you. <a href="https://www.ksoutdoors.gov/discover-learn/aquatic-invasive-species">Here's how to report it</a>.</p>`,2];
  if(g==="no"&&KSUN.includes(L.s)&&/bluegill|redear|green sunfish/i.test(f.n))return["Depends how long it is","<p>From 6 to 9 inches it goes back here. Over 9 inches you can keep 5 a day. Under 6 there's no limit.</p>"+sign,1];
  if(g==="no")return["Yes. No state limit",R?`<p>The state doesn't limit these at ${L.k}.</p>${sign}`:`<p>Whoever runs ${L.k} can set their own rule, so read the sign.</p>${sign}`];
  if(R){const r=R[g]||S,w=/ through December 31, 2026$/.test(r[1])&&new Date>=new Date(2027,0,1)?[S[0],S[1],"The longer length limit here came off January 1, 2027. "+S[2]]:r,v=verdict(w);return[v[0],v[1]+sign]}
  return["Read the sign first",`<p>${L.k} isn't on either of the state's lists. Statewide it's ${S[0]}, ${len(S[1])}, but whoever runs this lake can set their own rule.</p>${sign}`,1]}
const drawn="Drawings made with AI, then corrected against field guides.";
function credit(P){const C={},seen={};let d=0,n=0;for(const p of P){const c=KCRED[p.split("/").pop().replace(".webp","")];if(!c)d=1;else if(!seen[c[2]]){seen[c[2]]=1;n++;(C[c[0]+", "+c[1]]=C[c[0]+", "+c[1]]||[]).push(c)}}
  const T=Object.values(C).map(g=>g.map((c,i)=>`<a href="${c[2]}">${i?i+1:c[0]}</a>`).join(" and ")+", "+g[0][1]);return(n?`Photo${n>1?"s":""}: ${T.join(". ")}. Cropped. `:"")+(d?drawn:"")}
const back=()=>"";   // the Back button at the top of the screen steps through these
function step(id){const k=KEY[id];return`${back()}<h2>${k.q}</h2>${k.s?`<p>${k.s}</p>`:""}<div class="an${id==="start"?" g":k.a.length>2?" n3":""}">${k.a.map(x=>`<button data-to="${x[4]}"><img src="../${x[2]}" alt="${x[3]}" width="760" height="380"><span>${x[0]}${x[1]?`<small>${x[1]}</small>`:""}</span></button>`).join("")}</div><p class="s kc">${credit(k.a.map(x=>x[2]))}</p>`}
const others=()=>`${back()}<h2>One of these?</h2><p>Tap it to see where it lives and what the law says.</p><div class="an g">${KELSE.map(x=>`<a href="../fish/${x[0]}.html"><img src="../fish/img/${x[0]}-s.webp" alt="" width="240" height="160"><span>${x[1]}</span></a>`).join("")}</div><p>Still stumped? Take a picture of its whole side and one of the fin under the tail before you let it go.</p>${around()}<p class="s kc">Each fish's page says who took the photo.</p>`;
function fish(s){const f=KF[s],keyed=path.length>1,v=keep(f),inLake=f.k&&L.f.includes(f.k);
  const pic=f.p?`<div class="pl"><img src="../fish/plates/${s}.webp" alt="Drawing of ${a(f.n)} from the side" width="1600" height="800">${f.p.map((p,i)=>`<button class="pn" data-n="${i+1}" style="left:${p[0]}%;top:${p[1]}%" aria-label="${i+1}. ${p[2]}"><i>${i+1}</i></button>`).join("")}</div>`:`<div class="pl"><img class="ph" src="../fish/img/${s}.webp" alt="Photo of ${a(f.n)}" width="900" height="600"></div>`;
  return`${back()}<h2>${keyed?"That's "+a(f.n):f.n}</h2>${pic}<div class="kp k${v[2]||0}"><b>Can you keep it at ${L.k}?</b><p class="v">${v[0]}</p>${v[1]}<button class="lnk" data-lake>Not at ${L.k}? Change lake</button></div>
  <h3>${keyed?"Make sure":"How to tell"}</h3>${f.p?`<ol class="mk">${f.p.map((p,i)=>`<li data-n="${i+1}"><i>${i+1}</i><span>${p[2]}</span></li>`).join("")}</ol><p class="s">Tap a number to see where to look.</p>`:`<ul class="r">${f.m.map(x=>`<li>${x}</li>`).join("")}</ul>`}${f.x?`<p>${f.x}</p>`:""}
  <p class="kl"><a class="btn" href="../fish/${s}.html">More about this fish</a>${inLake?`<button class="btn sh" data-see="${f.k}">How ${L.k} stacks up</button>`:""}<button class="btn sh" data-send="${s}">Send this to somebody</button></p><p><button class="lnk" data-to="start">${keyed?"Start over":"Caught something else?"}</button></p><p class="s kc">${f.p?"Drawing made with AI, then corrected against field guides.":f.c}</p>`}
/* the newsletter signup, Beehiiv's own form. No signal: the plain link shows instead. */
const SIGN='<section class="sg"><h3>Know when something changes</h3><p>The site is for today. The email is for what changed: limits, water levels, and what the fish are about to do. Once a month, free.</p><div class="sgb"><a class="btn" href="https://floresfishing.beehiiv.com/">Get the newsletter</a></div></section>';
/* the note box, on the first screen and wherever you end up. ../tell.js sends it. */
const TELL='<form class="tell"><h3>Still dialing this in.</h3><p>Try it out and let me know what\'s missing, what looks off, or what would make it more useful.</p><label>Your note<textarea name="message" rows="3" maxlength="4000" required></textarea></label><label>Email or name, only if you want<input name="who" maxlength="120" autocomplete="email"></label><input class="hny" name="_honey" tabindex="-1" autocomplete="off" aria-hidden="true"><button class="btn">Send it</button><p class="ok" role="status"></p></form>';
function draw(){const c=path[path.length-1];box().innerHTML=(c==="else"?others():c[0]==="="?fish(c.slice(1)):step(c))+(c==="start"?'<p class="jr"><button class="btn sh" data-jr>Open my journal</button></p>':"")+(c==="start"||c==="else"||c[0]==="="?SIGN+TELL:"");box().scrollTop=0;
  const sb=box().querySelector(".sgb");if(sb){const f=document.createElement("iframe");f.title="Newsletter signup";f.setAttribute("sandbox","allow-scripts allow-forms allow-same-origin allow-popups");f.src="https://subscribe-forms.beehiiv.com/v3/forms/e8c8204e-b969-4e64-a59d-91cb78966f60?layout=slim";sb.prepend(f)}
  if(c[0]!=="="&&KEY[c])KEY[c].a.forEach(x=>(KEY[x[4]]||{a:[]}).a.forEach(y=>{new Image().src="../"+y[2]}))}
const go=c=>{if(c==="start")path=["start"];else if(path[path.length-1]!==c)path.push(c);draw();nav();box().focus({preventScroll:true})};
$("catch").addEventListener("click",e=>{if(e.target===$("catch"))return $("catch").close();const b=e.target.closest("[data-to],[data-n],[data-see],[data-lake],[data-send],[data-jr]");if(!b)return;const d=b.dataset;if("jr"in d)return Log.show();
  if(d.n){const on=b.classList.contains("on");box().querySelectorAll("[data-n]").forEach(x=>x.classList.toggle("on",!on&&x.dataset.n===d.n));return}
  if(d.to)return go(d.to);
  if(d.see){$("catch").close();setF(d.see);quiet(false);return}
  if("lake"in d){wait=path.slice();$("catch").close();$("pickb").click();return}
  if(d.send){const u=new URL("../fish/"+d.send+".html"+(KF[d.send].p?"#know":""),location.href).href;navigator.share?navigator.share({title:KF[d.send].n+": how to tell",url:u}).catch(()=>{}):navigator.clipboard&&navigator.clipboard.writeText(u).then(()=>b.textContent="Link copied")}});
/* picked another lake from the fish card: come back to the same card with that lake's rule */
$("lakes").addEventListener("close",()=>{if(!wait)return;const p=wait;wait=null;sheet("catch",()=>{path=p;draw()})});
return{deep:()=>path.length>1,back(){if(path.length<2)return false;path.pop();draw();return true},open(c){path=!c||c==="start"?["start"]:c[0]==="="?[c]:["start",c];draw()},has:c=>c in KEY||c[0]==="="&&c.slice(1)in KF,
/* every picture the key uses, questions first, so the phone can save them for a lake with no signal */
pics:()=>[...new Set(Object.values(KEY).flatMap(k=>k.a.map(x=>"../"+x[2])).concat(Object.keys(KF).map(s=>"../fish/"+(KF[s].p?"plates/":"img/")+s+".webp"),KELSE.map(x=>"../fish/img/"+x[0]+"-s.webp")))],
/* which question to open for what somebody typed: "blue or channel", "is this a saugeye" */
ask(t){const n=(...r)=>r.filter(x=>x.test(t)).length;return n(/blue/,/channel/)>1?"rays":n(/flathead/,/bullhead|channel|blue/)>1?"tail":n(/walleye/,/saugeye/,/sauger/)>1?"blotch":n(/white bass|sand ?bass/,/wiper/,/strip(?:er|ed)/,/white perch/)>1?"fins":n(/large ?mouth/,/small ?mouth/,/spotted|kentucky/)>1?"jaw":/crappie/.test(t)&&n(/black/,/white/)>1?"spines":n(/bluegill/,/redear/,/longear/,/green sunfish/)>1?"mouth":""},
near:{wal:"blotch",blu:"rays",chn:"rays",flt:"tail",lmb:"jaw",smb:"jaw",crp:"spines",wht:"fins",blg:"mouth"}}})();
