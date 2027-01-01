/* Small helpers every page shares: the offline helper, your pinned lake, Share, the count down to 60, and plain counts for Clarity.
   Your pinned lake stays on your phone. Clarity gets the kind of page, the state, and which button got tapped. Never a name, an email or what you typed. */
(()=>{
  const $=(s,r=document)=>r.querySelector(s),KEY="ff.homeLake";
  const cl=(...a)=>{if(typeof window.clarity==="function")try{window.clarity(...a)}catch(_){}};
  const mine=()=>{try{return JSON.parse(localStorage.getItem(KEY)||"null")}catch(_){return null}};
  const keep=v=>{try{v?localStorage.setItem(KEY,JSON.stringify(v)):localStorage.removeItem(KEY);return true}catch(_){return false}};
  if("serviceWorker" in navigator)addEventListener("load",()=>navigator.serviceWorker.register("/sw.js").catch(()=>{}));

  /* pin and share */
  const row=$(".ps"),pin=$("[data-pin]"),here=row&&row.dataset.p?{p:row.dataset.p,n:row.dataset.n,s:row.dataset.s,c:JSON.parse(row.dataset.c)}:null;
  const label=()=>{const on=!!here&&(mine()||{}).p===here.p;pin.textContent=on?"Home lake. Tap to unpin":"Pin as my home lake";pin.setAttribute("aria-pressed",on)};
  if(pin){label();pin.onclick=()=>{const on=(mine()||{}).p===here.p;if(!keep(on?null:here)){pin.textContent="Your browser won't let me save that";return}label();if(!on)cl("event","lake_pinned");cl("set","has_pinned_lake",on?"false":"true")}}
  const sh=$("[data-share]");
  if(sh)sh.onclick=async()=>{const u=(($('link[rel="canonical"]')||{}).href||location.href),t=here?here.n:document.title,w=($(".rn .wn b")||$("#wn")||{}).textContent||"",say=here?t+"."+(/mph/.test(w)?" "+w.replace(/ right now$/,"")+" right now.":/^No wind/.test(w)?" No wind right now.":"")+" You in?":"";
    try{if(navigator.share)await navigator.share(say?{text:say,url:u}:{title:t,url:u});else{await navigator.clipboard.writeText(say?say+" "+u:u);sh.textContent="Link copied";setTimeout(()=>sh.textContent="Share",2500)}cl("event","lake_shared")}catch(x){if(!x||x.name!=="AbortError"){sh.textContent="Couldn't share it. Copy the address up top";setTimeout(()=>sh.textContent="Share",4000)}}};

  /* your pinned lake on the front page is docs/today.js */

  /* put it on the home screen. A phone's browser can only do that from the real browser. Facebook, Instagram and TikTok open links in a window of their own that can't */
  const A=navigator.userAgent,ios=/iPhone|iPad|iPod/.test(A)||(/Mac/.test(A)&&navigator.maxTouchPoints>1),droid=/Android/.test(A),box=/FBAN|FBAV|FB_IAB|Messenger|Instagram|musical_ly|BytedanceWebview|TikTok|Snapchat/i.exec(A),app=matchMedia("(display-mode:standalone)").matches||navigator.standalone===true,ins=$("#ins");let ask=null;
  cl("set","home_screen",app?"true":"false");
  if(ins&&!app&&(ios||droid)){const b=$("button",ins),st=$("ol",ins),no=$(".no",ins),off=()=>{try{return Date.now()-(+localStorage.getItem("ff.ins")||0)<2592e6}catch(_){return false}},li=a=>{st.innerHTML=a.map(x=>"<li>"+x+"</li>").join("");st.hidden=false},nm=box&&(/Instagram/i.test(box[0])?"Instagram":/TikTok|musical|Byte/i.test(box[0])?"TikTok":/Snap/i.test(box[0])?"Snapchat":"Facebook");
    if(!off()){ins.hidden=false;
      if(box){ins.className="in2";$("span",ins).textContent="You're inside "+nm+"'s own window, and it can't save to your home screen. Your regular browser can.";b.textContent="Show me how"}
      b.onclick=async()=>{cl("event","home_screen_tap");
        if(box){li(["Tap the three dots in the corner of this window.","Tap Open in browser. It might say external browser, Safari or Chrome.","Tap Add it here once you're there."]);return}
        if(ask){const a=ask;ask=null;a.prompt();const r=await a.userChoice.catch(()=>({}));if(r.outcome==="accepted"){ins.hidden=true;cl("event","home_screen_added")}return}
        li(ios?["Tap Share, the square with an arrow pointing up. On some iPhones it's behind the three dots by the address.","Scroll down and tap Add to Home Screen. Then tap Add.","Open it from the new icon and pick your lake one time. It remembers after that."]:["Tap the three dots at the top of your browser.","Tap Add to home screen, then Install.","Open it from the new icon. It opens right to your lake."])};
      no.onclick=()=>{ins.hidden=true;try{localStorage.setItem("ff.ins",Date.now())}catch(_){}}}}
  addEventListener("beforeinstallprompt",e=>{e.preventDefault();ask=e});addEventListener("appinstalled",()=>{if(ins)ins.hidden=true;cl("event","home_screen_added")});
  if(app&&ins&&!mine()){const s=$(".hm .sub");if(s)s.textContent="Type your lake, open it, and tap Make this my lake. After that it opens right to it."}

  /* typing opens the long lists, so a match is never hidden in a fold */
  const q=$("#q"),F=document.querySelectorAll("main details.all");if(q&&F.length)q.addEventListener("input",()=>F.forEach(d=>d.open=!!q.value.trim()));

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
