import numpy as np,wave
sr=44100;D=18;n=sr*D;rg=np.random.default_rng(3);L=np.zeros(n+sr*2)
def add(t,x,g=1):
    i=int(t*sr);x=x[:len(L)-i];L[i:i+len(x)]+=x*g
tt=lambda d:np.arange(int(d*sr))/sr
def lpf(x,f):
    X=np.fft.rfft(x);q=np.fft.rfftfreq(len(x),1/sr);return np.fft.irfft(X/(1+(q/f)**4),len(x))
def bpf(x,a,b):return lpf(x,b)-lpf(x,a)
nz=lambda d:rg.standard_normal(int(d*sr))
def kick():t=tt(.28);return np.sin(2*np.pi*(48*t+9*(1-np.exp(-t*28))))*np.exp(-t*13)
def snare():t=tt(.2);return bpf(nz(.2),900,7000)*np.exp(-t*24)*.6+np.sin(2*np.pi*190*t)*np.exp(-t*30)*.5
def hat():t=tt(.06);x=nz(.06);return (x-lpf(x,7000))*np.exp(-t*70)
def bass(f,d):
    t=tt(d);x=sum(np.sin(2*np.pi*f*k*t)/k for k in range(1,9));return lpf(x,700)*np.minimum(1,t*200)*np.exp(-t*5)
def pl(f,d=.35):t=tt(d);return (np.sign(np.sin(2*np.pi*f*t))*.4+np.sin(2*np.pi*f*t))*np.exp(-t*11)
def whoosh(d,a,b):t=tt(d);return bpf(nz(d),a,b)*np.sin(np.pi*t/d)**2
def thud():t=tt(.25);return np.sin(2*np.pi*(65*t+3*(1-np.exp(-t*40))))*np.exp(-t*18)+bpf(nz(.25),200,1500)*np.exp(-t*30)*.6
B=.4;roots=[55,55,43.65,49];TK=13.6;CUT=16.2
for b in range(34):
    t=b*B;ro=roots[(b//4)%4]
    add(t,kick(),.8)
    if b%2:add(t,snare(),.45)
    for h in range(4 if b>=15 else 2):add(t+h*B/(4 if b>=15 else 2),hat(),.13)
    add(t,bass(ro,.2),.3);add(t+.2,bass(ro*(2 if b%4==3 else 1),.2),.25)
    if b>=7:
        for h in range(2):add(t+h*.2,pl(ro*4*[1,1.5,2,2.4][(b*2+h)%4]),.09 if b<15 else .13)
# train rumble + clacks
r=lpf(nz(TK),180);add(0,r/np.abs(r).max()*np.linspace(.5,1,len(r)),.3)
t=0.1
while t<TK:
    add(t,bpf(nz(.05),500,3000)*np.exp(-tt(.05)*80),.25);add(t+.09,bpf(nz(.05),500,3000)*np.exp(-tt(.05)*80),.18);t+=.62-.3*t/TK
EV=[(1.2,'b'),(2.8,'b'),(4.4,'m'),(5.6,'b'),(6.8,'m'),(7.6,'b'),(8.4,'b'),(9.2,'m'),(10,'b'),(10.8,'m'),(11.6,'b')]
for e,k in EV:
    d=.66 if e<7 else .54
    if k=='b':
        add(e-d/2,whoosh(.35,500,3500),.5);add(e+d/2,thud(),.8)
        j=tt(.16);add(e-d/2,np.sin(2*np.pi*(320*j+1500*j*j))*np.exp(-j*14),.16)
    else:
        add(e-.3,whoosh(.5,2500,8000),.35);add(e-.12,whoosh(.26,150,1400),1.1)
        for q in(.6,.43):j=tt(.09);add(e-q,np.sign(np.sin(2*np.pi*988*j))*np.exp(-j*20),.1)
# decoupling
c=tt(.9);add(12.8,sum(np.sin(2*np.pi*f*c)*np.exp(-c*k) for f,k in((523,6),(1170,9),(1893,12),(2710,16))),.22);add(12.8,thud(),1)
add(12,whoosh(3.1,800,6000)[:int(1.6*sr)],.35)
# slow motion
add(TK,whoosh(.5,300,2500),.7)
s=tt(CUT-TK);w=lpf(nz(CUT-TK),500);add(TK,w/np.abs(w).max()*np.sin(np.pi*np.clip(s/2.6,0,1))**.5,.22)
for h in(13.95,14.65,15.25,15.7,16.0):
    add(h,kick(),.9);add(h+.16,kick(),.5)
f=220*2**(s/2.6*1.5);ph=2*np.pi*np.cumsum(f)/sr;add(TK,(np.sin(ph)+.5*np.sin(ph*1.5)+.4*np.sin(ph*2.01))*(s/2.6)**2,.2)
u=tt(1.7);add(CUT+.25,np.sin(2*np.pi*(38*u+4*(1-np.exp(-u*10))))*np.exp(-u*2.6),1.0);add(CUT+.25,snare(),.3)
L=L[:n];L[int(CUT*sr):int((CUT+.24)*sr)]=0
L=np.tanh(L*1.15);L/=np.abs(L).max();L*=.89;L[-sr//10:]*=np.linspace(1,0,sr//10)
st=np.stack([L,np.r_[np.zeros(300),L[:-300]]*.35+L*.65],1)
with wave.open('a.wav','wb') as o:o.setnchannels(2);o.setsampwidth(2);o.setframerate(sr);o.writeframes((st*32767).astype('<i2').tobytes())
