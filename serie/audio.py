# Son d'un épisode : voix, bruitages (EPISODE/sons.py), pluie et musique à suspense. python3 audio.py ep1
import numpy as np,wave,json,os,sys
os.chdir(os.path.dirname(os.path.abspath(__file__))+'/'+sys.argv[1])
ST=json.load(open('story.json'));sr=44100;D=ST['duree'];n=int(sr*D);rg=np.random.default_rng(5);X=np.zeros((2,n+sr*4));VX=np.zeros(n+sr*4);MU=np.zeros((2,n+sr*4));GM=np.full(n+sr*4,1.);GP=np.full(n+sr*4,1.)
def add(t,x,g=1,pan=0,b=None):
    b=X if b is None else b;i=max(0,int(t*sr));x=x[:max(0,b.shape[1]-i)]
    for c,p in((0,min(1,1-pan)),(1,min(1,1+pan))):b[c,i:i+len(x)]+=x*g*p
tt=lambda d:np.arange(int(d*sr))/sr
def lpf(x,f):F=np.fft.rfft(x);q=np.fft.rfftfreq(len(x),1/sr);return np.fft.irfft(F/(1+(q/f)**4),len(x))
bpf=lambda x,a,b:lpf(x,b)-lpf(x,a);nz=lambda d:rg.standard_normal(int(d*sr));sweep=lambda f:np.sin(2*np.pi*np.cumsum(f)/sr);hz=lambda m:440*2**((m-69)/12)
def wav(f):
    with wave.open(f) as o:return np.frombuffer(o.readframes(1<<30),'<i2')/32768
PL={p['nom']:p for p in ST['plans']}
T=lambda k,u=0:PL[k]['a']+u
A=lambda k,i,u=0:PL[k]['a']+PL[k]['lignes'][i]['a']+u
F=lambda k,i,u=0:A(k,i)+PL[k]['lignes'][i]['d']+u
def couper(a,b,g=0,pluie=None):
    GM[int(a*sr):int(b*sr)]=g
    if pluie is not None:GP[int(a*sr):int(b*sr)]=pluie
def thud(f=70,d=.35):t=tt(d);return .7*np.tanh(3*sweep(f*(1+2*np.exp(-t*35)))*np.exp(-t*4.5/d))+bpf(nz(d),300,2500)*np.exp(-t*28)*1.2
def whoosh(d,a=500,b=3800):t=tt(d);return bpf(nz(d),a,b)*np.sin(np.pi*t/d)**2
def bell(f,d=1.1):t=tt(d);return sum(np.sin(2*np.pi*f*k*t)*np.exp(-t*(3+k*2))*g for k,g in((1,1),(2.76,.5),(5.4,.25)))
def tinte(f=2600):t=tt(.5);return sum(np.sin(2*np.pi*f*k*t)*np.exp(-t*(9+k*6)) for k in(1,1.51,2.33))*.4
def tonnerre(d=3):t=tt(d);x=lpf(nz(d),170);x/=np.abs(x).max();return x*np.minimum(1,t*40)*np.exp(-t*1.5)*(.7+.3*np.sin(2*np.pi*3.1*t))*1.6+bpf(nz(d),400,5000)*np.exp(-t*14)*.35
def impact():t=tt(2.4);return sweep(42+30*np.exp(-t*9))*np.exp(-t*2.2)*1.3+lpf(nz(2.4),500)*np.exp(-t*7)
def cuivre(ms,d=1.8,f=900):
    t=tt(d);x=sum(2*((hz(m)*(1+q)*t)%1)-1 for m in ms for q in(-.004,0,.004))/len(ms)/3;return lpf(x,f)*np.minimum(1,t*25)*np.exp(-t*2.2)*1.6
def monte(d=1.2):t=tt(d);return bpf(nz(d),300,6000)*(t/d)**3+sweep(200+700*(t/d)**2)*(t/d)**2*.25
def gres(d=.5):t=tt(d);return lpf(np.sign(np.sin(2*np.pi*100*t))*(rg.random(len(t))>.4),4000)*np.exp(-t*3)*(np.sin(2*np.pi*11*t)>-.2)
def papier(d=.35):t=tt(d);return bpf(nz(d),1800,9000)*(.3+.7*np.abs(np.sin(2*np.pi*7*t)))*np.sin(np.pi*t/d)
def pas(f=95):t=tt(.16);return sweep(f*(1+np.exp(-t*50)))*np.exp(-t*30)+bpf(nz(.16),500,2500)*np.exp(-t*60)*.4
def vibre(d=.35):t=tt(d);return lpf(np.sign(np.sin(2*np.pi*155*t)),900)*np.minimum(1,t*80)*np.minimum(1,(d-t)*60)
def eau(d):
    x=bpf(nz(d),700,5200)*.5;t=tt(d)
    for q in range(int(d*14)):
        i=int(rg.random()*max(1,len(x)-3000));z=tt(.05);f=400+rg.random()*900;x[i:i+len(z)]+=np.sin(2*np.pi*(f*z+f*5*z*z))*np.exp(-z*70)*1.2
    return x*np.minimum(1,t*6)*np.minimum(1,(d-t)*6)
def grince(d=.8,a=300,b=520):t=tt(d);f=np.linspace(a,b,len(t))*(1+.05*np.sin(2*np.pi*17*t));return lpf(np.sign(sweep(f))*(.5+.5*np.sin(2*np.pi*31*t)),2600)*np.sin(np.pi*t/d)
def pz(f,d=.5):t=tt(d);return (np.sin(2*np.pi*f*t)+.45*np.sin(4*np.pi*f*t)*np.exp(-t*12)+.2*np.sin(6*np.pi*f*t)*np.exp(-t*20))*np.exp(-t*9)
def cel(f,d=1.3):t=tt(d);return (np.sin(2*np.pi*f*t)+.35*np.sin(2*np.pi*4*f*t)*np.exp(-t*14))*np.exp(-t*4)
def nappe(ms,d):t=tt(d);return lpf(sum(2*((hz(m)*(1+q)*t+q*90)%1)-1 for m in ms for q in(-.005,.004))/len(ms),520)*np.minimum(1,t*1.2)*np.minimum(1,(d-t)*1.2)
# égalisation : les voix graves doivent rester audibles sur un téléphone
def eq(x,w):
    lo,hi={'ines':(.2,.6),'theo':(.35,1),'malik':(.5,1.5),'michel':(.55,1.8),'sam':(.35,1)}[w];y=x-lo*lpf(x,230)+hi*bpf(x,1000,5000);b=bpf(y,250,8000);e=np.abs(b);return y*.165/np.sqrt(np.mean(b[e>.05*e.max()]**2))
# voix, avec une petite réverbération de pièce
for p in ST['plans']:
    for q in p['lignes']:x=wav(q['son']);i=int((p['a']+q['a'])*sr);VX[i:i+len(x)]+=eq(x,q['qui']);GM[int((p['a']+q['a']-.08)*sr):int((p['a']+q['a']+q['d']+.05)*sr)]=.42
exec(open('sons.py').read())
# musique : pizzicati en la mineur à pas feutrés, célesta et nappe
B=60/104/2;ch=[(45,(57,60,64)),(45,(57,60,64)),(41,(57,60,65)),(40,(56,59,64)),(45,(57,60,64)),(38,(57,62,65)),(40,(56,59,64)),(40,(56,62,64))]
mel=[76,None,75,76,None,72,None,69,None,None,71,72,None,71,None,None,77,None,76,77,None,72,None,69,71,None,None,68,None,None,None,None,76,None,75,76,None,81,None,79,77,None,None,74,None,None,72,None,71,None,72,74,None,71,None,68,69,None,None,None,64,None,None,None]
for b in range(int(D/B)):
    r0,c=ch[(b//8)%8];t=b*B;k=b%8
    if k in(0,3,6):add(t,pz(hz(r0),.6),.36,0,MU)
    if k in(2,5):
        for j,m in enumerate(c):add(t+j*.012,pz(hz(m)),.085,.35,MU)
    q=nz(.04);add(t,(q-lpf(q,7000))*np.exp(-tt(.04)*90),.05 if k%2 else .025,-.4,MU)
    if k==4:add(t,bpf(nz(.09),900,5000)*np.exp(-tt(.09)*45),.10,.1,MU)
    m=mel[b%64]
    if m and (b//64)%2==0 or m and b%2==0:add(t,cel(hz(m)),.13,-.25,MU)
    if b%8==0:add(t,nappe([r0+12,c[0],c[2]],B*8+.6),.10,0,MU)
pl=np.stack([bpf(rg.standard_normal(n+sr*4),900,7000) for _ in(0,1)])*.013
w=int(.06*sr);ker=np.ones(w)/w
from numpy.fft import rfft,irfft
def liss(g):N=len(g)+w;return irfft(rfft(g,N)*rfft(ker,N),N)[w//2:w//2+len(g)]
GM=liss(GM);GP=liss(GP)
ir=rg.standard_normal((2,int(.55*sr)))*np.exp(-tt(.55)*11);ir[:, :600]=0
def rev(x,g):N=x.shape[-1]+ir.shape[1];return irfft(rfft(x,N)*rfft(ir,N),N)[:, :x.shape[-1]]*g
Y=VX+rev(VX[None],.012)+X*.8+rev(X.mean(0)[None],.010)+MU*GM*.62+pl*GP
Y=np.tanh(Y[:, :n]*1.02);Y*=.89/np.abs(Y).max();Y[:, -sr//10:]*=np.linspace(1,0,sr//10)
with wave.open('a.wav','wb') as o:o.setnchannels(2);o.setsampwidth(2);o.setframerate(sr);o.writeframes((Y.T*32767).astype('<i2').tobytes())
print('son',D,'s')
