# Musique et bruitages synthétisés + voix off du dossier voix/.
import numpy as np,wave,json,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
S=json.load(open('story.json'));LG=S['lignes'];sr=44100;D=S['duree'];n=int(sr*D);rg=np.random.default_rng(5);VX=np.zeros(n+sr*3);X=np.zeros(n+sr*3);MU=np.zeros(n+sr*3)
def add(t,x,g=1,b=None):
    b=X if b is None else b;i=int(t*sr);x=x[:max(0,len(b)-i)];b[i:i+len(x)]+=x*g
tt=lambda d:np.arange(int(d*sr))/sr
def lpf(x,f):F=np.fft.rfft(x);q=np.fft.rfftfreq(len(x),1/sr);return np.fft.irfft(F/(1+(q/f)**4),len(x))
bpf=lambda x,a,b:lpf(x,b)-lpf(x,a);nz=lambda d:rg.standard_normal(int(d*sr));sweep=lambda f:np.sin(2*np.pi*np.cumsum(f)/sr)
def wav(f):
    with wave.open(f) as o:return np.frombuffer(o.readframes(1<<30),'<i2')/32768
for i,(s,a,l) in enumerate(LG):add(a,wav(f'voix/{i:02d}.wav'),1.5,VX)
T=lambda i,u=0:max(0,LG[i][1]-.07)+u;E=lambda i:LG[i][1]+LG[i][2]
def thud(f=70):t=tt(.35);return sweep(f*(1+2*np.exp(-t*35)))*np.exp(-t*13)+bpf(nz(.35),150,1400)*np.exp(-t*28)*.7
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
add(0,bell(1319),.16);add(.12,bell(1568),.13)
add(T(1,.2),whoosh(.4),.3);[add(T(1,.6+.3*k),(lambda q:np.sin(2*np.pi*(900+1500*q*8)*q)*np.exp(-q*45))(tt(.08)),.16) for k in range(3)]
add(T(2,.2),whoosh(.5),.3);[add(T(3,.15+.42*k),squeak(.3,500,720),.04) for k in range(3)]
add(T(4,.5),thud(80),.6);add(T(4,.95),thud(65),.8);add(T(4,1.0),boing(.5,120),.18)
add(T(5,.45),bell(1760),.16);add(T(6,0),thud(48),.9);add(T(6,.02),bell(392,1.4),.13)
add(T(7,.75),squeak(.4,300,520),.04);add(T(8,.4),rustle(.9),.25)
add(E(9)-.1,squeak(.45,200,420),.05);add(T(9,.05),rustle(.9),.14);add(T(10,0),squeak(E(10)-T(10)+.3,380,900),.06);add(T(10,.05),rustle(1),.4)
add(T(11)-.24,zap(.55),.4);add(T(11),thud(38),1.2);add(T(11,.3),lpf(sweep(np.linspace(420,40,int(.7*sr))),1200)*np.exp(-tt(.7)*2),.2)
for k in range(5):q=tt(.05);add(T(11,.9)+k*.62,bpf(nz(.05),2500,6000)*np.exp(-q*90),.12)
add(T(12,.55),boing(.35,520),.12);add(T(13),bpf(nz(.04),1500,6000)*np.exp(-tt(.04)*120),.9)
add(T(14,.02),whoosh(.4),.5);[add(E(14)+k*.1,bell(f),.11) for k,f in enumerate((1047,1319,1568,2093))]
for k in range(8):add(T(15,.1)+k*.17,bpf(nz(.09),5000,12000)*np.exp(-tt(.09)*35),.16)
[add(T(16,1.0)+k*.33,thud(110),.25) for k in range(4)];add(T(17,.2),whoosh(.4),.25);add(T(17,1.1),bell(2637,.6),.12)
def mouche(d):t=tt(d);return lpf(2*((np.cumsum(190+25*np.sin(2*np.pi*1.7*t)+12*np.sin(2*np.pi*5*t))/sr)%1)-1,1800)*(.6+.4*np.sin(2*np.pi*1.1*t))*np.minimum(1,t*8)*np.minimum(1,(d-t)*8)
add(T(18),mouche(T(19)-T(18)),.045)
for k in range(7):f=rg.integers(180,420);q=tt(.12);add(T(19,.25)+k*.13,np.sin(2*np.pi*(f*q+f*3*q*q))*np.exp(-q*24),.22)
add(T(19,1.0),squeak(.5,240,110),.07);add(T(20,.2),rustle(.9),.3)
add(T(22),crac(),.85);add(T(22),thud(55),.8);add(T(22,.1),rustle(.6),.3);add(T(22,.3),boing(.6,150),.15)
for k in np.arange(0,1.5,.35):add(T(23)+k,thud(75),.5);add(T(23)+k,rustle(.25),.4)
add(T(24,.24),boing(.7,240),.3);add(T(24,.24),whoosh(.25),.4);[add(E(25)+.03+k*.09,bell(f),.09) for k,f in enumerate((784,988,1175,1568))]
add(T(26,.75),whoosh(.4),.3);add(T(27,.3),whoosh(.3),.6);add(T(27,.55),thud(40),1.2);add(T(27,.55),bell(262,1.8),.14)
wah(T(28,.05));add(T(29,.5),thud(75),.7);add(T(29,.75),thud(90),.5);add(T(29,1.4),thud(70),.8);add(T(29,1.42),boing(.5,120),.18)
# --- petite musique : marche en pizzicato, coupée pendant le noir et le choc du calendrier
B=.29;ch=[(48,(60,64,67)),(43,(59,62,67)),(45,(60,64,69)),(41,(60,65,69)),(48,(60,64,67)),(40,(59,64,67)),(41,(60,65,69)),(43,(59,62,65))];mel=[79,None,76,79,81,None,79,None,77,76,74,None,76,None,None,None,79,None,76,79,84,None,83,81,79,77,74,71,72,None,None,None];hz=lambda m:440*2**((m-69)/12)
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
g=np.full(len(MU),.75)
for s,a,l in LG:g[int((a-.05)*sr):int((a+l+.05)*sr)]=.36
for a,b in((T(11)-.24,T(13)),(T(6),E(6)+.1),(T(21),T(22,.5)),(T(27,.3),T(29))):g[int(a*sr):int(b*sr)]=0
w=int(.05*sr);g=np.convolve(g,np.ones(w)/w,'same')
Y=np.tanh((VX+X*.8+MU*g)[:n]*1.05);Y*=.89/np.abs(Y).max();Y[-sr//8:]*=np.linspace(1,0,len(Y[-sr//8:]))
with wave.open('a.wav','wb') as o:o.setnchannels(2);o.setsampwidth(2);o.setframerate(sr);o.writeframes((np.stack([Y,Y],1)*32767).astype('<i2').tobytes())
print('son',D,'s')
