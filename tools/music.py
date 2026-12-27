"""The app's own quiet. 16 slow bars at 60 beats a minute, all made here: water from Ernesto's own video up front, a soft guitar well behind it, and a low warm note under each chord. No drums. No samples from anybody's song.
Everything wraps around, so it loops with no seam."""
import numpy as np,subprocess
from scipy.signal import lfilter,butter,sosfilt,fftconvolve
SR=44100;BPM=60;B=60/BPM;BAR=4*B;L=int(round(16*BAR*SR));rng=np.random.default_rng(1227)
bus=lambda:np.zeros((L,2))
def put(b,x,t,pan=0,g=1):
    i=np.arange(len(x))+int(round(t*SR));a=(pan+1)*np.pi/4;np.add.at(b,(i%L,0),x*g*np.cos(a));np.add.at(b,(i%L,1),x*g*np.sin(a))
flt=lambda x,f,k,o=2:sosfilt(butter(o,f,k,fs=SR,output='sos'),x,axis=0)
hz=lambda m:440*2**((m-69)/12)
def pluck(m,dur=2.6,v=1,soft=2600):
    """a string: a short burst of noise going around a loop the length of the note, losing a little brightness each time"""
    f=hz(m)*(1+rng.normal(0,.0006));P=SR/f-1.0;N=int(P);fr=P-N;n=int(dur*SR);x=np.zeros(n);k=int(SR/f);e=flt(rng.uniform(-1,1,k),min(soft*(.7+.5*v),9000),'low',1);e-=e.mean();x[:k]=e;j=int(k*.19);x[j:j+k]-=.75*e
    d=.10+.05*(m<52);lp=np.array([d,1-2*d,d]);h=np.convolve(lp,[1-fr,fr])*np.exp(-6.9/(f*(3.4 if m<55 else 2.5)));a=np.zeros(N+len(h));a[0]=1;a[N:N+len(h)]-=h
    y=lfilter([1],a,x);y=y/np.abs(y).max()*v
    body=y+.55*flt(y,[85,125],'band')+.5*flt(y,[185,260],'band')+.25*flt(y,[380,520],'band');fade=int(.05*SR);body[-fade:]*=np.linspace(1,0,fade);body[:40]*=np.linspace(0,1,40);return body
def tone(f,d,dec,sweep=0,sat=1):
    t=np.arange(int(d*SR))/SR;ph=2*np.pi*np.cumsum(f*(1+sweep*np.exp(-t*38)))/SR;return np.tanh(np.sin(ph)*sat)/np.tanh(sat)*np.exp(-t/dec)*np.minimum(1,t/.002)
gt,lead,bs,dr=bus(),bus(),bus(),bus()
CH=[(45,52,57,60,64),(43,50,55,59,62),(41,48,53,57,60),(40,47,52,56,59)]            # A minor, G, F, E: older than anybody's copyright
PAT=[[(0,0),(1,2),(1.5,3),(2.5,4)],[(0,1),(1,3),(2,2)],[(0,0),(1,2),(2,4),(2.5,3)],[(0,1),(1.5,2)]]
for bar in range(16):
    c=CH[(bar//2)%4]
    for b,q in PAT[bar%4]:
        v=(.62 if b==0 else .42)*(1+rng.normal(0,.08));put(gt,pluck(c[q],4.2,v,1500),max(0,bar*BAR+b*B+rng.normal(0,.014)),pan=-.25+.12*q)
MEL={3:[(2,67,1)],5:[(1,69,1)],7:[(2,68,1)],9:[(1,72,1),(2.5,71,1)],11:[(1.5,67,1)],13:[(1,69,1),(3,72,1)],15:[(1,71,1)]}
for bar,N_ in MEL.items():
    for b,m,d in N_:put(lead,pluck(m,4.0,.42,1700),bar*BAR+b*B+rng.normal(.004,.004),pan=.28)
for k in range(8):
    c=CH[k%4];n=int((2*BAR+3)*SR);t=np.arange(n)/SR;env=np.clip(t/2.6,0,1)**2*(3-2*np.clip(t/2.6,0,1))*np.clip((n/SR-t)/3,0,1)**2
    for m,a in((c[0]-12 if c[0]>=43 else c[0],.5),(c[0],.42),(c[1],.30),(c[2],.16)):
        for det,pan in((-.0011,-.5),(.0011,.5)):put(bs,a*env*(np.sin(2*np.pi*hz(m)*(1+det)*t+rng.uniform(0,6))+.12*np.sin(4*np.pi*hz(m)*(1+det)*t)),k*2*BAR,pan)
# one small room for all of it
def room(b,sec=3.2):
    n=int(sec*SR);t=np.arange(n)/SR;ir=np.stack([flt(rng.normal(0,1,n),[250,4200],'band')*np.exp(-t/(sec/5.5)) for _ in(0,1)],1);ir[:int(.012*SR)]=0;ir/=np.sqrt((ir**2).sum(0));F=np.fft.rfft(b,axis=0)*np.fft.rfft(np.vstack([ir,np.zeros((L-n,2))]),axis=0);return np.fft.irfft(F,L,axis=0)
raw=subprocess.run(['ffmpeg','-v','error','-i','water.wav','-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout;w=np.frombuffer(raw,np.float32).reshape(-1,2).astype(float);w=flt(flt(w,180,'high'),6500,'low');X=int(1.5*SR)
while len(w)<L+X:
    f=np.linspace(0,1,X)[:,None];w=np.vstack([w[:-X],w[-X:]*np.sqrt(1-f)+w[:X]*np.sqrt(f),w[X:]])
f=np.linspace(0,1,X)[:,None];W=w[:L].copy();W[:X]=w[:X]*np.sqrt(f)+w[L:L+X]*np.sqrt(1-f);W/=np.sqrt((W**2).mean())
wrap=lambda b,fn:fn(np.vstack([b[-SR:],b]))[SR:]
G=wrap(gt*.5+lead*.5,lambda x:flt(x,3200,'low',1));nz=lambda x:x/np.sqrt((x**2).mean());mus=nz(G)*.8+nz(room(gt*.5+lead*.6))*.62+nz(bs)*.42
mus/=np.sqrt((mus**2).mean());mix=mus*.036+W*.034;mix=np.tanh(mix*1.25)/1.25;mix=wrap(mix,lambda x:flt(x,32,'high'))
pad=int(.25*SR);out=np.vstack([mix[-pad:],mix,mix[:pad]]);print('seconds',L/SR,'peak',round(np.abs(out).max(),3),'level by part',{n:round(float(np.sqrt((x**2).mean())),4) for n,x in(('music',mus*.036),('water',W*.034))})
np.save('quiet.npy',mix.astype(np.float32));p=lambda x:(np.clip(x,-1,1)*32767).astype('<i2').tobytes()
subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar',str(SR),'-ac','2','-i','-','-map_metadata','-1','-c:a','libmp3lame','-b:a','72k','music.mp3'],input=p(out),check=True)
two=np.vstack([mix,mix]);n=SR*2;two[:n]*=np.linspace(0,1,n)[:,None];two[-n*2:]*=np.linspace(1,0,n*2)[:,None];subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar',str(SR),'-ac','2','-i','-','-c:a','libmp3lame','-b:a','160k','quiet.mp3'],input=p(two),check=True)
