/* The app's own music: a quiet minute that loops, made for this app: water from Ernesto's own video with a soft guitar behind it. Nobody else's song, so it can play here.
   Phones won't let any page make a sound before the first touch, so it tries at the door and otherwise comes in on that first touch.
   One button turns it off and the phone remembers. It stops when the app's put away, and it never loads on a phone that's saving data. */
const Music=(()=>{const b=document.getElementById("mu"),K="ff-music",AC=window.AudioContext||window.webkitAudioContext,VOL=.8,LOOP=64,IN=.12,FIRST=.27;
  if(!b||!AC)return{on:()=>false};b.hidden=false;
  let keep;try{keep=localStorage.getItem(K)}catch(_){}
  let want=keep!=="0"&&!(navigator.connection&&navigator.connection.saveData),cx,vol,src,buf,get;
  const save=()=>{try{localStorage.setItem(K,want?"1":"0")}catch(_){}},on=()=>!!(want&&src&&cx.state==="running"),
    face=()=>{const y=on();b.setAttribute("aria-pressed",y);b.setAttribute("aria-label",y?"Turn the music off":"Turn the music on")},
    load=()=>get||(get=fetch("music.mp3").then(r=>{if(!r.ok)throw 0;return r.arrayBuffer()}).catch(()=>{get=null})),
    /* "ambient" leaves a person's own music alone and stays quiet when the phone's on silent */
    open=()=>{if(cx)return;try{if(navigator.audioSession)navigator.audioSession.type="ambient"}catch(_){}cx=new AC;vol=cx.createGain();vol.gain.value=0;vol.connect(cx.destination);cx.onstatechange=lift},
    /* it comes up slow, over four seconds, whenever the phone finally lets it */
    lift=()=>{face();if(!on())return;const t=cx.currentTime;vol.gain.cancelScheduledValues(t);vol.gain.setValueAtTime(vol.gain.value,t);vol.gain.linearRampToValueAtTime(VOL,t+4)},
    begin=async()=>{if(!want||document.hidden)return;open();if(cx.state!=="running")cx.resume().catch(()=>{});
      if(!buf){const d=await load();if(!d||buf)return;try{buf=await new Promise((y,n)=>{const p=cx.decodeAudioData(d,y,n);if(p&&p.catch)p.catch(n)})}catch(_){return}}
      if(!src){src=cx.createBufferSource();src.buffer=buf;src.loop=true;src.loopStart=IN;src.loopEnd=IN+LOOP;src.connect(vol);src.start(0,FIRST);lift()}},
    hush=()=>{if(!cx)return;vol.gain.cancelScheduledValues(cx.currentTime);vol.gain.value=0;cx.suspend().then(face,face)},
    EV=["touchend","pointerup","click","keydown"],touch=e=>{if(b.contains(e.target))return;if(!want||on())return;begin()};
  for(const e of EV)addEventListener(e,touch,{capture:true,passive:true});
  b.onclick=()=>{want=!on();save();want?begin():hush();face()};
  document.addEventListener("visibilitychange",()=>{if(document.hidden)hush();else if(want&&src)begin()});
  /* the lake first, then the song */
  const door=()=>setTimeout(()=>{if(want){load();begin()}},900);document.readyState==="complete"?door():addEventListener("load",door);
  face();return{on,_:()=>({state:cx&&cx.state,vol:vol&&vol.gain.value,src:!!src,want,cx,node:vol})}})();
