# Musique et bruitages synthétisés + voix off du dossier voix/.
import numpy as np,wave,json,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
S=json.load(open('story.json'));LG=S['lignes'];REP=S['rep'];sr=44100;D=S['duree'];n=int(sr*D);rg=np.random.default_rng(5);VX=np.zeros(n+sr*3);X=np.zeros(n+sr*3);MU=np.zeros(n+sr*3)
def add(t,x,g=1,b=None):
    b=X if b is None else b;i=int(t*sr);x=x[:max(0,len(b)-i)];b[i:i+len(x)]+=x*g
tt=lambda d:np.arange(int(d*sr))/sr
def lpf(x,f):F=np.fft.rfft(x);q=np.fft.rfftfreq(len(x),1/sr);return np.fft.irfft(F/(1+(q/f)**4),len(x))
bpf=lambda x,a,b:lpf(x,b)-lpf(x,a);nz=lambda d:rg.standard_normal(int(d*sr));sweep=lambda f:np.sin(2*np.pi*np.cumsum(f)/sr)
def wav(f):
    with wave.open(f) as o:return np.frombuffer(o.readframes(1<<30),'<i2')/32768
for i,(s,a,l) in enumerate(LG):add(a,wav(f'voix/{i:02d}.wav'),1.5,VX)
# égalisation : chaque voix reste audible sur un téléphone
def eq(x,w):lo,hi,g={'H':(.45,1.2,1.75),'G':(.3,.7,1.8),'N':(.75,2.5,2.0)}[w];return (x-lo*lpf(x,230)+hi*bpf(x,1000,5000))*g
for q in REP:add(q['a'],eq(wav(q['son']),q['qui']),1,VX)
T=lambda i,u=0:max(0,LG[i][1]-.07)+u;NE=lambda i,u=0:LG[i][1]+LG[i][2]+u;E=lambda i:max([NE(i)]+[q['a']+q['d'] for q in REP if q['plan']==i])
def thud(f=70):t=tt(.35);return .7*np.tanh(3*sweep(f*(1+2*np.exp(-t*35)))*np.exp(-t*13))+bpf(nz(.35),300,2500)*np.exp(-t*28)*1.6
def boing(d=.6,f=170):t=tt(d);return np.sin(2*np.pi*np.cumsum(f*(1+.55*np.sin(2*np.pi*13*t*(1+t))*np.exp(-t*4)))/sr)*np.exp(-t*5)
def whoosh(d):t=tt(d);return bpf(nz(d),500,3800)*np.sin(np.pi*t/d)**2
def squeak(d,a,b):t=tt(d);return np.sign(sweep(np.linspace(a,b,len(t))+40*np.sin(2*np.pi*23*t)))*np.sin(np.pi*t/d)*.5
def bell(f,d=1.1):t=tt(d);return sum(np.sin(2*np.pi*f*k*t)*np.exp(-t*(3+k*2))*g for k,g in((1,1),(2.76,.5),(5.4,.25)))
def crac():
    o=bpf(nz(.5),300,6000)*np.exp(-tt(.5)*22)
    for q in rg.random(16)*.32:i=int(q*sr);z=bpf(nz(.02),800,7000)*np.exp(-tt(.02)*150);o[i:i+len(z)]+=z*2*rg.random()
    return o
def zap(d=.5):t=tt(d);return lpf(np.sign(np.sin(2*np.pi*100*t))*(rg.random(len(t))>.35),5000)*np.exp(-t*4)+bpf(nz(d),2000,9000)*np.exp(-t*9)
def rustle(d):t=tt(d);return bpf(nz(d),1500,8000)*(.3+.7*np.abs(np.sin(2*np.pi*4.5*t+rg.random())))*np.sin(np.pi*t/d)
def wah(t0,g=.16):
    for k,(f,d) in enumerate(((233,.3),(220,.3),(208,.3),(196,.9))):
        t=tt(d);v=f*(1+.02*np.sin(2*np.pi*6*t)*(k==3));x=lpf(2*((np.cumsum(v)/sr)%1)-1 if np.ndim(v) else 2*((f*t)%1)-1,900);add(t0+k*.32,x*np.minimum(1,t*30)*np.minimum(1,(d-t)*12),g)
# --- bruitages par plan
def pop(f=400,g=.3):q=tt(.1);return np.sin(2*np.pi*(f*q+f*6*q*q))*np.exp(-q*30)*g/.3
def sifflet(d):t=tt(d);return (np.sin(2*np.pi*2350*t+3*np.sin(2*np.pi*32*t))+.3*bpf(nz(d),1800,5000))*np.minimum(1,t*60)*np.minimum(1,(d-t)*30)
def ronfle(d=.9):t=tt(d);return lpf(np.sign(np.sin(2*np.pi*(55+10*t)*t))*(.6+.4*np.sin(2*np.pi*23*t)),420)*np.sin(np.pi*t/d)
def bip(f,d=.07):t=tt(d);return np.sin(2*np.pi*f*t)*np.minimum(1,t*300)*np.minimum(1,(d-t)*200)
def galop(t):
    for k in(0,.09,.18):add(t+k,thud(120),.09)
add(0,sifflet(.2),.14);[add(T(0,.3)+k*.483,whoosh(.25),.1) for k in range(5)]
add(E(1)+.05,sifflet(.22),.13);add(T(2,.35),whoosh(.4),.25);[add(E(2)-.1+k*.2,bpf(nz(.06),1500,5000)*np.exp(-tt(.06)*50),.18) for k in range(3)]
add(NE(3)-.1,squeak(.3,180,330),.05);add(NE(3,.02),thud(60),.5);add(T(4,.7),bell(1319),.09)
add(T(5),thud(50),.8);[add(NE(5,-.1)+k*.95,ronfle(.8),.3) for k in range(1)];add(T(5,.05),whoosh(.2),.2)
add(E(6)-.05,squeak(.4,260,520),.045);add(T(7),thud(45),.8);add(T(7,.03),bell(220,1.2),.12);add(E(7)+.05,bell(1568),.1)
add(T(8,-.25),whoosh(.4),.2);[add(T(9,.05)+k*.483,boing(.25,210),.06) for k in range(3)]
add(NE(10,.1),whoosh(.3),.25);add(NE(10,.4),thud(36),1.5);add(NE(10,.4),crac(),.7);add(T(11),bpf(nz(.8),60,900)*np.exp(-tt(.8)*5),.5);[add(E(11)+k*.13,thud(140),.18) for k in range(3)]
add(T(12,.1),bell(2093,.5),.13);add(T(12,.25),bell(2093,.5),.13);[add(T(12,.5)+k*.35,thud(110),.22) for k in range(4)]
add(E(13)-.05,pop(300),.2);add(T(14),thud(48),.8);add(T(14,.02),bell(392,1.4),.12)
for k in np.arange(0,T(16)-T(15),.29):galop(T(15)+k)
add(T(15),whoosh(1.2),.15);add(T(16)-.3,squeak(.28,900,300),.06)
[add(T(16,.1)+k*.45,bpf(nz(.25),600,2500)*np.hanning(len(tt(.25))),.08) for k in range(5)];[add(E(16)+k*.08,bell(f,.6),.08) for k,f in enumerate((1047,784,523))]
[add(T(17,.1)+k*.09,bell(f),.08) for k,f in enumerate((784,988,1175,1568))]
add(E(18)-.05,rustle(.45),.4);add(T(19,.12),pop(180),.6);add(T(19,.02),crac(),.25);add(NE(19,-.02),boing(.5,240),.22);[add(E(19)+k*.1,bell(f),.11) for k,f in enumerate((1047,1319,1568,2093))]
[add(T(20,.1)+k*.07,bip(700+k*45,.04),.055) for k in range(15)];[add(NE(20,.0)+k*.12,bip(1650,.09),.05) for k in range(3)]
add(T(21,-.2),whoosh(.3),.2);add(E(21)+.05,boing(.5,130),.2)
[add(T(22)+k*.5,bpf(nz(.03),2500,7000)*np.exp(-tt(.03)*150),.3) for k in range(5)];add(E(22),squeak(.4,300,140),.06)
[add(T(23)+k*.09,bell(f),.12) for k,f in enumerate((784,1047,1319,1568,2093))];add(T(23),bpf(nz(.3),500,6000)*np.exp(-tt(.3)*16),.35);add(E(23)+.1,sifflet(.35),.13)
# --- petite musique : marche en pizzicato, coupée pendant le noir et le choc du calendrier
B=.2415;ch=[(48,(60,64,67)),(43,(59,62,67)),(45,(60,64,69)),(41,(60,65,69)),(48,(60,64,67)),(40,(59,64,67)),(41,(60,65,69)),(43,(59,62,65))];mel=[79,None,76,79,81,None,79,None,77,76,74,None,76,None,None,None,79,None,76,79,84,None,83,81,79,77,74,71,72,None,None,None];hz=lambda m:440*2**((m-69)/12)
def pz(f,d=.3):t=tt(d);return (np.sin(2*np.pi*f*t)+.4*np.sin(4*np.pi*f*t)*np.exp(-t*12))*np.exp(-t*13)
def ba(f):t=tt(.28);return lpf(np.sin(2*np.pi*f*t)+.5*np.sin(4*np.pi*f*t),800)*np.minimum(1,t*90)*np.exp(-t*7)
for b in range(int(D/B)):
    r0,c=ch[(b//4)%8];t=b*B
    if b%2==0:add(t,ba(hz(r0-(5 if b%4==2 else 0))),.32,MU)
    else:
        for m in c:add(t,pz(hz(m)),.085,MU)
        q=nz(.05);add(t,(q-lpf(q,6500))*np.exp(-tt(.05)*70),.05,MU)
    m=mel[b%32]
    if m:add(t,pz(hz(m),.4),.12,MU)
g=np.full(len(MU),1.2)
for s,a,l in LG+[(0,q['a'],q['d']) for q in REP]:g[int((a-.05)*sr):int((a+l+.05)*sr)]=.58
for a,b in((T(5),T(6)),(NE(10),T(12)),(T(14),T(15)),(T(19)-.15,T(19,.1)),(T(22),T(23))):g[int(a*sr):int(b*sr)]=0
w=int(.05*sr);g=np.convolve(g,np.ones(w)/w,'same')
Y=np.tanh((VX+X*.7+MU*g*.8)[:n]*.85);Y*=.89/np.abs(Y).max();Y[-sr//8:]*=np.linspace(1,0,len(Y[-sr//8:]))
with wave.open('a.wav','wb') as o:o.setnchannels(2);o.setsampwidth(2);o.setframerate(sr);o.writeframes((np.stack([Y,Y],1)*32767).astype('<i2').tobytes())
print('son',D,'s')
