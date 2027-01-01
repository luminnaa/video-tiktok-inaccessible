# Bande-son de la bande-annonce : pluie, pas, cuivres, voix -> a.wav (stéréo)
import wave,os,numpy as np
from scipy.signal import butter,sosfiltfilt,fftconvolve
os.chdir(os.path.dirname(os.path.abspath(__file__)));sr=48000;D=13.65;n=int(sr*D);rg=np.random.default_rng(3);V,X,M,P=(np.zeros((n+sr*3,2)) for _ in range(4))
tt=lambda d:np.arange(int(d*sr))/sr
def bp(x,a,b):return sosfiltfilt(butter(2,[a,min(b,sr*.48)],'band',fs=sr,output='sos'),x,axis=0)
def lp(x,f):return sosfiltfilt(butter(3,f,fs=sr,output='sos'),x,axis=0)
nz=lambda d:rg.standard_normal(int(d*sr));sw=lambda f:np.sin(2*np.pi*np.cumsum(f)/sr)
def add(b,t,x,g=1,pan=0):
    i=int(t*sr);x=x[:len(b)-i];b[i:i+len(x)]+=(x if x.ndim==2 else np.stack([x*(1-max(0,pan)),x*(1+min(0,pan))],1))*g
def lis(f):
    with wave.open(f) as o:q=o.getframerate();x=np.frombuffer(o.readframes(1<<30),'<i2')/32768
    return np.interp(np.arange(0,len(x)/q,1/sr),np.arange(len(x))/q,x)
ir=lambda d,f:np.stack([lp(nz(d),f)*np.exp(-tt(d)*5/d) for _ in(0,1)],1)
def rev(x,d=2.2,f=3500,g=.25):r=ir(d,f);r/=np.sqrt((r**2).sum(0));return np.stack([np.pad(x,(0,len(r)-1))+g*fftconvolve(x,r[:,c]) for c in(0,1)],1)
# --- voix : découpée et posée sur l'image
ba1,ba2,g1=(lis(f'son/{k}.wav') for k in('ba1','ba2','g1'))
def coupe(x,a,b):
    y=x[max(0,int((a-.05)*sr)):int((b+.10)*sr)].copy();k=int(.03*sr);y[:k]*=np.linspace(0,1,k);y[-k:]*=np.linspace(1,0,k);return y
T=7.75
LIG=[(ba1,0,.83,.35),(ba1,1.70,2.25,2.02),(ba1,3.26,3.98,3.10),(ba1,4.64,6.38,4.35),(ba2,0,.72,T+.28),(ba2,1.35,2.30,T+1.15),(ba2,3.14,3.46,T+2.42),(ba2,4.17,5.3,T+2.92)]
for x,a,b,t in LIG:y=coupe(x,a,b);y=y+.35*lp(y,220);add(V,t-.05,rev(y/np.abs(y).max()*.72,2.0,3200,.20 if t<T+2 else .06))
y=g1/np.abs(g1).max()*.66;add(V,6.45,rev(y,.35,5000,.06))
# --- pluie
r=np.stack([bp(nz(D),700,9000)*.5+bp(nz(D),180,700)*.45 for _ in(0,1)],1);e=np.ones(n)
t=np.arange(n)/sr;e*=np.interp(t,[0,.4,4.2,4.5,7.7,7.8,8.1,D-.3,D],[0,1,1,.6,.75,.75,.0,.0,.0]);P[:n]+=r*e[:,None]*.055
for k in range(260):add(P,rg.uniform(0,7.6),bp(nz(.02),1800,9000)*np.exp(-tt(.02)*260),rg.uniform(.02,.09),rg.uniform(-.8,.8))
# --- pas dans l'eau
def pas():t=tt(.5);return sw(95*(1+1.2*np.exp(-t*60)))*np.exp(-t*22)*.9+bp(nz(.5),900,6500)*np.exp(-t*16)*.55*(1-np.exp(-t*200))+bp(nz(.5),2500,11000)*np.exp(-((t-.10)/.09)**2)*.25
for a,g in((.667,1),(1.57,1.15),(2.32,.6),(3.16,.62),(3.99,.65)):add(X,a,rev(pas(),1.1,4200,.20),g*.62)
add(X,4.25,bp(nz(.3),900,5000)*np.hanning(int(.3*sr)),.10)
# --- musique : bourdon, pouls, cuivres
def cuivre(f,d,g=1):
    t=tt(d);o=np.zeros((len(t),2))
    for c in(0,1):
        for m in(1,1.498,2,.5):
            for dt in(-.006,0,.007):q=f*m*(1+dt*(1 if c else -1))*(1-.012*np.exp(-t*9));o[:,c]+=2*((np.cumsum(q)/sr+rg.random())%1)-1
    o=np.tanh(o*.22);b=lp(o,420);h=bp(o,420,2600);k=np.minimum(1,t/.05)*np.exp(-t*1.5/d*1.6);return (b*k[:,None]+h*(k**1.7)[:,None]*.75)*g
def boum(f=42,d=2.2):t=tt(d);return sw(f*(1+2.4*np.exp(-t*26)))*np.exp(-t*2.6)+lp(nz(d),900)*np.exp(-t*20)*1.5
def montee(d,a=300,b=5000):t=tt(d);k=t/d;return (bp(nz(d),a,b)*k**2.6+.35*sw(110*2**(k*1.6))*k**2)*np.minimum(1,(d-t)*60)
bd=lambda a,b,f,g:add(M,a,np.stack([lp(sum(np.sin(2*np.pi*f*m*(1+c*.002)*tt(b-a)+m)/m for m in(1,2,3,4,6)),500) for c in(0,1)],1)*(np.minimum(1,tt(b-a)*1.2)*np.minimum(1,(b-a-tt(b-a))*25))[:,None],g)
bd(0,6.15,36.7,.16);add(M,0,cuivre(36.7,1.7),.42);add(M,0,boum(),.55)
for a,f in((1.75,36.7),(4.25,34.65)):add(M,a,cuivre(f,2.3),.60);add(M,a,boum(),.9)
for k in np.arange(.0,4.2,.4375):add(M,k,sw(55*(1+1.5*np.exp(-tt(.3)*40)))*np.exp(-tt(.3)*16),.30)
for k in np.arange(1.75,4.2,.109):add(M,k,bp(nz(.05),3000,9000)*np.exp(-tt(.05)*90),.05+.03*(k-1.75)/2.4,.5*(-1)**int(k/.109))
add(M,3.05,montee(1.2),.34);add(M,4.9,montee(1.25,200,3500),.26)     # puis tout s'arrête net : silence, pluie… et Gérard
add(M,7.55,montee(.2,500,6000),.15);add(M,T,cuivre(36.7,3.2),.85);add(M,T,boum(38,3),1.15);add(M,T,np.stack([bp(nz(2.6),2500,9000)*np.exp(-tt(2.6)*2.2) for _ in(0,1)],1),.07)
for f,g in((880,.05),(1318.5,.04),(1760,.03)):add(M,T+.1,np.sin(2*np.pi*f*tt(2.2))*np.minimum(1,tt(2.2)*5)*np.exp(-tt(2.2)*1.8),g)
# --- les lettres tombent, puis ronflement
def chute(f):t=tt(.6);return sw(f*(1+1.6*np.exp(-t*45)))*np.exp(-t*15)+bp(nz(.6),300,2400)*np.exp(-t*42)*1.3+.18*np.sin(2*np.pi*f*9.3*t)*np.exp(-t*11)+.10*np.sin(2*np.pi*f*14.9*t)*np.exp(-t*14)
for k,a in enumerate((2.60,2.95,3.12,3.29,3.46,4.35)):add(X,T+a+.33,rev(chute(72+5*k),1.0,3800,.16),.62 if k!=5 else .9,(-.5+.2*k))
d=1.0;t=tt(d);ro=bp((np.sin(2*np.pi*np.cumsum(27+5*np.sin(np.pi*t/d))/sr)>.35)*1.*nz(d)+.9*(2*((np.cumsum(62+18*t)/sr)%1)-1),110,1500)*np.sin(np.pi*t/d)**1.3
add(X,T+4.72,rev(ro,.5,3000,.12),.34)
# --- la musique baisse sous la voix
ev=np.abs(V).max(1);w=int(.05*sr);ev=np.convolve(ev,np.ones(w)/w,'same');du=1-.55*np.clip(ev/.14,0,1);du=np.convolve(du,np.ones(w*2)/(w*2),'same')
y=V*1.0+X*.8+(M*.62+P)*du[:,None];y=y[:n];k=int(.25*sr);y[-k:]*=np.linspace(1,0,k)[:,None];y=np.tanh(y*1.05);y/=np.abs(y).max()/.92
wave_=wave.open('a.wav','wb');wave_.setnchannels(2);wave_.setsampwidth(2);wave_.setframerate(sr);wave_.writeframes((y*32767).astype('<i2').tobytes());wave_.close()
