"use strict";
/* The flat map: airphoto on the land, depth colors on the bottom, and the sonar survey's own depth lines on top. Drag it, pinch it, tap the water to read it.
   Built by tools/glassmaps.py into m/<lake>.webp and m/<lake>.json. It never asks where you are. */
const LakeMap=(()=>{
const cv=document.getElementById("m"),cx=cv.getContext("2d"),lim=(x,a,b)=>Math.max(a,Math.min(b,x)),calm=matchMedia("(prefers-reduced-motion:reduce)").matches;
let L=null,V={x:0,y:0,s:.1},W=0,H=0,R=1,pin=null,dirty=false,fly=null,on=false,off=()=>0,onPin=()=>{},cache={},want="";const free={top:120,bottom:150};
const img=u=>new Promise((ok,no)=>{const i=new Image;i.onload=()=>ok(i);i.onerror=()=>no(Error(u));i.src=u});
/* the colors run shallow to deep, stretched to fit each lake */
const RAMP=[[0,"#fae2ac"],[4,"#f3cc80"],[7,"#c4d696"],[10,"#7ecbba"],[15,"#42aac6"],[20,"#2c86c0"],[25,"#2a66b0"],[30,"#2c4c9c"],[35,"#2e3686"],[40,"#2f2670"],[46,"#281856"]];
function key(mx){const k=Math.min(45/mx,2.1),top=mx*k;return"linear-gradient(90deg,"+RAMP.filter((r,i)=>r[0]<=top||RAMP[i-1][0]<top).map(r=>r[1]+" "+Math.min(100,r[0]/top*100).toFixed(1)+"%").join(",")+")"}
async function load(k){if(cache[k])return cache[k];const[d,im,t]=await Promise.all([fetch("m/"+k+".json").then(r=>{if(!r.ok)throw Error(k);return r.json()}),img("m/"+k+".webp"),img("t-"+k+".png")]);
  const c=document.createElement("canvas");c.width=t.width;c.height=t.height;const x=c.getContext("2d",{willReadFrequently:true});x.drawImage(t,0,0);const px=x.getImageData(0,0,c.width,c.height).data,z=new Float32Array(c.width*c.height);for(let i=0;i<z.length;i++)z[i]=px[i*4]?(px[i*4]-20)/2:-99;
  const path=(l,shut)=>{const p=new Path2D;for(const a of l){p.moveTo(a[0],a[1]);for(let i=2;i<a.length;i+=2)p.lineTo(a[i],a[i+1]);if(shut)p.closePath()}return p},w=d.w*2,h=d.h*2;let b=[1e9,1e9,-1e9,-1e9];for(const a of d.shore)for(let i=0;i<a.length;i+=2)b=[Math.min(b[0],a[i]),Math.min(b[1],a[i+1]),Math.max(b[2],a[i]),Math.max(b[3],a[i+1])];
  const land=new Path2D;land.rect(0,0,w,h);land.addPath(path(d.shore,1));
  const S0=d.st||10,lab=d.con.map(([v,a])=>{const n=a.length/2,s=new Float32Array(n);for(let i=1;i<n;i++)s[i]=s[i-1]+Math.hypot(a[2*i]-a[2*i-2],a[2*i+1]-a[2*i-1]);return{v,a,s,L:s[n-1]}}).sort((p,q)=>!(q.v%S0)-!(p.v%S0)||q.L-p.L);
  return cache[k]={k,S0,w,h,b,im,z,zw:c.width,zh:c.height,ft:d.ft/2,mx:d.mx,land,shore:path(d.shore,1),c10:path(d.con.filter(c=>!(c[0]%S0)).map(c=>c[1])),c5:path(d.con.filter(c=>c[0]%S0).map(c=>c[1])),lab}}
function depth(x,y){const m=L,X=x/m.w*m.zw-.5,Y=y/m.h*m.zh-.5,i=Math.floor(X),j=Math.floor(Y);let t=0,w=0;for(const[a,b]of[[0,0],[1,0],[0,1],[1,1]]){const p=i+a,q=j+b;if(p<0||q<0||p>=m.zw||q>=m.zh)continue;const v=m.z[q*m.zw+p];if(v<0)continue;const g=(1-Math.abs(X-p))*(1-Math.abs(Y-q));t+=v*g;w+=g}return w>.35?t/w:null}
function size(){W=cv.clientWidth;H=cv.clientHeight;R=Math.min(devicePixelRatio||1,2.5);cv.width=Math.round(W*R);cv.height=Math.round(H*R);dirty=true}
function fit(){const[a,b,c,d]=L.b,m=W<700?16:40,top=free.top+10,bot=H-free.bottom-10,s=Math.min((W-m*2)/(c-a),(bot-top)/(d-b));return{s,x:(a+c)/2,y:(b+d)/2-((top+bot)/2-H/2)/s}}
const toS=(x,y)=>[(x-V.x)*V.s+W/2,(y-V.y)*V.s+H/2],toW=(x,y)=>[(x-W/2)/V.s+V.x,(y-H/2)/V.s+V.y];
const hold=()=>{V.s=lim(V.s,fit().s*.8,Math.max(fit().s*3,3));V.x=lim(V.x,0,L.w);V.y=lim(V.y,0,L.h)};
function zoom(f,x,y){const[a,b]=toW(x,y);V.s*=f;V.s=lim(V.s,fit().s*.8,Math.max(fit().s*3,3));V.x=a-(x-W/2)/V.s;V.y=b-(y-H/2)/V.s}
const go=b=>{fly={t:performance.now(),a:{...V},b}};
function draw(){cx.setTransform(1,0,0,1,0,0);cx.fillStyle="#0d1430";cx.fillRect(0,0,cv.width,cv.height);if(!L)return;const k=V.s*R,px=1/V.s,rel=V.s/fit().s;cx.setTransform(k,0,0,k,(W/2-V.x*V.s)*R,(H/2-V.y*V.s)*R);cx.imageSmoothingQuality="high";cx.drawImage(L.im,0,0,L.w,L.h);
  cx.fillStyle="rgba(10,16,40,.44)";cx.fill(L.land,"evenodd");
  const e=Math.min(L.w,L.h)*.09;for(const[x,y,w,h,a,b,c,d]of[[-2,-2,e,L.h+4,0,0,e,0],[L.w-e,-2,e+2,L.h+4,L.w,0,L.w-e,0],[-2,-2,L.w+4,e,0,0,0,e],[-2,L.h-e,L.w+4,e+2,0,L.h,0,L.h-e]]){const g=cx.createLinearGradient(a,b,c,d);g.addColorStop(0,"#0d1430");g.addColorStop(1,"#0d143000");cx.fillStyle=g;cx.fillRect(x,y,w,h)}
  cx.lineJoin=cx.lineCap="round";cx.strokeStyle="#0d1430";cx.globalAlpha=.55;cx.lineWidth=3*px;cx.stroke(L.shore);cx.strokeStyle="#f6eeda";cx.globalAlpha=.8;cx.lineWidth=1*px;cx.stroke(L.shore);
  cx.strokeStyle="#f3f6fa";if(rel>1.6){cx.globalAlpha=.6;cx.lineWidth=(rel>3?1.1:.7)*px;cx.stroke(L.c5)}cx.globalAlpha=.92;cx.lineWidth=(rel>3?1.9:rel>1.6?1.4:.9)*px;cx.stroke(L.c10);cx.globalAlpha=1;
  cx.setTransform(R,0,0,R,0,0);names(rel);bar();
  if(pin){const[x,y]=toS(pin.x,pin.y);cx.lineWidth=5;cx.strokeStyle="#0d1430";cx.beginPath();cx.arc(x,y,8,0,7);cx.stroke();cx.lineWidth=2.5;cx.strokeStyle="#fff";cx.stroke();onPin(x,y-10,pin.d+off())}}
function names(rel){const used=[];cx.font="700 15px BC,sans-serif";cx.textAlign="center";cx.textBaseline="middle";for(const q of L.lab){if(q.v%L.S0&&rel<2.6)continue;const len=q.L*V.s;if(len<80)continue;const n=Math.max(1,Math.min(12,Math.floor(len/280)));for(let i=0;i<n;i++){const t=(i+.5)/n*q.L;let a=1,b=q.s.length-1;while(a<b){const m=(a+b)>>1;q.s[m]<t?a=m+1:b=m}const u=(t-q.s[a-1])/(q.s[a]-q.s[a-1]||1),[X,Y]=toS(q.a[2*a-2]+(q.a[2*a]-q.a[2*a-2])*u,q.a[2*a-1]+(q.a[2*a+1]-q.a[2*a-1])*u);if(X<10||Y<10||X>W-10||Y>H-10||used.some(z=>Math.hypot(z[0]-X,z[1]-Y)<40))continue;used.push([X,Y]);
  let r=Math.atan2(q.a[2*a+1]-q.a[2*a-1],q.a[2*a]-q.a[2*a-2]);if(r>Math.PI/2)r-=Math.PI;if(r<-Math.PI/2)r+=Math.PI;cx.save();cx.translate(X,Y);cx.rotate(r);cx.lineWidth=4;cx.strokeStyle="#0d1430";cx.strokeText(q.v,0,0);cx.fillStyle="#fff";cx.fillText(q.v,0,0);cx.restore()}}}
/* how far is that? a bar in plain distances, with north up */
function bar(){const f=L.ft/V.s;let s=[100,200,500,1000,1320,2640,5280,10560].filter(x=>x/f<W*.34).pop()||100;const n=s/f,x=W>=900?W-n-44:18,y=W>=900?H-96:H-free.bottom-14,t=s>=5280?s/5280+(s>5280?" miles":" mile"):s===2640?"half a mile":s===1320?"quarter mile":s+" feet";cx.lineWidth=5;cx.lineCap="butt";cx.strokeStyle="#0d1430";cx.beginPath();cx.moveTo(x-1.5,y);cx.lineTo(x+n+1.5,y);cx.stroke();cx.lineWidth=2;cx.strokeStyle="#fdf6e6";cx.beginPath();cx.moveTo(x,y-5);cx.lineTo(x,y);cx.lineTo(x+n,y);cx.lineTo(x+n,y-5);cx.stroke();cx.font="600 13.5px -apple-system,system-ui,Segoe UI,Roboto,sans-serif";cx.textAlign="left";cx.textBaseline="alphabetic";cx.lineWidth=3.5;cx.lineJoin="round";cx.strokeStyle="#0d1430";cx.strokeText(t,x,y-9);cx.fillStyle="#fdf6e6";cx.fillText(t,x,y-9)}
function tick(t){if(!on)return;requestAnimationFrame(tick);if(fly){const u=calm?1:lim((t-fly.t)/420,0,1),e=u*u*(3-2*u);V.x=fly.a.x+(fly.b.x-fly.a.x)*e;V.y=fly.a.y+(fly.b.y-fly.a.y)*e;V.s=Math.exp(Math.log(fly.a.s)+(Math.log(fly.b.s)-Math.log(fly.a.s))*e);dirty=true;if(u>=1)fly=null}if(dirty){dirty=false;draw()}}
const clear=()=>{pin=null;onPin(null);dirty=true};
{const P=new Map;let mv=0,pd=0,last=0;cv.addEventListener("pointerdown",e=>{cv.setPointerCapture(e.pointerId);P.set(e.pointerId,[e.clientX,e.clientY]);mv=P.size>1?99:0;pd=0;fly=null});
  cv.addEventListener("pointermove",e=>{if(!P.has(e.pointerId)||!L)return;const o=P.get(e.pointerId),dx=e.clientX-o[0],dy=e.clientY-o[1];mv+=Math.abs(dx)+Math.abs(dy);V.x-=dx/V.s/P.size;V.y-=dy/V.s/P.size;P.set(e.pointerId,[e.clientX,e.clientY]);if(P.size===2){const[a,b]=[...P.values()],d=Math.hypot(a[0]-b[0],a[1]-b[1]);if(pd)zoom(d/pd,(a[0]+b[0])/2,(a[1]+b[1])/2);pd=d}hold();dirty=true});
  const up=e=>{if(!P.delete(e.pointerId))return;pd=0;if(e.type!=="pointerup"||mv>9||P.size||!L)return;const n=performance.now(),[x,y]=toW(e.clientX,e.clientY);if(n-last<300){last=0;const f=fit();clear();go(V.s>f.s*2.4?f:{x,y,s:V.s*2.6});return}last=n;const d=depth(x,y);if(d===null)clear();else{pin={x,y,d};dirty=true}};
  cv.addEventListener("pointerup",up);cv.addEventListener("pointercancel",up);cv.addEventListener("wheel",e=>{e.preventDefault();if(!L)return;fly=null;zoom(Math.exp(-e.deltaY*.0016),e.clientX,e.clientY);hold();dirty=true},{passive:false})}
addEventListener("resize",()=>{if(!on)return;size();if(L)V=fit()});
return{free,key,async show(k){want=k;on=true;size();if(!L||L.k!==k){L=null;dirty=true}requestAnimationFrame(tick);const m=await load(k);if(want!==k)return null;if(L!==m){L=m;V=fit();clear()}dirty=true;return m},hide(){on=false;pin=null},refit(){if(on&&L){V=fit();dirty=true}},redraw(){dirty=true},by(f){if(!L)return;const s=lim(V.s*f,fit().s*.8,Math.max(fit().s*3,3));go({x:V.x,y:V.y,s})},off(f){off=f},onPin(f){onPin=f},_:()=>({L,V,pin,depth,toS})}
})();
