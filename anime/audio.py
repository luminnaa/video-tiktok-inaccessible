#!/usr/bin/env python3
# CENDRE, épisode 1 : bande-son complète (voix + musique originale + bruitages) -> son/ep1.wav
#   python audio.py minutage   : recalcule son/minutage.json et son/bouche.json à partir des voix réelles
#   python audio.py            : mixe tout (48 kHz stéréo, durée exacte du minutage)
# Python avec numpy, scipy, soundfile. Mixe en ~1 min 30 ; pas de carte graphique.
# Instruments (à télécharger, non inclus dans le dépôt) :
#   VSCO-2 Community Edition, Versilian Studios, CC0 1.0 : git clone https://github.com/sgossner/VSCO-2-CE  -> variable VSCO
#   FluidR3 GM, Frank Wen, licence MIT (paquet Ubuntu fluid-soundfont-gm + fluidsynth) : seulement le chœur
# Tout le reste (graves, chœur d'hommes, vent, cendre, métal, rugissement, lame, pierres) est synthétisé ici.
import os,sys,re,json,glob,subprocess,numpy as np,soundfile as sf
from scipy.signal import butter,sosfiltfilt,sosfilt,fftconvolve,resample_poly,lfilter,iirpeak
ICI=os.path.dirname(os.path.abspath(__file__));SON=os.environ.get('CENDRE_SON',ICI+'/son')
S='/tmp/claude-0/s/589975577628/scratchpad';BR=S+'/an/son'
VSCO=os.environ.get('VSCO',BR+'/vsco/r');SF2=os.environ.get('SF2','/usr/share/sounds/sf2/FluidR3_GM.sf2')
sr=48000;ips=24
# ------------------------------------------------------------------ outils
rg=np.random.default_rng(7)
tt=lambda d:np.arange(int(d*sr))/sr
nz=lambda d:rg.standard_normal(int(d*sr))
def fl(x,a=None,b=None,o=2):
    if a and b:q=butter(o,[a,min(b,sr*.48)],'band',fs=sr,output='sos')
    elif a:q=butter(o,a,'high',fs=sr,output='sos')
    else:q=butter(o,min(b,sr*.48),fs=sr,output='sos')
    return sosfilt(q,x,axis=0)
sw=lambda f:np.sin(2*np.pi*np.cumsum(f)/sr)
env=lambda d,*p:np.interp(tt(d),[a for a,_ in p],[b for _,b in p])
db=lambda g:10**(g/20)
def st(x,pan=0):
    if x.ndim==2:return x
    a=(pan+1)*np.pi/4;return np.stack([x*np.cos(a),x*np.sin(a)],1)*1.2
def add(b,t,x,g=1,pan=0):
    i=int(round(t*sr));x=st(x,pan)
    if i<0:x=x[-i:];i=0
    x=x[:max(0,len(b)-i)];b[i:i+len(x)]+=x*g
def doux(x,a=.005,r=.03):
    x=x.copy();k=min(int(a*sr),len(x));j=min(int(r*sr),len(x))
    w=np.ones(len(x));w[:k]*=np.linspace(0,1,k);w[len(x)-j:]*=np.linspace(1,0,j);return x*(w[:,None] if x.ndim==2 else w)
def pic(x):return x/(np.abs(x).max()+1e-9)
def vite(x,r):
    """joue l'échantillon r fois plus vite (donc plus aigu si r>1)"""
    n=int(len(x)/r);p=np.arange(n)*r;i=np.minimum(p.astype(int),len(x)-2);f=(p-i);f=f[:,None] if x.ndim==2 else f;return x[i]*(1-f)+x[i+1]*f
# --- espaces : réponses impulsionnelles fabriquées (premières réflexions + queue diffuse, aigus plus courts)
def espace(d,bas,haut,pre=.02,refl=8,dens=1.,g=17):
    r=np.random.default_rng(g);n=int((d+pre)*sr);o=np.zeros((n,2));t=np.arange(n)/sr
    for a,b,k in((60,300,bas),(300,1200,(bas+haut)/2),(1200,4000,haut),(4000,12000,haut*.45)):
        z=r.standard_normal((n,2));z=sosfilt(butter(2,[a,b],'band',fs=sr,output='sos'),z,axis=0);e=np.exp(-6.9*np.maximum(0,t-pre)/k)*(1-np.exp(-np.maximum(0,t-pre)*45/dens));o+=z*e[:,None]*(1. if a<1200 else .8)
    o*=.5/np.sqrt((o**2).sum(0))
    for k in range(refl):i=int((pre*.5+r.uniform(.004,.07))*sr);o[i,r.integers(2)]+=r.uniform(.05,.2)*r.choice((-1,1))
    return o
SALLE=espace(4.2,4.6,2.6,.035);SCENE=espace(2.4,2.4,1.7,.018);RUE=espace(1.1,.9,.8,.05,14,1,3);PIECE=espace(.5,.35,.3,.006,10,.4,5)
def rev(x,ir,g=.25,sec=1.):x=st(x);y=np.stack([fftconvolve(x[:,c],ir[:,c]) for c in(0,1)],1)*g;y[:len(x)]+=x*sec;return y
# --- échantillons
NOTE=dict(C=0,D=2,E=4,F=5,G=7,A=9,B=11);_c={}
def lire(f):
    if f not in _c:
        x,r=sf.read(f,always_2d=True);x=x[:,:2] if x.shape[1]>1 else np.repeat(x,2,1)
        _c[f]=(resample_poly(x,160,147,axis=0) if r==44100 else resample_poly(x,sr,r,axis=0) if r!=sr else x)
    return _c[f]
class Inst:
    """instrument échantillonné VSCO-2 : note la plus proche, nuance, prises alternées"""
    def __init__(s,d):
        s.m={};s.k=0;s.court=bool(re.search('spic|stac',d,re.I))
        for f in sorted(glob.glob(f'{VSCO}/{d}/*.wav')):
            q=re.search(r'_([A-G]#?)(-?\d)_',os.path.basename(f));v=re.search(r'_v(\d)',f)
            if q:s.m.setdefault(12*(int(q[2])+2)+NOTE[q[1][0]]+('#' in q[1]),{}).setdefault(int(v[1]) if v else 1,[]).append(f)
        assert s.m,d
    def note(s,n,d,v=.8,a=.01,r=.18,forme=None):
        m=min(s.m,key=lambda k:abs(k-n)+.1*(k>n));L=sorted(s.m[m]);q=s.m[m][L[min(len(L)-1,int(v*len(L)))]];s.k+=1;f=q[s.k%len(q)];h=(f,'n')
        if h not in _c:
            x=lire(f);e=np.abs(x).max(1);i=max(0,int(np.argmax(e>.08*e.max()))-int(.008*sr));x=x[i:];j=x[:int((.28 if s.court else 1.2)*sr)];_c[h]=x*.12/np.sqrt((j**2).mean()+1e-12)
        x=_c[h];x=vite(x,2**((n-m)/12)) if n!=m else x;k=int((d+r)*sr)
        if len(x)<k:k=len(x)
        x=x[:k].copy();e=np.ones(k);i=int(a*sr);e[:i]=np.linspace(0,1,i);j=min(int(r*sr),k);e[k-j:]*=np.linspace(1,0,j)**1.5
        if forme:e*=np.interp(np.arange(k)/sr,[p[0] for p in forme],[p[1] for p in forme])
        return x*e[:,None]*(.25+.75*v)
def coup(f,g=1,r=1.,d=None,h=None):
    x=lire(f'{VSCO}/{f}');e=np.abs(x).max(1);x=x[max(0,int(np.argmax(e>.05*e.max()))-int(.004*sr)):];x=pic(x)
    if r!=1:x=vite(x,r)
    if d:x=doux(x[:int(d*sr)],.001,min(.4,d*.6))
    if h:x=fl(x,h)
    return x*g
# --- chœur d'hommes et de femmes synthétisé : douze chanteurs par note, chacun son vibrato et son placement
FORM={'o':((430,1.,90),(820,.55,110),(2450,.10,180),(2900,.08,200)),'a':((680,1.,110),(1120,.7,130),(2600,.22,190),(3050,.16,220)),'ou':((320,1.,80),(720,.25,100),(2350,.04,180))}
def choeur(n,d,v='o',g=1,a=.25,r=.5,q=10,forme=None):
    t=tt(d+r);f0=440*2**((n-69)/12);o=np.zeros((len(t),2))
    for k in range(q):
        c=rg.normal(0,7)+np.interp(t,np.linspace(0,d+r,8),rg.normal(0,6,8))+rg.uniform(6,16)*np.sin(2*np.pi*rg.uniform(4.6,6.1)*t+rg.uniform(0,6))*np.minimum(1,t/.5);p=np.cumsum(f0*2**(c/1200))/sr+rg.random()
        x=(p%1);x=(1-x)**2*2-.66;x+=.03*rg.standard_normal(len(t));e=np.minimum(1,np.maximum(0,t-rg.uniform(0,.05))/a)
        o+=st(x*e,rg.uniform(-.8,.8))
    y=np.zeros_like(o)
    for f,h,bw in FORM[v]:y+=sosfilt(butter(1,[max(60,f-bw),f+bw],'band',fs=sr,output='sos'),o,axis=0)*h
    y=fl(y,b=5200)+.03*fl(o,2200,7000);e=np.clip((d+r-t)/r,0,1)**1.3
    if forme:e*=np.interp(t,[p[0] for p in forme],[p[1] for p in forme])
    return y*e[:,None]*g*.16/np.sqrt(q)
def choeur_sf(notes,d):
    """chœur échantillonné FluidR3 (MIT) : notes=[(t,durée,midi,force 0..127)]"""
    ev=[]
    for t,l,n,v in notes:ev+=[(t,1,n,v),(t+l,0,n,0)]
    ev.sort(key=lambda e:(e[0],e[1]));b=bytearray();der=0
    def vl(x):
        o=[x&127];x>>=7
        while x:o.append(x&127|128);x>>=7
        return bytes(o[::-1])
    b+=b'\0\xc0\x34\0\xb0\x5b\0\0\xb0\x5d\0'
    for t,o,n,v in ev:k=int(round(t*960));b+=vl(k-der)+bytes([0x90 if o else 0x80,n,v]);der=k
    b+=vl(960*3)+b'\xff\x2f\0';m=b'MThd\0\0\0\6\0\0\0\1\1\xe0MTrk'+len(b).to_bytes(4,'big')+bytes(b);f=BR+'/c.mid';open(f,'wb').write(m)
    subprocess.run(['fluidsynth','-ni','-q','-R','0','-C','0','-g','0.6','-r',str(sr),'-F',BR+'/c.wav',SF2,f],check=True,capture_output=True);x=sf.read(BR+'/c.wav',always_2d=True)[0];n=int(d*sr);return np.pad(x,((0,max(0,n-len(x))),(0,0)))[:n]
# ------------------------------------------------------------------ voix et minutage
# plan : (début de la voix dans le plan, blanc après la dernière voix, durée minimale)   suites = blanc avant chaque réplique suivante
LIGNES=[('1a',1,'NOE','Je suis mort sept fois.'),('2a',2,'NOE',"Ça, c'est la première."),('4a',4,'NOE','Les autres combattent. Moi… je porte les sacs.'),('5a',5,'VICTOR','Reste derrière, porteur.'),
('8a',8,'VICTOR','On se replie !'),('9a',9,'VICTOR','Désolé.'),('10a',10,'NOE','Ouvrez ! Ouvrez !'),('11s',11,'NOE','(souffle)'),('12a',12,'NOE','… Tant pis.'),('13c',13,'NOE','(cri)'),
('15a',15,'ALDRIC','Tu es faible.'),('15b',15,'NOE','… Merci.'),('16a',16,'ALDRIC','Tu as couru vers lui. Pourquoi ?'),('16b',16,'NOE',"J'avais plus rien à perdre."),('16c',16,'ALDRIC','Parfait.'),
('17a',17,'NOE','Y a deux fois oui.'),('17b',17,'ALDRIC','Je sais.'),('21a',21,'NOE',"… J'ai gagné ?"),('22a',22,'ALDRIC',"Petit… C'était le plus faible.")]
PERSO=dict(NOE='NOÉ',ALDRIC='ALDRIC',VICTOR='VICTOR')
# plan : (blanc avant la 1re voix, blancs entre voix, blanc après, durée minimale)
CAL={1:(.72,(),.18,2.5),2:(.16,(),.20,1.7),3:(0,(),0,.92),4:(.25,(),.25,3.4),5:(.42,(),.35,2.1),6:(0,(),0,1.46),7:(0,(),0,1.6),8:(.35,(),.8,2.1),9:(.25,(),.62,1.5),10:(.42,(),.30,1.9),
11:(.55,(),.2,2.1),12:(.72,(),.25,1.7),13:(.12,(),.05,1.75),14:(0,(),0,1.42),15:(.75,(.34,),.35,3.1),16:(.15,(.32,.38),.35,4.9),17:(.72,(.26,),.35,2.7),18:(0,(),0,2.0),19:(0,(),0,1.5),20:(0,(),0,2.05),21:(.85,(),.35,2.0),22:(.42,(),.30,2.9)}
# chocs et repères : (nom, plan, seconde dans le plan, ou None = calculé)
def lire_voix(k):
    f=[p for e in('ogg','wav','mp3') for p in glob.glob(f'{SON}/{k}.{e}')]
    if not f:return None
    x,r=sf.read(f[0],always_2d=True);x=x.mean(1);return resample_poly(x,sr//np.gcd(sr,r),r//np.gcd(sr,r)) if r!=sr else x
im=lambda t:int(round(t*ips))
def minutage(version='finale'):
    t=0;pl=[];re_=[];D={};V={k:lire_voix(k) for k,*_ in LIGNES}
    for p in range(1,23):
        a,e,z,mi=CAL[p];c=a;n=0
        for k,q,w,x in LIGNES:
            if q!=p or V[k] is None:continue
            if n:c+=e[n-1]
            l=len(V[k])/sr;re_.append(dict(id=k,perso=PERSO[w],texte=x,plan=p,debut=round(t/ips+c,3),fin=round(t/ips+c+l,3)));c+=l;n+=1
        d=max(im(mi),int(np.ceil((c+z)*ips-.01)) if n else 0);pl.append(dict(plan=p,debut=round(t/ips,4),fin=round((t+d)/ips,4),image_debut=t,image_fin=t+d));D[p]=(t/ips,(t+d)/ips);t+=d
    R={r['id']:r for r in re_};u=lambda p,x:round(im(D[p][0]+x)/ips,4);fin=lambda p,x:round(im(D[p][1]-x)/ips,4);ap=lambda k,x:round(im(R[k]['fin']+x)/ips,4) if k in R else None
    d18=D[18][1]-D[18][0];ar=[u(18,d18*k) for k in(.02,.22,.42,.62,.86)]
    C=[('yeux_heaume',1,u(1,1.9) if '1a' not in R else max(u(1,1.6),round(im(R['1a']['fin']-.12)/ips,4))),('cuivres',2,u(2,0)),('titre',3,u(3,0)),('oeil_colosse',6,u(6,.79)),('rugissement',7,u(7,.25)),('porte_boum',9,ap('9a',.17) or u(9,1)),
    ('poing_porte',10,u(10,.12)),('poing_porte',10,u(10,.33)),('poing_porte',10,ap('10a',.08) or u(10,1.5)),('epee_ramassee',12,u(12,.3)),('impact',14,u(14,0)),('braise',15,u(15,.25)),('texte',17,u(17,.08)),
    ('gantelet',18,ar[0]),('epaule',18,ar[1]),('plastron',18,ar[2]),('heaume',18,ar[3]),('yeux_chevalier',18,ar[4]),('blocage',19,u(19,.54)),('lame',20,u(20,.25)),('fente',20,u(20,.84)),('effondrement',20,u(20,.96)),('cent_yeux',22,u(22,.12)),('coupe_noir',22,fin(22,.083))]
    J=dict(version=version,ips=ips,duree=round(t/ips,4),images=t,plans=pl,repliques=re_,chocs=[dict(nom=a,plan=b,t=c,image=im(c)) for a,b,c in C])
    json.dump(J,open(SON+'/minutage.json','w'),ensure_ascii=False,indent=1)
    B=[]
    for r in re_:
        x=V[r['id']];x=fl(x,90,4000);n=im(r['fin'])-im(r['debut'])+1;e=np.array([np.sqrt(np.mean(x[max(0,int((i/ips-.021)*sr)):max(1,int((i/ips+.042)*sr))]**2)) if i/ips<len(x)/sr else 0 for i in range(n)]);e=np.clip(e/(np.percentile(e,92)+1e-9),0,1)**.7;e[e<.10]=0
        e=np.convolve(np.pad(e,1,'edge'),(.18,.64,.18),'valid');e[-1]=0;B.append(dict(id=r['id'],perso=r['perso'],texte=r['texte'],plan=r['plan'],image_debut=im(r['debut']),ouverture=[round(float(v),2) for v in e]))
    json.dump(dict(ips=ips,note="ouverture de la bouche 0..1, une valeur par image à partir de image_debut ; NOÉ est en voix off aux plans 1, 2 et 4 ; ALDRIC n'a pas de bouche : faire briller ses yeux",repliques=B),open(SON+'/bouche.json','w'),ensure_ascii=False)
    print('durée',J['duree'],'images',t);return J
# ------------------------------------------------------------------ bruitages
def sub(f=40,d=2.,k=2.2,m=2.5):t=tt(d);return sw(f*(1+m*np.exp(-t*26)))*np.exp(-t*k)*np.minimum(1,t*900)*np.minimum(1,(d-t)*12/min(d,1))
def sat(x,g=2.):return np.tanh(x*g)/np.tanh(g)
def boum(g=1,d=3.,f=36,k=1.7):
    a=st(sat(sub(f,d,k,3.2),2.4))*.8;add(a,0,coup('VSCO 1 Percussion/drums/bass/bdrum_fff_1.wav',.9,.8),1);add(a,0,coup('VSCO 1 Percussion/drums/other/ethnic/giant/mallet/EthnicLargeMallet_hit_ff_1.wav',.9,.75),1)
    add(a,0,fl(nz(.5),b=1400)*np.exp(-tt(.5)*16),.55);add(a,0,fl(nz(.12),1500,7000)*np.exp(-tt(.12)*60),.25);return sat(a*.75,1.6)*g
def tamb(g=1,r=1.,k=0):
    a=coup('VSCO 1 Percussion/drums/other/ethnic/giant/mallet/EthnicLargeMallet_hit_ff_%d.wav'%(1+k%2),.9,.8*r,1.6).copy();add(a,0,coup('VSCO 1 Percussion/drums/bass/bdrum_muted_fff_%d.wav'%(1+k%2),.8,.95*r,1.2));add(a,0,sub(52*r,.9,6,1.6),.55);return sat(a*.8,1.5)*g
def coeur(g=1):
    x=np.zeros(int(.75*sr))
    for a,f,h in((0,50,1.),(.24,60,.62)):t=tt(.4);y=sw(f*(1+1.1*np.exp(-t*45)))*np.exp(-t*15)*h+fl(nz(.4),b=240)*np.exp(-t*34)*1.1*h;add2(x,a,y)
    y=sat(x,2.6);return (y*.8+fl(y,100,260)*.9)*g
def add2(b,t,x):i=int(t*sr);x=x[:len(b)-i];b[i:i+len(x)]+=x
def vent(d,g=1):
    o=np.zeros((int(d*sr),2))
    for c in(0,1):
        for a,b,h in((90,300,1.),(300,800,.8),(800,1900,.35)):m=np.interp(tt(d),np.linspace(0,d,int(d*1.3)+3),rg.uniform(.25,1,int(d*1.3)+3));o[:,c]+=fl(nz(d),a,b)[:len(o)]*m[:len(o)]*h
    return o*g
def cendre(d,n=14,g=1):
    """cendre qui tombe : souffle très fin et petits craquements de braise"""
    o=np.stack([fl(nz(d),4500,11000) for _ in(0,1)],1)*.05
    for k in range(int(d*n)):l=rg.uniform(.004,.02);y=fl(rg.standard_normal(int(.05*sr)),rg.uniform(900,4000),9000)*np.exp(-tt(.05)*rg.uniform(120,500));add(o,rg.uniform(0,max(.01,d-.06)),y,rg.uniform(.05,.45)**2*2,rg.uniform(-1,1))
    return o*g
def flamme(d=1.2,g=1,haut=1.,prep=.0):
    """une braise qui s'allume : appel d'air, souffle grave, craquements, halo"""
    t=tt(d);o=np.zeros((len(t),2))
    for c in(0,1):o[:,c]=fl(nz(d),70,380)*np.minimum(1,t/.03)*np.exp(-t*4.5)*1.3+fl(nz(d),380,1700)*np.minimum(1,t/.05)*np.exp(-t*6.5)*.8+fl(nz(d),2500,8000)*np.minimum(1,t/.02)*np.exp(-t*12)*.35*haut
    o+=cendre(d,40,.7)*np.exp(-t*1.6)[:,None];h=sum(np.sin(2*np.pi*f*t+f)*a for f,a in((587.3,.5),(880,.45),(1174.7,.3),(1864.7,.18),(2637,.10)))*np.minimum(1,t/.18)*np.exp(-t*3.2)*np.clip((d-t)*12,0,1);o+=st(h*.16*haut);add(o,0,sub(46,min(d,1),6,1.2),.7);return o*g
def pas(g=1,lourd=0.,sol=1.):
    t=tt(.34);x=sub(78-25*lourd,.34,20,1.2)*(.6+lourd)+fl(nz(.34),250,2200)*np.exp(-t*45)*.8+fl(nz(.34),2200,8000)*np.exp(-((t-.055)/.03)**2)*.22*sol;return x*g*rg.uniform(.8,1.1)
def souffle_air(d,a,b,g=1,pointe=.7):
    """passage d'air : bruit dont la bande glisse de a à b"""
    t=tt(d);k=t/d;e=np.where(k<pointe,(k/pointe)**2.4,np.maximum(0,(1-k)/(1-pointe))**1.4);o=np.zeros(len(t));B=np.geomspace(a,b,7)
    for i,f in enumerate(B):o+=fl(nz(d),f*.72,f*1.38)*np.exp(-((k*6-i)/1.1)**2)/np.sqrt(f)*26
    return o*e*g
def rugit(d=1.9,g=1):
    t=tt(d);f=np.interp(t,[0,.18,.7,d],[46,78,66,38])*(1+.05*np.interp(t,np.linspace(0,d,60),rg.normal(0,1,60)));ph=np.cumsum(f)/sr;e=np.interp(t,[0,.10,.35,d*.62,d],[0,.75,1,.8,0])
    x=((1-ph%1)**3*2-.5)+.8*((1-(ph/2)%1)**3*2-.5)+nz(d)*.9*((1-ph%1)**2);x+=fl(nz(d),900,4500)*.5*(.5+.5*np.sign(np.sin(2*np.pi*np.cumsum(f*.43)/sr)))
    k=np.interp(t,[0,.3,.8,d],[0,1,.8,.1]);y=sum(fl(x,a*.8,a*1.25)*h for a,h in((240,1.),(520,.8),(900,.35)))*(1-k)+sum(fl(x,a*.82,a*1.22)*h for a,h in((430,1.),(820,1.),(1500,.6),(2600,.35)))*k
    o=st(sat(y*1.4+fl(x,45,140)*.45,2.)*e);b=coup('Percussion/bassdrum_rub2_v1.wav',1,.62);add(o,0,b[:len(o)],.55);add(o,.05,coup('VSCO 1 Percussion/varMetal/Gong/gong_scrape_1.wav',1,.4)[:int((d-.1)*sr)],.30);return doux(sat(o,1.3),.01,.35)*g
def pierres(d=2.,n=120,g=1,a=1.2):
    """éboulement : des blocs graves, puis du gravier, puis la cendre"""
    o=np.zeros((int(d*sr),2))
    for k in range(n):
        u=rg.random()**1.35;f=rg.uniform(.15,1)**2;l=.08+.25*f;t=tt(l);y=fl(rg.standard_normal(len(t)),90+700*(1-f),500+5200*(1-f))*np.exp(-t*(14+60*(1-f)))*(.4+f*1.1)
        if f>.45:y+=sub(rg.uniform(48,95),l,12,1.)[:len(t)]*f*.9
        add(o,u*(d-.35),y,rg.uniform(.3,1)*np.exp(-u*a),rg.uniform(-.9,.9))
    r=np.stack([fl(nz(d),40,260) for _ in(0,1)],1)*(np.exp(-tt(d)*a*1.6)*np.minimum(1,tt(d)*20))[:,None];return sat(o*.7+r*1.5,1.3)*g
def lame(g=1):
    """un seul trait : attaque très nette, acier pur, puis plus rien"""
    d=1.5;t=tt(d);o=np.zeros((len(t),2))
    for i,(f,a,k) in enumerate(((1961,.5,3.2),(3178,.8,3.8),(4410,.7,4.6),(5893,.55,5.6),(7720,.4,7.5),(9980,.22,10))):
        for c in(0,1):o[:,c]+=np.sin(2*np.pi*f*(1+.0007*c)*t+i)*a*np.exp(-t*k)
    o*=(np.minimum(1,t/.0015)*.30)[:,None];add(o,0,fl(nz(.16),3000,13000)*np.exp(-tt(.16)*34),.9);add(o,0,sub(70,.5,9,3),.8);add(o,0,coup('Percussion/Triangle6-Hit_v2_rr1_Sum.wav',.35,.82,1.2));return o*g
METAL=('Percussion/Anvil_Hit1_v3_Sum.wav','Percussion/BrakeDrum1_Hammer_v3_Sum.wav','Percussion/Anvil_Hit1_v2_Sum.wav','VSCO 1 Percussion/varMetal/various/brake_fff.wav')
def plaque(k=0,g=1,r=.6):
    """une pièce d'armure : glissement, choc d'acier, poids dans la poitrine"""
    o=np.zeros((int(1.5*sr),2));add(o,0,doux(coup('VSCO 1 Percussion/varMetal/Cymbals/susp/susp_FX_scrape_%d.wav'%(1+k%3),1,1.15+.1*k)[:int(.14*sr)],.05,.02),.30)
    add(o,.12,coup(METAL[k%4],1,r,1.1),.62);add(o,.135,coup(METAL[(k+1)%4],1,r*1.32,.5),.34);add(o,.12,fl(nz(.05),1800,9000)*np.exp(-tt(.05)*90),.5);add(o,.12,sub(58,.7,8,2.),.9)
    add(o,.12,coup('VSCO 1 Percussion/drums/bass/bdrum_muted_fff_1.wav',1,1.1,.6),.5)
    for i in range(5):add(o,.17+.035*i,coup('VSCO 1 Percussion/varMetal/various/cabasa_%d.wav'%(1+i),1,.8,.12),.10,rg.uniform(-.6,.6))
    return sat(o,1.4)*g
def debris(d=1.2,n=26,g=1):
    o=np.zeros((int(d*sr),2))
    for k in range(n):l=.09;y=fl(nz(l),rg.uniform(500,1600),rg.uniform(3000,8000))*np.exp(-tt(l)*rg.uniform(50,130));add(o,rg.random()**1.8*(d-.12),y,rg.uniform(.1,.6),rg.uniform(-1,1))
    return o*g
def souffle(d=1.6,g=1):
    """respiration : inspire (clair), expire (sombre, tremblé)"""
    o=np.zeros(int(d*sr));c=0
    for a,l,q in((0,.42,1),(.50,.62,0),(1.22,.38,1)):
        if a+l>d:break
        t=tt(l);k=t/l;e=np.sin(np.pi*k**.7)**1.5*(1+.15*np.sin(2*np.pi*9*t));x=nz(l);y=(fl(x,1300,2300)*1.+fl(x,2900,4200)*.7+fl(x,5000,8000)*.3 if q else fl(x,420,900)*1.2+fl(x,1000,1700)*.8+fl(x,2300,3300)*.35);add2(o,a,y*e*(.8 if q else 1))
    return o*g
# ------------------------------------------------------------------ musique
# Thème du Chevalier, 4 notes : RÉ – LA – SI bémol – MI (quinte qui monte, demi-ton qui serre, triton qui tombe).
# Le MI reste toujours en suspens : il ne se résout sur RÉ qu'une seule fois, quand l'armure arrête le poing.
THEME=(62,69,70,64)
RE=(38,45,50,53,57,62,65);FA=(41,48,53,57,60,65,69);SIB=(34,46,53,58,62,65,70);DO=(36,48,55,60,64,67,72);LA=(33,45,52,57,61,64,69);SOLM=(31,43,50,55,58,62,67)
class Orchestre:
    def __init__(s):
        s.cb=Inst('Strings/Solo Contrabass/SusVib');s.vc=Inst('Strings/Cello Section/susvib');s.va=Inst('Strings/Viola Section/susvib');s.vn=Inst('Strings/Violin Section/susVib')
        s.vcs=Inst('Strings/Cello Section/spic');s.vas=Inst('Strings/Viola Section/spic');s.vns=Inst('Strings/Violin Section/Spic');s.vct=Inst('Strings/Cello Section/trem');s.vnt=Inst('Strings/Violin Section/Trem')
        s.cor=Inst('Brass/F Horn/sus');s.trb=Inst('Brass/Tenor Trombone/sus');s.tub=Inst('Brass/Tuba/sus');s.trp=Inst('Brass/Trumpet/sus');s.cors=Inst('Brass/F Horn/stac');s.trbs=Inst('Brass/Tenor Trombone/stac')
def tutti(M,O,t,d,mel,acc,v=.9,g=1.,cho=1.,att=.012,rel=.35):
    """l'orchestre entier sur un accord, thème aux cors et aux violons"""
    F=[(0,1),(.12,1),(.4,.78),(d+rel,.7)]
    for n,p in((mel,-.35),(mel-12,-.2)):add(M,t,O.cor.note(n,d,v,att,rel,F),.95*g,p);add(M,t+.008,O.cor.note(n,d,v*.97,att,rel,F)[:,::-1],.6*g)
    add(M,t,O.trp.note(mel+(12 if v>.9 and mel<68 else 0),d,v,att,rel,F),.42*g)
    for n in acc:
        if 38<=n<=62:add(M,t,O.trb.note(n,d,v,att,rel,F),.55*g)
        if n>=50:add(M,t,(O.va if n<62 else O.vn).note(n,d,v,.03,rel),.42*g)
    b=acc[0];add(M,t,O.tub.note(b+(12 if b<31 else 0),d,v,att,rel,F),.8*g);add(M,t,O.cb.note(b,d,v,.01,rel),.9*g);add(M,t,O.vc.note(b+12 if b<36 else b,d,v,.01,rel),.9*g)
    for o in(0,12):add(M,t,O.vn.note(mel+o,d,v,.02,rel),.5*g)
    if cho:
        for n in acc[2:]:add(M,t,choeur(n,d,'a' if n>55 else 'o',.55*g*cho,.06,rel,8))
        add(M,t,choeur(mel,d,'a',.9*g*cho,.05,rel,10));add(M,t,choeur(mel-12,d,'o',.9*g*cho,.05,rel,10))
def osti(M,O,t0,t1,p,notes,v0,v1,g=1.,haut=False,bas=True):
    """cordes qui courent"""
    k=0;t=t0
    while t<t1-.03:
        u=(t-t0)/(t1-t0);v=v0+(v1-v0)*u;n=notes[k%len(notes)];h=g*(1. if k%4==0 else .72)
        if n:
            if bas:add(M,t,O.vcs.note(n,.16,v,.002,.16),h*.95,-.25)
            add(M,t,O.vas.note(n+12,.14,v,.002,.14),h*.6,.3)
            if haut:add(M,t,O.vns.note(n+24,.12,v,.002,.12),h*.5*min(1,.4+u),-.45)
        t+=p;k+=1
def musique(D,C,T,N):
    O=Orchestre();M=np.zeros((N,2));P=np.zeros((N,2));d=lambda p:D[p][0];f=lambda p:D[p][1];c=lambda n,i=0:C[n][i]
    # 1. mystère : une note de contrebasse, un souffle de chœur, puis les yeux
    L=f(1);add(M,0,O.cb.note(38,L,.3,.8,.3),.55);add(M,.1,choeur(50,L-.1,'ou',.55,.9,.2));add(M,.5,O.vnt.note(81,L-.5,.15,.9,.06,[(0,.2),(L-.5,1)]),.22)
    add(M,0,st(sw(np.full(int(L*sr),36.7)))*env(L,(0,0),(1.2,.13),(L,.16))[:,None]);y=coup('VSCO 1 Percussion/varMetal/Cymbals/susp/susp_hit_softmall_roll2_cresc.wav');l=int((L-c('yeux_heaume'))*sr+.35*sr);i=int(np.argmax(np.abs(y).max(1)));add(P,L-i/sr,doux(y[:i+int(.02*sr)],.3,.02),.20)
    # 2-3. thème : RÉ, LA, SI bémol… et le MI tombe avec le titre
    a,b=d(2),d(3);e=(b-a)/3
    for k,(n,A) in enumerate(zip(THEME[:3],(RE,FA,SIB))):tutti(M,O,a+k*e,e*.96,n,A,.95,.62 if k else .78,.8);add(P,a+k*e,boum(.62 if k else .95,1.6))
    for k in(.5,.75):add(P,a+2*e+k*e,tamb(.42,1,int(k*4)))
    tutti(M,O,b,.95,THEME[3],LA,1.,.95,1.1,rel=.75);add(P,b,boum(1.15,3.4,33,1.3));add(P,b,coup('VSCO 1 Percussion/varMetal/Cymbals/clash/crash_hit_fff_loose.wav',.34));add(P,b,coup('VSCO 1 Percussion/varMetal/Gong/gong_hit_ff.wav',.30,.8,3.))
    # 4. la rue : cordes tendues, tout bas ; deux notes du thème au cor, derrière « je porte les sacs »
    a,b=d(4),f(4);osti(M,O,a+.15,b-.05,.2,(50,0,50,53,50,0,57,50,50,0,50,58,57,0,53,50),.15,.4,.50,False)
    add(M,a,O.cb.note(38,b-a,.35,.3,.3),.5);add(M,a+.2,O.vnt.note(81,b-a-.1,.15,1.,.3),.16);add(M,a+.3,O.va.note(57,b-a-.3,.2,.8,.4),.25);add(M,a+1.9,O.cor.note(50,.9,.2,.1,.3),.26,-.3);add(M,a+2.75,O.cor.note(57,b-a-2.6,.2,.12,.7),.28,-.3)
    # 5. la salle : chœur grave, immense
    a,b=d(5),f(6);add(P,a,boum(.5,3.,32,1.2));l=f(5)-a
    for n,g in((38,.9),(45,.8),(50,.8),(53,.6),(57,.35)):add(M,a,choeur(n,l,'o',g*.75,.35,.9,12))
    sf_=[(0,l,50,70),(0,l,57,60),(0,l,62,52),(l*.5,l*.6,65,44)];add(M,a,choeur_sf(sf_,l+2)[:, :],1.1);add(M,a,O.cb.note(38,l,.5,.2,.5),.6)
    # 6. ça tremble : trémolo de violoncelles, demi-ton qui frotte
    a=d(6);l=b-a;add(M,a,O.vct.note(40,l,.7,.5,.05,[(0,.15),(l,1)]),.75,-.3);add(M,a,O.vct.note(41,l,.7,.6,.05,[(0,.1),(l,1)]),.7,.3);add(M,a+.2,O.vnt.note(76,l-.2,.5,.5,.04,[(0,.05),(l,.8)]),.3);add(M,a+.2,O.vnt.note(77,l-.2,.5,.5,.04,[(0,.05),(l,.8)]),.3)
    t=c('oeil_colosse');[add(M,t,O.trbs.note(n,.5,1.,.003,.5),.45) for n in(38,39,45)];add(P,t,tamb(.5,.7))
    # 7. il se lève : cuivres en grappe
    a,b=d(7),f(7);l=b-a
    for n in(38,44,45,50,51):add(M,a+.02,O.trb.note(n,l-.1,.95,.02,.1,[(0,1),(.3,.6),(l,1.1)]),.42)
    for n in(50,51,57,63):add(M,a+.02,O.cor.note(n,l-.1,.95,.03,.1,[(0,.8),(.4,.5),(l,1.1)]),.5)
    add(M,a,O.tub.note(38,l,1.,.01,.1),.8);add(P,a,boum(.85,2.2));add(P,a+l*.5,boum(.6,1.4))
    for k in range(4):add(P,b-(4-k)*.1,tamb(.35+.12*k,1,k))
    # 8-9. fuite : doubles croches, tambours 3+3+2
    a=d(8);b=c('porte_boum')-.02;s=.1;osti(M,O,a,b,s,(50,50,51,50,50,53,50,51,50,50,56,50,53,51,50,49),.7,1.,.95,True)
    k=0;t=a
    while t<f(8)-.02:
        if k%8 in(0,3,6):add(P,t,tamb(.72 if k%8==0 else .52,1 if k%8==0 else 1.25,k))
        elif k%2==0:add(P,t,coup('VSCO 1 Percussion/drums/tenor/tenor_lower/'+TEN[k%len(TEN)],.16,1))
        if k%16 in(0,6,12):[add(M,t,O.cors.note(n+(1 if k%16==6 else 0),.3,.95,.003,.25),.5) for n in(50,57,62)];[add(M,t,O.trbs.note(n+(1 if k%16==6 else 0),.3,.95,.003,.25),.45) for n in(38,45,50)]
        t+=s;k+=1
    add(M,d(9),O.vnt.note(86,b-d(9),.6,.05,.03,[(0,.5),(b-d(9),1)]),.45);add(M,d(9),O.vnt.note(87,b-d(9),.6,.05,.03,[(0,.3),(b-d(9),1)]),.4)
    # 10. enfermé : violons qui montent, tout seuls
    a=c('porte_boum')+.25;b=D[11][0]+.12;l=b-a
    for q,n in enumerate((74,75,80,81)):y=O.vnt.note(n,l*1.25,.6,.5,.05);r=np.interp(np.arange(int(l*sr))/sr,[0,l],[1,1.12+.02*q]);ph=np.minimum(np.cumsum(r),len(y)-2).astype(int);add(M,a,doux(y[ph]*np.linspace(.15,1,len(ph))[:,None],.3,.05),.30,0)
    add(M,a,O.cb.note(38,l,.5,.4,.1),.5)
    # 12. l'épée : les deux premières notes du thème, violoncelles seuls
    a=d(12);add(M,a+.1,O.vc.note(50,.85,.4,.10,.35),.55);add(M,a+.95,O.vc.note(57,f(12)-a-.9,.5,.08,.25),.6);add(M,a,O.cb.note(38,f(12)-a,.35,.3,.2),.45)
    # 13. il court vers la mort : tout monte
    a,b=d(13),d(14);l=b-a;s=l/18;osti(M,O,a,b,s,(50,50,53,50,57,50,53,50,51,51,55,51,58,51,55,51,53,57),.6,1.,1.05,True)
    for k,(q,A) in enumerate(((0,(50,57,62)),(.445,(51,58,63)),(.78,(53,60,65)))):
        n2=(.445,.78,1.)[k];z=(n2-q)*l;[add(M,a+q*l,choeur(n,z,'a',.55+.2*k,.08,.05,8)) for n in A];[add(M,a+q*l,O.cor.note(n,z,.8+.07*k,.03,.05,[(0,.5),(z,1.1)]),.55) for n in A[:2]];[add(M,a+q*l,O.trb.note(n-12,z,.8+.07*k,.03,.05,[(0,.5),(z,1.1)]),.5) for n in A]
    for k in range(18):
        if k%3==0 or k>11:add(P,a+k*s,tamb(.4+.03*k,1+.01*k,k))
    y=coup('VSCO 1 Percussion/varMetal/Cymbals/susp/susp_hit_softmall_roll2_cresc.wav');i=int(np.argmax(np.abs(y).max(1)));add(P,b-min(i/sr,l),y[max(0,i-int(l*sr)):i],.42)
    # 15. entre la vie et la mort : halo, trois notes de cristal
    a=c('braise');b=d(18);l=f(16)-a
    for n,g in((50,.5),(57,.5),(62,.34)):add(M,a,choeur(n,f(15)-a,'ou',g,1.2,.6,10))
    for n,q in((74,.15),(81,1.05),(82,1.95)):add(M,a+q,vite(coup('Percussion/Glock/glock_medium_C5.wav',1),2**((n-72)/12)),.07);add(M,a+q,O.vn.note(n-12,1.6,.15,.5,.8),.10)
    add(M,a,O.cb.note(38,f(15)-a,.3,.8,.4),.45)
    # 16. ses questions : accords de cordes qui glissent, chœur très loin
    a=d(16);b=f(16);h=(b-a)/3
    for k,A in enumerate((SIB,SOLM,LA)):
        for n in A[1:5]:add(M,a+k*h,(O.vc if n<55 else O.va).note(n,h*.98,.28,.30,.45),.34)
        add(M,a+k*h,O.cb.note(A[0] if A[0]>32 else A[0]+12,h,.3,.25,.4),.40);add(M,a+k*h,choeur(A[3],h,'ou',.32,.5,.5,8));add(M,a+k*h,choeur(A[4],h,'ou',.28,.5,.5,8))
    # 17. le contrat : le cœur devient tambour
    a=d(17);b=f(17);n_=int((b-a)/.42)
    for k in range(n_+1):
        t=b-(k+1)*.42
        if t>=a:add(P,t,tamb(.42-.05*k,.85,k));add(P,t+.21,tamb(.16,.85,k+1))
    osti(M,O,a,b-.02,.105,(50,0,50,0,50,0,53,0,50,0,50,0,57,0,58,0),.15,.55,.5,False);add(M,a,O.cb.note(38,b-a,.4,.3,.05,[(0,.5),(b-a,1)]),.5);add(M,a,O.vct.note(50,b-a,.4,.8,.05,[(0,.1),(b-a,1)]),.4)
    y=coup('Percussion/susCymb1-cresc-Short_v1.wav');i=int(np.argmax(np.abs(y).max(1)));z=min(i,int(1.1*sr));add(P,b-z/sr,doux(y[i-z:i],.1,.005),.35)
    # 18. transformation : le thème entier, une note par pièce d'armure
    T4=[c('gantelet'),c('epaule'),c('plastron'),c('heaume'),c('yeux_chevalier')]
    for k,(n,A) in enumerate(zip(THEME,(RE,FA,SIB,DO))):
        t=T4[k]-.0;z=(T4[k+1]-t) if k<3 else d(19)+.30-t;tutti(M,O,t,z*.97,n,A,1.,.62+.06*k,1.25,rel=.12);add(P,t,boum(.62+.07*k,1.5))
        for q in(.5,.75):add(P,t+(T4[1]-T4[0])*q,tamb(.45,1.1,k+int(q*4)))
    osti(M,O,T4[0],d(19)+.3,(T4[1]-T4[0])/4,(62,65,69,65, 65,69,72,69, 62,65,70,65, 64,67,72,67),.8,1.,.55,True,False)
    # 19. il arrête le poing : RÉ, enfin
    t=c('blocage');z=c('lame')-t;tutti(M,O,t,z,62,(38,45,50,57,62,65,69),1.,1.08,1.35,rel=.02);add(P,t,boum(1.25,3.,34,1.4));add(P,t,coup('VSCO 1 Percussion/varMetal/Cymbals/clash/crash_hit_fff_loose_2.wav',.36));osti(M,O,t,t+z,.1,(62,62,65,62,69,62,65,62),.9,1.,.7,True)
    # 20. silence, puis le géant tombe : grande vague claire
    t=c('effondrement');z=f(20)-t;add(P,t,boum(.9,3.,34,1.3))
    for q,A,n in((0,SIB,70),(.5,DO,72)):tutti(M,O,t+q*z,z*.5*(.98 if q==0 else 1.) ,n,A,.9,.66,1.35,att=.03,rel=.1 if q==0 else 1.1)
    # 21. cendres : le cor seul rappelle le thème… sans la dernière note
    a=d(21);l=f(21)-a
    for n in(50,57,62,65):add(M,a,(O.vc if n<55 else O.va).note(n,l,.25,.5,.5),.24)
    add(M,a,choeur(62,l,'ou',.28,.5,.6));e=.36
    for k,n in enumerate(THEME[:3]):add(M,a+.05+k*e*1.0,O.cor.note(n-12,e*(1. if k<2 else 3.2),.3,.04,.35),.38,-.25)
    # 22. cent paires d'yeux : la quatrième note arrive, par en dessous
    a=c('cent_yeux');b=T;l=b-a
    add(M,a,O.cb.note(40,l,.8,.15,.01,[(0,.5),(l*.6,.6),(l,1.2)]),.95);add(M,a,O.tub.note(40,min(l,3.),.6,.2,.01,[(0,.4),(l,1.2)]),.6);add(M,a,O.vct.note(40,l,.7,.3,.01,[(0,.25),(l*.6,.4),(l,1.3)]),.8,-.3);add(M,a,O.vct.note(41,l,.7,.5,.01,[(0,.05),(l*.6,.3),(l,1.2)]),.7,.3)
    for n,g in((40,1.),(47,.9),(52,.9),(58,.6),(64,.5)):add(M,a,choeur(n,l,'o',g*.75,.5,.01,12,[(0,.35),(l*.6,.5),(l,1.45)]))
    add(M,a,st(sub(30,l,.05,.3))*env(l,(0,.0),(.4,.35),(l,.55))[:,None]);add(P,a,coup('VSCO 1 Percussion/varMetal/Gong/gong_hit_mf.wav',.35,.6,min(3.,l)))
    y=coup('VSCO 1 Percussion/varMetal/Cymbals/susp/susp_hit_softmall_roll2_cresc.wav');i=int(np.argmax(np.abs(y).max(1)));z=min(i,int(1.6*sr));add(P,b-z/sr,doux(y[i-z:i],.3,.001),.36)
    return M,P
TEN=sorted(os.path.basename(f) for f in glob.glob(VSCO+'/VSCO 1 Percussion/drums/tenor/tenor_lower/*.wav'));TEN=[f for f in TEN if re.search(r'_(f|ff|mf)_',f)] or TEN
# ------------------------------------------------------------------ bruitages posés sur l'image
def bruitages(D,C,R,N):
    X=np.zeros((N,2));H=np.zeros((N,2));A=np.zeros((N,2));d=lambda p:D[p][0];f=lambda p:D[p][1];c=lambda n,i=0:C[n][i]
    # X : près, H : dans la grande salle (réverbération), A : ambiances
    t=.12
    for g in(.95,1.):add(X,t,coeur(g),.9);t+=.92
    add(A,0,vent(f(2)+.2)*env(f(2)+.2,(0,0),(.6,.5),(f(2),.8),(f(2)+.2,0))[:,None],.09);add(A,.1,cendre(f(2),16),.55);add(H,c('yeux_heaume'),flamme(1.,.85),.62)
    add(X,d(2)+.15,np.stack([fl(nz(1.3),150,900) for _ in(0,1)],1)*(np.hanning(int(1.3*sr))*(.6+.4*np.sin(2*np.pi*5.5*tt(1.3))))[:,None],.20)        # la cape claque
    add(X,c('titre'),flamme(1.1,.7,1.3),.55)
    # 4. rue, faille : bourdonnement chaud, vent, pas mouillés de l'équipe, sac qui brinquebale
    a,l=d(4),f(4)-d(4);t=tt(l+.1);e=np.minimum(1,t/.5)*np.clip((l+.1-t)*10,0,1);add(A,a,vent(l+.1)*e[:,None],.085);q=sat(sum(np.sin(2*np.pi*h*49*t+h)*g for h,g in((1,1),(2,.7),(3,.5),(5,.3),(7,.16)))*(1+.25*np.sin(2*np.pi*.9*t)+.12*fl(nz(l+.1),b=12)*8),1.2)
    add(A,a,st(q*e),.050);add(A,a,cendre(l+.1,26)*e[:,None],.50)
    for k in range(3):
        u=a+.10+.13*k
        while u<f(4)-.1:add(A,u+rg.uniform(-.02,.02),pas(.5,.1,1.5),.17,(-.6,.1,.6)[k]);u+=.60+.03*k
    for u in np.arange(a+.32,f(4)-.1,.66):add(X,u,pas(.9,.35,1.4),.26,.25);add(X,u+.06,coup('VSCO 1 Percussion/varMetal/various/cabasa_3.wav',.5,.7,.2),.09,.3)
    # 5-6. la salle : grondement de pierre, pas perdus, poussière qui tremble
    a,l=d(5),f(6)-d(5);g=np.stack([fl(nz(l),b=130) for _ in(0,1)],1);add(A,a,g*env(l,(0,.3),(f(5)-a,.35),(l,1.))[:,None],.55);add(A,a,vent(l),.05)
    for u in np.arange(a+.15,a+1.7,.31):add(H,u,pas(.5,0,.6),.20,rg.uniform(-.5,.5))
    a,l=d(6),f(6)-d(6);tr=1+.9*np.sign(np.sin(2*np.pi*13*tt(l)));add(X,a,st(fl(nz(l),40,150)*tr*env(l,(0,.1),(l,1.))),.62);add(X,a,debris(l,60,1)*env(l,(0,.3),(l,1))[:,None],.30);add(H,c('oeil_colosse'),flamme(1.,1.,1.),.75);add(H,c('oeil_colosse')-.02,coup('Percussion/bassdrum_rub1_v1.wav',.5,.7,.9),.4)
    # 7. rugissement
    add(H,d(7),pierres(1.3,50,.7,.9),.5);add(H,c('rugissement'),rugit(f(7)-c('rugissement')+.35),.72)
    # 8-9. fuite, porte
    for k in range(4):
        u=d(8)+.05*k
        while u<f(8):add(H,u,pas(.9,.15),.26,(-.7,-.2,.3,.7)[k]);u+=.27+.012*k
    for u in np.arange(d(8)+.1,f(8),.30):add(X,u,pas(1.,.5),.34,.1);add(X,u+.04,coup('VSCO 1 Percussion/varMetal/various/cabasa_%d.wav'%(1+int(u*9)%5),.5,.7,.2),.13,.1)
    b=c('porte_boum');a=f(8)-.55;l=b-a;t=tt(l);gr=(fl(nz(l),60,260)*1.3+fl(nz(l),300,1400)*.45)*(.55+.45*np.sign(np.sin(2*np.pi*np.cumsum(np.interp(t,[0,l],[17,11]))/sr)))*env(l,(0,0),(.15,1),(l-.02,.8),(l,0));add(H,a,sat(st(gr),1.4),.50);add(H,a,coup('VSCO 1 Percussion/varMetal/Gong/gong_scrape_2.wav',1,.5)[:int(l*sr)],.24)
    add(H,b,boum(1.25,2.6,40,1.9));add(H,b,coup('VSCO 1 Percussion/varMetal/various/brake_fff_2.wav',1,.32,2.),.55);add(H,b+.05,coup('VSCO 1 Percussion/varMetal/Gong/gong_smack_low_1.wav',1,.6,2.),.45);add(H,b+.02,debris(1.1,30),.35);add(H,b+.16,coup(METAL[1],1,.38,1.),.30)
    # 10. les poings sur la porte
    for k,u in enumerate(C['poing_porte']):add(H,u,coup('VSCO 1 Percussion/drums/bass/bdrum_muted_fff_%d.wav'%(1+k%2),1,1.25,.6),.85);add(H,u,coup(METAL[1],1,.42,.7),.20);add(H,u,fl(nz(.04),300,2600)*np.exp(-tt(.04)*110),.7)
    u=d(10)+.05;k=0
    while u<f(10)-.1:add(X,u,coeur(.8),.42+.04*k);u+=.52;k+=1
    # 11. le silence : son cœur, son souffle, et une masse qui approche
    for u,g in((d(11)+.02,1.),(d(11)+.72,.95),(d(11)+1.50,.9)):add(X,u,coeur(g),.75)
    add(H,d(11)+1.25,boum(.45,1.8,30,1.8));add(H,d(11)+1.3,debris(.8,16),.16)
    if '11s' not in R:add(X,d(11)+.30,rev(souffle(1.65),PIECE,.15),.20)
    # 12. l'épée rouillée
    u=c('epee_ramassee');add(H,u,doux(coup('Percussion/susCymb1-scrape1_v1.wav',1,.8)[:int(.6*sr)],.05,.3),.22);add(H,u+.02,coup('VSCO 1 Percussion/varMetal/various/brake_mf_1.wav',1,.9,1.2),.14);add(H,u+.45,coup(METAL[2],.5,1.3,.8),.07)
    # 13. la course
    a,b=d(13),d(14);u=a+.04;p=.27
    while u<b-.05:add(X,u,pas(1.05,.5),.55,.0);u+=p;p*=.95
    add(X,a,st(souffle_air(b-a,200,2600,1,.97)),.30);add(H,a+.15,rugit(b-a-.15,.8),.30)
    # 14. l'impact, puis l'oreille bouchée
    b=c('impact');k=boum(1.4,2.4,34,2.2);add(k,0,coup('VSCO 1 Percussion/varMetal/Gong/gong_smack_1.wav',1,.5,1.5),.5);add(k,0,fl(nz(.5),200,6000)*np.exp(-tt(.5)*9),1.);add(k,0,coup(METAL[0],1,.4,1.),.35)
    z=fl(k,b=170);e=env(len(k)/sr,(0,1),(.16,1),(.34,0),(3,0))[:len(k),None];k=k*e+z*(1-e)*env(len(k)/sr,(0,1),(.3,.8),(1.3,0),(3,0))[:len(k),None]
    Q=np.zeros((N,2));add(Q,b,k);l=f(14)-b+.55;t=tt(l);add(Q,b+.12,st((np.sin(2*np.pi*3150*t)*.6+np.sin(2*np.pi*4730*t+1)*.3)*np.minimum(1,t/.25)*np.exp(-t*1.5)*np.clip((l-t)*4,0,1)),.020);add(Q,b+.2,np.stack([fl(nz(l),b=300) for _ in(0,1)],1)*(np.hanning(int(l*sr)))[:,None],.05)
    add(Q,b+.72,fl(coeur(1.),b=120),.55)
    # 15-17. la braise, le heaume vide, le texte gravé
    u=c('braise');add(X,u,flamme(1.4,.5,1.4),.42);l=f(17)-u;add(A,u,cendre(l,7),.42);t=tt(l);add(A,u,st(fl(nz(l),60,240)*(1+.4*np.sin(2*np.pi*.7*t))*np.minimum(1,t)),.06)
    add(X,d(16)+.02,flamme(1.,.45,.8),.40);add(X,d(16)+.05,coup(METAL[2],.4,.5,1.3),.05)
    u=c('texte')
    for k,q in enumerate((0,.22,.46)):t=tt(.5);y=fl(nz(.5),1800,9000)*np.exp(-t*7)*(.5+.5*np.sign(fl(nz(.5),b=60)))*np.minimum(1,t*60);add(X,u+q,y,.24,(-.4,.4,0)[k]);add(X,u+q,sub(62,.5,9,1.5),.5);add(X,u+q,cendre(.5,50),.5)
    # 18. l'armure se ferme, pièce par pièce
    for k,n in enumerate(('gantelet','epaule','plastron','heaume')):add(H,c(n)-.12,plaque(k,1.,(.78,.66,.54,.46)[k]),.85 if k<3 else 1.,(-.45,.45,0,0)[k])
    add(H,c('heaume')+.10,coup(METAL[1],1,.5,.9),.35);add(H,c('yeux_chevalier'),flamme(.8,1.2,1.4),1.05)
    # 19. le poing s'abat… bloqué
    u=c('blocage');add(X,d(19)-.06,st(souffle_air(u-d(19)+.05,2200,140,1,.93)),.85);add(H,d(19),rugit(u-d(19)+.1,.8),.35)
    add(H,u,coup(METAL[0],1,.34,2.),.75);add(H,u,coup(METAL[1],1,.27,2.),.7);add(H,u,fl(nz(.3),300,7000)*np.exp(-tt(.3)*16),.9);add(H,u+.03,debris(1.1,60),.6);add(H,u+.05,pierres(1.,40,.8,1.5),.55);add(H,u,sub(30,1.6,2,4),.8)
    # 20. un trait de lumière, le silence, la chute
    add(Q,c('lame'),rev(lame(1.),SCENE,.10),.62);add(Q,c('fente'),coup('VSCO 1 Percussion/drums/bass/bdrum_special_sidehit.wav',1,.7,.5),.35);add(Q,c('fente'),debris(.25,14),.45)
    u=c('effondrement');add(H,u,pierres(2.3,150,1.,1.0),1.05);add(H,u,np.stack([fl(nz(2.4),900,7000) for _ in(0,1)],1)*env(2.4,(0,0),(.25,1),(2.4,0))[:,None]**1.5,.10)
    # 21. cendres
    l=T_(D)-d(21);add(A,d(21),cendre(l,18),.60);add(A,d(21),vent(l),.06);add(X,d(21)+.25,coup(METAL[2],.4,.55,1.),.07)
    # 22. cent paires d'yeux, en vague, du fond vers nous
    u=c('cent_yeux');b=c('coupe_noir')
    for k in range(44):q=(k/43)**.62;y=flamme(.55,.6,.9);r=rg.uniform(.8,1.5);add(H,u+q*min(1.55,(b-u)*.62)+rg.uniform(0,.03),vite(y,r),.10+.22*q,rg.uniform(-.95,.95)*(.3+.7*q))
    add(H,u,flamme(1.,.9),.5);l=b-u;add(A,u,np.stack([fl(nz(l),b=110) for _ in(0,1)],1)*env(l,(0,0),(l*.6,.5),(l,1.2))[:,None],.75)
    return X,H,A,Q
T_=lambda D:max(f for _,f in D.values())
# ------------------------------------------------------------------ voix : compression douce, présence, lieu
def actif(x):e=np.sqrt(np.convolve(x**2,np.ones(960)/960,'same'));return np.sqrt((x[e>.12*e.max()]**2).mean())
def voix_propre(x,cible=.115):
    x=sosfiltfilt(butter(2,80,'high',fs=sr,output='sos'),x);x=x/actif(x)*.1;e=np.sqrt(np.convolve(x**2,np.ones(480)/480,'same'))+1e-6;g=np.minimum(1,(.11/e))**.45;g=np.convolve(g,np.hanning(960)/np.hanning(960).sum(),'same');x=x*g
    x=x+.22*fl(x,2200,5200,1)+.10*fl(x,140,260,1);return doux(x/actif(x)*cible,.008,.03)
HEAUME=np.zeros((int(.03*sr),2))
for i_,(a_,g_) in enumerate(((1.3,.5),(2.1,-.42),(3.4,.36),(4.9,-.30),(6.6,.25),(8.8,-.19),(11.7,.15),(15.1,-.11),(19.6,.08))):HEAUME[int(a_/1000*sr),i_%2]+=g_;HEAUME[int((a_+.35)/1000*sr),1-i_%2]+=g_*.7
def voix(R,N):
    V=np.zeros((N,2));sec=np.zeros(N)
    for r in R.values():
        k,p=r['id'],r['plan'];x=lire_voix(k);cri=p in(8,10,13);y=voix_propre(x,GV.get(k,.115))
        if k=='11s':z=rev(y,PIECE,.2)
        elif r['perso']=='NOÉ':z=rev(y,PIECE,.07) if p in(1,2,4) else rev(y,SALLE,.20 if cri else .13) if p in(10,12,13,21) else rev(y,SCENE,.09)
        elif r['perso']=='VICTOR':z=rev(y,SALLE,.20)
        else:h=st(y)+.34*fl(np.stack([fftconvolve(y,HEAUME[:,c]) for c in(0,1)],1)[:len(y)],250,4200,1);z=rev(h,SALLE,.15 if p==22 else .11)
        pan=0 if p in(1,2,4,15,16,17,22,11,13) else(-.12 if r['perso']=='VICTOR' else .08);i=z*np.array([1-max(0,pan),1+min(0,pan)]);add(V,r['debut'],i)
        if k not in('11s','13c'):add2(sec,r['debut'],y)
    return V,sec
GV={'11s':.030,'13c':.13,'8a':.125,'10a':.125,'9a':.10,'15b':.10,'1a':.115}
# ------------------------------------------------------------------ mixage final
def rampe(N,pts):return np.interp(np.arange(N)/sr,[p[0] for p in pts],[p[1] for p in pts])[:,None]
def lufs(x):
    sf.write(BR+'/l.wav',x,sr,subtype='FLOAT');o=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',BR+'/l.wav','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr;o=o[o.rindex('Summary'):]
    return float(re.search(r'I:\s+(-?[\d.]+) LUFS',o)[1]),float(re.search(r'Peak:\s+(-?[\d.]+|-inf)',o)[1]),float(re.search(r'LRA:\s+([\d.]+)',o)[1])
def limiteur(x,pl=.84,rel=.09):
    from scipy.ndimage import minimum_filter1d
    o=np.abs(resample_poly(x,4,1,axis=0)).max(1);o=np.pad(o,(0,-len(o)%4)).reshape(-1,4).max(1)[:len(x)];B=24;n=-(-len(x)//B);q=np.pad(o,(0,n*B-len(o))).reshape(n,B).max(1);g=np.minimum(1,pl/np.maximum(q,1e-9));g=minimum_filter1d(g,9);k=np.exp(-B/sr/rel);c=1.;h=np.empty(n)
    for i in range(n):c=min(g[i],1-(1-c)*k);h[i]=c
    h=np.convolve(np.pad(h,4,'edge'),np.hanning(11)[1:-1]/np.hanning(11).sum(),'valid');return x*np.minimum(1,np.interp(np.arange(len(x)),np.arange(n)*B+B/2,h))[:,None]
def mixe():
    J=json.load(open(SON+'/minutage.json'));D={p['plan']:(p['debut'],p['fin']) for p in J['plans']};C={};R={r['id']:r for r in J['repliques']};T=J['duree']
    for c in J['chocs']:C.setdefault(c['nom'],[]).append(c['t'])
    n=int(round(T*sr));N=n+5*sr;c=lambda k:C[k][0]
    V,sec=voix(R,N);M,P=musique(D,C,T,N);X,H,A,Q=bruitages(D,C,R,N)
    M=rev(M,SALLE,.34)[:N];P=rev(P,SALLE,.20)[:N];H=rev(H,SALLE,.26)[:N];X=rev(X,SCENE,.06)[:N]
    # les coupes nettes : l'impact, le trait de lame
    k=.012;w=rampe(N,[(0,1),(c('impact')-.002,1),(c('impact')+k,0),(c('braise')-.05,0),(c('braise'),1),(c('lame')-.02,1),(c('lame')+.01,0),(c('effondrement')-.03,0),(c('effondrement')-.005,1)])
    for t,q in((c('titre'),.07),(c('impact'),.06),(c('blocage'),.10)):w*=rampe(N,[(0,1),(t-q-.03,1),(t-q,.12),(t-.012,.12),(t-.004,1)])     # une aspiration juste avant les grands coups
    wb=rampe(N,[(0,1),(c('porte_boum')-.02,1),(c('porte_boum')+.06,.15),(c('porte_boum')+.25,1),(D[11][0]+.05,1),(D[11][0]+.35,.12),(D[12][0]-.1,.12),(D[12][0],1)])
    M*=w*wb;P*=w;H*=w;X*=w;A*=np.maximum(w,.0)
    # la musique s'écarte sous la voix : un peu partout, beaucoup dans la bande de la parole
    e=np.convolve(np.abs(sec),np.ones(2400)/2400,'same');e=np.clip(e/.045,0,1);e=np.convolve(np.pad(e,(0,4800)),np.hanning(9600)/4800,'same')[:N];e=np.maximum(e,np.roll(e,-2400))[:,None]
    def ecarte(B,tout,med):q=fl(B,350,4200,1);return (B-q*(1-db(-med*e)))*db(-tout*e)
    bus=dict(voix=V*1.,musique=ecarte(M,GA['duck'],6.5)*GA['M'],percu=ecarte(P,3.,3.)*GA['P'],pres=ecarte(X,2.5,2.5)*GA['X'],salle=ecarte(H,3.,4.)*GA['H'],amb=ecarte(A,2,3)*GA['A'],vide=Q*GA['Q'])
    np.savez(BR+'/bus.npz',T=T,**{k:v[:n].astype('f4') for k,v in bus.items()});return finit(bus,T,c)
GA=dict(M=.62,P=.50,X=.60,H=.55,A=.75,Q=.62,duck=4.)
def finit(bus,T,c):
    n=int(round(T*sr));y=sum(bus.values())[:n].copy();y-=fl(y,b=18,o=1)*.9;q=int((c('coupe_noir'))*sr);y[q:]=0;y[q-int(.004*sr):q]*=np.linspace(1,0,int(.004*sr))[:,None];y[:int(.02*sr)]*=np.linspace(0,1,int(.02*sr))[:,None]
    g=1.
    for _ in range(6):
        z=np.tanh(y*g*.8)/.8 if 0 else y*g;z=np.where(np.abs(z)>.55,np.sign(z)*(.55+.6*np.tanh((np.abs(z)-.55)/.6)),z);z=limiteur(z,.845);i,p,l=lufs(z)
        if abs(i+14)<.15:break
        g*=db((-14-i)*.95)
    print('sonie %.1f LUFS, crête vraie %.1f dBTP, écart %.1f LU, gain %.2f'%(i,p,l,g));sf.write(SON+'/ep1.wav',z,sr,subtype='PCM_16');return z
if __name__=='__main__':
    if 'minutage' in sys.argv:minutage()
    else:mixe()
