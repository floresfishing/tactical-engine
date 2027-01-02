/* Pages you've opened still open with no signal, and the lake you pinned always does.
   Two boxes. site-N holds the last 160 things you opened and clears out the oldest. ff-pinned-v1 is the locker for your home lake. Nothing ages out of it, and it only changes when you pick a different lake or a fresher copy comes in.
   The web wins when there is one. If it hasn't answered in 4 seconds and there's a saved copy, you get the saved copy. Live wind and levels never come from here. */
const C="site-107",MAX=160,PIN="ff-pinned-v1",SLOW=4000;
addEventListener("install",()=>skipWaiting());
addEventListener("activate",e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C&&x!==PIN&&/^(site-|fishflores-)/.test(x)).map(x=>caches.delete(x)))).then(()=>clients.claim())));
/* fill the locker. All of it has to land before the old one is let go, so bad signal can't leave half a lake */
addEventListener("message",e=>{const d=e.data||{};if(!("pin" in d))return;const say=ok=>{if(e.ports[0])e.ports[0].postMessage({ok})};
  if(!d.pin){e.waitUntil(caches.delete(PIN));return}
  e.waitUntil((async()=>{const got=await Promise.all(d.pin.map(async u=>{const r=await fetch(u,{cache:"no-cache"});if(!r.ok)throw Error(u);return[u,r]})),c=await caches.open(PIN),want=new Set(d.pin.map(u=>new URL(u,location.origin).href));for(const[u,r]of got)await c.put(u,r);for(const k of await c.keys())if(!want.has(k.url))await c.delete(k);say(true)})().catch(()=>say(false)))});
const saved=async q=>{const nav=q.mode==="navigate";return await caches.match(q)||(nav?await caches.match(q,{ignoreSearch:true}):null)};
addEventListener("fetch",e=>{const u=new URL(e.request.url);
  if(e.request.method!=="GET"||u.origin!==location.origin||e.request.headers.has("range")||/\.(mp4|pdf|zip|xlsx|gpx|usr|kml|pmtiles)$/.test(u.pathname)||u.pathname.startsWith("/app/")&&e.request.mode==="navigate")return;
  const web=fetch(e.request).then(r=>{if(r.ok&&r.status===200){const k=r.clone();e.waitUntil(caches.open(C).then(async c=>{await c.put(e.request,k);const a=await c.keys();for(const x of a.slice(0,Math.max(0,a.length-MAX)))await c.delete(x)}).catch(()=>{}))}return r});
  e.respondWith(new Promise((ok,no)=>{let done=0;const give=r=>{if(!done){done=1;ok(r)}},t=setTimeout(()=>saved(e.request).then(h=>{if(h)give(h)}),SLOW);web.then(r=>{clearTimeout(t);give(r)},()=>{clearTimeout(t);saved(e.request).then(h=>give(h||Response.error()))})}))});
