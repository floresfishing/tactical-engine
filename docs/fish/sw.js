/* Pages from the network first, then from the phone if the signal is gone or slow. Pictures from the phone first. */
const C="fish-5";
self.addEventListener("install",e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(["./","data.js","fish.js","basins.svg","../site.css","../logo.webp","../app/bc.woff2"])).then(()=>self.skipWaiting()))});
self.addEventListener("activate",e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>/^fish-\d/.test(x)&&x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim()))});
self.addEventListener("fetch",e=>{const u=new URL(e.request.url);if(e.request.method!=="GET"||u.origin!==location.origin||e.request.cache==="no-cache")return;
 const any=()=>caches.match(e.request,{ignoreSearch:true,ignoreVary:true}),keep=r=>{if(r.ok&&r.status===200){const k=r.clone();caches.open(C).then(c=>c.put(e.request,k)).catch(()=>{})}return r};
 if(/\.(webp|woff2|jpg|png)$/.test(u.pathname))e.respondWith(any().then(h=>h||fetch(e.request).then(keep)));
 else e.respondWith((async()=>{const net=fetch(e.request).then(keep),h=await any();if(!h)return net.catch(()=>caches.match("./",{ignoreSearch:true}));return Promise.race([net.catch(()=>h),new Promise(r=>setTimeout(()=>r(h),2500))])})())});
