"use strict";
/* The lake, in 3D, with no library. Terrain and lakebed come from t-<lake>.png: red = depth (feet x 2 + 20, 0 on land), green = land height above normal pool.
   It reads like a depth map with a little shape to it. The bottom is stretched, but only a quarter of what it used to be (RELIEF), so a deep hole sits where it really is.
   The shading still comes from the taller version, so ledges and channels show. The land is drawn at its real height. */
const Lake3D=(()=>{
const V=`#version 300 es
precision highp float;layout(location=0)in vec3 p;layout(location=1)in vec3 n;layout(location=2)in vec3 a;uniform mat4 M;out vec3 P,N,A;void main(){P=p;N=n;A=a;gl_Position=M*vec4(p,1.);}`;
const LIB=`#version 300 es
precision highp float;uniform vec3 sun,sunC,amb,bg,eye,land;uniform float L,t,day;out vec4 o;
float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
vec3 fin(vec3 c){c=c*(2.51*c+.03)/(c*(2.43*c+.59)+.14);return pow(clamp(c,0.,1.),vec3(1./2.2));}
const vec3 DEEP=vec3(.002,.020,.052),SHAL=vec3(.018,.20,.215);`;
/* A.x feet above pool, A.y lake mask, A.z distance fade */
const TF=LIB+`in vec3 P,N,A;uniform vec2 band,uvk;uniform vec3 key;uniform float glow,step10,nrm,skin,dry,kd,bare;uniform sampler2D tex,edge;
/* depth sets the color: pale green in the shallows, down through blue to indigo, stretched to fit each lake. Light only shades it a little. */
const vec4 RP[11]=vec4[11](vec4(0.,0.827,0.918,0.776),vec4(4.,0.698,0.875,0.753),vec4(7.,0.557,0.824,0.749),vec4(10.,0.400,0.753,0.761),vec4(15.,0.243,0.643,0.769),vec4(20.,0.173,0.510,0.737),vec4(25.,0.165,0.392,0.675),vec4(30.,0.173,0.294,0.600),vec4(35.,0.176,0.208,0.514),vec4(40.,0.173,0.149,0.424),vec4(46.,0.145,0.090,0.329));
vec3 ramp(float t){vec3 c=RP[0].yzw;for(int i=1;i<11;i++)c=mix(c,RP[i].yzw,clamp((t-RP[i-1].x)/(RP[i].x-RP[i-1].x),0.,1.));return c;}
vec3 un(vec3 s){vec3 y=pow(s,vec3(2.2)),a=2.51-2.43*y,b=.59*y-.03;return (b+sqrt(b*b+.56*a*y))/(2.*a);}
void main(){vec3 n=normalize(N);float e=A.x,d=L-e,wet=smoothstep(.0,.5,d)*smoothstep(.16,.24,A.y);
 float sl_=length(n.xz)/max(n.y,.02);vec3 sm_=normalize(vec3(n.x,0.,n.z)/max(length(n.xz),1e-4)*(.95*sl_/(sl_+1.2))+vec3(0.,1.,0.));float soft=1.+(dot(sm_,key)/key.y-1.)*.62;
 float lit=max(dot(n,sun),0.);float g=ns(P.xz*70.)*.5+ns(P.xz*190.)*.5;
 vec3 grass=pow(land,vec3(1.25))*(.95+.7*g);grass=mix(grass,vec3(.20,.17,.13),smoothstep(.9,.6,n.y)*.6);
 vec3 mud=mix(vec3(.31,.245,.170),vec3(.165,.128,.098),clamp(-e*kd/45.,0.,1.))*(.86+.24*g);
 float inn=max(A.y,smoothstep(0.,-.0015,P.y)*step(.02,A.y));vec3 c=mix(grass,mud,smoothstep(.2,.55,inn)*step(e,nrm+1.5));
 float land_=0.;if(skin>0.){vec3 ph=pow(texture(tex,P.xz*uvk+.5).rgb,vec3(2.2));ph=mix(ph,vec3(dot(ph,vec3(.3,.59,.11))),.3*dry)*mix(.74,.42,dry);float bed=smoothstep(.35,.65,inn);float sl=skin*(1.-bed);c=mix(c,ph*.95*(.95+.1*g),sl);c=mix(c,c*mix(vec3(1.22,1.10,.92),vec3(1.95,1.72,1.42),dry),skin*bed);land_=sl;}
 float bd=smoothstep(.2,.55,inn);c=c*(amb*mix(1.,1.45,land_)+sunC*mix(mix(lit,.62*soft,bd),.34+.56*lit,land_))*mix(1.,.55+.45*soft,bd);
 float dep=-e,fw=fwidth(dep)+1e-4,ln=abs(fract(dep/step10+.5)-.5)*step10/fw;
 float l5=abs(fract(dep/5.+.5)-.5)*5./fw;float thin=(1.-smoothstep(.3,1.1,l5))*step(.5,A.y)*step(1.-nrm,dep)*(1.-smoothstep(.5,1.6,fw))*smoothstep(.012,.05,length(n.xz)/n.y);
 float line=(1.-smoothstep(.5,1.4,ln))*step(.5,A.y)*step(1.-nrm,dep)*(1.-smoothstep(1.5,5.,fw))*smoothstep(.012,.05,length(n.xz)/n.y);
 if(wet>0.){vec3 day_=(amb*1.15+sunC*.42)/vec3(1.10,1.19,1.26);vec3 u=un(ramp(max(dep,0.)*kd))*day_*soft*(.96+.08*g);if(nrm<-.5)u*=mix(1.,.55,step(nrm+1.5,e));
  float inb=smoothstep(band.x-1.2,band.x+1.2,d)*(1.-smoothstep(band.y-1.2,band.y+1.2,d))*glow;
  float ed=(1.-smoothstep(.6,1.8,min(abs(d-band.x),abs(d-band.y))/fw))*glow;
  vec3 gold=vec3(1.,.40,.018)*(.30+.42*lit+.24*g)*(.55+dot(sunC,vec3(.33))*.55);u=mix(u,gold,inb*.80);u=mix(u,vec3(1.1,.62,.12),ed*.6);u*=1.+(line*.55+thin*.20)*(1.-inb*.5);u+=line*.012;
  c=mix(c,u,wet);}
 else if(nrm<-.5)c+=line*vec3(.085,.075,.052)+thin*vec3(.030,.026,.018);
 else{float bb=smoothstep(.35,.65,inn)*bare;c*=mix(1.,mix(1.12,.40,smoothstep(0.,42.,dep*kd)),bb);c*=1.-(line*.55+thin*.26)*bb;c+=(1.-bare)*(line*vec3(.085,.075,.052)+thin*vec3(.030,.026,.018));}
 float see=A.z;if(P.y<0.)see=min(see,texture(edge,mix(eye,P,eye.y/(eye.y-P.y)).xz*uvk+.5).r);c=fin(c);o=vec4(mix(bg,c,see),1.);}`;
const WF=LIB+`in vec3 P,N,A;uniform vec2 wind;uniform float amp,open,foam;
void main(){if(A.y<.12||A.z<.02||A.x>=L)discard;vec2 q=P.xz,w=wind,s=vec2(-w.y,w.x);vec2 r=vec2(dot(q,w),dot(q,s));
 vec2 g=vec2(0.);float f=46.,a=1.;for(int i=0;i<4;i++){float ph=r.x*f-t*(1.6+.5*float(i))+sin(r.y*f*.33+float(i)*2.1+t*.4)*1.4+ns(q*f*.18)*5.;g+=(w+s*.35*sin(r.y*f*.2))*cos(ph)*a;f*=1.9;a*=.62;}
 float lane=ns(vec2(r.x*3.-t*.15,r.y*26.));vec3 n=normalize(vec3(-g.x*amp*(.6+.8*lane),1.,-g.y*amp*(.6+.8*lane)));
 vec3 v=normalize(eye-P),hv=normalize(v+sun);float fr=.03+.97*pow(1.-max(dot(n,v),0.),5.);
 vec3 sky=mix(vec3(.05,.10,.17),vec3(.30,.47,.60),day);float sp=pow(max(dot(n,hv),0.),220.)*2.2+pow(max(dot(n,hv),0.),40.)*.10;sp=.16*sp/(.16+sp);
 float d=max(L-A.x,0.);sp*=smoothstep(0.,.5,d)*(.2+.8*foam);vec3 c=sky*(.5+.6*n.y);float al=clamp(fr*1.05+.03+.04*lane*amp*6.,0.,.7);al=mix(al,.0,1.-smoothstep(0.,.5,d));
 float edge=(1.-smoothstep(.15,.9,d))*.05*foam;vec3 col=fin(c)*al*.8+fin(sunC*sp*.8+vec3(.6,.75,.75)*edge*(amb+sunC*.3));
 float oa=clamp(al+sp*.6+edge,0.,1.)*open*A.z;o=vec4(col*open*A.z,oa);}`;
const FV=`#version 300 es
precision highp float;layout(location=0)in vec3 p;layout(location=1)in vec3 n;layout(location=3)in vec4 i0;layout(location=4)in vec4 i1;uniform mat4 M;uniform vec3 shape;uniform float t;out vec3 P,N;out float Y,D,Al,G;
void main(){G=floor(i1.z/10.);float ph=i1.x+t*(5.+3.*(i1.z-10.*G));vec3 q=vec3(p.x,p.y*shape.x,p.z*shape.y);float b=.13*sin(ph-p.x*3.2)*(1.-smoothstep(-.6,.55,p.x)*.85);q.z+=b;q*=i0.w;float c=cos(i1.y),s=sin(i1.y);
 mat3 R=mat3(c,0.,s,0.,1.,0.,-s,0.,c);P=R*q+i0.xyz;N=R*vec3(n.x,n.y/shape.x,n.z/shape.y);Y=p.y;D=i1.w;Al=1.;gl_Position=M*vec4(P,1.);}`;
const FF=LIB+`in vec3 P,N;in float Y,D,Al,G;uniform vec3 back,belly;void main(){vec3 tint=G<.5?vec3(1.):G<1.5?vec3(1.05,1.08,1.1):G<2.5?vec3(1.,.50,.02):vec3(1.,.10,.04);vec3 n=normalize(N);float l=max(dot(n,sun),0.);vec3 c=mix(belly,back,smoothstep(-.25,.35,Y));float w=dot(amb,vec3(.4))+dot(sunC,vec3(.33))*(.4+.8*l);if(G>.5)c=mix(tint*.34,tint*.95,smoothstep(.5,-.5,Y));c*=G>.5?.75+w*.35:.55+w*1.25;c=mix(c,mix(DEEP,SHAL,exp(-D*.07))*1.8,(1.-exp(-D*.007))*(G>.5?.12:1.));o=vec4(fin(c),1.);}`;
/* the gold line: the edge of the water, traced through the same triangles the lake is drawn with, so every bit of it is the same depth */
const GV=`#version 300 es
precision highp float;layout(location=0)in vec2 q;layout(location=1)in vec4 s;uniform mat4 M;uniform vec3 w;out float v;void main(){vec4 a=M*vec4(s.x,w.x,s.y,1.),b=M*vec4(s.z,w.x,s.w,1.);vec2 d=(b.xy/b.w-a.xy/a.w)/w.yz;d=dot(d,d)>1e-9?normalize(d):vec2(1.,0.);vec4 p=q.x<.5?a:b;p.xy+=(vec2(-d.y,d.x)*q.y+d*(q.x*2.-1.)*.5)*w.yz*p.w;p.z-=.0009*p.w;v=q.y;gl_Position=p;}`;
const GF=`#version 300 es
precision highp float;in float v;uniform float al;uniform vec3 ink;out vec4 o;void main(){float g=1.-smoothstep(.46,.66,abs(v)),k=(1.-smoothstep(.7,1.,abs(v)))*al;o=vec4(mix(vec3(.024,.063,.118),ink,g)*k*mix(.55,1.,g),k*mix(.55,1.,g));}`;
function trace(m,lv){const W=m.W,F=m.ft;if(!m.quads){const q=[];for(let y=0;y<m.H-1;y++)for(let x=0;x<W-1;x++){const i=y*W+x;if(m.lake[i]||m.lake[i+1]||m.lake[i+W]||m.lake[i+W+1])q.push(i)}m.quads=new Uint32Array(q)}
  let n=0;const P=(a,b)=>{const t=(lv-F[a])/(F[b]-F[a]),ax=a%W,ay=(a/W)|0;gold[n++]=(ax+((b%W)-ax)*t-W/2)/m.S;gold[n++]=(ay+(((b/W)|0)-ay)*t-m.H/2)/m.S};
  const T=(a,b,c)=>{const A=F[a]<lv,B=F[b]<lv,C=F[c]<lv;if(A===B&&B===C||n>gold.length-4)return;if(A!==B)P(a,b);if(B!==C)P(b,c);if(A!==C)P(a,c)};
  for(const i of m.quads){T(i,i+W,i+1);T(i+1,i+W,i+W+1)}return n/4}
const gold=new Float32Array(64000);let goldN=0,goldK="",gb,gv,strip;
const mul=(a,b)=>{const o=new Float32Array(16);for(let c=0;c<4;c++)for(let r=0;r<4;r++){let s=0;for(let k=0;k<4;k++)s+=a[k*4+r]*b[c*4+k];o[c*4+r]=s}return o};
const nrm=v=>{const l=Math.hypot(...v)||1;return v.map(x=>x/l)},crs=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const TAU=Math.PI*2,calm=matchMedia("(prefers-reduced-motion:reduce)").matches;
let cv,gl,pT,pW,pF,pG,sk=null,cur=null,U={},cam={yaw:0,pitch:.95,dist:3,x:0,z:0},home={},free={top:120,bottom:330},fishMesh,ib,inst=new Float32Array(420*8),fish=[],opt={to:-1,a:10,z:20,L:0,wind:180,mph:8,doy:355,sun:[0,1,0]},st={L:0,a:10,z:20,open:1,drain:0,mph:8,wind:180,land:[.3,.3,.2],glow:0},pin=null,onPin=()=>{},onView=()=>{},cache={},last=0,busy=0,onTap=()=>{},shape=[.3,.16,0],cols=[[.1,.1,.1],[.8,.7,.5]],MV,E3,running=true,T0=performance.now(),spin=0;
function prog(v,f){const p=gl.createProgram();for(const[t,s]of[[gl.VERTEX_SHADER,v],[gl.FRAGMENT_SHADER,f]]){const o=gl.createShader(t);gl.shaderSource(o,s);gl.compileShader(o);if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(o));gl.attachShader(p,o)}gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));const u={};for(let i=0;i<gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);i++){const n=gl.getActiveUniform(p,i).name;u[n]=gl.getUniformLocation(p,n)}return{p,u}}
function init(c){cv=c;gl=cv.getContext("webgl2",{antialias:true,alpha:false,powerPreference:"high-performance"});if(!gl)return false;
  pT=prog(V,TF);pW=prog(V,WF);pF=prog(FV,FF);pG=prog(GV,GF);
  gv=gl.createVertexArray();gl.bindVertexArray(gv);{const c=strip=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,c);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([0,-1,1,-1,0,1,1,1]),gl.STATIC_DRAW);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);gb=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,gb);gl.bufferData(gl.ARRAY_BUFFER,gold.byteLength,gl.DYNAMIC_DRAW);gl.enableVertexAttribArray(1);gl.vertexAttribPointer(1,4,gl.FLOAT,false,0,0);gl.vertexAttribDivisor(1,1)}gl.bindVertexArray(null);
  // one fish: a tapered body plus tail and top fin
  const v=[],id=[],R=10,Q=8,prof=x=>Math.pow(Math.max(0,1-Math.pow(Math.abs((x-.12)/(x>.12?.40:.58)),2.1)),.62);
  for(let i=0;i<=R;i++){const x=.5-i/R*.94,r=Math.max(prof(x),i===R?.16:.02);for(let j=0;j<Q;j++){const a=j/Q*TAU;v.push(x,Math.sin(a)*r,Math.cos(a)*r,.15*(x>.1?1:-1),Math.sin(a),Math.cos(a))}}
  for(let i=0;i<R;i++)for(let j=0;j<Q;j++){const a=i*Q+j,b=i*Q+(j+1)%Q;id.push(a,b,a+Q,b,b+Q,a+Q)}
  const fin=(...q)=>{const b=v.length/6;q.forEach(s=>v.push(s[0],s[1],0,0,.2,1));for(let k=1;k<q.length-1;k++)id.push(b,b+k,b+k+1)};
  fin([-.40,0],[-.62,.72],[-.55,0],[-.62,-.72]);fin([.14,.9],[-.02,1.35],[-.24,.62]);fin([-.05,-.85],[-.16,-1.2],[-.26,-.6]);
  fishMesh={vao:gl.createVertexArray(),n:id.length};gl.bindVertexArray(fishMesh.vao);const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(v),gl.STATIC_DRAW);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,3,gl.FLOAT,false,24,0);gl.enableVertexAttribArray(1);gl.vertexAttribPointer(1,3,gl.FLOAT,false,24,12);
  ib=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,ib);gl.bufferData(gl.ARRAY_BUFFER,inst.byteLength,gl.DYNAMIC_DRAW);for(const[l,f]of[[3,0],[4,16]]){gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,4,gl.FLOAT,false,32,f);gl.vertexAttribDivisor(l,1)}
  const e=gl.createBuffer();gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,e);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint16Array(id),gl.STATIC_DRAW);gl.bindVertexArray(null);
  blank=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,blank);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([128,128,128,255]));
  touch();addEventListener("resize",()=>{size();if(cur)fit(false)});size();document.addEventListener("visibilitychange",()=>{last=0});requestAnimationFrame(frame);return true}
let blank=null,skinN=0;
/* one picture at a time, so a phone never holds more than it needs. If it can't load, the plain ground stays. */
function skin(u){const m=cur,n=++skinN;if(!m||sk&&sk.m===m)return;const i=new Image;i.onload=()=>{if(n!==skinN||cur!==m)return;if(sk)gl.deleteTexture(sk.t);const t=gl.createTexture(),x=gl.getExtension("EXT_texture_filter_anisotropic"),big=gl.getParameter(gl.MAX_TEXTURE_SIZE);let s=i;if(Math.max(i.width,i.height)>big){s=document.createElement("canvas");const k=big/Math.max(i.width,i.height);s.width=i.width*k;s.height=i.height*k;s.getContext("2d").drawImage(i,0,0,s.width,s.height)}
  gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,s);gl.generateMipmap(gl.TEXTURE_2D);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);if(x)gl.texParameterf(gl.TEXTURE_2D,x.TEXTURE_MAX_ANISOTROPY_EXT,Math.min(8,gl.getParameter(x.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));sk={t,m,a:0};busy=performance.now()};i.src=u}
const RELIEF=.25;
function size(){const r=Math.min(devicePixelRatio||1,2),w=cv.clientWidth,h=cv.clientHeight;cv.width=Math.round(w*r);cv.height=Math.round(h*r)}
function blur(a,W,H,ok,n){let s=a;for(let k=0;k<n;k++){const o=new Float32Array(s.length);for(let y=0;y<H;y++)for(let x=0;x<W;x++){const i=y*W+x;let t=0,c=0;for(let dy=-1;dy<2;dy++)for(let dx=-1;dx<2;dx++){const X=x+dx,Y=y+dy;if(X<0||Y<0||X>=W||Y>=H)continue;const q=Y*W+X;if(ok&&ok[q]!==ok[i])continue;const g=dx&&dy?1:dx||dy?2:4;t+=s[q]*g;c+=g}o[i]=t/c}s=o}return s}
/* the dam. The lake goes from its deepest water to dry land in one step there, so without a wall it looks like it falls off the earth.
   A ridge stands along the dam with the water side sloped down off it. Only the shape changes. The depths, the colors and the gold line stay with the survey. */
function wall(l,W,H,lake,e,ex,xl,mx){const D=typeof DAMS==="undefined"||l.vx?null:DAMS[l.s];if(!D)return null;const L=D.map(a=>{const o=[];for(let i=0;i<a.length;i+=2)o.push([a[i]/1000*W,a[i+1]/1000*H]);return o}),q=Math.max(1,Math.max(W,H)/640),top=clamp(mx*.4,9,26)*ex*1.5,R=10*q,N=new Map;
  for(const a of L)for(let i=0;i+1<a.length;i++){const[x0,y0]=a[i],[x1,y1]=a[i+1],dx=x1-x0,dy=y1-y0,m=dx*dx+dy*dy||1;for(let y=Math.max(0,Math.floor(Math.min(y0,y1)-R));y<=Math.min(H-1,Math.max(y0,y1)+R);y++)for(let x=Math.max(0,Math.floor(Math.min(x0,x1)-R));x<=Math.min(W-1,Math.max(x0,x1)+R);x++){const u=clamp(((x-x0)*dx+(y-y0)*dy)/m,0,1),d=Math.hypot(x-x0-u*dx,y-y0-u*dy),k=y*W+x;if(d<R&&d<(N.has(k)?N.get(k):1e9))N.set(k,d)}}
  const sm=u=>{u=clamp(u,0,1);return u*u*(3-2*u)};
  return{by:k=>N.has(k)&&N.get(k)<7.5*q,stand(Y,Z){for(const[k,d]of N){const f=sm((d-1.1*q)/(6.4*q)),h=top*(1-sm((d-.9*q)/(3.1*q)));Y[k]=Y[k]*f+h;Z[k]=Z[k]*f+h*1.6}},
    line(S){const o=[];for(const a of L)for(let i=0;i+1<a.length;i++)o.push((a[i][0]-W/2)/S,(a[i][1]-H/2)/S,(a[i+1][0]-W/2)/S,(a[i+1][1]-H/2)/S);const v=gl.createVertexArray();gl.bindVertexArray(v);gl.bindBuffer(gl.ARRAY_BUFFER,strip);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(o),gl.STATIC_DRAW);gl.enableVertexAttribArray(1);gl.vertexAttribPointer(1,4,gl.FLOAT,false,0,0);gl.vertexAttribDivisor(1,1);gl.bindVertexArray(null);return{v,n:o.length/4,y:top*1.02}}}}
async function build(l){
  if(cache[l.s])return cache[l.s];const im=new Image;im.src=/\./.test(l.src||"")?l.src:"t-"+l.s+".png";await im.decode();const W=im.width,H=im.height,N=W*H,c=document.createElement("canvas");c.width=W;c.height=H;const x=c.getContext("2d",{willReadFrequently:true});x.drawImage(im,0,0);const d=x.getImageData(0,0,W,H).data;
  let e=new Float32Array(N);const lake=new Uint8Array(N);let mx=0;for(let i=0;i<N;i++){const r=d[i*4];lake[i]=r?1:0;e[i]=r?-(r-20)/(l.q||2):d[i*4+1]/.8-100;if(r)mx=Math.max(mx,-e[i])}
  e=blur(e,W,H,lake,l.bl??2);const mask=blur(Float32Array.from(lake),W,H,null,2),far=t=>{const a=new Float32Array(N);for(let i=0;i<N;i++)a[i]=t(i)?0:1e6;for(const s of[1,-1])for(let j=0,y=s>0?0:H-1;j<H;j++,y+=s)for(let i=0,x=s>0?0:W-1;i<W;i++,x+=s){const k=y*W+x,X=x-s,Q=x+s,Y=y-s,l=X>=0&&X<W;let m=a[k];if(l)m=Math.min(m,a[y*W+X]+1);if(Y>=0&&Y<H){m=Math.min(m,a[Y*W+x]+1);if(l)m=Math.min(m,a[Y*W+X]+1.41);if(Q>=0&&Q<W)m=Math.min(m,a[Y*W+Q]+1.41)}a[k]=m}return a};
  const S=Math.max(W,H)/2,G=S*.34,d0=far(i=>lake[i]),d1=far(i=>d0[i]>G),dist=far(i=>lake[i]||d1[i]>=G),xs=(l.vx||.21)/Math.max(mx,38),ex=xs*(l.vx?1:RELIEF);let nl=0;for(let i=0;i<N;i++)nl+=lake[i];const xl=1/(S*Math.sqrt(l.d[2]*43560/nl));let Yf=new Float32Array(N);for(let i=0;i<N;i++)Yf[i]=lake[i]?e[i]*ex:e[i]*xl+ex*.35;let Ys=new Float32Array(N);for(let i=0;i<N;i++)Ys[i]=lake[i]?e[i]*xs:e[i]*xl+xs*.35;Ys=blur(Ys,W,H,null,2);const dam=wall(l,W,H,lake,e,ex,xl,mx);
  Yf=blur(Yf,W,H,null,2);if(dam)dam.stand(Yf,Ys);const es=blur(e,W,H,null,1),sm=new Float32Array(N);for(let i=0;i<N;i++)sm[i]=lake[i]&&dam&&dam.by(i)?Yf[i]/ex:lake[i]&&mask[i]>.97?e[i]:Yf[i]<0||lake[i]?Math.min(Yf[i]/ex,es[i]<0?0:9):es[i];
  const vb=new Float32Array(N*9),mar=S*.24;for(let y=0;y<H;y++)for(let X=0;X<W;X++){const i=y*W+X,o=i*9,l0=Ys[y*W+Math.max(0,X-1)],r0=Ys[y*W+Math.min(W-1,X+1)],u=Ys[Math.max(0,y-1)*W+X],b=Ys[Math.min(H-1,y+1)*W+X],n=nrm([(l0-r0)*S/2,1,(u-b)*S/2]);
    const ed=Math.min(X,y,W-1-X,H-1-y)/(S*.12),f=clamp(1-dist[i]/mar,0,1)*clamp(ed,0,1);vb.set([(X-W/2)/S,Yf[i],(y-H/2)/S,n[0],n[1],n[2],sm[i],mask[i],f*f*(3-2*f)],o)}
  const ix=[],wx=[];for(let y=0;y<H-1;y++)for(let X=0;X<W-1;X++){const i=y*W+X;if(Math.max(vb[i*9+8],vb[(i+1)*9+8],vb[(i+W)*9+8],vb[(i+W+1)*9+8])<=0)continue;ix.push(i,i+W,i+1,i+1,i+W,i+W+1);if(mask[i]>.02||mask[i+W+1]>.02)wx.push(i,i+W,i+1,i+1,i+W,i+W+1)}
  const mk=(v,q)=>{const a=gl.createVertexArray();gl.bindVertexArray(a);const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,v,gl.STATIC_DRAW);for(let k=0;k<3;k++){gl.enableVertexAttribArray(k);gl.vertexAttribPointer(k,3,gl.FLOAT,false,36,k*12)}const E=gl.createBuffer();gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,E);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint32Array(q),gl.STATIC_DRAW);gl.bindVertexArray(null);return{a,n:q.length}};
  // the water sheet carries the same feet-above-pool, but lies flat
  const wv=vb.slice();for(let i=0;i<N;i++){wv[i*9+1]=0;wv[i*9+7]=Math.max(vb[i*9+7],mask[i])}
  const fd=new Uint8Array(N);for(let i=0;i<N;i++)fd[i]=vb[i*9+8]*255;const edge=gl.createTexture();gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,edge);gl.pixelStorei(gl.UNPACK_ALIGNMENT,1);gl.texImage2D(gl.TEXTURE_2D,0,gl.R8,W,H,0,gl.RED,gl.UNSIGNED_BYTE,fd);gl.pixelStorei(gl.UNPACK_ALIGNMENT,4);for(const[a,b]of[[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]])gl.texParameteri(gl.TEXTURE_2D,a,b);gl.activeTexture(gl.TEXTURE0);
  const cells=[],rim=[];for(let i=0;i<N;i++)if(lake[i]){cells.push(i);if(i%7===0||mask[i]<.9)rim.push(i)}
  return cache[l.s]={W,H,S,ex,xl,edge,ft:sm,e,lake,Yf,land:mk(vb,ix),water:mk(wv,wx),cells,rim:rim.filter((_,i)=>i%5===0),mx,step:l.st||10,l,dam:dam&&dam.line(S)}}
const world=(m,i)=>[(i%m.W-m.W/2)/m.S,0,(((i/m.W)|0)-m.H/2)/m.S];
function view(c){const f=[Math.sin(c.yaw)*Math.cos(c.pitch),-Math.sin(c.pitch),-Math.cos(c.yaw)*Math.cos(c.pitch)],e=[c.x-f[0]*c.dist,-f[1]*c.dist-.05,c.z-f[2]*c.dist],r=nrm(crs(f,[0,1,0])),u=crs(r,f);
  const W=cv.clientWidth,H=cv.clientHeight,t=Math.tan(.33),n=.05,F=20,as=W/H,off=((H-free.bottom+free.top)/2-H/2)/(H/2);
  const P=new Float32Array([1/(t*as),0,0,0,0,1/t,0,0,0,off,-(F+n)/(F-n),-1,0,0,-2*F*n/(F-n),0]);
  const v=new Float32Array([r[0],u[0],-f[0],0,r[1],u[1],-f[1],0,r[2],u[2],-f[2],0,-dot(r,e),-dot(u,e),dot(f,e),1]);return{M:mul(P,v),e,f,r,u,t,as,off}}
const proj=(M,p)=>{const w=M[3]*p[0]+M[7]*p[1]+M[11]*p[2]+M[15];return[(M[0]*p[0]+M[4]*p[1]+M[8]*p[2]+M[12])/w,(M[1]*p[0]+M[5]*p[1]+M[9]*p[2]+M[13])/w,w]};
function aim(Y,pitch){const m=cur,W=cv.clientWidth,H=cv.clientHeight,top=1-2*free.top/H,bot=-1+2*free.bottom/H;let ax=m.l.ax;if(W>H*1.1)ax+=90;let y=Y===undefined?((ax+90)%180)-90:Y*180/Math.PI;const pts=m.rim.map(i=>world(m,i)),c={yaw:y*Math.PI/180,pitch:pitch||.98,dist:3,x:0,z:0};
  // center on the lake, then back off until every bit of shoreline fits the open part of the screen
  let a=[9,9,-9,-9];for(const p of pts)a=[Math.min(a[0],p[0]),Math.min(a[1],p[2]),Math.max(a[2],p[0]),Math.max(a[3],p[2])];c.x=(a[0]+a[2])/2;c.z=(a[1]+a[3])/2;let lo=.8,hi=9;
  for(let k=0;k<22;k++){c.dist=(lo+hi)/2;let ok=true;for(let q=0;q<2;q++){const v=view(c);let b=[9,9,-9,-9];for(const p of pts){const s=proj(v.M,p);b=[Math.min(b[0],s[0]),Math.min(b[1],s[1]),Math.max(b[2],s[0]),Math.max(b[3],s[1])]}
      ok=(b[2]-b[0])<1.86&&(b[3]-b[1])<(top-bot)*.96;const dx=(b[0]+b[2])/2*c.dist*v.t*v.as,dy=((b[1]+b[3])/2-(top+bot)/2)*c.dist*v.t/Math.sin(c.pitch);c.x+=Math.cos(c.yaw)*dx+Math.sin(c.yaw)*dy;c.z+=Math.sin(c.yaw)*dx-Math.cos(c.yaw)*dy}ok?hi=c.dist:lo=c.dist}
  return c}
function fit(anim){home=aim();if(!anim&&own)return;own=false;glide=null;gr=2.6;if(anim&&!calm){cam={...home,pitch:1.35,dist:home.dist*1.3};goal={...home}}else{cam={...home};goal=null}}
/* own: you've moved it yourself. glide: what's left of a flick. gr: how fast it gets where it's going */
let own=false,glide=null,gr=2.6;
let goal=null,shown=112;
/* fish: each one belongs to a school, slides up or down slope to its depth, then cruises along it */
/* everything that lives here, drawn small: shad schools, the fish that eat shad, and the rest. Positions are made up. */
let mix=[],mixN=[],kinds=[],sch=[];
function crowd(K){kinds=K;if(!cur)return;const m=cur,at=()=>{for(let i=0;i<40;i++){const w=world(m,m.cells[Math.random()*m.cells.length|0]);if(dep(m,w[0],w[2])>4)return w}return world(m,m.cells[Math.random()*m.cells.length|0])};mix=[];mixN=[];sch=Array.from({length:7},()=>{const w=at();return{x:w[0],z:w[2],h:Math.random()*TAU,w:.25+Math.random()*.5}});
  K.forEach((q,k)=>{for(let i=0;i<q.n;i++){const j=q.bait?i%7:q.hunt&&Math.random()<.65?Math.random()*7|0:-1,w=j<0?at():[sch[j].x,0,sch[j].z];mix.push({x:w[0],z:w[2],h:Math.random()*TAU,w:j<0?Math.random():clamp(sch[j].w+(Math.random()-.5)*.25,0,1),ph:Math.random()*TAU,v:.7+Math.random()*.6,dir:i%2?1:-1,sz:q.s*(.85+Math.random()*.3),d:2,k:0,g:0,F:null,j,r:q.bait?Math.sqrt(Math.random())*.030:.036+Math.random()*.03,o:(q.bait?.25:.5+Math.random()*.5)*(i%2?1:-1)})}mixN.push(q.n)})}
function school(dt,now){for(const c of sch){c.h+=Math.sin(now*.21+c.w*40)*dt*.5;const x=c.x+Math.cos(c.h)*dt*.009,z=c.z+Math.sin(c.h)*dt*.009;if(dep(cur,x,z)<3)c.h+=dt*2.5;else{c.x=x;c.z=z}}}
function stock(){const m=cur,N=112;fish=[];for(let k=0;k<N;k++){const w=world(m,m.cells[Math.random()*m.cells.length|0]);fish.push({x:w[0],z:w[2],h:Math.random()*TAU,w:Math.random(),ph:Math.random()*TAU,v:.7+Math.random()*.6,dir:k%2?1:-1,sz:.75+Math.random()*.5,d:2,k,g:0,F:null})}if(homes)follow(homes,true)}
/* swimming distance from one spot to everywhere else in the lake, so nobody cuts across land */
function field(m,x,y){const K=y*m.W+x;m.F=m.F||{};if(m.F[K])return m.F[K];const F=new Float32Array(m.W*m.H).fill(1e6);F[K]=0;for(let g=0,ch=1;g<90&&ch;g++){ch=0;for(const s of[1,-1])for(let q=0;q<m.cells.length;q++){const i=m.cells[s>0?q:m.cells.length-1-q];let v=F[i];for(const[o,w]of[[-1,1],[1,1],[-m.W,1],[m.W,1],[-m.W-1,1.41],[-m.W+1,1.41],[m.W-1,1.41],[m.W+1,1.41]]){const u=F[i+o]+w;if(u<v)v=u}if(v<F[i]-.01){F[i]=v;ch=1}}}return m.F[K]=F}
let homes=null;
function follow(T,now){homes=T;if(!cur||!fish.length)return;if(!T){for(const f of fish){f.F=null;f.g=0}return}
  const m=cur,q8=m.W/237;T=T.map(t=>[Math.round(t[0]*q8),Math.round(t[1]*m.H/360),t[2]]);const left=T.map(t=>({F:field(m,t[0],t[1]),t})),cell=f=>clamp(Math.round(f.z*m.S+m.H/2),0,m.H-1)*m.W+clamp(Math.round(f.x*m.S+m.W/2),0,m.W-1);
  for(let k=0;k<T.length;k++){const f=fish[k],c=cell(f);let b=0,bv=1e9;left.forEach((l,i)=>{const v=l.F[c]+(f.g&&f.g!==l.t[2]+1?25:0);if(v<bv){bv=v;b=i}});const l=left.splice(b,1)[0];f.F=l.F;f.g=l.t[2]+1;if(now){const a=Math.random()*TAU,q=Math.random()*5*q8,x=(l.t[0]+Math.cos(a)*q-m.W/2)/m.S,z=(l.t[1]+Math.sin(a)*q-m.H/2)/m.S;const ok=dep(m,x,z)>1;f.x=ok?x:(l.t[0]-m.W/2)/m.S;f.z=ok?z:(l.t[1]-m.H/2)/m.S}}}
function el(m,x,z){const X=clamp(x*m.S+m.W/2,0,m.W-1.01),Y=clamp(z*m.S+m.H/2,0,m.H-1.01),i=X|0,j=Y|0,u=X-i,v=Y-j,k=j*m.W+i;return(m.e[k]*(1-u)+m.e[k+1]*u)*(1-v)+(m.e[k+m.W]*(1-u)+m.e[k+m.W+1]*u)*v}
const dep=(m,x,z)=>{const X=Math.round(x*m.S+m.W/2),Y=Math.round(z*m.S+m.H/2);return X<0||Y<0||X>=m.W||Y>=m.H||!m.lake[Y*m.W+X]?-9:st.L0-el(m,x,z)};
function swim(dt,now,all,sz0){const m=cur,sz=sz0*Math.pow(cam.dist/home.dist,.95);let n=0;
  for(const f of all){if(f.k>=shown)continue;const X=clamp(Math.round(f.x*m.S+m.W/2),1,m.W-2),Y=clamp(Math.round(f.z*m.S+m.H/2),1,m.H-2),i=Y*m.W+X,d=dep(m,f.x,f.z);let vx=Math.cos(f.h)+Math.sin(now*.5+f.ph)*.5,vz=Math.sin(f.h)+Math.cos(now*.43+f.ph*2)*.5,far=0;
    if(f.F){const D=f.F[i];if(D>6*m.W/237){const q=D<1e5?2:7;let b=D,bx=0,bz=0;for(let y=-q;y<=q;y++)for(let x=-q;x<=q;x++){const v=f.F[clamp(Y+y,0,m.H-1)*m.W+clamp(X+x,0,m.W-1)];if(v<b){b=v;bx=x;bz=y}}vx=bx;vz=bz;far=Math.min(D,150)}}
    let go=0;if(f.j>=0){const c=sch[f.j],q=f.ph+now*f.o;vx=c.x+Math.cos(q)*f.r-f.x;vz=c.z+Math.sin(q)*f.r-f.z;go=Math.min(.05,Math.hypot(vx,vz)*1.2)}
    const a=Math.atan2(vz,vx);let da=((a-f.h+Math.PI)%TAU+TAU)%TAU-Math.PI;f.h+=clamp(da,-1,1)*Math.min(1,dt*(far?9:f.j>=0?4:1.6));
    const sp=dt*f.v*(far?.05+far/m.S*1.5:.016+go),dirx=far?vx/(Math.hypot(vx,vz)||1):Math.cos(f.h),dirz=far?vz/(Math.hypot(vx,vz)||1):Math.sin(f.h);let nx=f.x+dirx*sp,nz=f.z+dirz*sp;
    if(dep(m,nx,nz)<1.2){f.h+=dt*4*f.dir;if(Math.random()<.01)f.dir=-f.dir;if(d<0){const q=world(m,m.cells[Math.random()*m.cells.length|0]);nx=q[0];nz=q[2]}else if(!far){nx=f.x;nz=f.z}}f.x=nx;f.z=nz;
    f.d+=(Math.max(1,d*(f.g?.45:.15+.7*f.w))-f.d)*Math.min(1,dt*3);if(st.L-(st.L0-f.d)<.8)continue;const o=n++*8;inst[o]=f.x;inst[o+1]=(st.L0>0?-f.d*Math.max(0,1-st.L0/Math.max(d,1)):st.L0-f.d)*m.ex;inst[o+2]=f.z;inst[o+3]=sz*(f.g?1.5:f.sz);inst[o+4]=f.ph;inst[o+5]=f.h;inst[o+6]=f.v+10*f.g;inst[o+7]=f.d}return n}
const LAND=[[0,.30,.245,.16],[75,.27,.25,.13],[110,.16,.25,.085],[150,.13,.225,.07],[230,.15,.21,.07],[275,.27,.21,.085],[305,.33,.215,.10],[340,.30,.245,.16],[366,.30,.245,.16]];
function season(d){for(let i=1;i<LAND.length;i++)if(d<=LAND[i][0]){const a=LAND[i-1],b=LAND[i],t=(d-a[0])/(b[0]-a[0]);return[1,2,3].map(k=>a[k]+(b[k]-a[k])*t)}return LAND[0].slice(1)}
function frame(now){requestAnimationFrame(frame);if(!cur||!running||document.hidden)return;const idle=now-busy>9000&&!goal;if(last&&idle&&now-last<30)return;let dt=Math.min(.05,(now-(last||now))/1000);last=now;const t=(now-T0)/1000,m=cur,e=1-Math.exp(-dt*4.2);
  st.glow+=((opt.glow?1:0)-st.glow)*e;st.a+=(opt.a-st.a)*e;st.z+=(opt.z-st.z)*e;st.mph+=(opt.mph-st.mph)*e;st.L0+=(opt.L-st.L0)*e;if(opt.to>=0)st.drain+=(.5-Math.sin(Math.asin(1-2*opt.to)/3)-st.drain)*(1-Math.exp(-dt*13));else st.drain+=clamp((opt.drain?1:0)-st.drain,-dt/3.6,dt/3.6);if(opt.drain&&opt.hold&&!st.held){const kh=clamp((st.L0+opt.hold)/(m.mx+st.L0+2),0,1),dh=.5-Math.sin(Math.asin(1-2*kh)/3);if(st.drain>=dh){st.drain=dh;st.at=st.at||now;if(now-st.at>1900)st.held=true}}const k=st.k=st.drain*st.drain*(3-2*st.drain);st.L=st.L0-k*(m.mx+st.L0+2);let dw=((opt.wind-st.wind+540)%360)-180;st.wind+=dw*e;const ls=season(opt.doy);st.land=st.land.map((v,i)=>v+(ls[i]-v)*e);
  if(goal){const g=1-Math.exp(-dt*gr);for(const q in goal)cam[q]+=(goal[q]-cam[q])*g;if(Math.abs(goal.dist-cam.dist)<.004&&Math.abs(goal.yaw-cam.yaw)<.003&&Math.abs(goal.pitch-cam.pitch)<.004&&Math.hypot(goal.x-cam.x,goal.z-cam.z)<.002)goal=null}
  else if(glide){cam.x+=glide[0]*dt;cam.z+=glide[1]*dt;const q=Math.exp(-dt*4.5);glide=[glide[0]*q,glide[1]*q];bound();busy=performance.now();if(Math.hypot(...glide)<.004)glide=null}
  const s=opt.sun,alt=s[1],dy=clamp((alt+.05)/.3,0,1),night=alt<.02,sd=nrm(night?[-.45,.62,-.5]:[s[0],Math.max(alt,.16),s[2]]),warm=clamp(1-alt/.45,0,1),sc=night?[.62,.80,1.12]:[1.75,1.68-.72*warm,1.52-1.12*warm].map(v=>v*(.5+.5*dy)),am=night?[.40,.53,.74]:[.24+.08*dy,.29+.13*dy,.36+.18*dy],bg=night?[.024,.058,.108]:[.0627+.003*dy,.0667+.003*dy,.051+.003*dy];
  const v=view(cam);MV=v.M;E3=v;onView(cam.yaw,st,own,(goal||cam).pitch>1.3);gl.viewport(0,0,cv.width,cv.height);gl.clearColor(...bg,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);gl.disable(gl.BLEND);
  if(sk&&sk.m===cur)sk.a=Math.min(1,sk.a+dt*(calm?99:1.4));
  const com=p=>{gl.useProgram(p.p);const u=p.u;gl.uniformMatrix4fv(u.M,false,v.M);u.sun&&gl.uniform3fv(u.sun,sd);u.sunC&&gl.uniform3fv(u.sunC,sc);u.amb&&gl.uniform3fv(u.amb,am);u.bg&&gl.uniform3fv(u.bg,bg);u.eye&&gl.uniform3fv(u.eye,v.e);u.land&&gl.uniform3fv(u.land,st.land);u.L&&gl.uniform1f(u.L,st.L);u.t&&gl.uniform1f(u.t,calm?0:t%600);u.day&&gl.uniform1f(u.day,night?0:dy);return u};
  let u=com(pT);gl.uniform2f(u.band,st.a+(st.L-st.L0),st.z+(st.L-st.L0));gl.uniform1f(u.glow,(1-k)*st.glow);gl.uniform1f(u.step10,m.step);gl.uniform1f(u.nrm,m.l.nrm||0);gl.uniform1f(u.kd,Math.min(45/m.mx,2.1));gl.uniform1f(u.bare,opt.gold===false?0:1);{const w=cam.yaw,S_=Math.sin(w),C_=Math.cos(w);gl.uniform3f(u.key,-.40*C_-.34*S_,.85,-.40*S_+.34*C_)}{const ok=sk&&sk.m===m;gl.uniform1f(u.skin,ok?sk.a:0);gl.uniform1f(u.dry,k);gl.uniform2f(u.uvk,m.S/m.W,m.S/m.H);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,ok?sk.t:blank);gl.uniform1i(u.tex,0);gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,m.edge);gl.uniform1i(u.edge,1);gl.activeTexture(gl.TEXTURE0)}gl.bindVertexArray(m.land.a);gl.drawElements(gl.TRIANGLES,m.land.n,gl.UNSIGNED_INT,0);
  const put=(n,sh,cb,cy)=>{if(!n)return;u=com(pF);gl.uniform3fv(u.shape,sh);gl.uniform3fv(u.back,cb);gl.uniform3fv(u.belly,cy);gl.bindVertexArray(fishMesh.vao);gl.bindBuffer(gl.ARRAY_BUFFER,ib);gl.bufferSubData(gl.ARRAY_BUFFER,0,inst.subarray(0,n*8));gl.drawElementsInstanced(gl.TRIANGLES,fishMesh.n,gl.UNSIGNED_SHORT,0,n)};
  if(k>.03);else if(opt.mix&&mix.length){const keep=shown;shown=1;school(dt,t);let o=0;kinds.forEach((q,k)=>{put(swim(dt,t,mix.slice(o,o+q.n),.026),q.shape,q.back,q.belly);o+=q.n});shown=keep}else put(swim(dt,t,fish,.027),shape,cols[0],cols[1]);
  gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false);const up=new Float32Array(v.M);for(let q=0;q<4;q++)up[12+q]+=v.M[4+q]*st.L*(st.L>0?m.xl:m.ex);u=com(pW);gl.uniformMatrix4fv(u.M,false,up);const wr=(st.wind+180)*Math.PI/180;gl.uniform2f(u.wind,Math.sin(wr),-Math.cos(wr));gl.uniform1f(u.amp,clamp(st.mph/25,.06,1)*.17);gl.uniform1f(u.foam,1-clamp(k*30,0,1));gl.uniform1f(u.open,1-clamp((k-.96)/.04,0,1));gl.bindVertexArray(m.water.a);gl.drawElements(gl.TRIANGLES,m.water.n,gl.UNSIGNED_INT,0);
  if(opt.gold&&k>.004&&k<.985){const key=m.l.s+Math.round(st.L*20);gl.bindVertexArray(gv);if(key!==goldK){goldK=key;goldN=trace(m,st.L);gl.bindBuffer(gl.ARRAY_BUFFER,gb);gl.bufferSubData(gl.ARRAY_BUFFER,0,gold.subarray(0,goldN*4))}u=com(pG);const hw=2.4*cv.width/cv.clientWidth;gl.uniform3f(u.w,st.L*(st.L>0?m.xl:m.ex),2*hw/cv.width,2*hw/cv.height);gl.uniform1f(u.al,clamp(k*30,0,1));gl.uniform3f(u.ink,1,.76,.27);gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,goldN)}
  if(m.dam){u=com(pG);const hw=2.7*cv.width/cv.clientWidth;gl.uniform3f(u.w,m.dam.y,2*hw/cv.width,2*hw/cv.height);gl.uniform1f(u.al,1);gl.uniform3f(u.ink,.93,.92,.88);gl.bindVertexArray(m.dam.v);gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,m.dam.n)}
  gl.depthMask(true);gl.bindVertexArray(null);
  if(pin){const q=proj(v.M,[pin.x,pin.y,pin.z]);onPin((q[0]+1)/2*cv.clientWidth,(1-q[1])/2*cv.clientHeight,st.L0-pin.e)}}
function pick(px,py){if(!cur||!E3)return;const m=cur,v=E3,nx=px/cv.clientWidth*2-1,ny=1-py/cv.clientHeight*2,a=nx*v.t*v.as,b=(ny+v.off)*v.t,d=nrm([0,1,2].map(i=>v.f[i]+v.r[i]*a+v.u[i]*b));for(let s=.2;s<14;s+=.004){const x=v.e[0]+d[0]*s,y=v.e[1]+d[1]*s,z=v.e[2]+d[2]*s,X=Math.round(x*m.S+m.W/2),Y=Math.round(z*m.S+m.H/2);if(y>.5||X<0||Y<0||X>=m.W||Y>=m.H)continue;const i=Y*m.W+X;if(y<=m.Yf[i]){pin=m.lake[i]?{x,y:m.Yf[i],z,e:el(m,x,z)}:null;if(!pin)onPin(null);onTap(where());return}if(m.lake[i]&&!opt.drain&&y<=st.L*m.ex&&!pick.w){}}pin=null;onPin(null);onTap(null)}
/* the tapped point as a share of the way across and down the lake's map */
const where=()=>pin?{u:(pin.x*cur.S+cur.W/2+.5)/cur.W,v:(pin.z*cur.S+cur.H/2+.5)/cur.H,d:st.L0-pin.e}:null;
/* the ground under a point on the screen, at water level */
function gnd(px,py){const v=view(cam),a=(px/cv.clientWidth*2-1)*v.t*v.as,b=(1-py/cv.clientHeight*2+v.off)*v.t,d=[0,1,2].map(i=>v.f[i]+v.r[i]*a+v.u[i]*b);if(d[1]>-.06)return null;const s=-v.e[1]/d[1],x=v.e[0]+d[0]*s,z=v.e[2]+d[2]*s;return Math.abs(x)+Math.abs(z)>9?null:[x,z]}
/* slide the lake so ground p is back under that point */
function stay(p,px,py){const q=p&&gnd(px,py);if(!q)return[0,0];const d=[p[0]-q[0],p[1]-q[1]];cam.x+=d[0];cam.z+=d[1];return d}
const near=()=>home.dist*.12,wide=()=>home.dist*1.12;
/* you can't lose the lake: the farther out you are, the less it slides */
function bound(c=cam){const m=cur,r=.22+2.2*clamp(1-c.dist/home.dist,0,1),X=m.W/2/m.S,Z=m.H/2/m.S;c.x=clamp(c.x,Math.max(-X,home.x-r),Math.min(X,home.x+r));c.z=clamp(c.z,Math.max(-Z,home.z-r),Math.min(Z,home.z+r));return c}
const send=(c,rate)=>{let y=c.yaw;while(y-cam.yaw>Math.PI)y-=TAU;while(y-cam.yaw<-Math.PI)y+=TAU;c.yaw=y;glide=null;gr=rate||7;if(calm){Object.assign(cam,c);goal=null}else goal=c;busy=performance.now()};
/* zoom by k. With a point, that spot stays put on the screen. Without one, it's the middle */
function step(k,px,py){if(!cur)return;const b=goal?{...goal}:{...cam},d=clamp(b.dist/k,near(),wide()),p=px===undefined?null:gnd(px,py),f=d/b.dist;own=true;if(p){b.x=p[0]+(b.x-p[0])*f;b.z=p[1]+(b.z-p[1])*f}b.dist=d;if(k<1&&d>=home.dist*.97&&Math.abs(b.yaw-home.yaw)<.05){own=false;return send({...home,pitch:b.pitch})}send(bound(b))}
/* The same rules as the maps on your phone, and the same as our Map tab. One finger slides it, two fingers zoom right where they are, and a real twist turns it.
   With a mouse: drag to slide, wheel to zoom, right button to turn and tilt. */
function touch(){const P=new Map;let mv=0,tap=-999,at=[0,0],two=null,vel=[0,0],vt=0,eat=-999;const twice=(x,y)=>{tap=-999;pin=null;onPin(null);onTap(null);cam.dist<home.dist*.2?whole():step(2.4,x,y)},hit=()=>{busy=performance.now();goal=null;glide=null},pair=()=>{const[a,b]=[...P.values()];return{x:(a[0]+b[0])/2,y:(a[1]+b[1])/2,d:Math.max(20,Math.hypot(a[0]-b[0],a[1]-b[1])),a:Math.atan2(b[1]-a[1],b[0]-a[0])}};
  cv.addEventListener("pointerdown",e=>{cv.setPointerCapture(e.pointerId);P.set(e.pointerId,[e.clientX,e.clientY]);mv=P.size>1?99:0;vel=[0,0];two=P.size===2?{...pair(),tw:0,on:false}:null;hit()});
  cv.addEventListener("pointermove",e=>{if(!P.has(e.pointerId)||!cur)return;const o=P.get(e.pointerId),dx=e.clientX-o[0],dy=e.clientY-o[1];mv+=Math.abs(dx)+Math.abs(dy);if(P.size===1&&mv<7)return;hit();own=true;
    if(P.size===1){P.set(e.pointerId,[e.clientX,e.clientY]);if(e.pointerType==="mouse"&&(e.buttons&2||e.shiftKey||e.ctrlKey)){cam.yaw-=dx*.0062;cam.pitch=clamp(cam.pitch+dy*.0045,cur.l.vx?.22:.5,1.52);return}
      const n=performance.now(),q=stay(gnd(...o),e.clientX,e.clientY),s=Math.max(8,n-vt)/1000;vt=n;vel=[vel[0]*.6+q[0]/s*.4,vel[1]*.6+q[1]/s*.4];bound();return}
    P.set(e.pointerId,[e.clientX,e.clientY]);if(P.size!==2||!two)return;const p=gnd(two.x,two.y),n=pair();let a=n.a-two.a;a=Math.atan2(Math.sin(a),Math.cos(a));cam.dist=clamp(cam.dist*two.d/n.d,near(),wide());two.tw+=a;if(two.on)cam.yaw-=a;else if(Math.abs(two.tw)>.26)two.on=true;Object.assign(two,n);stay(p,n.x,n.y);bound()});
  const up=e=>{if(!P.delete(e.pointerId))return;two=null;if(P.size)return;const n=performance.now();if(e.type!=="pointerup")return;if(mv>=9){if(n-vt<70&&mv<90000&&Math.hypot(...vel)>.05){const q=Math.min(1,cam.dist*1.4/Math.hypot(...vel));glide=[vel[0]*q,vel[1]*q]}if(cam.dist>home.dist*1.02){const c={...home,yaw:cam.yaw,pitch:cam.pitch};glide=null;send(c)}return}
    if(e.timeStamp-tap<320&&Math.hypot(e.clientX-at[0],e.clientY-at[1])<40)twice(...at);else{tap=e.timeStamp;at=[e.clientX,e.clientY];pick(...at)}};cv.addEventListener("pointerup",up);cv.addEventListener("pointercancel",up);cv.addEventListener("contextmenu",e=>e.preventDefault());
  /* the first tap opens the depth card, and the second one can land on it. It still counts as a double tap */
  document.addEventListener("pointerdown",e=>{if(e.target!==cv&&e.timeStamp-tap<320&&Math.hypot(e.clientX-at[0],e.clientY-at[1])<40){e.preventDefault();e.stopPropagation();eat=performance.now();twice(...at)}},true);document.addEventListener("click",e=>{if(performance.now()-eat<500){e.preventDefault();e.stopPropagation()}},true);
  cv.addEventListener("wheel",e=>{e.preventDefault();if(!cur)return;hit();own=true;const p=gnd(e.clientX,e.clientY);cam.dist=clamp(cam.dist*Math.exp(e.deltaY*.0014),near(),wide());stay(p,e.clientX,e.clientY);bound()},{passive:false})}
const whole=()=>{if(!cur)return;own=false;pin=null;onPin(null);send({...home},5)};
return{step,whole,north(){if(cur){own=true;send(aim(0,(goal||cam).pitch),5)}},tilt(){if(cur){own=true;const b=goal?{...goal}:{...cam};b.pitch=b.pitch>1.3?.98:1.5;send(b,6)}},init,free,skin,skinned:()=>!!(sk&&sk.m===cur&&sk.a>=1),async show(l,o){const m=await build(l);cur=m;pin=null;onPin(null);Object.assign(opt,o,{drain:false,to:-1});Object.assign(st,{L0:opt.L,L:opt.L,a:opt.a,z:opt.z,glow:opt.glow?1:0,drain:0,wind:opt.wind,mph:opt.mph,land:season(opt.doy)});busy=performance.now();last=0;own=false;fit(true);stock();crowd(kinds);return m},
  set(o){Object.assign(opt,o)},fish(s,c){shape=s;cols=c},count(n){shown=n},crowd,follow,restock(){if(cur)stock()},/* h: how far down to stop and wait a moment, where about half the lake is dry */drain(v,h){opt.drain=v;opt.to=-1;opt.hold=v&&h||0;st.held=false;st.at=0;busy=performance.now()},/* k: 0 is the lake as it sits today, 1 is dry. share(h) is where h feet down falls between them */level(k){opt.drain=true;opt.hold=0;opt.to=clamp(k,0,1);st.held=false;st.at=0;busy=performance.now()},share(h){return cur?clamp((st.L0+h)/(cur.mx+st.L0+2),0,1):-1},get byHand(){return !!opt.drain&&opt.to>=0},get draining(){return !!opt.drain},onPin(f){onPin=f},onTap(f){onTap=f},unpin(){pin=null;onPin(null)},onView(f){onView=f},pause(v){running=!v;last=0},refit(){if(cur)fit(false)},_:()=>({cam,st,opt,fish,cur,home,own,gnd,still:!goal&&!glide}),spin(y,p,d){cam.yaw=home.yaw+y;cam.pitch=p;cam.dist=home.dist*d;goal=null;glide=null}}
})();
