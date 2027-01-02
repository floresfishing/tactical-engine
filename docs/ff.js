/* Small helpers every page shares: the offline helper, your pinned lake, Share, the count down to 60, and plain counts for Clarity.
   Your pinned lake stays on your phone. Clarity gets the kind of page, the state, and which button got tapped. Never a name, an email or what you typed. */
(()=>{
  const $=(s,r=document)=>r.querySelector(s),KEY="ff.homeLake",CSS=(($("link[href*='site.css']")||{}).href||"/site.css").replace(location.origin,""),VER=CSS.split("=")[1]||"0";
  const cl=(...a)=>{if(typeof window.clarity==="function")try{window.clarity(...a)}catch(_){}};
  const mine=()=>{try{return JSON.parse(localStorage.getItem(KEY)||"null")}catch(_){return null}};
  const keep=v=>{try{v?localStorage.setItem(KEY,JSON.stringify(v)):localStorage.removeItem(KEY);return true}catch(_){return false}};
  if("serviceWorker" in navigator)addEventListener("load",()=>navigator.serviceWorker.register("/sw.js").then(()=>locker()).catch(()=>{}));
  /* the locker: everything your lake needs to open at a ramp with no signal, kept apart from the pages that get cleared out. Fresh copies go in at most every six hours */
  const LK="ff.locker",locker=async()=>{const m=mine(),w=await navigator.serviceWorker.ready;if(!w.active)return;if(!m){w.active.postMessage({pin:null});return}
    let o={};try{o=JSON.parse(localStorage.getItem(LK)||"{}")}catch(_){}if(o.p===m.p&&Date.now()-o.t<216e5&&o.v===VER)return;
    const sl=/^(?:lakes\/([\w-]+)\.html|app\/\?lake=([\w-]+))$/.exec(m.p||""),k=sl&&(sl[1]||sl[2]),U=["/",CSS,"/ff.js","/today.js","/launch.js","/ask.js","/res.js","/brief.js","/warn.js","/live.js","/all.js","/ask/pts.js","/near.js","/app/lakes.js","/app/fish.js","/find.js","/tell.js","/logo.webp","/favicon.png","/icon-180.png","/icon-192.png","/manifest.json"];
    if(k)U.push("/maps/img/"+k+".webp");if(sl&&sl[1])U.push("/lakes/"+k+".html","/lake.js","/lakes/img/"+k+".webp","/lakes/img/"+k+"-depth-map.webp");if(/^temp\//.test(m.p||""))U.push("/"+m.p,"/now.js");
    const ch=new MessageChannel;ch.port1.onmessage=e=>{if(e.data&&e.data.ok)try{localStorage.setItem(LK,JSON.stringify({p:m.p,t:Date.now(),v:VER}));dispatchEvent(new Event("ff:locked"))}catch(_){}};w.active.postMessage({pin:U},[ch.port2])};
  addEventListener("ff:pinned",()=>{if("serviceWorker" in navigator)locker().catch(()=>{})});

  /* pin and share */
  const row=$(".ps"),pin=$("[data-pin]"),here=row&&row.dataset.p?{p:row.dataset.p,n:row.dataset.n,s:row.dataset.s,c:JSON.parse(row.dataset.c)}:null;
  const label=()=>{const on=!!here&&(mine()||{}).p===here.p;pin.textContent=on?"Home lake. Tap to unpin":"Pin as my home lake";pin.setAttribute("aria-pressed",on)};
  if(pin){label();pin.onclick=()=>{const on=(mine()||{}).p===here.p;if(!keep(on?null:here)){pin.textContent="Your browser won't let me save that";return}label();if(!on)cl("event","lake_pinned");dispatchEvent(new Event("ff:pinned"));cl("set","has_pinned_lake",on?"false":"true")}}
  const sh=$("[data-share]");
  if(sh)sh.onclick=async()=>{if(window.Brief&&Brief.ready){cl("event","lake_shared");return Brief.send(sh,"Share")}const u=(($('link[rel="canonical"]')||{}).href||location.href),t=here?here.n:document.title,w=($(".rn .wn b")||$("#wn")||{}).textContent||"",say=here?t+"."+(/mph/.test(w)?" "+w.replace(/ right now$/,"")+" right now.":/^No wind/.test(w)?" No wind right now.":"")+" You in?":"";
    try{if(navigator.share)await navigator.share(say?{text:say,url:u}:{title:t,url:u});else{await navigator.clipboard.writeText(say?say+" "+u:u);sh.textContent="Link copied";setTimeout(()=>sh.textContent="Share",2500)}cl("event","lake_shared")}catch(x){if(!x||x.name!=="AbortError"){sh.textContent="Couldn't share it. Copy the address up top";setTimeout(()=>sh.textContent="Share",4000)}}};

  /* your pinned lake on the front page is docs/today.js */

  /* Put FishFlores on your phone. Three kinds of phone, one quiet card on the front page and under your pinned lake. Nothing ever opens by itself.
     Android can add it in one tap. An iPhone needs two taps in its own Share menu, so a sheet shows them. Facebook, Instagram, TikTok and Snapchat open links in a window of their own that can't save anything, so those people get the way out. Already added? It never shows. */
  const A=navigator.userAgent,ios=/iPhone|iPad|iPod/.test(A)||(/Mac/.test(A)&&navigator.maxTouchPoints>1),droid=/Android/.test(A),box=/FBAN|FBAV|FB_IAB|Messenger|Instagram|musical_ly|BytedanceWebview|TikTok|Snapchat/i.exec(A),app=matchMedia("(display-mode:standalone)").matches||navigator.standalone===true,ins=$("#ins"),WAIT=14*864e5;let ask=null;
  cl("set","home_screen",app?"true":"false");
  const nm=box&&(/Instagram/i.test(box[0])?"Instagram":/TikTok|musical|Byte/i.test(box[0])?"TikTok":/Snap/i.test(box[0])?"Snapchat":"Facebook"),real=ios?"Safari":"Chrome";
  const sheet=()=>{let d=document.getElementById("iss");if(!d){d=document.createElement("dialog");d.id="iss";d.setAttribute("aria-labelledby","isst");document.body.append(d);d.addEventListener("click",e=>{if(e.target===d||e.target.closest("[data-x]"))d.close()})}
    const S='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15V3M8 6.500 12 3l4 3.500M7 10H5v11h14V10h-2"/></svg>',P='<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="4" width="16" height="16" rx="4"/><path d="M12 8.500v7M8.500 12h7"/></svg>',O='<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="5.500" cy="12" r="1.300"/><circle cx="12" cy="12" r="1.300"/><circle cx="18.500" cy="12" r="1.300"/></svg>',B='<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="m15.500 8.500-2 5-5 2 2-5z"/></svg>';
    const st=box?[[O,"Tap the three dots","They're in the corner of this "+nm+" window."],[B,"Tap Open in "+real,"It might say Open in browser or Open in external browser. Then tap Put it on my phone there."]]:ios?[[S,"Tap Share","It's the square with the arrow. If you don't see it, tap the three dots by the address first."],[P,"Tap Add to Home Screen","Scroll down a little to find it, then tap Add."]]:[[O,"Tap the three dots","They're at the top of your browser."],[P,"Tap Add to home screen","It might say Install app. Then tap Install."]];
    d.innerHTML='<div><h2 id="isst">'+(box?"Open it in "+real+" first":"Two taps and it's on your phone")+"</h2>"+(box?"<p>"+nm+"'s window can't save to your home screen. Your regular browser can.</p>":"")+"<ol>"+st.map(x=>"<li>"+x[0]+"<span><b>"+x[1]+"</b>"+x[2]+"</span></li>").join("")+"</ol>"+(box?'<button type="button" class="btn" data-copy>Copy the link</button>':"")+'<button type="button" class="btn q" data-x>'+(box?"Not now":"Got it")+"</button></div>";
    const c=$("[data-copy]",d);if(c)c.onclick=async()=>{cl("event","install_inapp_copy");const u=location.origin+"/";try{await navigator.clipboard.writeText(u);c.textContent="Copied. Paste it in "+real}catch(_){const t=document.createElement("textarea");t.value=u;d.append(t);t.select();let ok=false;try{ok=document.execCommand("copy")}catch(_){}t.remove();c.textContent=ok?"Copied. Paste it in "+real:"Type fishflores.com in "+real}};
    cl("event","install_sheet_open");d.showModal()};
  if(ins&&!app&&(ios||droid)){const b=$("button",ins),off=()=>{try{return Date.now()-(+localStorage.getItem("ff.ins")||0)<WAIT}catch(_){return false}};
    if(!off()){ins.hidden=false;if(box)$("span",ins).textContent="You're inside "+nm+"'s window, and it can't save anything. Here's the quick way out.";
      b.onclick=async()=>{if(ask&&!box){const a=ask;ask=null;a.prompt();const r=await a.userChoice.catch(()=>({}));if(r.outcome==="accepted"){ins.hidden=true;cl("event","install_prompt_accepted")}return}sheet()};
      $(".no",ins).onclick=()=>{ins.hidden=true;try{localStorage.setItem("ff.ins",Date.now())}catch(_){}}}}
  addEventListener("beforeinstallprompt",e=>{e.preventDefault();ask=e});addEventListener("appinstalled",()=>{if(ins)ins.hidden=true});
  if(app&&ins&&!mine()){const s=$(".hm .sub");if(s)s.textContent="Type your lake, open it, and tap Make this my lake. After that it opens right to it."}

  /* typing opens the long lists, so a match is never hidden in a fold */
  const q=$("#q"),F=document.querySelectorAll("main details.all,main details.st");if(q&&F.length)q.addEventListener("input",()=>F.forEach(d=>d.open=!!q.value.trim()));

  /* days until it's normally 60. These are 30 year averages, so it always says normally */
  const D=864e5,now=new Date(),t0=Date.UTC(now.getFullYear(),now.getMonth(),now.getDate()),at=(s,y)=>Date.UTC(y,+s.slice(0,2)-1,+s.slice(3)),say=s=>new Date(at(s,2027)).toLocaleDateString("en-US",{month:"short",day:"numeric",timeZone:"UTC"});
  document.querySelectorAll("[data-d60]").forEach(e=>{const a=e.dataset.d60,b=e.dataset.d65,y=now.getFullYear(),d=Math.round((at(a,at(a,y)>=t0?y:y+1)-t0)/D),win=b&&at(a,y)<=t0&&t0<=at(b,y),li=e.tagName==="LI";let w;
    if(win)w=li?"in the 60 to 65° window":"It's normally between 60 and 65° right now.";
    else if(d===0)w=li?"60° today":"Today is the day it normally hits 60°.";
    else if(d>240)w=li?"60° "+say(a):"Past 60° for this year. Next time is normally about "+say(a)+".";
    else w=li?"60° in "+d+(d===1?" day":" days"):"Normally hits 60° in "+d+(d===1?" day":" days")+", about "+say(a)+".";
    if(li){const s=document.createElement("span");s.textContent=w;e.append(s)}else e.textContent=w});

  /* counts */
  const P=location.pathname.replace(/^\//,""),f=P.split("/")[0],slug=s=>s.toLowerCase().replace(/[^a-z]+/g,"-").replace(/^-|-$/g,""),m=/^temp\/crappie-spawn-([a-z-]+)\.html/.exec(P);
  cl("set","page_type",document.title.startsWith("Page not found")?"404":P===""||P==="index.html"?"home":f==="temp"?(m?"temp_state":/^temp\/(index\.html)?$/.test(P)?"temp_hub":"temp_lake"):f==="gear.html"?"gear":f.replace(".html",""));
  cl("set","has_pinned_lake",mine()?"true":"false");const st=m?m[1]:here&&slug(here.s);if(st)cl("set","state",st);
  addEventListener("click",e=>{const a=e.target.closest&&e.target.closest("[data-track]");if(!a)return;const k=a.dataset.track;if(k==="amazon")cl("set","last_asin",a.dataset.asin||"unknown");cl("event",k+"_click")},true);
  /* the email box is Beehiiv's own. A tap in it is all I can see from here */
  let once=0;addEventListener("blur",()=>setTimeout(()=>{const i=document.activeElement;if(!once&&i&&i.tagName==="IFRAME"&&/beehiiv/.test(i.src)){once=1;cl("event","beehiiv_click")}},0));

  /* the address is put together on the tap, so the bots that collect addresses don't get it */
  const mail=e=>{const a=e.target.closest&&e.target.closest("[data-partner]");if(a)a.href="mailto:"+["floresfishing3","gmail.com"].join("@")+"?subject=FishFlores%20Local%20Sponsor"};
  addEventListener("pointerdown",mail,true);addEventListener("keydown",mail,true);
})();
