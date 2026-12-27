"use strict";
/* Getting to the bank on foot. Knows the roads, trails, parking, ramps and public land around each lake, and walks a line around the coves instead of across them.
   One rule comes first: a walk only uses ground we can show is public, or a regular public road. If it can't get there that way, there's no walk. Nobody gets sent across a yard.
   The file for each lake is built by tools/ways.py. All the figuring happens on the phone, so it works with no signal and nobody's spot goes anywhere.
   Roads, trails and parking: OpenStreetMap. Public land: PAD-US, U.S. Geological Survey, and the Kansas Department of Wildlife and Parks. */
const Ways=(()=>{const mem={},FAR=8200;let F=null;
/* map units are LakeMap's. A saved file holds whole numbers, each point a step from the last */
const open=(a,i,q)=>{const o=[];let x=0,y=0;for(;i<a.length;i+=2){x+=a[i];y+=a[i+1];o.push(x/q,y/q)}return o};
function load(k){return mem[k]||(mem[k]=fetch("m/"+k+"-w.json").then(r=>{if(!r.ok)throw Error(k);return r.json()}).then(j=>({k,known:!!j.known,who:j.who||[],park:j.k.map(p=>({x:p[0]/j.q,y:p[1]/j.q,ramp:!!p[2],n:p[3]||""})),way:j.p.map(a=>({t:a[0],a:open(a,1,j.q)})),wet:j.w.map(a=>open(a,0,j.q)),land:j.l.map(r=>r.map(a=>open(a,0,j.q))),easy:j.e})).catch(e=>{delete mem[k];return null}))}
const trace=(p,a,f)=>{p.moveTo(f(a[0],0),f(a[1],1));for(let i=2;i<a.length;i+=2)p.lineTo(f(a[i],0),f(a[i+1],1));p.closePath()};
/* a square of ground around a point: what's water, what's public, and what's a road or a trail */
function field(W,L,cx,cy){const half=FAR/L.ft,n=Math.min(660,Math.round(FAR*2/25)),k=n/(half*2),ox=cx-half,oy=cy-half,f=(v,i)=>(v-(i?oy:ox))*k,c=document.createElement("canvas");c.width=c.height=n;const g=c.getContext("2d",{willReadFrequently:true}),hit=a=>{let q=0,r=0,s=0,t=0;for(let i=0;i<a.length;i+=2){if(a[i]>ox)q=1;if(a[i]<ox+half*2)r=1;if(a[i+1]>oy)s=1;if(a[i+1]<oy+half*2)t=1}return q&&r&&s&&t};
  g.fillStyle="#000";g.fillRect(0,0,n,n);g.globalCompositeOperation="lighter";g.fillStyle=g.strokeStyle="#0f0";for(const r of W.land)if(hit(r[0])){const p=new Path2D;for(const a of r)trace(p,a,f);g.fill(p,"evenodd");g.lineWidth=1.2;g.stroke(p)}
  g.fillStyle="#f00";{g.save();g.setTransform(k,0,0,k,-ox*k,-oy*k);g.fill(L.shore,"evenodd");g.restore();for(const a of W.wet)if(hit(a)){const p=new Path2D;trace(p,a,f);g.fill(p)}}
  const px=g.getImageData(0,0,n,n).data,N=n*n,cost=new Float32Array(N),wet=new Uint8Array(N),pub=new Uint8Array(N),sx=new Float32Array(N),sy=new Float32Array(N),road=new Uint8Array(N);
  for(let i=0;i<N;i++){wet[i]=px[i*4]>127?1:0;pub[i]=px[i*4+1]>90?1:0;cost[i]=!wet[i]&&pub[i]?2.4:0}
  /* a way keeps its exact line, so the walk drawn on the photo sits on the real trail */
  const C=[1.1,1,1,1,7];for(const w of[...W.way].sort((a,b)=>b.t-a.t)){const a=w.a;for(let i=0;i+3<a.length;i+=2){const x0=f(a[i],0),y0=f(a[i+1],1),x1=f(a[i+2],0),y1=f(a[i+3],1);if(Math.max(x0,x1)<0||Math.max(y0,y1)<0||Math.min(x0,x1)>n||Math.min(y0,y1)>n)continue;const m=Math.max(1,Math.ceil(Math.hypot(x1-x0,y1-y0)*2));for(let j=0;j<=m;j++){const u=j/m,x=x0+(x1-x0)*u,y=y0+(y1-y0)*u,X=x|0,Y=y|0;if(X<0||Y<0||X>=n||Y>=n||x<0||y<0)continue;const q=Y*n+X;if(w.t===4&&wet[q]||w.t&&w.t<4&&!pub[q])continue;cost[q]=w.t||!wet[q]?C[w.t]:5;sx[q]=x;sy[q]=y;road[q]=w.t+1}}}
  return{n,k,ox,oy,half,cost,wet,pub,sx,sy,road,ft:L.ft/k,at:(x,y)=>{const X=(x-ox)*k|0,Y=(y-oy)*k|0;return X<0||Y<0||X>=n||Y>=n||x<ox||y<oy?-1:Y*n+X},xy:q=>[ox+(sx[q]||q%n+.5)/k,oy+(sy[q]||(q/n|0)+.5)/k]}}
/* spread out from the start until everything reachable has a walking cost */
function flood(G,from){const{n,cost,ft}=G,N=n*n,d=new Float32Array(N).fill(1e9),back=new Int32Array(N).fill(-1),H=new Int32Array(N*2),K=new Float32Array(N*2);let m=0;const push=(q,v)=>{if(m>=H.length)return;let i=m++;while(i){const p=(i-1)>>1;if(K[p]<=v)break;H[i]=H[p];K[i]=K[p];i=p}H[i]=q;K[i]=v},pop=()=>{const q=H[0],v=K[--m],e=H[m];let i=0;for(;;){let c=2*i+1;if(c>=m)break;if(c+1<m&&K[c+1]<K[c])c++;if(K[c]>=v)break;H[i]=H[c];K[i]=K[c];i=c}H[i]=e;K[i]=v;return q};
  for(const[q,v]of from){d[q]=v;push(q,v)}const D=[[1,1],[-1,1],[n,1],[-n,1],[n+1,1.4142],[n-1,1.4142],[1-n,1.4142],[-n-1,1.4142]];
  while(m){const v=K[0],q=pop();if(v>d[q])continue;const x=q%n;for(const[o,l]of D){const p=q+o;if(p<0||p>=N||Math.abs(p%n-x)>1||!cost[p])continue;const w=v+l*ft*(cost[p]+cost[q])/2;if(w<d[p]){d[p]=w;back[p]=q;push(p,w)}}}return{d,back}}
const dryNear=(G,q,r)=>{if(q<0)return-1;if(G.cost[q])return q;const n=G.n,X=q%n,Y=q/n|0;let b=-1,bd=1e9;for(let y=Math.max(0,Y-r);y<=Math.min(n-1,Y+r);y++)for(let x=Math.max(0,X-r);x<=Math.min(n-1,X+r);x++){const p=y*n+x,e=(x-X)**2+(y-Y)**2;if(G.cost[p]&&e<bd){bd=e;b=p}}return b};
/* the dry cells right on the lake's edge */
const rim=(G,q)=>{const n=G.n,x=q%n,y=q/n|0;return G.cost[q]&&G.road[q]!==5&&(x&&G.wet[q-1]||x<n-1&&G.wet[q+1]||y&&G.wet[q-n]||y<n-1&&G.wet[q+n])};
const thin=(a,t)=>{if(a.length<3)return a;const k=new Uint8Array(a.length),S=[[0,a.length-1]];k[0]=k[a.length-1]=1;while(S.length){const[i,j]=S.pop(),[x,y]=a[i],dx=a[j][0]-x,dy=a[j][1]-y,l=dx*dx+dy*dy||1;let b=0,m=0;for(let q=i+1;q<j;q++){const u=Math.max(0,Math.min(1,((a[q][0]-x)*dx+(a[q][1]-y)*dy)/l)),e=Math.hypot(a[q][0]-x-u*dx,a[q][1]-y-u*dy);if(e>b){b=e;m=q}}if(b>t){k[m]=1;S.push([i,m],[m,j])}}return a.filter((_,i)=>k[i])};
/* the walk to a spot. spot and me are map units. If you're close enough to walk, it starts at your feet. If you aren't, it starts at the best place to park */
function plan(W,L,spot,me,inWater){if(!W.known)return null;const by=!!me&&Math.hypot(me.x-spot.x,me.y-spot.y)*L.ft<FAR*1.7,mid=by?[(me.x+spot.x)/2,(me.y+spot.y)/2]:[spot.x,spot.y],G=field(W,L,...mid),n=G.n;let from=[],start=null,road=false;const mine=me?dryNear(G,G.at(me.x,me.y),14):-1;
  if(mine>=0&&by){from=[[mine,0]];start="me"}else{const lots=W.park.map(p=>({p,q:dryNear(G,G.at(p.x,p.y),10)})).filter(o=>o.q>=0);from=lots.map(o=>[o.q,0]);start=lots}
  let R=flood(G,from);const want=G.at(spot.x,spot.y);
  const pickBank=()=>{let b=-1,bs=1e9;for(let q=0;q<n*n;q++){if(R.d[q]>=1e9||!G.pub[q]||!rim(G,q))continue;const[x,y]=G.xy(q),c=Math.hypot(x-spot.x,y-spot.y)*L.ft,s=c*1.6+(c>130?(c-130)*2:0)+R.d[q]*.1;if(s<bs){bs=s;b=q}}return b},end=()=>inWater?pickBank():(q=>q>=0&&R.d[q]<1e9?q:-1)(dryNear(G,want,8));
  let t=end();
  /* no lot close by: the nearest regular road, and say so */
  if(start!=="me"&&(t<0||R.d[t]>6000)){const r=[];for(let q=0;q<n*n;q++)if(G.road[q]===1||G.road[q]===2&&G.pub[q])r.push([q,G.pub[q]?300:900]);if(r.length){const R0=R,t0=t,d0=t<0?1e9:R.d[t];R=flood(G,r);t=end();if(t<0||R.d[t]>d0*.45){R=R0;t=t0}else road=true}}
  if(t<0)return null;const c=[];for(let q=t;q>=0;q=R.back[q])c.push(q);c.reverse();const line=thin(c.map(G.xy),9/L.ft);let len=0;for(let i=1;i<line.length;i++)len+=Math.hypot(line[i][0]-line[i-1][0],line[i][1]-line[i-1][1])*L.ft;
  const trail=c.filter(q=>G.road[q]).length/c.length,lot=start!=="me"&&!road?start.find(o=>o.q===c[0]):null;
  return{line,ft:len,bank:line[line.length-1],start:line[0],from:start==="me"?"me":road?"road":lot&&lot.p.ramp?"ramp":"lot",lot:lot?lot.p:null,cast:inWater?Math.hypot(line[line.length-1][0]-spot.x,line[line.length-1][1]-spot.y)*L.ft:0,short:inWater?0:Math.hypot(line[line.length-1][0]-spot.x,line[line.length-1][1]-spot.y)*L.ft,trail}}
/* from where you're standing to the closest water you can fish */
function toWater(W,L,me){if(!W.known)return null;const G=field(W,L,me.x,me.y),n=G.n,s=dryNear(G,G.at(me.x,me.y),14);if(s<0)return null;const R=flood(G,[[s,0]]);let b=-1,bs=1e9;const lake=(q)=>{const x=q%n,y=q/n|0;for(const[dx,dy]of[[1,0],[-1,0],[0,1],[0,-1]]){const X=G.ox+(x+.5+dx*2.5)/G.k,Y=G.oy+(y+.5+dy*2.5)/G.k;const d=LakeMap._().depth(X,Y);if(d!==null)return true}return false};
  for(let q=0;q<n*n;q++)if(R.d[q]<bs&&rim(G,q)&&G.pub[q]&&lake(q)){bs=R.d[q];b=q}return b<0?null:G.xy(b)}
return{load,plan,toWater,FAR,_:{field,flood}}})();
