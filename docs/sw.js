/* Pages you've opened still open with no signal. The web always wins when there is one. Live wind and levels are never answered from here. */
const C="site-102",MAX=160;
addEventListener("install",()=>skipWaiting());
addEventListener("activate",e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C&&/^(site-|fishflores-)/.test(x)).map(x=>caches.delete(x)))).then(()=>clients.claim())));
addEventListener("fetch",e=>{const u=new URL(e.request.url);
  if(e.request.method!=="GET"||u.origin!==location.origin||e.request.headers.has("range")||/\.(mp4|pdf|zip|xlsx|gpx|usr|kml)$/.test(u.pathname))return;
  e.respondWith(fetch(e.request).then(r=>{if(r.ok&&r.status===200){const k=r.clone();e.waitUntil(caches.open(C).then(async c=>{await c.put(e.request,k);const a=await c.keys();for(const x of a.slice(0,Math.max(0,a.length-MAX)))await c.delete(x)}).catch(()=>{}))}return r}).catch(()=>caches.match(e.request).then(h=>h||Response.error())))});
