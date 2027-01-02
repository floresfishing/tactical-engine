/* Ask it like you'd ask a buddy: "calm lake for crappie near Emporia Saturday".
   This is plain word matching that runs on your phone. No AI service reads it and nothing you type gets sent anywhere.
   read(text, towns, lakes, now) gives back what it understood: fish, bank or boat, the day, the town, how far, or one lake. */
window.Ask=(()=>{const clean=s=>s.toLowerCase().replace(/['\u2019]/g,"").replace(/[^a-z0-9 ]/g," ").replace(/\s+/g," ").trim();
const FISH=[["wht",/\b(white bass|whites|whitebass|wipers?|stripers?|sand ?bass)\b/],["crp",/\b(crappies?|slabs?|specks?)\b/],["cat",/\b(cats?|catfish|channels?|blue ?cats?|flatheads?)\b/],["wal",/\b(walleyes?|saugeyes?|saugers?|eyes)\b/],["bass",/\b(bass|largemouths?|smallmouths?|smallies|lmb|bucketmouths?)\b/]];
const DAYS=["sunday","monday","tuesday","wednesday","thursday","friday","saturday"],ymd=d=>d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0");
const LITTLE=new Set("a an the is it its be will to go going fish fishing for from on at in of and or my me i we can could should would where what when which whats wheres how any some good best better great nice place places spot spots lake lakes water reservoir pond near around by close closest nearby within under miles mile mi hour hours drive away out today tomorrow tonight morning afternoon evening weekend this next day calm calmest wind windy flat least less low not too no with that has have bank shore shoreline dock pier land kayak kayaking boat boating canoe jon paddle paddling take kid kids son daughter wife dad mom family launch ramp right now show find tell like want wanna gonna biting catch catching get there here kansas ks start look first".split(" "));
function read(text,towns,lakes,now){let t=" "+clean(text)+" ";const o={f:"",h:"",d:"",w:null,x:null,mi:0,me:false,n:0};
  for(const[k,r]of FISH)if(r.test(t)){o.f=k;o.n++;t=t.replace(new RegExp(r.source,"g")," ");break}
  if(/\b(bank|shore|shoreline|dock|pier|from land|on foot)\b/.test(t)){o.h="bank";o.n++}else if(/\b(kayak\w*|boat\w*|canoe|jon|paddl\w*)\b/.test(t)){o.h="boat";o.n++}
  const D=new Date(now);let k=DAYS.findIndex(d=>new RegExp("\\b("+d+"|"+d.slice(0,3)+"|"+d.slice(0,4)+"|thurs)s?\\b".replace("|thurs",d==="thursday"?"|thurs":"")).test(t));
  if(k<0&&/\bweekend\b/.test(t))k=D.getDay()===0?0:6;
  if(/\btomorrow\b/.test(t)){D.setDate(D.getDate()+1);o.d=ymd(D);o.n++}else if(/\b(today|tonight|right now|this (morning|afternoon|evening))\b/.test(t)){o.d=ymd(D);o.n++}else if(k>=0){D.setDate(D.getDate()+((k-D.getDay()+7)%7));o.d=ymd(D);o.n++}
  const m=/\b(\d{1,3}) ?(miles?|mi)\b/.exec(t),h=/\b(an?|one|two|1|2|half an?) ?hours?\b/.exec(t);if(m)o.mi=Math.min(200,+m[1]);else if(h)o.mi=/half/.test(h[1])?25:/two|2/.test(h[1])?100:50;if(o.mi)o.n++;
  o.calm=/\b(calm\w*|windy?|flat|least wind)\b/.test(t)?1:0;o.n+=o.calm;if(/\b(near me|around me|close to me|by me|nearby|around here|near here)\b/.test(t)){o.me=true;o.n++}
  for(const d of DAYS)t=t.replace(new RegExp("\\b("+d+"|"+d.slice(0,3)+"|"+(d==="thursday"?"thurs|":"")+d.slice(0,4)+")s?\\b","g")," ");
  /* a town: the longest one they said. After near, around, by, from or in counts first, so "fall fishing near Park" still works */
  let best=null;for(const w of towns){const c=clean(w[0]),i=t.indexOf(" "+c+" ");if(i<0)continue;const pre=/\b(near|around|by|from|in|close to|outside|of)\s*$/.test(t.slice(0,i+1)),lk=/^ (lake|reservoir|river|creek|city lake)\b/.test(t.slice(i+c.length+1));if(!pre&&(LITTLE.has(c)||c.length<4))continue;const v=(pre?100:0)+c.length-(lk?60:0);if(!best||v>best.v)best={v,w,c,i,pre,lk}}
  /* or one lake by name */
  let lake=null;for(const x of lakes){if(!x.ks||x.k===4)continue;const c=clean(x.n).replace(/\b(lake|reservoir|city|state|fishing|county)\b/g," ").replace(/\s+/g," ").trim();if(c.length<4||LITTLE.has(c)||!t.includes(" "+c+" "))continue;const v=c.length+(x.s?3:0)+(x.k===0?6:0)+(new RegExp(" (lake )?"+c+" (lake|reservoir)").test(t)?4:0);if(!lake||v>lake.v)lake={v,x,c}}
  if(lake&&(!best||!best.pre||best.lk)&&!(best&&lake.x.k!==0&&!best.lk)){o.x=lake.x}else if(best)o.w=best.w;
  const left=t.trim().split(" ").filter(w=>w&&!LITTLE.has(w)&&!/^\d+$/.test(w)&&!(o.w&&best.c.split(" ").includes(w))&&!(o.x&&(clean(o.x.n).includes(w)||lake.c.includes(w))));o.left=left;
  return o}
return{read,clean}})();
