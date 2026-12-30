# Musique et bruitages synthétisés, plus les voix du dossier voix/ (voir voix.py).
import numpy as np,wave,json,os,unicodedata
os.chdir(os.path.dirname(os.path.abspath(__file__)))
S=json.load(open('story.json'));P=S['pauses'];sr=44100
D=S['duree']+sum(p[1] for p in P);n=int(sr*D);rg=np.random.default_rng(5);X=np.zeros(n+sr*3);MU=np.zeros(n+sr*3)
out=lambda t:t+sum(p[1] for p in P if p[0]<t)
def add(t,x,g=1,b=None):
    b=X if b is None else b;i=int(t*sr);x=x[:max(0,len(b)-i)];b[i:i+len(x)]+=x*g
tt=lambda d:np.arange(int(d*sr))/sr
def lpf(x,f):F=np.fft.rfft(x);q=np.fft.rfftfreq(len(x),1/sr);return np.fft.irfft(F/(1+(q/f)**4),len(x))
bpf=lambda x,a,b:lpf(x,b)-lpf(x,a);nz=lambda d:rg.standard_normal(int(d*sr))
sweep=lambda f:np.sin(2*np.pi*np.cumsum(f)/sr)
# --- voix : les voyelles du texte donnent le timbre
FO={'a':(800,1250,2600),'e':(480,1750,2500),'i':(300,2250,3000),'o':(470,900,2500),'u':(320,1300,2300),'y':(300,2250,3000)}
VO={'A':(205,1.05),'B':(300,1.2),'C':(98,.84),'D':(430,1.5)}
def voice(who,s,d):
    f0,k=VO[who];c=unicodedata.normalize('NFD',s.lower());c=''.join(q for q in c if q.isalpha() or q==' ').replace('ou','u').replace('ai','e').replace('oi','a').replace('au','o').replace('qu','k')
    v=[(q,c[i-1] if i else ' ') for i,q in enumerate(c) if q in FO and not(i and c[i-1] in FO)] or [('a','k')]
    st=min(.19,(d-.3)/len(v));o=np.zeros(int((d+.4)*sr));q=s.strip()[-1]=='?'
    for i,(w,pr) in enumerate(v):
        L=st*(1.5 if i==len(v)-1 else .95);t=tt(L);u=i/max(1,len(v)-1);p=f0*(1+.1*np.sin(i*2.4+len(s)))*(1+(.4*u**3 if q else -.17*u))
        f=p*(1+.03*np.sin(2*np.pi*6*t)+(.22*(t/L)**2 if q and i==len(v)-1 else 0));x=2*((np.cumsum(f)/sr)%1)-1+.05*nz(L)[:len(t)]
        F=np.fft.rfft(x);h=np.fft.rfftfreq(len(x),1/sr);H=sum(g/(1+((h-a*k)/bw)**2) for a,bw,g in zip(FO[w],(90,130,190),(1,.6,.28)));y=np.fft.irfft(F*(H+.015),len(x))
        y*=np.minimum(1,t/.018)*np.minimum(1,(L-t)/.045);y/=np.abs(y).max()+1e-9
        if pr in 'stcfkpzjg':z=nz(.045);z=(z-lpf(z,2500))*np.hanning(len(z));j=int(max(0,i*st-.03)*sr);o[j:j+len(z)]+=z*.13
        j=int(i*st*sr);o[j:j+len(y)]+=y
    return o
def wav(f):
    with wave.open(f) as o:return np.frombuffer(o.readframes(1<<30),'<i2')/32768
for i,(t0,d,L,*_) in enumerate(P):
    for j,(w,s,a,l,_e) in enumerate(L):
        f=f'voix/{i}_{j}.wav';add(out(t0)+a,wav(f) if os.path.exists(f) else voice(w,s,l),1.5 if os.path.exists(f) else .5)
# --- bruitages
def thud(f=70):t=tt(.35);return sweep(f*(1+2*np.exp(-t*35)))*np.exp(-t*13)+bpf(nz(.35),150,1400)*np.exp(-t*28)*.7
def knock():t=tt(.25);return (np.sin(2*np.pi*310*t)+.6*np.sin(2*np.pi*505*t))*np.exp(-t*26)
def boing(d=.6,f=170):t=tt(d);return np.sin(2*np.pi*np.cumsum(f*(1+.55*np.sin(2*np.pi*13*t*(1+t))*np.exp(-t*4)))/sr)*np.exp(-t*5)
def whoosh(d):t=tt(d);return bpf(nz(d),500,3800)*np.sin(np.pi*t/d)**2
def step(g=1):return bpf(nz(.05),300,1800)*np.exp(-tt(.05)*70)*g
def squeak(d,a,b):t=tt(d);return np.sign(sweep(np.linspace(a,b,len(t))+40*np.sin(2*np.pi*23*t)))*np.sin(np.pi*t/d)*.5
def pan():t=tt(1.1);return sum(np.sin(2*np.pi*f*t)*np.exp(-t*k) for f,k in((640,5),(1480,7),(2390,9),(3310,13)))
def run(a,b,dt,g=.5):
    t=a
    while t<b:add(out(t),step(g));t+=dt
run(0,.7,.13);run(1.9,2.6,.13);run(3,3.4,.13,.4);run(3.4,3.95,.12);run(8.5,9.1,.14,.4);run(11.95,12.25,.13,.3);run(16.8,17.1,.12,.4);run(18.1,18.75,.09,.6);run(10,10.55,.14,.8)
for t in np.arange(8.2,9.5,.33):add(out(t),thud(55),.55)
for h in(.7,18.8):add(out(h),thud(),.9);add(out(h),knock(),.5);add(out(h)+.1,boing(),.3)
add(out(3.5),whoosh(.5),.6);add(out(4),thud(90),.8);add(out(4),bpf(nz(.2),400,2500)*np.exp(-tt(.2)*20),.5);add(out(4.27),squeak(.65,900,300),.06)
for t in(1.25,11.8,19.5):add(out(t),thud(60),.7)
add(out(10.1),whoosh(.5),.7);add(out(10.6),thud(42),1.5);add(out(10.6),pan(),.32);add(out(10.6),bpf(nz(.9),60,900)*np.exp(-tt(.9)*5),.8);add(out(18.8),pan(),.22);add(out(18.8),thud(42),1)
h=out(6.9)-1.1
for t in np.arange(out(5.7),out(8.2),.16):add(t,step(.35))
for t in np.arange(out(5.8),out(8.1),.75):add(t,squeak(.3,180,230),.035)
for t in np.arange(12.42,13.8,.13):add(out(t),(lambda q:np.sin(2*np.pi*(700*q+2500*q*q))*np.exp(-q*50))(tt(.07)),.2)
add(out(14.8),whoosh(.2),.4);add(out(15),squeak(.7,420,760),.07);add(out(16.7),thud(80),.8);add(out(16.7),knock(),.4)
u=tt(1.1);
for i,f in enumerate((523,659,784,1047)):add(out(15.75)+i*.09,np.sin(2*np.pi*f*u)*np.exp(-u*6),.13)
for a,b in((.85,2.65),(4.1,5.2),(10.8,12.3),(19.1,20.9)):
    for t in np.arange(out(a),out(a)+(b-a),.21):q=tt(.12);add(t,np.sin(2*np.pi*(2100+500*np.sin(t*17))*q)*np.exp(-q*30),.045)
# --- fanfare « oum-pah », plus douce sous les dialogues
B=.3;ch=[(48,(60,64,67)),(43,(59,62,67)),(45,(60,64,69)),(41,(60,65,69))];mel=[72,76,79,76,74,71,67,None,72,76,81,79,77,74,72,None]
hz=lambda m:440*2**((m-69)/12)
def tuba(f):t=tt(.26);return lpf(np.sin(2*np.pi*f*t)+.5*np.sin(4*np.pi*f*t)+.3*np.sin(6*np.pi*f*t),900)*np.minimum(1,t*90)*np.exp(-t*7)
def pizz(f,d=.25):t=tt(d);return (np.sin(2*np.pi*f*t)+.4*np.sin(4*np.pi*f*t)*np.exp(-t*12))*np.exp(-t*14)
for b in range(int((out(20.9)+1.5)/B)):
    t=b*B;r0,c=ch[(b//8)%4]
    if b%2==0:add(t,tuba(hz(r0-(5 if b%4==2 else 0))),.34,MU)
    else:
        for m in c:add(t,pizz(hz(m)),.1,MU)
        q=nz(.05);add(t,(q-lpf(q,6000))*np.exp(-tt(.05)*70),.06,MU)
    m=mel[b%16]
    if m and (b//16)%2:add(t,pizz(hz(m),.35),.17,MU)
g=np.ones(len(MU))
for t0,d,*_ in P:g[int(out(t0)*sr):int((out(t0)+d)*sr)]=.2
for h,l in((10.6,1.0),(13.8,1.0)):g[int(out(h)*sr):int((out(h)+l)*sr)]=0
i0=int((out(14.4)-.6)*sr);g[i0:i0+int(2.2*sr)]=0
w=int(.06*sr);g=np.convolve(g,np.ones(w)/w,'same')
Y=np.tanh((X+MU*g*.75)[:n]*1.1);Y*=.89/np.abs(Y).max();Y[-sr//5:]*=np.linspace(1,0,sr//5)
with wave.open('a.wav','wb') as o:o.setnchannels(2);o.setsampwidth(2);o.setframerate(sr);o.writeframes((np.stack([Y,Y],1)*32767).astype('<i2').tobytes())
print('son',D,'s')
