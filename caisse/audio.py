# Voix, bruitages et petite musique en boucle -> a.wav
import json,wave,os,re,numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__)))
J=json.load(open('story.json'));LG=J['lignes'];sr=44100;D=J['duree'];n=int(sr*D);rg=np.random.default_rng(8);VX,X,MU=(np.zeros(n+sr*3) for _ in range(3))
S=[0 if (l,k)==(0,0) else LG[l][1]-.06+k*LG[l][2] for l,k in((int(a),float(b)) for a,b in re.findall(r'^P\((\d+),([\d.]+),',open('scene.js').read(),re.M))]+[D]
def add(t,x,g=1,b=None):
    b=X if b is None else b;i=max(0,int(t*sr));x=x[:max(0,len(b)-i)];b[i:i+len(x)]+=x*g
tt=lambda d:np.arange(int(d*sr))/sr
def lpf(x,f):F=np.fft.rfft(x);q=np.fft.rfftfreq(len(x),1/sr);return np.fft.irfft(F/(1+(q/f)**4),len(x))
bpf=lambda x,a,b:lpf(x,b)-lpf(x,a);nz=lambda d:rg.standard_normal(int(d*sr));sweep=lambda f:np.sin(2*np.pi*np.cumsum(f)/sr)
def wav(f):
    with wave.open(f) as o:x=np.frombuffer(o.readframes(1<<30),'<i2')/32768
    return x+.25*bpf(x,2000,6000)
for i,(s,a,l) in enumerate(LG):add(a,wav(f'voix/{i:02d}.wav'),1.5,VX)
def thud(f=70):t=tt(.35);return .7*np.tanh(3*sweep(f*(1+2*np.exp(-t*35)))*np.exp(-t*13))+bpf(nz(.35),300,2500)*np.exp(-t*28)*1.6
def boing(d=.6,f=170):t=tt(d);return np.sin(2*np.pi*np.cumsum(f*(1+.55*np.sin(2*np.pi*13*t*(1+t))*np.exp(-t*4)))/sr)*np.exp(-t*5)
def whoosh(d):t=tt(d);return bpf(nz(d),500,3800)*np.sin(np.pi*t/d)**2
def squeak(d,a,b):t=tt(d);return np.sign(sweep(np.linspace(a,b,len(t))+40*np.sin(2*np.pi*23*t)))*np.sin(np.pi*t/d)*.5
def bell(f,d=1.1):t=tt(d);return sum(np.sin(2*np.pi*f*k*t)*np.exp(-t*(3+k*2))*g for k,g in((1,1),(2.76,.5),(5.4,.25)))
def rustle(d):t=tt(d);return bpf(nz(d),1500,8000)*(.3+.7*np.abs(np.sin(2*np.pi*4.5*t+rg.random())))*np.sin(np.pi*t/d)
def pop(f=400):q=tt(.1);return np.sin(2*np.pi*(f*q+f*6*q*q))*np.exp(-q*30)
def bip(f,d=.07):t=tt(d);return (np.sin(2*np.pi*f*t)+.25*np.sin(6*np.pi*f*t))*np.minimum(1,t*300)*np.minimum(1,(d-t)*200)
def pas(f=110):t=tt(.12);return sweep(f*(1+np.exp(-t*60)))*np.exp(-t*38)+bpf(nz(.12),700,3500)*np.exp(-t*60)*.7
def claque():t=tt(.25);return bpf(nz(.25),900,7000)*np.exp(-t*34)*2.2+sweep(190*(1+np.exp(-t*50)))*np.exp(-t*26)
def ventouse():t=tt(.22);return bpf(nz(.22),300,2600)*np.exp(-((t-.07)/.03)**2)*1.5+sweep(90+500*t)*np.exp(-((t-.09)/.035)**2)
def porte():return thud(85)+np.pad(bpf(nz(.12),1500,6000)*np.exp(-tt(.12)*40)*.8,(int(.03*sr),int(.35*sr)-int(.12*sr)-int(.03*sr)))
def air(d,a,b):t=tt(d);x=nz(d);k=np.linspace(0,1,len(t));return (bpf(x,a,a*3)*(1-k)+bpf(x,b,b*3)*k)
def degonfle(d):t=tt(d);f=np.linspace(430,120,len(t))*(1+.18*np.sin(2*np.pi*27*t));return lpf(2*((np.cumsum(f)/sr)%1)-1,1700)*np.minimum(1,t*30)*np.minimum(1,(d-t)*9)*.5+bpf(nz(d),2500,9000)*(1-t/d)*.35
def siffle(a,d):t=tt(d);return np.sin(2*np.pi*np.cumsum(a*(1+.012*np.sin(2*np.pi*6*t)))/sr)*np.sin(np.pi*t/d)**.5
def bourdon(t0,t1,f,g):d=t1-t0;t=tt(d);add(t0,(lpf(sum(np.sin(2*np.pi*f*k*t+k)/k for k in(1,2,3,5)),600))*np.minimum(1,t*12)*np.minimum(1,(d-t)*12),g)
# --- bruitages, plan par plan
add(S[0]+.2,squeak(.34,420,620),.045);add(S[0]+.1,whoosh(.45),.25);add(S[0]+.57,thud(95),.55);add(S[0]+.57,boing(.35,240),.12)
add(S[1]+.05,pop(250),.25)
d=S[3]-S[2];add(S[2],air(d,500,1900)*np.linspace(.1,1,int(d*sr)),.28);add(S[2]+.05,squeak(d-.05,170,640),.05);add(S[3],degonfle(min(.75,S[4]-S[3]+.1)),.34)
for k,w in enumerate((0,.36,.72)):
    a=S[4]+max(0,w-.42+.55);add(a,whoosh(.4),.22);add(a+.12,squeak(.12,700+90*k,420),.10);add(a+.12,pas(90),.55)
for k in range(9):add(S[4]+k*.13,pas(120+20*(k%2)),.22)
add(S[5],thud(50),.9);add(S[5]+.02,bell(185,1.2),.16);add(S[5]+.02,lpf(np.sign(np.sin(2*np.pi*98*tt(.35))),900)*np.exp(-tt(.35)*6),.16)
add(S[6]+.25,whoosh(.25),.16);[add(S[6]+.42+k*.09,bell(f,.5),.10) for k,f in enumerate((1319,1760))]
for k in range(14):add(S[7]+k*.045,bpf(nz(.035),900,5200)*np.hanning(int(.035*sr)),.26)
add(S[7]+.66,bell(1568,.9),.14)
for k in range(5):add(S[8]+.02+k*.19,pas(105+15*(k%2)),.5)
add(S[8],whoosh(.7),.14);add(S[9],whoosh(.36),.35);add(S[9]+.35,thud(62),1);add(S[9]+.36,boing(.6,150),.2);[add(S[9]+.40+k*.07,pop(500+170*k),.2) for k in range(5)]
bourdon(S[10],S[13],62,.10);add(S[10],bpf(nz(S[12]-S[10]),200,900),.035);add(S[11]+.25,squeak(.16,500,720),.07);add(S[11]+.42,pop(520),.2)
for k in range(5):add(S[12]+.06+k*.13,bip(1450+60*k,.05),.05)
add(S[13],bip(1180,.17),.55);add(S[13]+.02,bip(2360,.14),.14);add(S[13]+.33,pop(300),.2)
for k in range(5):add(S[14]+.03+k*.07,bip(800+k*70,.035),.09)
add(S[14]+.40,bell(2093,1),.24);add(S[14]+.47,bell(2637,1.1),.24);add(S[14]+.40,bpf(nz(.18),2500,8000)*np.exp(-tt(.18)*22),.3)
add(S[15]+.10,whoosh(.18),.3);add(S[15]+.27,claque(),.75);add(S[15]+.30,boing(.4,300),.12);[add(S[15]+.55+k*.07,bell(f,.8),.10) for k,f in enumerate((1047,1319,1568,2093))]
d=S[17]-S[16];add(S[16],rustle(d),.45);[add(S[16]+.05+k*.17,thud(130),.14) for k in range(int(d/.17))];[add(S[16]+.05+k*.24,siffle(f,.2),.07) for k,f in enumerate((1568,1760,1568,1319)) if .05+k*.24<d]
add(S[17],rustle(.35),.35);add(S[17]+.2,pop(330),.45);add(S[18]+.15,squeak(.2,420,560),.06);add(S[18]+.72,squeak(.2,560,400),.06)
d=S[20]-S[19];t=tt(d-.06);add(S[19]+.05,sweep(np.linspace(170,620,len(t)))*np.linspace(.1,1,len(t))+.5*sweep(np.linspace(172,640,len(t)))*np.linspace(.1,1,len(t)),.13)
for k in np.arange(.05,d-.15,.30):add(S[19]+k,thud(48),.5);add(S[19]+k+.11,thud(42),.32)
for k in np.arange(0,S[22]-S[20],.37):add(S[20]+k,pas(95),.42);add(S[20]+k+.05,rustle(.15),.16)
for k,(a,f) in enumerate(((.05,3200),(.17,3700),(.55,3400),(.9,3900),(1.0,3500),(1.3,3300))):add(S[20]+a,siffle(np.linspace(f,f*1.15,int(.08*sr)),.08),.05)
bourdon(S[22]+.1,S[30],50,.055);t=tt(S[30]-S[22]);add(S[22],np.sin(2*np.pi*4200*t)*(np.sin(2*np.pi*15*t)>0)*(np.sin(2*np.pi*1.1*t)>.3)*.5,.012)
add(S[22]+.08,ventouse(),.8);[add(S[22]+.15+k*.3,pas(100),.35) for k in range(4) if .15+k*.3<S[23]-S[22]]
add(S[23]+.03,squeak(.3,240,520),.10);add(S[23]+.1,thud(110),.45);add(S[23]+.28,bell(880,.4),.12);add(S[23]+.55,pop(420),.25)
add(S[24]+.12,ventouse(),.9);add(S[24]+.3,bell(523,1.2),.12);add(S[24]+.32,bell(554,1.2),.10)
add(S[25]+.12,bell(2093,1),.24);add(S[25]+.16,bell(3136,.9),.14)
add(S[26]+.31,porte(),.95);add(S[27],ventouse(),.9);add(S[27]+.12,bell(415,1),.12);add(S[27]+.12,bell(440,1),.12);add(S[28]+.08,bell(2349,1),.26);add(S[28]+.13,bell(3520,.9),.15);[add(S[28]+.2+k*.2,squeak(.1,900,1000),.03) for k in range(2)]
d=S[30]-S[29]
for k in range(int(d*3.3)+1):
    if k/3.3<d-.05:add(S[29]+k/3.3,porte(),.55);add(S[29]+k/3.3+.06,ventouse(),.5)
for k in np.arange(0,d,.085):add(S[29]+k,bpf(nz(.02),2500,7000)*np.exp(-tt(.02)*200),.4)
d=S[31]-S[30];t=tt(d);add(S[30],bpf(nz(d),600,5000)*(.4+.6*(np.sin(2*np.pi*11*t)>.2)),.11);add(S[30],squeak(d,900,980),.02);[add(S[30]+k,pas(95),.35) for k in np.arange(0,d,.37)]
add(S[31]+.1,thud(90),.3);[add(S[31]+.3+k*.14,bip(f,.12),.16) for k,f in enumerate((520,390))]
add(S[32]+.1,whoosh(.5),.12)
for k in(.9,3.7,9.4,11.7,14.9,S[30]+.9-0,S[32]+.5):add(k,bip(1180,.08),.035)
# --- musique : basse malicieuse, claquements de doigts et petite mélodie. Un nombre entier de mesures pour boucler.
nb=int(round(D/.215/32))*32;B=D/nb;hz=lambda m:440*2**((m-69)/12)
ch=[(45,(57,60,64)),(45,(57,60,64)),(38,(57,62,65)),(40,(56,59,62)),(45,(57,60,64)),(41,(57,60,65)),(47,(57,62,65)),(40,(56,59,64))]
mel=[None,None,76,None,75,76,None,72,None,None,None,69,None,None,None,None,None,None,77,None,76,77,None,74,None,71,None,68,None,None,None,None,None,None,81,None,80,81,None,76,None,None,77,None,76,None,72,None,None,74,None,77,None,81,None,80,None,76,None,74,None,71,68,None]
def pz(f,d=.3):t=tt(d);return (np.sin(2*np.pi*f*t)+.4*np.sin(4*np.pi*f*t)*np.exp(-t*12))*np.exp(-t*12)
def cl(f,d):t=tt(d);return (np.sin(2*np.pi*f*t)+.33*np.sin(6*np.pi*f*t)+.16*np.sin(10*np.pi*f*t))*np.minimum(1,t*70)*np.exp(-t*6)*np.minimum(1,(d-t)*40)
def ba(f):t=tt(.34);return lpf(np.sin(2*np.pi*f*t)+.6*np.sin(4*np.pi*f*t)+.2*np.sin(6*np.pi*f*t),900)*np.minimum(1,t*120)*np.exp(-t*6)
def doigt():t=tt(.07);return bpf(nz(.07),1400,4200)*np.exp(-t*75)+.5*np.sin(2*np.pi*1900*t)*np.exp(-t*90)
li=[0,None,7,None,12,None,10,7]
for b in range(nb):
    r0,c=ch[(b//8)%8];t=b*B+(.16*B if b%2 else 0);k=li[b%8]
    if k is not None:add(t,ba(hz(r0-12+k if r0-12+k>=33 else r0+k)),.40,MU)
    if b%4==2:add(t,doigt(),.20,MU)
    if b%8 in(3,6):
        for m in c:add(t,pz(hz(m)),.075,MU)
    m=mel[b%64]
    if m:add(t,cl(hz(m),.26),.085,MU)
g=np.full(len(MU),1.15)
for s,a,l in LG:g[int((a-.05)*sr):int((a+l+.05)*sr)]=.62
g[int(S[19]*sr):int(S[20]*sr)]=0;g[int(S[13]*sr):int((S[13]+.3)*sr)]*=.3
w=int(.04*sr);g=np.convolve(g,np.ones(w)/w,'same')
Y=np.tanh((VX+X*.72+MU*g*.8)[:n]*.85);Y*=.89/np.abs(Y).max();w=int(.012*sr);Y[-w:]*=np.linspace(1,0,w);Y[:w]*=np.linspace(0,1,w)
with wave.open('a.wav','wb') as o:o.setnchannels(2);o.setsampwidth(2);o.setframerate(sr);o.writeframes((np.stack([Y,Y],1)*32767).astype('<i2').tobytes())
print('son',D,'s',nb,'temps de',round(B,3),'s');print('ecart voix/bruits dB par ligne',[round(20*np.log10((np.sqrt(np.mean(VX[int(a*sr):int((a+l)*sr)]**2))+1e-9)/(np.sqrt(np.mean((X*.72+MU*g*.8)[int(a*sr):int((a+l)*sr)]**2))+1e-9))) for s,a,l in LG])
