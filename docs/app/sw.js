/* Opens with no signal. Shows the saved copy at once, then refreshes it for next time. Weather and levels are never answered from here. */
const C="ff-2",F=["./","app.js","lakes.js","fish.js","bc.woff2","manifest.json",...["lake-fort-scott","milford","wilson","melvern","big-hill","perry"].map(x=>"d-"+x+".png")];
addEventListener("install",e=>e.waitUntil(caches.open(C).then(c=>c.addAll(F)).then(()=>skipWaiting())));
addEventListener("activate",e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))).then(()=>clients.claim())));
addEventListener("fetch",e=>{const u=new URL(e.request.url);if(e.request.method!=="GET"||u.origin!==location.origin)return;e.respondWith(caches.open(C).then(async c=>{const k=e.request.mode==="navigate"?"./":e.request,h=await c.match(k),n=fetch(e.request).then(r=>{if(r.ok)c.put(k,r.clone());return r});if(h){e.waitUntil(n.catch(()=>{}));return h}return n}))});
