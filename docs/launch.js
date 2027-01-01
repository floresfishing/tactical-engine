/* The launch call. Pick a day and it says when it's good to be on the water, which ramp is calmest in that wind, and what to watch for.
   Everything here comes from the Weather Service's hour by hour forecast and the ramps in near.js. It's the forecast, so it can be wrong. */
window.Launch=(()=>{const HR=36e5,R=Math.PI/180,DN=["north","northeast","east","southeast","south","southwest","west","northwest"],CD={N:0,NNE:0,NE:1,ENE:2,E:2,ESE:2,SE:3,SSE:4,S:4,SSW:4,SW:5,WSW:6,W:6,WNW:6,NW:7,NNW:0};
const rate=(w,g)=>w>=15||g>=22?2:w<10&&!(g>=15)?0:1,clk=h=>(h%12||12)+(h%24<12?" AM":" PM"),max=(a,f)=>Math.max(...a.map(f)),min=(a,f)=>Math.min(...a.map(f));
/* sunrise and sunset for a spot, good to a couple of minutes */
function sun(ymd,la,lo){const[y,m,d]=ymd.split("-").map(Number),n=Math.round((Date.UTC(y,m-1,d)-Date.UTC(2000,0,1))/864e5),J=n-lo/360,M=(357.5291+.98560028*J)%360,C=1.9148*Math.sin(M*R)+.02*Math.sin(2*M*R)+.0003*Math.sin(3*M*R),L=(M+C+282.9372)%360,T=J+.0053*Math.sin(M*R)-.0069*Math.sin(2*L*R),D=Math.asin(Math.sin(L*R)*Math.sin(23.44*R)),H=Math.acos(Math.max(-1,Math.min(1,(Math.sin(-.833*R)-Math.sin(la*R)*Math.sin(D))/(Math.cos(la*R)*Math.cos(D)))))/R,k=t=>Date.UTC(2000,0,1,12)+t*864e5;return[k(T-H/360),k(T+H/360)]}
/* the daylight hours of each day that's left, a week out at the most */
function days(v,p){const by={};for(const q of v.all)if(q.e>Date.now())(by[q.y]=by[q.y]||[]).push(q);const now=v.all.find(q=>q.e>Date.now()),o=[];
  for(const y in by){const[a,b]=sun(y,p[0],p[1]),Q=by[y].filter(q=>q.e>a-HR/2&&q.t<b);if(Q.length<(y===now.y?2:5))continue;const t=new Date(y+"T18:00:00Z"),df=Math.round((t-new Date(now.y+"T18:00:00Z"))/864e5),G=(z)=>new Date(z).toLocaleTimeString("en-US",{timeZone:v.tz,hour:"numeric",minute:"2-digit"});
    o.push({y,Q,df,n:df===0?"Today":df===1?"Tomorrow":t.toLocaleDateString("en-US",{weekday:"long",timeZone:"UTC"}),up:a>Date.now()?G(a):"",down:G(b),...call(Q)})}return o.slice(0,7)}
/* stretches of the day that feel the same, then the words for it */
function call(Q){const S=[];for(const q of Q){const r=rate(q.w,q.g),l=S[S.length-1];l&&l.r===r?l.q.push(q):S.push({r,q:[q]})}
  const big=r=>S.filter(s=>s.r===r).reduce((a,b)=>b.q.length>(a?a.q.length:0)?b:a,null),g=big(0),y=big(1),from=s=>clk(s.q[0].h),to=s=>clk(s.q[s.q.length-1].h+1),first=s=>s.q[0]===Q[0],last=s=>s.q[s.q.length-1]===Q[Q.length-1];let c,t,use=Q;
  if(g&&g.q.length===Q.length){c=0;t="Good all day"}else if(g&&g.q.length>=2){c=g.q.length>=4?0:1;use=g.q;t=first(g)?"Good until "+to(g):last(g)?"Good after "+from(g):"Good "+from(g)+" to "+to(g)}
  else if(y&&y.q.length>=Q.length-2){c=1;t="Choppy all day"}else if(y&&y.q.length>=2){c=1;use=y.q;t=first(y)?"Choppy until "+to(y)+", then too much":last(y)?"Too much until "+from(y)+", then choppy":"Choppy "+from(y)+" to "+to(y)}else{c=2;t="Too much wind"}
  return{c,t,use}}
const way=Q=>{let x=0,y=0;for(const q of Q){const a=CD[q.d];if(a===undefined)continue;x+=Math.sin(a*45*R)*q.w;y+=Math.cos(a*45*R)*q.w}return Math.hypot(x,y)<Q.length*2?-1:(Math.round(Math.atan2(x,y)/R/45)+8)%8};
function why(D){const Q=D.Q,a=min(Q,q=>q.w),b=max(Q,q=>q.w),g=max(Q,q=>q.g),top=Q.find(q=>q.w===b),d1=way(Q.slice(0,Math.ceil(Q.length/3))),d2=way(Q.slice(-Math.ceil(Q.length/3))),turn=d1>=0&&d2>=0&&Math.min((d1-d2+8)%8,(d2-d1+8)%8)>=3,d=way(Q),r=max(Q,q=>q.r),L=[];
  L.push((b<1?"No wind to speak of":a===b?"Wind around "+b:"Wind "+a+" to "+b+", most around "+clk(top.h))+(g>=b+5?", gusts to "+g:"")+"."+(turn?" It starts out of the "+DN[d1]+" and swings around to the "+DN[d2]+".":d>=0&&b?" Out of the "+DN[d]+".":""));
  if(Q.some(q=>/thunder/i.test(q.s)))L.push("<b>Lightning is possible. If you hear thunder, get off the water.</b>");else if(r>=20)L.push(r+"% chance of "+(Q.some(q=>/snow|sleet|ice|freez/i.test(q.s))?"snow or ice":"rain")+".");
  const lo=min(Q,q=>q.f),hi=max(Q,q=>q.f),th=Q.find(q=>q.f>32);if(lo<=32)L.push(th?"Below freezing until "+clk(th.h)+", so the ramp could be slick.":"Below freezing all day, so the ramp could be slick.");
  L.push("Air "+(lo===hi?lo:lo+" to "+hi)+"°. "+(D.up?"Sunrise "+D.up+", sunset ":"Sunset ")+D.down+".");if(D.df>2)L.push("That's a few days out, so check it again the night before.");return L}
/* the calmest place to put in: the least open water for that wind to cross */
function ramps(list,D){const d=way(D.use),R0=list.map(r=>({r,f:d<0?0:r[3][d]}));if(d>=0)R0.sort((a,b)=>a.f-b.f);return{d,a:R0}}
return{rate,days,why,ramps,way,DN,clk}})();
