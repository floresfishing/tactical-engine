/* The map on /maps/. Every dot is a lake somebody ran sonar on. Zoom in and the dot turns into the bottom.
   The ground is the U.S. Geological Survey's own map and airphotos. The bottoms are ours, drawn from the surveys (tools/atlas_data.py). Leaflet does the dragging and pinching, from our own copy. */
(()=>{const E=document.getElementById("am"),A=window.ATLAS,LL=window.LakeList;if(!E||!A||!window.L||!LL)return;
const calm=matchMedia("(prefers-reduced-motion:reduce)").matches,KS=L.latLngBounds([36.95,-102.1],[40.05,-94.55]),EAST=L.latLngBounds([36.98,-99.3],[40.02,-94.58]),narrow=innerWidth<700;
const m=L.map(E,{zoomControl:false,attributionControl:false,preferCanvas:true,minZoom:5,maxZoom:16,zoomSnap:.25,maxBounds:KS.pad(.35),maxBoundsViscosity:.7,zoomAnimation:!calm,fadeAnimation:!calm});
m.fitBounds(narrow?EAST:KS,{padding:narrow?[6,6]:[14,14],animate:false});const Z0=m.getZoom();
L.control.zoom({position:"topright"}).addTo(m);L.control.attribution({prefix:false,position:"bottomleft"}).addAttribution("USGS. Sonar: KU and KDWP").addTo(m);
const T="https://basemap.nationalmap.gov/arcgis/rest/services/",opt={maxNativeZoom:16,maxZoom:16};
L.tileLayer(T+"USGSImageryOnly/MapServer/tile/{z}/{y}/{x}",{...opt,className:"air"}).addTo(m);
L.polyline(A.ks,{color:"#8fa6c2",weight:1.2,opacity:.55,interactive:false}).addTo(m);
const ramp=ft=>ft>=50?"#6b62d9":ft>=35?"#3f7fd6":ft>=22?"#42aac6":ft>=12?"#7ecbba":"#f3cc80",by={};
let sel=null;const R=z=>Math.max(.75,(z-6)*.34+.8);
/* little ones on top so you can still tap them */
for(const l of LL.L){const a=A.box[l.s],o=by[l.s]={l,b:L.latLngBounds([a[1],a[0]],[a[3],a[2]])};o.d=L.circleMarker([l.la,l.lo],{radius:5,weight:1.5,color:"#06101E",fillColor:ramp(l.ft),fillOpacity:.95}).addTo(m).on("click",()=>pick(l.s,1));o.d.bindTooltip(l.n,{direction:"top",className:"tt",offset:[0,-6]})}
const names=L.layerGroup().addTo(m);
function paint(){const z=m.getZoom(),v=m.getBounds().pad(.15),used=[];names.clearLayers();
  for(const k in by){const o=by[k],r=Math.min(15,(3.2+Math.sqrt(o.l.ac)/22)*R(z)*.8),px=(o.b.getEast()-o.b.getWest())*256*2**z/360,show=px>46&&v.intersects(o.b);
    if(show&&!o.i)o.i=L.imageOverlay("o/"+k+".webp",o.b,{opacity:.96,className:"bt",interactive:true,alt:"The bottom of "+o.l.n}).addTo(m).on("click",()=>pick(k,0));else if(!show&&o.i){o.i.remove();o.i=null}
    o.d.setStyle({radius:show?0:k===sel?r+3:r,opacity:show?0:1,fillOpacity:show?0:.95,color:k===sel?"#fff":"#06101E",weight:k===sel?2.5:1.5});o.on=show}
  /* names where there's room: big lakes first */
  for(const k of Object.keys(by).sort((a,b)=>(b===sel)-(a===sel)||by[b].l.ac-by[a].l.ac)){const o=by[k];if(!v.contains(o.d.getLatLng()))continue;if(z<7.4&&o.l.ac<4500&&k!==sel)continue;if(z<8.6&&o.l.ac<300&&k!==sel)continue;if(z<12.6&&!o.on&&o.l.ac<120&&k!==sel)continue;const p=m.latLngToContainerPoint(o.on?[o.b.getNorth(),o.l.lo]:o.d.getLatLng()),w=o.l.n.length*3.3+6,y=p.y+(o.on?-9:o.d.getRadius()+9);if(used.some(u=>Math.abs(u[0]-p.x)<u[2]+w&&Math.abs(u[1]-y)<15))continue;used.push([p.x,y,w]);
    L.marker(o.on?[o.b.getNorth(),o.l.lo]:o.d.getLatLng(),{interactive:false,keyboard:false,icon:L.divIcon({className:"ln"+(k===sel?" on":""),html:`<b style="top:${o.on?-18:o.d.getRadius()+1}px">${o.l.n.replace(/ Lake$/,"")}</b>`,iconSize:[0,0]})}).addTo(names)}
  for(const[n,la,lo]of A.towns){const p=m.latLngToContainerPoint([la,lo]),w=n.length*3+8;if(used.some(u=>Math.abs(u[0]-p.x)<u[2]+w&&Math.abs(u[1]-p.y)<17))continue;used.push([p.x,p.y,w]);L.marker([la,lo],{interactive:false,keyboard:false,icon:L.divIcon({className:"tn",html:`<b>${n}</b>`,iconSize:[0,0]})}).addTo(names)}}
const C=document.getElementById("amc");
function pick(k,fly){sel=k;const o=by[k],l=o.l;C.hidden=false;C.innerHTML=`<img src="img/${k}.webp" alt="" width="72" height="72"><div><b></b><span>${l.ft} feet at the deepest, ${l.avg} on average</span></div><p class="go"><a class="btn" href="../app/?lake=${k}&map">Depth map</a><a class="btn q" href="/?lake=${k}">When to launch</a></p><button type="button" aria-label="Close">&times;</button>`;C.querySelector("b").textContent=l.n;C.querySelector("button").onclick=()=>{C.hidden=true;sel=null;paint()};
  if(typeof window.clarity==="function")try{window.clarity("event","atlas_lake")}catch(_){}
  if(fly){const pad={paddingTopLeft:[24,34],paddingBottomRight:[24,C.offsetHeight+26],maxZoom:15};calm?m.fitBounds(o.b,pad):m.flyToBounds(o.b,{...pad,duration:1.1})}else paint()}
let home=true,hold=false;const back=document.getElementById("amb");
m.on("moveend zoomend",()=>{paint();const z=m.getZoom();home=z<=Z0+.3;back.hidden=home;if(hold)return;if(home)LL.only(null);else{const v=m.getBounds();LL.only(new Set(LL.L.filter(l=>v.contains([l.la,l.lo])||by[l.s].b.intersects(v)&&by[l.s].on).map(l=>l.s)))}});
addEventListener("ff:show",e=>{E.parentNode.scrollIntoView({behavior:calm?"auto":"smooth",block:"center"});pick(e.detail,1)});
const all=()=>m.fitBounds(narrow?EAST:KS,{padding:narrow?[6,6]:[14,14],animate:!calm});back.onclick=()=>{C.hidden=true;sel=null;all()};
paint();
LL.on((rows,searching,l)=>{if(l){if(l.li.classList.contains("on")&&innerWidth>=900){hold=true;pick(l.s,1);setTimeout(()=>{hold=false},1400)}return}
  if(searching&&rows.length&&rows.length<7){hold=true;const b=rows.reduce((a,x)=>a.extend(by[x.s].b),L.latLngBounds([]));m.fitBounds(b,{padding:[40,40],maxZoom:13,animate:!calm});setTimeout(()=>{hold=false},900)}
  if(LL.me()&&!pin){pin=L.circleMarker(LL.me(),{radius:7,color:"#fff",weight:3,fillColor:"#0A84FF",fillOpacity:1,interactive:false}).addTo(m)}});let pin=null;
const want=new URLSearchParams(location.search).get("lake");if(want&&by[want])pick(want,1)})();
