# Effets 2D de la série : étalonnage, lignes de vitesse, impacts, lame, aura, cendres, textes de braise, titre, sous-titres.
# Toutes les images sont des tableaux numpy float32 (H,L,3) entre 0 et 1. k = avancement ou force (0 à 1), t = secondes.
import os
for _v in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ.setdefault(_v,'1')   # un seul fil par processus (4 images en parallèle)
import math,subprocess,functools,numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter,gaussian_filter1d,map_coordinates,distance_transform_edt
D=os.path.dirname(os.path.abspath(__file__))+'/';W,H=1080,1920
F4=np.float32
BRAISE=np.array([1.,.416,.102],F4);OR=np.array([1.,.769,.42],F4);BLANC_OR=np.array([1.,.93,.78],F4);NUIT=np.array([.055,.068,.090],F4)
# =============================================================== outils
def lis(f,w=None,h=None):
    """Lit une image (PNG 16 bits compris) -> float (H,L,3), à sa taille d'origine ou redimensionnée."""
    if w is None:
        with Image.open(f) as m:w,h=m.size
    v=[] if h is None else ['-vf',f'scale={w}:{h}:flags=lanczos'];p=subprocess.run(['ffmpeg','-v','error','-threads','1','-i',f,*v,'-f','rawvideo','-pix_fmt','rgb48le','-'],capture_output=True,check=True).stdout
    return np.frombuffer(p,'<u2').reshape(h,w,3).astype(F4)/65535
def ecris(f,x,q=95):Image.fromarray((np.clip(x,0,1)*255+.5).astype('u1')).save(f,quality=q,subsampling=0) if f.endswith('.jpg') else Image.fromarray((np.clip(x,0,1)*255+.5).astype('u1')).save(f)
def taille(a,w,h,m=Image.BICUBIC):
    """Redimensionne un tableau float à 1 ou plusieurs couches."""
    if a.shape[1]==w and a.shape[0]==h:return a
    f=lambda c:np.asarray(Image.fromarray(np.ascontiguousarray(c,dtype=F4)).resize((w,h),m))
    if a.ndim==2:return f(a)
    o=np.empty((h,w,a.shape[2]),F4)
    for i in range(a.shape[2]):o[...,i]=f(a[...,i])
    return o
def flou(a,s,sortie=None):
    """Flou gaussien rapide : calculé en petit dès que le rayon est grand. sortie=(l,h) pour garder le résultat en petit."""
    h,w=a.shape[:2];n=1
    while s/n>3 and min(h,w)/n>24:n*=2
    b=taille(a,max(8,w//n),max(8,h//n),Image.BOX) if n>1 else a;q=math.sqrt(max((s/n)**2-.1,.05)) if n>1 else s
    b=np.stack([gaussian_filter(b[...,i],q,truncate=3) for i in range(b.shape[2])],-1) if b.ndim==3 else gaussian_filter(b,q,truncate=3)
    return taille(b,*(sortie or (w,h)),Image.BICUBIC if n>1 else Image.BILINEAR)
def lisse(a,b,x):k=np.clip((x-a)/(b-a),0,1);return k*k*(3-2*k)
def lum(x):return x[...,0]*F4(.30)+x[...,1]*F4(.59)+x[...,2]*F4(.11)
def bandes(h=H,p=80):
    """Découpe une image en bandes : chaque bande tient dans la mémoire rapide du processeur, c'est 2 fois plus vite."""
    return [slice(a,min(h,a+p)) for a in range(0,h,p)]
def ecran(x,l):   # ajout de lumière sans brûler
    o=np.empty(np.broadcast_shapes(x.shape,l.shape),F4)
    for s in bandes(len(o)):a=np.clip(x[s],0,1);b=np.clip(l[s],0,1);o[s]=a+b-a*b
    return o
@functools.lru_cache(24)
def bruit(w,h,maille,graine=0,oct=4,boucle=False):
    """Bruit nuageux lissé, 0 à 1 (moyenne .5). boucle : raccord sur les bords."""
    r=np.random.default_rng(graine);o=np.zeros((h,w),F4);a=1.;m=float(maille);tot=0
    for _ in range(oct):
        gw,gh=max(2,round(w/m)),max(2,round(h/m));g=r.random((gh,gw)).astype(F4)
        if boucle:g=np.pad(g,4,mode='wrap');kx,ky=w/gw,h/gh;o+=a*np.asarray(Image.fromarray(g).resize((w,h),Image.BICUBIC,box=(4,4,4+gw,4+gh)))
        else:g=np.pad(g,2,mode='reflect' if min(gw,gh)>2 else 'edge');o+=a*np.asarray(Image.fromarray(g).resize((w,h),Image.BICUBIC,box=(1.5,1.5,1.5+gw,1.5+gh)))
        tot+=a;a*=.5;m=max(1,m/2)
    o/=tot;o=(o-o.mean())/(o.std()*4.2+1e-6)+.5;o=np.clip(o,0,1);o.setflags(write=False);return o
def _tuile(a,w,h,dx,dy):n,m=a.shape;return a[np.ix_((np.arange(h)+int(dy))%n,(np.arange(w)+int(dx))%m)]   # morceau d'un bruit qui se répète, décalé
@functools.lru_cache(4)
def grille(w=W,h=H):y,x=np.mgrid[0:h,0:w].astype(F4);return x,y
@functools.lru_cache(6)
def polaire(cx,cy,w=W,h=H):
    """rayon (pixels) et angle (0 à 1) autour d'un point"""
    x,y=grille(w,h);return np.hypot(x-cx,y-cy),(np.arctan2(y-cy,x-cx)/(2*np.pi)%1).astype(F4)
def affine(x,m,fond=None):
    """Transforme l'image : m=(a,b,c,d,e,f) donne le point source de chaque pixel de sortie."""
    h,w=x.shape[:2]
    if x.ndim==2:return np.asarray(Image.fromarray(np.ascontiguousarray(x,dtype=F4)).transform((w,h),Image.AFFINE,m,Image.BILINEAR,fillcolor=fond or 0))
    return np.stack([affine(x[...,i],m,fond) for i in range(x.shape[2])],-1)
def police(nom,t,var=None):return _police(nom,t)
@functools.lru_cache(64)
def _police(nom,t):return ImageFont.truetype(D+'tex/'+nom,t)
# =============================================================== étalonnage
def agrandit(x,w=W,h=H,nettete=.8):
    """Agrandissement net : Lanczos puis accentuation du seul contraste fin, limitée pour ne pas faire de liserés."""
    y=taille(x,w,h,Image.LANCZOS) if x.shape[:2]!=(h,w) else np.array(x,F4);l=lum(y);r=w/max(1,x.shape[1]);s=.75*max(1.,r)
    d=l-gaussian_filter(l,s,truncate=3);d2=l-gaussian_filter(l,s*3,truncate=2.5) if nettete else 0;e=nettete*(1.5*d/(1+14*np.abs(d))+.30*d2/(1+10*np.abs(d2)))
    return np.clip(y+e[...,None]*(.35+.65*np.sqrt(np.clip(l,0,1)))[...,None],0,1)
@functools.lru_cache(1)
def _grain():
    r=np.random.default_rng(7);h,w=H+256,W+256;a=gaussian_filter(r.normal(0,1,(h,w)).astype(F4),.75);b=gaussian_filter(r.normal(0,1,(h,w)).astype(F4),1.6);g=a/a.std()*.8+b/b.std()*.45;return g.astype(F4)
@functools.lru_cache(1)
def _vignette():x,y=grille();d=np.sqrt(((x-W*.5)/(W*.80))**2+((y-H*.46)/(H*.64))**2);return (1-.50*lisse(.42,1.18,d)).astype(F4)
def nuit(x,k=.7,brume=.6,expo=1.):
    """Plonge une salle trop claire dans le froid et l'ombre : enlève le voile gris, creuse les noirs, garde la braise vive et la peau naturelle. k, brume 0 à 1 ; expo : lumière générale avant."""
    if k<=0 and expo==1:return x
    p=taille(x,W//8,H//8,Image.BOX)*F4(expo);v=taille(flou(p.min(-1),9)*F4(.62*brume),W,H,Image.BILINEAR);o=np.empty((H,W,3),F4);fr=np.array([.93,1.,1.10],F4)
    for s in bandes():
        y=x[s]*F4(expo);w=lisse(.05,.42,y[...,0]-y[...,2]).astype(F4);q=(1-w*F4(.9))*F4(k);a=(v[s]*(1-w*F4(.75)))[...,None]   # w : ce qui est chaud (braise, feu, peau) est moins touché
        y=np.clip((y-a)/(1-a*F4(.55)),0,1);l=np.clip(lum(y),1e-4,1);g=np.exp(np.log(l)*(q*F4(.62)))*(1-q*F4(.16));z=y*g[...,None];z=z*(1+(fr-1)*(q*F4(.9))[...,None]);o[s]=z*(1+F4(.22*k)*lisse(.38,.7,y[...,0]-y[...,2]))[...,None].astype(F4)
    return o
def etalonne(x,i=0,force=1.,halo=1.,grain=1.,vignette=1.,nettete=.8,nuit_=0.,brume=.6,expo=1.):
    """Rendu cinéma. i = numéro d'image (grain). Une petite image est d'abord agrandie et accentuée ; une image déjà en 1080x1920 garde sa netteté. nuit_, brume, expo : voir nuit()."""
    x=agrandit(np.clip(x,0,1),nettete=nettete) if x.shape[:2]!=(H,W) else x
    x=nuit(x,nuit_,brume,expo)
    p=taille(x,W//4,H//4,Image.BOX);p=np.clip(p,0,1)**2;m=p.max(-1);chaud=np.clip((p[...,0]-2.2*p[...,2]-.02)/(m+.02)*1.5,0,1)*lisse(.34,.85,m)   # ce qui est braise
    b=p*chaud[...,None];n=p*(lisse(.42,.95,m)*(1-.6*chaud))[...,None];lb=lum(b)
    hb=sum(w*flou(lb,s) for s,w in((2.5,.55),(9,.50),(34,.55)));hn=.30*flou(n,3)+.24*flou(n,14)+.14*flou(n,45)
    h=halo*(hb[...,None]*np.array([1.19,.42,.10],F4)+hn*np.array([.378,.36,.369],F4));df=flou(p,5)*.5+flou(p,22)*.5   # diffusion douce, comme un filtre devant l'objectif
    h=taille(h+np.clip(df-.02,0,None)*F4(.085*force),W,H,Image.BILINEAR);V=_vignette();f=F4(force);o=np.empty((H,W,3),F4)
    if grain:r=np.random.default_rng(1000+i);a_,b_=r.integers(0,256,2);g=_grain()[a_:a_+H,b_:b_+W][::(1,-1)[i&1],::(1,-1)[i>>1&1]]
    om,cl,bas=np.array([-.010,-.001,.016],F4)*f,np.array([.022,.006,-.026],F4)*f,np.array([.006,.008,.012],F4)*f
    for s in bandes():
        y=np.clip(x[s],0,1);y=np.sqrt(np.maximum(y*y+h[s],0));e=np.maximum(y-F4(.80),0);y=y-e+F4(.2)*(1-np.exp(e*F4(-1/.17)))   # épaule douce
        l=lum(y)[...,None];ch=(np.clip((y[...,0]-y[...,2]-F4(.22))*3,0,1)*lisse(.62,.95,y[...,0]))[...,None].astype(F4);y=l+(y-l)*(1+f*(F4(-.17)+F4(.33)*ch))   # nuit un peu éteinte, braise vive
        l=np.clip(l,0,1);q=1-l;q2=q*q;y=y+q2*q2*om+lisse(.45,1,l).astype(F4)*(1-ch*F4(.5))*cl;y=np.clip(y,0,1);y=y+f*F4(.30)*y*(1-y)*(2*y-1)   # contraste en S
        y=y*(1-F4(vignette)*(1-V[s]))[...,None]+bas*q
        if grain:z=l[...,0];y=y+(g[s]*F4(grain)*(F4(.0030)+F4(.018)*z*(1-F4(.80)*z)))[...,None]
        o[s]=np.clip(y,0,1)
    return o
def aberration(x,k,centre=None):
    """Franges rouge / bleu qui grandissent vers les bords. k=1 : très fort (environ 14 px au bord)."""
    if k<=0:return x
    cx,cy=centre or (W/2,H/2);o=x.copy()
    for c,s in((0,1-.0125*k),(2,1+.0125*k)):o[...,c]=affine(x[...,c],(s,0,cx*(1-s),0,s,cy*(1-s)))
    b=int(14*k)+2;o[:b]=x[:b];o[-b:]=x[-b:];o[:,:b]=x[:,:b];o[:,-b:]=x[:,-b:];return o
# =============================================================== mouvement
def flou_zoom(x,centre=(W/2,H/2),k=.5,net=.16):
    """Flou qui fonce vers un point. net : zone qui reste nette autour du centre (part de la hauteur)."""
    if k<=0:return x
    cx,cy=centre[0]/2,centre[1]/2;p=taille(x,W//2,H//2,Image.BOX);a=.30*k
    for _ in range(5):s=1-a/2;p=(p+affine(p,(s,0,cx*(1-s),0,s,cy*(1-s))))*.5;a/=2
    r,_=polaire(centre[0],centre[1]);m=lisse(H*net*.35,H*(net+.22),r)*min(1,k*2.5);return x+(taille(p,W,H,Image.BILINEAR)-x)*m[...,None]
def flou_direction(x,angle=0.,k=.5,masque=None,avant=None):
    """Filé dans une direction (radians, 0 = horizontal). k=1 : 260 px. masque (H,L) : ce qui reste net (sujet suivi). avant : déplacement (dx,dy,rotation) à faire en même temps."""
    if k<=0:return x
    L=130*k;n=max(2,math.ceil(math.log2(L/1.6)));dx,dy=math.cos(angle),math.sin(angle);b=int(L/2)+6;p=taille(x,W//2,H//2,Image.BOX);p=bouge(p,avant[0]/2,avant[1]/2,avant[2]) if avant else p;p=np.pad(p,((b,b),(b,b),(0,0)),mode='edge');q=L
    for _ in range(n):q/=2;p=(p+affine(p,(1,0,q*dx,0,1,q*dy)))*.5
    d=(L-q)/2;p=taille(affine(p,(1,0,-d*dx,0,1,-d*dy))[b:-b,b:-b],W,H,Image.BILINEAR);return p if masque is None else p+(x-p)*flou(masque,3)[...,None]
def decalage(t,force=1.,graine=0,duree=.55):
    """Tremblement amorti : (dx, dy en px, rotation en radians) t secondes après le choc."""
    if t<0:return 0.,0.,0.
    r=np.random.default_rng(graine);p=r.uniform(0,6.28,6);a=force*math.exp(-t/duree*3.2)*min(1,t*24+.45)
    return 46*a*(math.cos(61*t+p[0]*.15)*.8+.35*math.sin(97*t+p[1])),62*a*(math.cos(53*t+.3)*.85+.35*math.sin(109*t+p[2])),.017*a*math.sin(47*t+p[3])
def bouge(x,dx,dy,rot=0.,zoom=1.):
    """Déplace, tourne, agrandit l'image autour de son centre ; un petit zoom cache les bords."""
    h,w=x.shape[:2];C,S_=math.cos(rot),abs(math.sin(rot));z=zoom*max(((w/2+abs(dx))*C+(h/2+abs(dy))*S_)/(w/2-1.5),((h/2+abs(dy))*C+(w/2+abs(dx))*S_)/(h/2-1.5));c,s=math.cos(rot)/z,math.sin(rot)/z;a,b=w/2,h/2;return affine(x,(c,s,a-c*(a+dx)-s*(b+dy),-s,c,b+s*(a+dx)-c*(b+dy)))
def secousse(x,t,force=1.,graine=0,duree=.55,file=True):
    """Choc de caméra amorti, avec le flou de bougé qui va avec (file=False : sans flou, pour les dessins d'impact)."""
    dx,dy,r=decalage(t,force,graine,duree)
    if abs(dx)+abs(dy)<.3:return x
    e=decalage(t+1/48,force,graine,duree);v=(e[0]-dx,e[1]-dy);L=math.hypot(*v)
    return flou_direction(x,math.atan2(v[1],v[0]),min(.35,L/260*.8),avant=(dx,dy,r)) if file and L>12 else bouge(x,dx,dy,r)
def lueur(x,k,centre=(W/2,H*.45),t=0.):
    """Montée de lumière de braise qui envahit l'image depuis un point : k 0 à 1. Les formes passent en contre-jour avant d'être avalées."""
    if k<=0:return x
    r,a=polaire(centre[0]/4,centre[1]/4,W//4,H//4);r=r/(H/4);f=bruit(512,128,20,71,3,True)[np.clip(r*90-t*60,-1e6,1e6).astype('i4')%128,(a*512).astype('i4')%512]   # rayons irréguliers
    v=k**1.6*(1.25*np.exp(-(r/(.10+.42*k))**1.35)+.55*k*np.exp(-(r/(.25+.9*k))**2)*(.55+.9*f));v=taille(v,W,H,Image.BILINEAR);l=_rampe(v,[(0,(0,0,0)),(.25,(.30,.055,.008)),(.55,(.92,.34,.065)),(.95,(1,.60,.20)),(1.6,(1,.86,.58))])
    y=np.clip(x,0,1);return ecran(y+(y*y-y)*F4(.55*k),l)   # l'image se contraste pendant que la lumière monte
def _rayons(r,a,n,graine,r0,larg,nb=8192):
    """Pointes qui convergent vers un point. Renvoie (distance en px à l'intérieur d'une pointe, force de cette pointe). r0=(min,max) : rayon où naît la pointe ; larg : demi-largeur en radians."""
    g=np.random.default_rng(graine);R=np.full(nb,9e3,F4);V=np.zeros(nb,F4);an=(np.arange(nb)+.5)/nb*2*np.pi;t=(np.arange(n)+g.uniform(-.48,.48,n))/n*2*np.pi;w=larg*(.12+.88*g.random(n)**2.6);q=g.uniform(*r0,n);v=g.uniform(.35,1,n)
    for ti,wi,qi,vi in zip(t,w,q,v):
        d=np.abs((an-ti+np.pi)%(2*np.pi)-np.pi);m=np.flatnonzero(d<wi*.995);e=qi/(1-d[m]/wi);z=e<R[m];R[m[z]]=e[z];V[m[z]]=vi
    i=(a*nb).astype('i4')%nb;dR=np.gradient(R)*nb/(2*np.pi);pente=np.sqrt(1+(dR/np.minimum(R,1500))**2);return (r-np.take(R,i))/np.take(pente.astype(F4),i),np.take(V,i)
def _traits(sens,centre,graine,nb=3,larg=5.,vide=.05):
    """Traits parallèles effilés aux deux bouts. Renvoie (claire, sombre)."""
    c,s=math.cos(sens),math.sin(sens);X,Y=grille();v=-s*(X-W/2)+c*(Y-H/2);u=c*(X-W/2)+s*(Y-H/2);v0=-s*(centre[0]-W/2)+c*(centre[1]-H/2);z=lisse(vide,vide+.24,np.abs(v-v0)/H);M=2400;j=np.clip(v+M/2,0,M-1).astype('i4');o=[np.zeros((H,W),F4),np.zeros((H,W),F4)]
    for q in range(nb*2):
        g=np.random.default_rng(graine*31+q);e=np.maximum(3,g.exponential(34,400));b=np.cumsum(e);b=b[b<M];i=np.searchsorted(b,np.arange(M));m=len(b)+1;ce=np.r_[0,b]+np.r_[e[:m]]/2-M/2;la=larg*(.12+.88*g.random(m)**3);uc=g.uniform(-900,900,m);lo=g.uniform(300,1300,m);f=g.uniform(.25,1,m)*(g.random(m)<.75)
        T=lambda w:np.take(w.astype(F4)[i],j)
        p=1-((u-T(uc))/T(lo))**2;w=T(la)*np.clip(p,0,1);o[q&1]=np.maximum(o[q&1],np.clip(w-np.abs(v-T(ce))+.5,0,1)*np.clip(p*3,0,1)*T(f))
    return o[0]*z,o[1]*z
def lignes_vitesse(x,centre=(W/2,H*.45),k=1.,graine=0,sens=None,couleur=None,vide=.17):
    """Lignes de vitesse faites avec la lumière de l'image. sens=None : vers le centre ; sens=angle (radians) : filé parallèle. graine : en changer toutes les 1 ou 2 images. vide : zone libre autour du centre."""
    if k<=0:return x
    if sens is None:
        r,a=polaire(centre[0],centre[1]);p=flou_zoom(x,centre,1.,0.);z=lisse(vide,vide+.42,r/H);c=[]
        for q,(n,l) in enumerate(((120,.026),(60,.034))):d,v=_rayons(r,a,n,graine*13+q,(H*vide,H*(vide+.38)),l);c.append(np.clip(d*.8+.5,0,1)*(.35+.65*np.clip(d/260,0,1))*v)
        cl,so=c
    else:p=flou_direction(x,sens,1.25);cl,so=_traits(sens,centre,graine,vide=vide*.35);X,Y=grille();z=lisse(vide*.35,vide*.35+.34,np.abs(-math.sin(sens)*(X-centre[0])+math.cos(sens)*(Y-centre[1]))/H)
    g=p[::16,::16].reshape(-1,3);g=g[np.argsort(lum(g))[-len(g)//6:]].mean(0);g=g/max(.05,g.max());co=np.array(couleur,F4) if couleur is not None else .55*g+.45*np.array([.86,.93,1.],F4)   # teinte des lignes : la lumière de la scène
    y=x+(p-x)*(z*.85*k)[...,None];y=y*(1-.72*k*so)[...,None];t=np.clip(p*1.25+.10,0,1)*.5+co*.5;return np.clip(y+(np.maximum(t,y)-y)*(cl*.92*k)[...,None],0,1).astype(F4)
# =============================================================== impact
def _encre(l,w=540,h=960,s=1.15,pas=5,eps=.50,p=17.,phi=9.):
    """Dessin à l'encre tiré de la vraie image : différences de gaussiennes lissées le long des contours (lignes de pinceau). Renvoie (encrage, masses, contours seuls), en grand format."""
    g=taille(l,w,h,Image.BOX);g=gaussian_filter(g,.6);b0,b1=np.percentile(g,(2,98));g=(g-b0)/max(.10,b1-b0);g=np.clip(g,0,1)**.8;q=gaussian_filter(g,1.2)
    gy,gx=np.gradient(q);a=gaussian_filter(gx*gx,3.2);b=gaussian_filter(gy*gy,3.2);c=gaussian_filter(gx*gy,3.2);an=.5*np.arctan2(2*c,a-b)+np.pi/2;tx,ty=np.cos(an).astype(F4),np.sin(an).astype(F4)   # direction des contours
    dog=(1+p)*gaussian_filter(g,s)-p*gaussian_filter(g,s*1.6);X,Y=grille(w,h);ac=dog.copy();n=1.
    for e in(1,-1):
        x,y=X,Y
        for i in range(1,pas+1):x=x+e*tx*1.2;y=y+e*ty*1.2;k=math.exp(-i*i/(pas*pas*.7));ac+=k*map_coordinates(dog,[y,x],order=1,mode='nearest');n+=k
    ac/=n;g4=gaussian_filter(g,5);ga=lisse(.018,.060,gaussian_filter(np.abs(q-g4),3)).astype(F4);tr=g4+ga*(ac-g4);q=g4+ga*(gaussian_filter(g,1.6)-g4);co=ga*(gaussian_filter(g,s)-ac)/p;return taille(tr,W,H),taille(q,W,H),taille(co,W,H)
def _rampe(v,c):
    """valeur 0-1 -> couleur, par une liste [(position,(r,v,b)),...]"""
    px=[q[0] for q in c];return np.stack([np.interp(v,px,[q[1][i] for q in c]) for i in range(3)],-1).astype(F4)
def _taches(cx,cy,graine,n=46):
    """Projections d'encre autour du choc (1 = encre)."""
    g=np.random.default_rng(graine);m=Image.new('L',(W,H),0);d=ImageDraw.Draw(m)
    for _ in range(n):
        a=g.uniform(0,6.283);r=H*(.10+.50*g.random()**.8);z=g.exponential(6)+1.6;x,y=cx+math.cos(a)*r,cy+math.sin(a)*r;l=z*g.uniform(1.2,7);b=np.linspace(0,6.283,18,endpoint=False);u=np.cos(b)*l*np.where(np.cos(b)>0,.35,1);v=np.sin(b)*z*(.5+.5*np.sin(b/2+.0)**2);u+=g.normal(0,z*.10,18)
        d.polygon([(x-(-u_)*math.cos(a)-v_*math.sin(a),y+u_*math.sin(a)+v_*math.cos(a)) for u_,v_ in zip(u,v)],fill=255)
    return np.asarray(m,F4)/255
def _papier(graine):r=np.random.default_rng(graine);return gaussian_filter(r.normal(0,1,(H//2,W//2)).astype(F4),.8)
@functools.lru_cache(3)
def _poils(cx,cy,graine):
    """Bruit étiré depuis un point : la trace des poils du pinceau."""
    r,a=polaire(cx,cy);n=taille(bruit(2048,64,3,graine,4),2048,640);n2=taille(bruit(512,128,5,graine+1,3),512,512);i=(a*2048).astype('i4')%2048;j=(a*512).astype('i4')%512;return (.65*n[np.clip(r/4,0,639).astype('i4'),i]+.35*n2[np.clip(r/4,0,511).astype('i4'),j]).astype(F4)
def _eclats(cx,cy,graine,n=120):
    """Fragments pointus projetés depuis le choc : (masque, côté éclairé)."""
    g=np.random.default_rng(graine);m=Image.new('L',(W,H),0);e=Image.new('L',(W,H),0);d,f=ImageDraw.Draw(m),ImageDraw.Draw(e)
    for q in np.sort(g.random(n)):
        a=g.uniform(0,6.283);r=H*(.07+.60*q);z=(6+105*q**2.2)*g.uniform(.35,1.2);x,y=cx+math.cos(a)*r,cy+math.sin(a)*r;u=g.uniform(1.3,3.4);t=a+g.normal(0,.22);P=[(u*z,0),(.15*z,.55*z*g.uniform(.4,1)),(-.7*z,.2*z),(-.35*z,-.45*z*g.uniform(.4,1))];c,s=math.cos(t),math.sin(t);P=[(x+c*p-s*v,y+s*p+c*v) for p,v in P];d.polygon(P,fill=255);o=(x-c*.05*z,y-s*.05*z);f.polygon([P[2],P[3],P[0],o],fill=int(255*g.uniform(.45,1)))
    return np.asarray(m,F4)/255,np.asarray(e,F4)/255
def _sujet(x,centre):
    """Où regarder : ce qui brûle ou a une couleur chaude, et les alentours du choc. Le décor autour sera simplifié (0 à 1)."""
    p=taille(x,W//4,H//4,Image.BOX);c=lisse(.10,.45,p[...,0]-p[...,2]);X,Y=grille(W//4,H//4);a=flou(c,11);a=np.clip(a/max(.12,float(np.percentile(a,98))),0,1);b=np.exp(-((X-centre[0]/4)/88)**2-((Y-centre[1]/4)/110)**2);return taille(lisse(.14,.52,np.maximum(a,b*.9)),W,H).astype(F4)
def impact(x,n=5,centre=(W/2,H*.47),graine=0,seul=None,decor=.3,gros=0.):
    """Suite de n (3 à 6) images d'impact dessinées à partir de l'image : encre, négatif, braise, éclats, contours de braise. La lumière ne monte qu'une fois dans toute la suite ; garder chaque image 2 fois (à 24 i/s). seul=j : ne calcule que l'image j. decor : ce qui reste du décor derrière le sujet (0 à 1) ; gros : simplifie le dessin (0 à 4, pour un plan large chargé)."""
    cx,cy=centre;r,a=polaire(cx,cy);l=lum(x);sj=_sujet(x,centre);u_=l[::8,::8];w_=sj[::8,::8];ombre=float((u_*w_).sum()/w_.sum())<float((u_*(1-w_)).sum()/(1-w_).sum())-.02   # sujet plus sombre que le décor : il reste une silhouette d'encre
    sj=decor+(1-decor)*sj;fd=flou(l,9);fd=fd+(1-fd)*F4(.30) if ombre else fd*F4(.45);tr,ma,co=_encre(gaussian_filter(l,gros)*sj+fd*(1-sj) if gros else l*sj+fd*(1-sj),s=1.15+.35*gros);co=co*sj*sj;po=_poils(cx,cy,graine+5);rn=r/H;X,Y=grille()
    net=lambda v,s,p:np.clip((v-s)*p+.5,0,1)
    def R(n,g,r0,la,sec):d,_=_rayons(r,a,n,graine+g,(H*r0[0],H*r0[1]),la);return np.clip((d+(po-.62)*sec*np.clip(rn*3,.3,1.6))*.55+.5,0,1)
    R1=R(46,1,(.08,.50),.105,60);R2=R(80,2,(.17,.60),.026,34)
    gr_=(po-.5)*.06;trait=net(tr+gr_,.34,36);ligne=net(co,.011,160);clair=net(ma+gr_,.60,44);demi=net(ma+gr_,.30,44)
    pap,enc=np.array([.93,.915,.885],F4),np.array([.016,.015,.020],F4)
    def teinte(v,g):b=taille(_papier(graine+g),W,H,Image.BILINEAR)*.016;return np.clip(enc+(pap-enc)*v[...,None]+b[...,None],0,1).astype(F4)
    def encre():   # fond noir : contours et lumières taillés en blanc
        v=np.maximum(ligne,(1-demi)*(1-.0*ligne)) if ombre else np.maximum(ligne,clair*trait);return teinte(np.maximum(v*(1-R1),R2*(1-R1)),0)
    def negatif(dx=0,dy=0,z=1.,ro=0.):   # papier clair, sujet en masses noires, grands coups de pinceau
        v=trait*demi;v=v if ombre else 1-v;v=np.minimum(v,1-R1);v=np.maximum(v,R2*(rn>.2));v=np.minimum(v,1-_taches(cx,cy,graine+9))
        return teinte(v if z==1 else bouge(v,dx,dy,ro,z),1)
    def braise():   # trois tons de feu soufflés depuis le choc
        f=lum(flou_zoom(x,centre,.6,.12));p=f[::8,::8];b0,b1=np.percentile(p,4),np.percentile(p,97);f=np.clip((f-b0)/(b1-b0+1e-3),0,1);f=(f*.70)*(.25+.75*trait)+.46*np.exp(-(rn/.15)**2)+.30*R1*np.exp(-rn*1.7)+.26*R2*np.exp(-rn);f=f+(po-.5)*.10*np.clip(rn*4,0,1)
        return _rampe(f,[(0,(.018,.009,.011)),(.20,(.070,.016,.011)),(.42,(.52,.11,.02)),(.66,(1,.40,.085)),(.86,(1,.74,.36)),(1.05,(1,.96,.84))])
    def eclats():   # retour à l'image réelle : sombre, aspirée par le choc, fragments éclairés par la braise
        q=flou_zoom(x,centre,1.,.04);g=lum(q);g=np.clip(g/max(.06,float(np.percentile(g[::8,::8],97))),0,1);net_=np.clip(ma,0,1)*(.35+.65*trait);g=np.clip((g*.55+net_*.50-.20)/.85,0,1)[...,None];q=g**1.3*.46*np.array([.78,.90,1.08],F4)
        et=np.exp(-rn/(.045+.20*R1+.10*R2));ch=np.exp(-(rn/.27)**1.2);q=q*(1-.6*ch[...,None])+ch[...,None]*(.09+1.05*g**1.2)*(BRAISE+.25*g*OR)+(et*(.35+.65*po))[...,None]*(BRAISE*.9+OR*.45*et[...,None]);co_=np.exp(-(rn/(.030+.016*po))**2)[...,None];q=q*(1-co_)+co_*BLANC_OR
        m,e=_eclats(cx,cy,graine+4);e=e*np.exp(-rn*1.3);q=q*(1-m[...,None])+m[...,None]*(np.array([.020,.020,.026],F4)+e[...,None]*(BRAISE*.95+OR*.35*ch[...,None]));return q
    def contours():   # le noir revient : il ne reste que les contours de braise
        f=np.exp(-(rn/.40)**2);b=ligne*lisse(.40,.62,bruit(W,H,90,graine+8,4)*.75+.42*f)*(.12+.88*f);return enc+b[...,None]*(BRAISE*(1-.6*f[...,None])+OR*.6*f[...,None])+(flou(b,5)*.5+flou(b,30)*1.2)[...,None]*BRAISE
    L={3:[encre,negatif,braise],4:[encre,negatif,braise,contours],5:[encre,negatif,braise,eclats,contours],6:[encre,negatif,lambda:negatif(22,-26,1.10,.02),braise,eclats,contours]}[min(6,max(3,n))]
    return np.clip(L[seul](),0,1).astype(F4) if seul is not None else [np.clip(q(),0,1).astype(F4) for q in L]
# =============================================================== trait de lame
def _segment(p0,p1):
    """Prolonge p0-p1 jusqu'aux bords : (point, direction, longueur, distance signée en px, position le long)."""
    x0,y0,x1,y1=*map(float,p0),*map(float,p1);L=math.hypot(x1-x0,y1-y0);u=((x1-x0)/L,(y1-y0)/L);X,Y=grille();return u,L,(-(X-x0)*u[1]+(Y-y0)*u[0]),((X-x0)*u[0]+(Y-y0)*u[1])
def trait_de_lame(x,p0,p1,k,ecart=96,graine=0):
    """Un seul trait de lumière, de p0 à p1. k 0→.22 : le trait traverse l'écran ; .22→.5 : suspension ; .5→1 : l'image glisse le long de la coupe et la braise sort de l'entaille."""
    if k<=0:return x
    u,L,d,s=_segment(p0,p1);av=1-(1-min(1,k/.22))**3;tete=av*(L+260)-130;g=np.clip((k-.5)/.5,0,1);gl=1-(1-g)**3.2   # avancée du trait, glissement
    y=x
    if gl>0:
        q=ecart*gl/2;ou=ecart*.10*gl;n=(-u[1],u[0]);z=1-gl*2*max((ecart/2*abs(u[0])+ecart*.10*abs(n[0])+2)/W,(ecart/2*abs(u[1])+ecart*.10*abs(n[1])+2)/H);mx,my=W/2*(1-z),H/2*(1-z);a=affine(x,(z,0,mx+q*u[0]+ou*n[0],0,z,my+q*u[1]+ou*n[1]));b=affine(x,(z,0,mx-q*u[0]-ou*n[0],0,z,my-q*u[1]-ou*n[1]))   # deux moitiés qui s'écartent en sens contraire
        m=np.clip(d+.5,0,1)[...,None];y=a*(1-m)+b*m;j=np.nonzero(np.abs(d)<ou*1.1+2);dj,nb=d[j],bruit(W,H,60,graine+2,4)[j];o2=ou*(.75+.6*(nb-.5));ej=np.clip(o2-np.abs(dj)+.5,0,1);v=np.clip(np.abs(dj)/max(1.,ou),0,1);e=np.zeros((H,W),F4);e[j]=ej
        br=_rampe((1-v)*.75+.5*(nb-.35)+.35*(1-g),[(0,(.02,.008,.006)),(.35,(.35,.07,.015)),(.65,(1,.42,.10)),(1.,(1,.84,.52)),(1.3,(1,.97,.88))]);y[j]=y[j]*(1-ej[...,None])+br*ej[...,None]
        lu=flou(e,16)*.55+flou(e,70)*.8;y=ecran(y,lu[...,None]*BRAISE*(.9-.45*g))
    som=float(lisse(0,.10,k)*(1-lisse(.52,.9,k)))
    if som>0:y=y.copy();z=F4(1-.62*som);r_=F4(.7*som);gr=np.array([.93,.98,1.06],F4)
    if som>0:
        for q in bandes():y[q]=(y[q]+(lum(y[q])[...,None]*gr-y[q])*r_)*z   # le monde s'éteint pendant la coupe
    f=float(1-lisse(.50,.80,k))
    if f>0:
        n_=3200;ss=np.arange(n_)-500.;dd=np.arange(n_)/2.;i_s=np.clip(s+500,0,n_-1).astype('i4');i_d=np.clip(np.abs(d)*2,0,n_-1).astype('i4')   # profils : le long du trait, puis en travers
        de=np.clip((tete-ss)/90,0,1);fu=np.clip((ss+120)/300,0,1)*np.clip((L+120-ss)/300,0,1);tr=np.clip(1-(tete-ss)/(L*1.15),0,1)**.6 if k<.3 else np.ones(n_)
        ep=np.take(((.55+1.9*fu*(1-.55*lisse(.22,.5,k)))*f).astype(F4),i_s);c=np.clip(ep-np.abs(d)+.5,0,1)*np.take((de*(fu>0)).astype(F4),i_s)
        h=np.take((np.exp(-dd/5.)*.62+np.exp(-dd/26.)*.20+np.exp(-dd/120.)*.10).astype(F4),i_d)*np.take((de*fu*tr*f).astype(F4),i_s);C1,C2=np.array([1.,.80,.50],F4),np.array([1.,.985,.94],F4);y=y.copy()
        for q in bandes():z=np.clip(y[q],0,1);e=h[q][...,None]*C1;z=z+e-z*e;e=c[q][...,None];y[q]=z*(1-e)+e*C2
        if 0<k<.30:   # pointe du trait : éclat bref et étiré
            r2=((s-tete)/150)**2+(d/7)**2;r3=((s-tete)/34)**2+(d/34)**2;z=(np.exp(-r2)+.5*np.exp(-r3))*(1-lisse(.20,.30,k));y=ecran(y,z[...,None]*BLANC_OR)
    if k>.5:y=_etincelles(y,p0,p1,(k-.5)*1.2,graine)
    return np.clip(y,0,1).astype(F4)
def _etincelles(x,p0,p1,t,graine,n=130,ecl=1.):
    """Étincelles fines qui jaillissent d'une entaille (t : secondes après l'ouverture)."""
    g=np.random.default_rng(graine+77);L=[]
    for _ in range(n):
        q=g.random();sx,sy=p0[0]+(p1[0]-p0[0])*q,p0[1]+(p1[1]-p0[1])*q;v=g.normal(0,1,2)*560*ecl+np.array([0,-200]);vie=g.uniform(.15,.75);z=g.uniform(.4,1)
        if t>=vie:continue
        P=lambda e:(sx+v[0]*(1-math.exp(-3*e))/3,sy+v[1]*(1-math.exp(-3*e))/3+640*e*e);L.append((P(t),P(max(0,t-.024)),z*(1-t/vie)**.6,.8+1.5*z))
    l=_filets(L);return ecran(x,(l*1.3)[...,None]*OR+(flou(l,8)*1.8)[...,None]*BRAISE)
# =============================================================== aura, cendres, yeux
@functools.lru_cache(2)
def _tourbillons(n=512):
    """Champs de tourbillons qui se raccordent : vitesses (ux,uy) grandes et petites."""
    o=[]
    for m,g in((84,21),(30,22)):b=bruit(n,n,m,g,2,True);q=[np.roll(b,-2,0)-np.roll(b,2,0),np.roll(b,2,1)-np.roll(b,-2,1)];e=q[0].std();o+=[c/e for c in q]
    return [q.astype(F4).ravel() for q in o]
def _bord(masque):
    """Points du contour du masque (x,y), du haut vers le bas."""
    m=masque>.5;e=m&~(np.roll(m,1,0)&np.roll(m,-1,0)&np.roll(m,1,1)&np.roll(m,-1,1));e[[0,-1]]=0;e[:,[0,-1]]=0;y,x=np.nonzero(e);return x.astype(F4),y.astype(F4)
def aura(x,masque,t,force=1.,graine=0,vent=0.,chaleur=.85):
    """Flammes de cendre noire et de braise autour d'une silhouette. masque (H,L) 0-1, toute taille ; t en secondes ; force 0 à 1,5 ; vent : poussée de côté ; chaleur : part de feu (0,5 = presque que de la cendre, 1 = brasier)."""
    if force<=0:return x
    w,h=W//4,H//4;m=np.clip(taille(masque.astype(F4),w,h,Image.BOX),0,1);ys=np.nonzero(m.max(1)>.5)[0]
    if len(ys)==0:return x
    X,Y=grille(w,h);U=_tourbillons();N=26;dt=1/24;g1=flou(m,7);haut=np.clip(1.15-(Y-ys[0])/max(60,ys[-1]-ys[0]),.30,1)
    dv=gaussian_filter(m,3);so=np.clip(1-np.abs(g1-.46)/.42,0,1)*haut;so=np.maximum(so,np.clip((np.roll(dv,-7,0)-dv)*3.,0,1)*np.minimum(1,haut*1.15))   # la matière naît sur les bords, surtout ceux qui regardent le ciel
    pa=[bruit(512,512,22,graine+3,3,True),bruit(512,512,64,graine+4,2,True)];am=.55+.45*force
    xs=np.nonzero(m.max(0)>.5)[0];mo=int(26*(2.4+3.1*force)*1.05)+10;fe_=(slice(max(0,ys[0]-mo),min(h,ys[-1]+16)),slice(max(0,xs[0]-46-int(max(0,-vent)*57)),min(w,xs[-1]+47+int(max(0,vent)*57))))   # on ne calcule qu'autour de la silhouette
    Cen,Feu=np.zeros((h,w),F4),np.zeros((h,w),F4);cen,feu=Cen[fe_],Feu[fe_];qx,qy=X[fe_].copy(),Y[fe_].copy()
    for j in range(N):   # on remonte le chemin de chaque point : quand a-t-il quitté le contour ? (même résultat pour un même t, donc fluide et reprenable)
        s=t-j*dt;ix,iy=qx.astype('i4'),qy.astype('i4');a1=((iy+int(70*s))&511)*512+(ix&511);a2=((iy+int(130*s)+97)&511)*512+((ix+31)&511);v1=U[0].take(a1),U[1].take(a1);v2=U[2].take(a2),U[3].take(a2)
        ag=j/N;qx=qx-(v1[0]*1.05+v2[0]*.85)*am*(.55+ag)-vent*2.2;qy=qy-(v1[1]*.55+v2[1]*.45)*am+(2.4+3.1*force)*(1.15-.4*ag)
        ix,iy=np.clip(qx,0,w-1).astype('i4'),np.clip(qy,0,h-1).astype('i4');b=map_coordinates(so,[qy,qx],order=1,mode='constant')
        n=pa[0][(iy+int(26*s))&511,(ix+int(17*s))&511]*.6+pa[1][(iy+int(40*s))&511,ix&511]*.4;b=b*np.clip((n-.38)*4.4,0,1.1)
        np.maximum(cen,b*(1-ag)**.75,out=cen);np.maximum(feu,b*max(0,1-j/(4+5.5*force))**1.35,out=feu)
    cen,feu=Cen,Feu;l2=lambda a:taille(gaussian_filter(a,1.35),W//2,H//2);c,f=l2(cen),l2(feu);gr=taille(bruit(1024,256,9,graine+6,4,True),1024,1024)[np.ix_((np.arange(H//2)+int(210*t))&1023,np.arange(W//2))]-.5
    al=(lisse(.08,.44,c+gr*.24*(c>.03))*.45+lisse(.25,.95,c+gr*.30*(c>.03))*.55)*min(.90,.60+.3*force)*(.80+.55*gr);h_=np.clip(f*(.86+gr*.9)*chaleur*1.05,0,1.15)
    fe=_rampe(h_,[(0,(0,0,0)),(.24,(.05,.008,.003)),(.42,(.46,.085,.013)),(.62,(1,.36,.075)),(.82,(1,.70,.31)),(1.05,(1,.93,.74))])*min(1.15,.6+.45*force)
    ci=c+gr*.20;pr=lisse(.0,.22,taille(flou(feu,16),W//2,H//2));bd=(np.exp(-((ci-.26)/.040)**2)+.55*np.exp(-((ci-.52)/.030)**2))*pr*(.35+.65*lisse(-.12,.16,gr));fe=np.maximum(fe,bd[...,None]*np.array([.98,.30,.05],F4))   # les volutes de cendre brûlent encore sur leurs bords
    al,fe=taille(al,W,H),taille(fe,W,H);M=np.clip(taille(masque.astype(F4),W,H),0,1)[...,None];q=taille(feu*(1-m*.6),W//4,H//4);lu=taille(flou(q,7)*.5+flou(q,30)*1.0,W,H,Image.BILINEAR)[...,None]
    re=taille(flou(feu*(1-m),5),W,H)[...,None];y=np.empty((H,W,3),F4);gc,gl,fo=np.array([.030,.027,.029],F4),np.array([.16,.05,.015],F4),F4(force)
    for s in bandes():
        a=al[s][...,None];l=lu[s];z=x[s]*(1-a)+a*(gc+l*gl);z=ecran(ecran(z,l*BRAISE*(F4(.55)*fo)),fe[s]);co=ecran(x[s]*(1-F4(.25)*a),re[s]*BRAISE*(F4(.85)*fo)+fe[s]*F4(.10));y[s]=z+(co-z)*M[s]   # la silhouette reste devant, ses bords prennent la lumière
    bx_,by=_bord(m);r=np.random.default_rng(graine+9);n=int(130*min(1.5,force));L=[]   # étincelles
    o=np.lexsort((bx_,by));bx_,by=bx_[o],by[o]
    for i in range(n):
        u,vie,ph,v,a1,z=r.random(),r.uniform(.5,1.6),r.random()*9,r.uniform(180,660),r.uniform(0,6.28),r.uniform(.3,1);e=(t+ph)%vie;k=int(u**1.5*(len(by)-1));X0,Y0=bx_[k]*4,by[k]*4
        P=lambda e:(X0+(52*math.sin(a1+e*5.)+92*math.sin(a1*2+e*2.1))*e+vent*160*e,Y0-v*e*(1-.2*e));L.append((P(e),P(max(0,e-.014-.012*z)),z*math.sin(math.pi*min(1,e/vie))**.7,1.0+1.5*z))
    l=_filets(L);return np.clip(ecran(y,(l*1.35)[...,None]*OR+(flou(l,9)*2.)[...,None]*BRAISE),0,1).astype(F4)
def _filets(L):
    """Petits traits lumineux lissés : [(a,b,force,demi-largeur)], dessinés un par un au pixel près."""
    o=np.zeros((H,W),F4)
    for a,b,f,w in L:
        q=w+2;x0,x1,y0,y1=max(0,int(min(a[0],b[0])-q)),min(W,int(max(a[0],b[0])+q)+1),max(0,int(min(a[1],b[1])-q)),min(H,int(max(a[1],b[1])+q)+1)
        if x1<=x0 or y1<=y0:continue
        Y,X=np.ogrid[y0:y1,x0:x1];dx,dy=b[0]-a[0],b[1]-a[1];l=dx*dx+dy*dy+1e-6;k=np.clip(((X-a[0])*dx+(Y-a[1])*dy)/l,0,1);d=np.hypot(X-a[0]-k*dx,Y-a[1]-k*dy);np.maximum(o[y0:y1,x0:x1],np.clip(w*(1-.75*k)-d+.5,0,1)*(1-.6*k)*f,out=o[y0:y1,x0:x1])
    return o
@functools.lru_cache(1)
def _flocons():
    """Petits modèles de flocons de cendre : lambeaux fripés, un côté éclairé."""
    o=[];X,Y=grille(128,128);X,Y=(X-63.5)/30,(Y-63.5)/30
    for g in range(10):
        b=bruit(128,128,30,g+60,5);e=np.random.default_rng(g).uniform(.5,.95);an=np.arctan2(Y,X);r=np.hypot(X,Y/e)*(1+.16*np.sin(an*3+g)+.10*np.sin(an*5+g*2.3));a=np.clip((1.0-r+(b-.5)*.95)*8,0,1)*np.clip((1.75-np.hypot(X,Y))*4,0,1);bb=gaussian_filter(b,4.5);gy,gx=np.gradient(bb);pli=np.exp(-((bb-.5)/.05)**2);o.append((a.astype(F4),np.clip(.40+(gx+gy)*11-.26*Y-.25*pli,0,1).astype(F4)))
    return o
def _pose(buf,motif,cx,cy,ech,rot,val,mode='add',apl=1.):
    """Dépose un petit motif (tourné, agrandi, au pixel près) dans buf."""
    h,w=buf.shape[:2];n=motif.shape[0];R=int(n/2*ech)+2;x0,y0=int(cx)-R,int(cy)-R;x1,y1=max(0,x0),max(0,y0);x2,y2=min(w,int(cx)+R),min(h,int(cy)+R)
    if x2-x1<1 or y2-y1<1:return None
    c,s=math.cos(rot)/ech,math.sin(rot)/ech;ox,oy=x1+.5-cx,y1+.5-cy;m=np.asarray(Image.fromarray(motif).transform((x2-x1,y2-y1),Image.AFFINE,(c,s,n/2+c*ox+s*oy-.5*c-.5*s,-s/apl,c/apl,n/2-s/apl*ox+c/apl*oy+.5*s-.5*c),Image.BILINEAR));return m,slice(y1,y2),slice(x1,x2)
def cendres2d(x,t,n=46,force=1.,braises=.35,graine=0,vent=.3):
    """Cendres et braises en avant-plan, grandes et hors de la zone nette, qui tombent en tournant. braises : part de braises."""
    w,h=W//2,H//2;r=np.random.default_rng(graine+400);A=np.zeros((h,w),F4);C=np.zeros((h,w,3),F4);L=np.zeros((h,w),F4);L2=np.zeros((h,w),F4);X,Y=grille(128,128);d=np.hypot(X-63.5,Y-63.5)/45
    disque=(lisse(0,.34,1-d)*(.70+.30*np.clip(d,0,1)**5)*(.90+.25*(bruit(128,128,16,91,3)-.5))).astype(F4);F=_flocons()
    for i in range(n):
        pr,u,ph,a,sens,f=r.random()**1.45,r.random(),r.random()*40,r.uniform(0,6.28),r.choice([-1,1]),int(r.integers(10));br=r.random()<braises;z=.05+.58*pr if not br else .03+.21*pr;v=(70+330*pr)*(.85+.3*r.random());T=t+ph;tour=h+170
        cy=(u*tour+v*T*.5)%tour-85;cx=(r.random()*(w+160)+(vent*v*.45)*T*.5+26*math.sin(T*1.3+a)*(1+pr))%(w+160)-80;fl=(.8+7.5*abs(pr-.10)) if not br else 0
        if br:
            pu=.55+.45*math.sin(T*9+a*3)*math.sin(T*3.7+a);m=_pose(A,disque,cx,cy,z*2.2,a,1,apl=1.)
            if m:q,sy,sx=m;L[sy,sx]+=q*(.36+.64*(1-pr)**2)*pu*force
        else:
            al,ec=F[f];ap=max(.22,abs(math.cos(T*(1.1+1.4*(1-pr))*sens+a)));s=min(8,fl/max(.14,z*1.9));m=_pose(A,_flocon_flou(f,round(s)),cx,cy,z*1.9,a+T*sens*.8,1,apl=ap);e=_pose(A,ec,cx,cy,z*1.9,a+T*sens*.8,1,apl=ap)
            if m:
                q,sy,sx=m;q=q*(.95-.40*pr)*force;A[sy,sx]=A[sy,sx]+q*(1-A[sy,sx]);co=(np.array([.075,.08,.092],F4)+e[0][...,None]**1.5*np.array([.46,.465,.48],F4)*(1-.35*pr))*(.55+.45*ap);C[sy,sx]=C[sy,sx]*(1-q[...,None])+co*q[...,None]
    y=x*(1-np.clip(taille(A,W,H,Image.BILINEAR),0,1)[...,None])+taille(C,W,H,Image.BILINEAR);l=taille(gaussian_filter(L,1.3),W,H,Image.BILINEAR);co=l[...,None]*(np.array([1,.47,.12],F4)*(1-.5*l[...,None])+OR*.5*l[...,None])+flou(l,26)[...,None]*BRAISE*.55;return np.clip(np.sqrt(y*y+co*co*1.25+.35*y*co),0,1).astype(F4)
@functools.lru_cache(80)
def _flocon_flou(f,s):return gaussian_filter(_flocons()[f][0],max(.6,s)).astype(F4)
def yeux_trainee(x,points,t,force=1.,taille_=1.):
    """Traînée lumineuse des yeux. points : tableau (temps, yeux, 2) des positions en pixels 1080x1920, de la plus ancienne à la plus récente (8 à 14 images)."""
    P=np.asarray(points,float)
    if P.ndim==2:P=P[:,None]
    n,m=P.shape[:2];c=Image.new('F',(W//2,H//2),0);e=Image.new('F',(W//2,H//2),0);dc,de=ImageDraw.Draw(c),ImageDraw.Draw(e);r=np.random.default_rng(5)
    for q in range(m):
        Q=P[:,q]/2;u=np.linspace(0,n-1,max(2,(n-1)*14));i=np.clip(u.astype(int),0,max(0,n-2));f=(u-i)[:,None];g=lambda j:Q[np.clip(j,0,n-1)]   # courbe lisse passant par les points
        a,b,d,k=g(i-1),g(i),g(i+1),g(i+2);S=.5*((2*b)+(d-a)*f+(2*a-5*b+4*d-k)*f**2+(-a+3*b-3*d+k)*f**3);v=np.gradient(S,axis=0);N=np.stack([-v[:,1],v[:,0]],-1)/(np.hypot(*v.T)[:,None]+1e-3);age=1-u/(n-1 or 1);L=np.r_[0,np.cumsum(np.hypot(*np.diff(S,axis=0).T))]
        for w_,am,dr,val,ph in((6.5,0,de,.55,0),(2.6,0,dc,1.,0),(1.1,7,dc,.7,1.7),(.9,11,de,.8,4.1),(1.3,-9,dc,.55,2.9)):   # ruban + fils qui se défont
            o=am*age*(.6+.8*np.sin(L*.022+ph+t*9))+1.6*age*np.sin(L*.09+ph*3-t*16);C_=S+N*o[:,None];l=w_*taille_*(1-age)**.85+.25
            for j in range(len(S)-1):dr.line([*C_[j],*C_[j+1]],fill=float(val*(1-age[j])**1.25),width=max(1,int(round(l[j]*2))))
        s=5.5*taille_;dc.ellipse([S[-1][0]-s,S[-1][1]-s*.55,S[-1][0]+s,S[-1][1]+s*.55],fill=1.)
    c=gaussian_filter(np.asarray(c,F4),.9);e=gaussian_filter(np.asarray(e,F4),2.2);l=c+e;h=flou(l,9)*.9+flou(l,34)*1.1+flou(l,90)*.8;up=lambda a:taille(a,W,H,Image.BILINEAR)[...,None]
    return ecran(ecran(x,up(h)*BRAISE*force*.9+up(e)*np.array([1,.45,.12],F4)*force),up(c)*np.array([1,.90,.66],F4)*force).astype(F4)
# =============================================================== titre
# Lettres dessinées pour la série (aucune police) : des lames forgées. Repère : largeur libre, hauteur 0 à 1000 vers le bas. (pleins, creux, largeur)
_A=[(-4,-8),(170,12),(150,100),(150,900),(168,990),(-4,1010),(22,930),(22,70)]   # fût commun : deux pointes de lame
LETTRES={
'C':([[(352,240),(322,60),(262,-18),(128,36),(44,150),(16,270),(16,740),(44,858),(132,972),(256,1028),(358,892),(394,700),(326,826),(258,888),(196,846),(158,770),(144,690),(144,318),(158,240),(196,162),(258,112),(306,142)]],[],388),
'E':([_A,[(22,0),(332,-14),(364,214),(300,86),(140,82)],[(140,462),(246,452),(308,372),(288,492),(312,616),(246,532),(140,526)],[(22,1000),(352,1020),(394,756),(310,912),(140,918)]],[],380),
'N':([[(-8,-10),(156,-10),(128,90),(116,260),(116,880),(76,1030),(34,880),(34,70)],[(30,-8),(162,-8),(384,760),(384,1120),(332,1000)],[(326,120),(288,2),(432,-14),(384,120),(384,1120),(326,900)]],[],424),
'D':([[(-6,-8),(214,0),(322,84),(378,240),(386,500),(378,760),(322,916),(214,1000),(-6,1010),(22,930),(22,70)]],[[(150,84),(196,90),(238,150),(258,268),(260,500),(258,732),(238,850),(196,910),(150,916)]],414),
'R':([[(-6,-8),(222,0),(318,76),(350,194),(350,330),(310,448),(226,522),(150,540),(150,900),(168,990),(-6,1010),(22,930),(22,70)],[(150,516),(256,496),(330,700),(384,930),(462,1124),(318,1050),(262,900),(206,700)]],[[(150,82),(192,86),(220,138),(230,212),(230,316),(216,400),(186,452),(150,462)]],404)}
def yeux_statues(x,k=1.,masque=None,t=0.):
    """Renforce les petits yeux de braise déjà présents dans l'image 3D (statues au loin) : chaque petit point chaud gagne un cœur vif et un halo. Les grandes flammes et le Chevalier (masque) ne changent pas."""
    if k<=0:return x
    p=taille(x,W//2,H//2,Image.BOX);c=np.clip(p[...,0]-p[...,2]*1.1-.10,0,1)*p[...,0];g=np.clip(c-2.2*gaussian_filter(c,9)-.03,0,None)
    if masque is not None:g=g*(1-np.clip(taille(flou(masque.astype(F4),4),W//2,H//2)*3,0,1))
    g=g*np.clip(1-3.5*gaussian_filter((c>.25).astype(F4),14),0,1);v=k*(1+.10*math.sin(t*17)+.07*math.sin(t*29+1))   # rien près des grandes flammes
    a=np.clip(gaussian_filter(g,1.3)*5*v,0,1);h=np.clip(gaussian_filter(g,5)*9*v+flou(g,16)*16*v,0,.8);l=a[...,None]*np.array([1,.72,.36],F4)+h[...,None]*BRAISE;return ecran(x,taille(l,W,H,Image.BILINEAR))
def _dessin(mot,larg,haut,sur=3,esp=30,pad=80):
    """Dessine le mot avec les lettres maison -> masque float (haut+marges, W)"""
    tot=sum(LETTRES[c][2] for c in mot)+esp*(len(mot)-1);ex,ey=larg/tot,haut/1000;h=haut+2*pad+int(haut*.1);m=Image.new('L',(W*sur,h*sur),0);d=ImageDraw.Draw(m);x=(W-larg)/2;B=[]
    for c in mot:
        P,C_,l=LETTRES[c];f=lambda Q:[((x+a*ex)*sur,(pad+b*ey)*sur) for a,b in Q]
        for Q in P:d.polygon(f(Q),fill=255)
        for Q in C_:d.polygon(f(Q),fill=0)
        B.append((x,x+l*ex));x+=(l+esp)*ex
    return np.asarray(m.resize((W,h),Image.LANCZOS),F4)/255,B
def _fissures(w,h,maille,graine,fin=.045):
    """Réseau de craquelures : 1 au fond de la fissure, 0 ailleurs (distance entre deux cellules les plus proches)."""
    r=np.random.default_rng(graine);gw,gh=w//maille+3,h//maille+3;px=(np.arange(gw)+r.random((gh,gw))-1)*maille;py=(np.arange(gh)[:,None]+r.random((gh,gw))-1)*maille;X,Y=grille(w,h);n=bruit(w,h,maille*.8,graine+1,4)-.5;n2=bruit(w,h,maille*.8,graine+2,4)-.5;X=X+n*maille*.9;Y=Y+n2*maille*.9
    cx,cy=np.clip((X/maille+1).astype('i4'),0,gw-1),np.clip((Y/maille+1).astype('i4'),0,gh-1);d1=np.full((h,w),1e9,F4);d2=d1.copy()
    for j in(-1,0,1):
        for i in(-1,0,1):a,b=np.clip(cx+i,0,gw-1),np.clip(cy+j,0,gh-1);d=np.hypot(X-px[b,a],Y-py[b,a]).astype(F4);m=d<d1;d2=np.where(m,d1,np.minimum(d2,d));d1=np.where(m,d,d1)
    return np.clip(1-(d2-d1)/(maille*fin*2),0,1).astype(F4)
def _rayures(w,h,n,graine):
    """Fines rayures d'usure, 0 à 1."""
    r=np.random.default_rng(graine);m=Image.new('L',(w*2,h*2),0);d=ImageDraw.Draw(m)
    for _ in range(n):x,y,a,l=r.uniform(0,2*w),r.uniform(0,2*h),r.normal(-.9,.5),r.exponential(70)+14;d.line([x,y,x+l*math.cos(a),y+l*math.sin(a)],fill=int(r.uniform(60,255)),width=int(r.integers(1,4)))
    return np.asarray(m.resize((w,h),Image.BOX),F4)/255
def _normale(h):gy,gx=np.gradient(h);l=1/np.sqrt(gx*gx+gy*gy+1);return -gx*l,-gy*l,l
@functools.lru_cache(1)
def _titre():
    """Tout ce qui ne bouge pas dans le titre : métal forgé, suie, rayures, fissures."""
    m,B=_dessin('CENDRE',926,600);h=m.shape[0];w=W;b=bruit(w,h,26,70,5);e=distance_transform_edt(m>.5)-distance_transform_edt(m<=.5)
    e=e.astype(F4)+.6+(b-.5)*3.0-np.clip(bruit(w,h,52,71,3)-.70,0,1)*26;m=np.clip(e*.9+.5,0,1)   # bords rongés par le feu
    di=gaussian_filter(np.clip(e,0,None),1.3);ma=bruit(w,h,90,72,4);mi=bruit(w,h,7,73,3);f1=_fissures(w,h,104,74,.022);f2=_fissures(w,h,36,75,.040);ht=np.linspace(0,1,h,dtype=F4)[:,None];fi=np.maximum(f1,f2*lisse(.48,.70,ma*.7+ht*.42))*lisse(1,5,di)
    ry=gaussian_filter(np.random.default_rng(5).normal(0,1,(h,w)).astype(F4),(9,.6));ry/=ry.std();rx=_rayures(w,h,140,6)
    re=np.clip(di,0,60)*.80+(ma-.5)*7+(bruit(w,h,24,77,2)-.5)*2.6+(mi-.5)*(.5+1.4*lisse(.45,.8,ma))-fi*3.2-rx*1.5;nx,ny,nz=_normale(gaussian_filter(re,.75))   # lame à deux pans, martelée, rayée, fissurée
    spec=lambda lx,ly,lz,p:np.clip((nx*lx+ny*ly+nz*lz)/math.sqrt(lx*lx+ly*ly+lz*lz),0,1)**p
    froid=.80*spec(-.66,-.30,.70,13)+.85*spec(.10,-.80,.62,16)+.16*spec(-.2,-.5,.84,3)+.30*spec(.72,-.25,.64,26);chaud=.9*spec(.10,.78,.62,9)+.30*spec(.75,.30,.58,8);su=lisse(.42,.86,ma*.55+.16*(1-np.clip(di/14,0,1))+.42*ht)   # suie
    metal=((.030+.045*mi+froid*(1-.80*su))*(1+.07*ry))[...,None]*np.array([.84,.91,1.],F4)*1.05;metal=metal+(np.exp(-di/1.5)*(1-.7*su)*np.clip(-ny*.9-nx*.6,0,1)*.75)[...,None]*np.array([.88,.94,1.],F4);met2=(chaud*(1-.4*su)*(1+.07*ry))[...,None]*np.array([1,.36,.08],F4)
    return m,di.astype(F4),np.clip(metal,0,1.2).astype(F4),met2.astype(F4),fi.astype(F4),su.astype(F4),ma,mi,B
def _ecrit(texte,pol,taille_,esp,y,cx=W/2,h=H,gras=0):
    """Masque d'une ligne de texte centrée, lettres espacées (esp en px). Renvoie (masque, [x de chaque lettre], largeur)."""
    f=police(pol,taille_);m=Image.new('L',(W,h),0);d=ImageDraw.Draw(m);L=[f.getlength(c) for c in texte];l=sum(L)+esp*(len(texte)-1);x=cx-l/2;X=[]
    for c,q in zip(texte,L):d.text((x,y),c,font=f,fill=255,anchor='ls',stroke_width=gras);X.append(x);x+=q+esp
    return np.asarray(m,F4)/255,X,l
def _nuee(t,n,graine,y0=H*.95,vit=1.):
    """Braises fines qui montent : liste pour _filets."""
    r=np.random.default_rng(graine);L=[]
    for _ in range(n):
        vie=r.uniform(1.,3.2);e=(t+r.random()*9)%vie;x=r.uniform(-40,W+40);v=r.uniform(160,620)*vit;a=r.uniform(0,6.28);z=r.random()**2;y1=r.uniform(.25,1.08)*y0;P=lambda q:(x+(40*math.sin(a+q*3.1)+70*math.sin(a*2+q*1.3))*q,y1-v*q);L.append((P(e),P(e-.012-.012*z),math.sin(math.pi*e/vie)**.8*(.35+.65*z),.7+2.1*z))
    return L
@functools.lru_cache(1)
def _fond_titre():
    """Fond : nuit presque noire, fumée froide, lueur de braise venue d'en bas."""
    X,Y=grille();f=bruit(W,H,620,80,5);g=bruit(W,H,300,81,5);r=np.hypot((X-W/2)/(W*.70),(Y-H*.47)/(H*.30));l=np.exp(-r**2*1.3);y=(l*(.018+.070*lisse(.35,.95,f)))[...,None]*np.array([.72,.86,1.10],F4);y=y+(np.exp(-((Y-H*.66)/(H*.085))**2)*np.exp(-((X-W/2)/(W*.50))**2)*lisse(.28,.95,g)*.20)[...,None]*np.array([1,.30,.06],F4);return (y+.006).astype(F4)
def carton_titre(t,petit='ÉPISODE 1 — LE PLUS FAIBLE'):
    """Carton « CENDRE » complet (1080x1920). t = secondes depuis l'apparition : métal chauffé à blanc, puis refroidi et parcouru de braise ; la petite ligne vient vers 0,35 s."""
    m,di,metal,met2,fi,su,ma,mi,B=_titre();h=m.shape[0];y0=int(H*.455-h/2);X,Y=grille(W,h);ch=math.exp(-t*5.2);n1=_tuile(bruit(1024,1024,150,90,4,True),W,h,90*t,260*t);n2=_tuile(bruit(1024,1024,46,91,4,True),W,h,-60*t,330*t)
    on=.5+.5*np.sin(X/W*7.5+Y/h*2.4-t*3.1+n1*5);br=np.clip((n1*.62+n2*.38-.50)*3.6,0,1)*(.25+.75*on)   # la braise court dans le métal
    bord=np.exp(-np.clip(di,0,None)/5.)*lisse(.44,.70,n1*.55+n2*.45+.10*(Y/h));v=np.clip(fi*(.34+1.05*br),0,1.2)+bord*.72*(.45+.55*on)+br**2*su*(.25+.5*mi)*lisse(.35,.95,Y/h+.3*(n1-.5))*.80+ch*(1.25-.35*di/(di.max()+1))
    fe=_rampe(v,[(0,(0,0,0)),(.14,(.08,.012,.004)),(.36,(.50,.10,.015)),(.58,(1,.36,.07)),(.80,(1,.70,.30)),(1.02,(1,.95,.78))]);c=metal*(1-.55*np.clip(v,0,1))[...,None]*(1-.6*ch)+met2*(.30+.75*on*n1)[...,None];c=np.clip(c+fe,0,1)
    y=_fond_titre().copy();q=np.zeros((H//4,W//4),F4);z=taille(m*np.clip(v,0,1.1),W//4,h//4,Image.BOX);q[y0//4:y0//4+h//4]=z;lu=flou(q,4)*.35+flou(q,15)*.55+flou(q,55)*1.1;y=y+taille(lu,W,H,Image.BILINEAR)[...,None]*BRAISE*np.array([1,.85,.8],F4)*(.75+1.1*ch)
    l1=_filets(_nuee(t,46,5));y=y+(l1*.8)[...,None]*OR+(flou(l1,9)*1.4)[...,None]*BRAISE;s=y[y0:y0+h];s*=(1-.75*flou(m,7)*(1-m))[...,None];s[:]=s*(1-m[...,None])+c*m[...,None]
    if t>.10:   # petite ligne : se grave de gauche à droite
        k=min(1,(t-.10)/.28);e,_,l=_petit(petit);x0=(W-l)/2;X2=grille(W,90)[0];a=np.clip((k*1.25*l+x0-X2)/90,0,1);p=e*a;ar=np.clip(1-np.abs((k*1.25*l+x0-X2-60)/70),0,1)*e;yy=int(y0+80+600+88);z=y[yy:yy+90];z[:]=z*(1-p[...,None])+p[...,None]*np.array([.86,.80,.72],F4);z+=(ar+flou(ar,9)*.9)[...,None]*BRAISE
    l2=_filets(_nuee(t+3,24,6,vit=1.5));y=y+(l2*1.2)[...,None]*OR+(flou(l2,10)*2.)[...,None]*BRAISE
    g=_grain()[17:17+H,(int(t*24)*37)%256:][:,:W];y=y/(1+np.clip(y-.85,0,None));return np.clip(np.clip(y,0,1)*_vignette()[...,None]+g[...,None]*.006,0,1).astype(F4)
@functools.lru_cache(4)
def _petit(texte):e,x,l=_ecrit(texte,'caudex-700.woff2',38,9.5,58,h=90);return e,x,l
# =============================================================== textes de braise
SUR=(140,940,220,1540)   # zone jamais cachée par l'interface : x de 140 à 940 (centré), y de 220 à 1540
@functools.lru_cache(8)
def _gravure(lignes,y,inter,tmax):
    """Masque, profondeur et ordre d'apparition d'un bloc de texte gravé."""
    Z=[];h=0
    for l in lignes:
        l,ta=l if isinstance(l,tuple) else (l,1.);p=int(tmax*ta);e=p*.085
        while p>20 and sum(police('caudex-700.woff2',p).getlength(c) for c in l)+e*(len(l)-1)>SUR[1]-SUR[0]-10:p-=2;e=p*.085
        Z.append((l,p,e,h+p));h+=int(p*inter)
    h+=60;M=np.zeros((h,W),F4);O=np.zeros((h,W),F4);X=grille(W,h)[0];n=bruit(W,h,70,120,5);nl=len(Z)
    for i,(l,p,e,b) in enumerate(Z):
        if not l.strip():continue
        m,xs,lg=_ecrit(l,'caudex-700.woff2',p,e,b+20,h=h,gras=1);a=b+20-int(p*1.05);z=slice(max(0,a),min(h,b+20+int(p*.35)));M[z]=np.maximum(M[z],m[z]);O[z]=(i+.72*np.clip((X[z]-(W-lg)/2)/max(1,lg),0,1)+.28*n[z])/nl
    d=distance_transform_edt(M>.5).astype(F4);d=gaussian_filter(d,.8);M=np.clip(M+(bruit(W,h,9,121,3)-.5)*.34*(M>.02)*(d<1.8),0,1);return M,d,O,_fissures(W,h,40,122,.05),h
def grave(x,lignes,k,t,y=None,taille_max=104,inter=1.28,graine=0):
    """Texte gravé à la braise. lignes : liste de textes ou de (texte, taille relative). k 0→1 : le feu grave les lettres une à une ; k=1 : braise vivante ; k 1→2 : elles se consument et tombent en cendre. y : haut du bloc (centré sinon)."""
    if k<=0 or k>=2:return x
    L=tuple(tuple(l) if isinstance(l,(tuple,list)) else l for l in lignes);M,d,O,fi,h=_gravure(L,0,inter,taille_max);y0=int(y if y is not None else (SUR[2]+SUR[3]-h)/2);y0=max(0,min(H-h,y0))
    n1=_tuile(bruit(1024,1024,120,90,4,True),W,h,70*t,160*t);n2=_tuile(bruit(1024,1024,46,91,4,True),W,h,-50*t,210*t);dm=max(4.,float(np.percentile(d[d>.5],96)));pr=np.clip(d/dm,0,1)
    a=min(1,k)*1.16-O;vu=np.clip(a/.012,0,1)*(O>0);age=np.clip(a,0,None);front=np.exp(-(age/.035)**1.2)*vu   # front de feu
    v=(.44+.46*pr**.7)*(.74+.52*np.clip((n1*.55+n2*.45-.28)*1.9,0,1))+front*.75+.30*np.exp(-age/.14);v=v-fi*.20*(1-front)*(d>1.5)
    mort=0
    if k>1:z=(k-1)*1.3-(O*.45+.55*bruit(W,h,26,123,4));mort=np.clip(z/.10,0,1);v=v+.8*np.exp(-np.abs(z)/.045)*(z>-.2);vu=vu*np.clip(1-(z-.06)/.16,0,1)   # la lettre noircit puis s'efface
    fe=_rampe(v*(1-.95*mort),[(0,(.018,.012,.012)),(.20,(.10,.020,.008)),(.38,(.58,.115,.018)),(.60,(1,.38,.078)),(.82,(1,.73,.34)),(1.05,(1,.96,.82))]);m=M*vu
    o=x.copy();z=o[y0:y0+h];br=flou(m,3.2);z*=(1-.80*np.clip(br*1.9,0,1)*(1-m*0))[...,None]   # bord brûlé autour des lettres
    z*=(1-.35*np.clip(flou(m,26)*2.2,0,1))[...,None];hau=(H//4);q=np.zeros((hau,W//4),F4);e=taille(m*np.clip(v,0,1.2)*(1-mort),W//4,max(1,h//4),Image.BOX);q[y0//4:y0//4+e.shape[0]]=e[:hau-y0//4];lu=taille(flou(q,2.2)*.35+flou(q,9)*.55+flou(q,34)*.9,W,H,Image.BILINEAR)
    o=ecran(o,lu[...,None]*BRAISE*.95);z=o[y0:y0+h];z[:]=z*(1-m[...,None])+fe*m[...,None]
    rg=np.random.default_rng(graine+55);ys,xs=np.nonzero((M>.6)[::3,::3]);F=[]   # cendre et étincelles arrachées par le feu
    if len(ys):
        for _ in range(150):
            j=int(rg.integers(len(ys)));X0,Y0=xs[j]*3,ys[j]*3;c=(O[Y0,X0]/1.16) if k<=1 else 1+(O[Y0,X0]*.45+.55*.5)/1.3;e=(k-c)*2.2;vi=rg.uniform(.15,.8);w_,a1,z_=rg.uniform(60,330),rg.uniform(0,6.28),rg.random()**1.5
            if 0<e<vi:P=lambda q:(X0+(50*math.sin(a1+q*4)+40*math.sin(a1*3+q*9))*q,y0+Y0-w_*q);F.append((P(e),P(max(0,e-.03)),(1-e/vi)**.7*(.4+.6*z_),.8+1.7*z_))
    if F:l=_filets(F);o=ecran(o,(l*1.3)[...,None]*OR+(flou(l,8)*1.8)[...,None]*BRAISE)
    return np.clip(o,0,1).astype(F4)
@functools.lru_cache(8)
def _charbon(g,n=88):
    """Un morceau de braise : (masque, chaleur, relief, gris de cendre)."""
    r=np.random.default_rng(g+300);X,Y=grille(n,n);X,Y=(X-n/2)/(n*.36),(Y-n/2)/(n*.36);f=np.full((n,n),-9.,F4);a0=r.uniform(0,6.28)
    for i in range(7):a=a0+i*6.283/7+r.normal(0,.20);f=np.maximum(f,X*math.cos(a)+Y*math.sin(a)*1.0-r.uniform(.70,.98))   # caillou à facettes
    f=f+(bruit(n,n,22,g+310,4)-.5)*.30;m=np.clip(-f*n*.36*.8+.5,0,1);p=np.clip(-f/.75,0,1);fi=_fissures(n,n,21,g+320,.13);nn=bruit(n,n,26,g+330,4);nx,ny,nz=_normale(gaussian_filter(p*16+nn*9-fi*2.,1.))
    return m.astype(F4),np.clip(lisse(.35,.95,nn*.62+.55*np.clip(Y*.5+.35,0,1))*.62+fi*(.40+.62*nn)+.05,0,1.25).astype(F4),np.clip(-.45*nx-.75*ny+.35*nz,0,1).astype(F4),nn
def compteur(x,n,t,y=300,total=7,mort=.55):
    """« BRAISES 6 / 7 » : sept braises en ligne ; la (n+1)e brille une dernière fois puis s'éteint à t=mort. t : secondes depuis l'apparition."""
    if t<=0:return x
    o=x.copy();pas=84;x0=W/2-pas*(total-1)/2;ap=[lisse(.02+.045*i,.20+.045*i,t) for i in range(total)];lu=np.zeros((H//4,W//4),F4);z=o[y-90:y+230];z*=(1-.42*lisse(0,.3,t)*np.exp(-((grille(W,320)[1]-150)/120)**4)*np.exp(-((grille(W,320)[0]-W/2)/430)**6))[...,None]
    for i in range(total):
        m,c,re,nn=_charbon(i);q=m.shape[0];cx,cy=int(x0+i*pas),y;v=1.;d=-1.
        if i>n or (i==n and t>mort+.55):v=0.
        elif i==n:d=t-mort;v=1+1.1*math.exp(-((d+.02)/.07)**2) if d<0.05 else 1.9*math.exp(-(d-.05)*7.5)   # dernier éclat puis extinction
        pu=.86+.14*math.sin(t*5.1+i*2.1)+.05*math.sin(t*13+i);h_=c*v*pu;fe=_rampe(h_,[(0,(0,0,0)),(.25,(.10,.018,.006)),(.46,(.62,.13,.02)),(.68,(1,.42,.09)),(.92,(1,.78,.40)),(1.3,(1,.97,.86))]);co=np.clip((.035+.30*re*(.6+.5*nn))[...,None]*np.array([.93,.96,1.],F4)*(1-.6*min(1,v))+fe,0,1);a=(m*ap[i])[...,None]
        s=o[cy-q//2:cy+q//2,cx-q//2:cx+q//2];s[:]=s*(1-a)+co*a;e=taille(m*np.clip(h_,0,1.3)*ap[i]*min(1.6,v),q//4,q//4,Image.BOX);lu[(cy-q//2)//4:(cy-q//2)//4+q//4,(cx-q//2)//4:(cx-q//2)//4+q//4]+=e
        if i==n and t>mort:   # filet de fumée
            e=t-mort;hm=int(min(190,60+150*e));Yy,Xx=np.ogrid[-hm:0,-60:60];f=-Yy/hm;on=np.sin(f*6-e*5)*13*f+np.sin(f*13-e*8)*5*f;s=np.exp(-((Xx-on)/(2.5+11*f))**2)*(1-f)**1.2*np.clip(f*5,0,1)*.34*max(0,1-e/1.6);w=o[cy-20-hm:cy-20,cx-60:cx+60];w[:]=w+(np.array([.62,.64,.68],F4)-w)*s[...,None]
    o=ecran(o,taille(flou(lu,2.5)*.55+flou(lu,10)*1.1,W,H,Image.BILINEAR)[...,None]*BRAISE)
    a=lisse(.05,.35,t);b1,X1,l1=_ecrit('BRAISES','caudex-700.woff2',46,13,60,h=90,cx=W/2-78);p=lisse(mort+.02,mort+.22,t)
    def chiffre(c):return _ecrit(f'{c} / {total}','caudex-700.woff2',66,1,62,h=90,cx=W/2+176,gras=1)[0]
    nb=chiffre(n if p>=.5 else min(total,n+1));m=np.maximum(b1,nb)*a;yy=y+92;z=o[yy:yy+90];z*=(1-.6*np.clip(flou(m,5)*1.6,0,1))[...,None];z[:]=z*(1-m[...,None])+m[...,None]*np.array([.93,.87,.78],F4);e=nb*a*4*p*(1-p)*.8;z+=(e+flou(e,8)*1.2)[...,None]*BRAISE
    return np.clip(o,0,1).astype(F4)
# =============================================================== sous-titres
TEINTE={'NOE':(250,246,238),'VICTOR':(222,232,243),'IRIS':(206,232,250),'ALDRIC':(255,206,146)}
def _typo(s):   # espaces fines insécables à la française
    for p in '!?:;':s=s.replace(' '+p,'\u202f'+p)
    return s.replace("'",'\u2019')
@functools.lru_cache(32)
def _st(texte,perso):
    texte=_typo(texte);al=perso=='ALDRIC';pol='alegreya-sans-800i.woff2' if al else 'alegreya-sans-800.woff2';p=98;lar=SUR[1]-SUR[0]-20;lg=lambda s,p:police(pol,p).getlength(s);L=[texte]
    if lg(texte,84)>lar and ' ' in texte:   # deux lignes équilibrées
        M=texte.split(' ');i=min(range(1,len(M)),key=lambda i:max(lg(' '.join(M[:i]),p),lg(' '.join(M[i:]),p)));L=[' '.join(M[:i]),' '.join(M[i:])]
    while p>56 and max(lg(l,p) for l in L)>lar:p-=2
    f=police(pol,p);ip=int(p*.98);h=ip*len(L)+90;m=Image.new('L',(W,h),0);c=Image.new('L',(W,h),0);d,e=ImageDraw.Draw(m),ImageDraw.Draw(c)
    for i,l in enumerate(L):q=(W/2,45+ip*(i+.5));d.text(q,l,font=f,fill=255,anchor='mm');e.text(q,l,font=f,fill=255,anchor='mm',stroke_width=5,stroke_fill=255)
    m,c=np.asarray(m,F4)/255,np.asarray(c,F4)/255;o=np.clip(np.maximum(gaussian_filter(c,1.2)*.96,np.clip(gaussian_filter(c,15)*1.15,0,1)*.62),0,1);Y=np.linspace(0,1,h,dtype=F4)[:,None];co=np.array(TEINTE.get(perso,TEINTE['NOE']),F4)/255;return m,o,co
def sous_titres(x,texte,k=1.,perso='NOE',y=1440):
    """Sous-titre (1 à 4 mots). k 0→1 : arrivée (environ 3 images) ; y : milieu du texte, toujours hors des zones cachées."""
    if k<=0 or not texte:return x
    m,o,c=_st(texte,perso.upper().replace('É','E'));h=m.shape[0];e=1-(1-min(1,k))**3;y0=int(min(y+h/2,SUR[3]+40)-h+(1-e)*14)
    if e<1:z=1/(.93+.07*e);q=lambda a:np.asarray(Image.fromarray(a).transform((W,h),Image.AFFINE,(z,0,W/2*(1-z),0,z,h/2*(1-z)),Image.BILINEAR));m,o=q(m)*e,q(o)*e
    r=x.copy();s=r[y0:y0+h];s[:]=s*(1-o[...,None])+np.array([.016,.016,.020],F4)*o[...,None]*.8;s[:]=s*(1-m[...,None])+c*m[...,None];return r
def decoupe(texte,a,b):
    """Coupe une réplique en groupes de 1 à 4 mots avec leurs temps : [(texte, début, fin)]. Les indications entre crochets ne sont pas affichées."""
    import re,itertools
    T=_typo(re.sub(r'\[.*?\]','',texte)).strip();debut=T.startswith('… ');T=T[2:] if debut else T;P=[p.strip() for p in re.findall(r'[^.…!?]+[.…!?]*',T) if p.strip()]
    if not P:return []
    petits={'à','de','le','la','les','un','une','je','tu','il','et','du','des','c’est','c’était','a','se','on','y','plus','deux','vers','sept','n’as'};G=[]
    for p in P:
        M=p.split(' ');n=min(len(M),max(math.ceil(len(M)/4),math.ceil(len(p)/25)))
        if n==1:G.append(p);continue
        co=lambda c:[(i,j) for i,j in zip((0,)+c,c+(len(M),))];best=min(itertools.combinations(range(1,len(M)),n-1),key=lambda c:max(len(' '.join(M[i:j])) for i,j in co(c))+sum(5 for i in c if M[i-1].lower() in petits)+sum(50 for i,j in co(c) if j-i>4));G+=[' '.join(M[i:j]) for i,j in co(best)]
    if debut:G[0]='… '+G[0]
    w=[len(g)+3+(4 if g[-1] in '.…!?' else 0) for g in G];w[-1]-=4*(G[-1][-1] in '.…!?');o=[];t=a
    for g,q in zip(G,w):e=min(b,t+(b-a)*q/sum(w));o.append((g,t,e));t=e
    return o
def prechauffe():
    """Calcule une fois tout ce qui ne change pas (bruits, grain, titre…) : à appeler avant de lancer plusieurs processus."""
    x=np.full((H,W,3),.2,F4);m=np.zeros((H//4,W//4),F4);m[120:460,90:180]=1;aura(x,m,1.);etalonne(cendres2d(x,1.),0);carton_titre(.5);compteur(x,6,1.)
def yeux2d(c,f):
    """À appeler depuis le rendu 3D, juste après silhouette(c,…) : écrit la place des deux yeux du Chevalier à l'écran (pixels 1080x1920) dans f = SORTIE/y/0000.json, pour yeux_trainee."""
    import bpy,json
    from bpy_extras.object_utils import world_to_camera_view as vue
    o=c.objets()['heaume.yeux'];s=bpy.context.scene;L=[(v.co.x>0,vue(s,s.camera,o.matrix_world@v.co)) for v in o.data.vertices];o_=[]
    for g in (False,True):P=[p for q,p in L if q==g];o_.append([round(W*sum(p.x for p in P)/len(P),1),round(H-H*sum(p.y for p in P)/len(P),1)])
    os.makedirs(os.path.dirname(f) or '.',exist_ok=True);json.dump(o_,open(f,'w'))
