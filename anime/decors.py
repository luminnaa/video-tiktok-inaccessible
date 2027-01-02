# Décors de la série : la salle sous la Faille, la rue, le vide, et ce qui flotte dans l'air (cendres, poussière, cratère).
# Tout est fabriqué par code (aucune image téléchargée). Aperçus : python decors.py [salle bas porte rue vide] [taille en %] [échantillons]
from commun import *
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter as flou_,distance_transform_edt as edt
from PIL import Image,ImageDraw
TEX=D+'tex/';pi=math.pi
# ───────────────────────── textures (1024 au plus, raccord parfait)
def _nuage(n,beta,seed,ax=1.,ay=1.,bas=1):   # bruit fractal qui se raccorde, entre 0 et 1
    g=np.random.default_rng(seed);f=np.fft.fft2(g.normal(size=(n,n)));y,x=np.meshgrid(np.fft.fftfreq(n)*n*ay,np.fft.fftfreq(n)*n*ax,indexing='ij');r=np.hypot(x,y);a=np.where(r<bas,0,np.maximum(r,1e-3)**(-(beta+1.1)/2));z=np.fft.ifft2(f*a).real;z=(z-z.mean())/z.std();return np.clip(.5+z*.2,0,1)
def _cellules(n,k,seed,warp=None,d=0.):   # Voronoï raccordé : distance au bord des cellules, numéro de cellule
    g=np.random.default_rng(seed);p=g.random((k,2));y,x=np.mgrid[0:n,0:n]/n
    if warp is not None:x=x+(warp[0]-.5)*d;y=y+(warp[1]-.5)*d
    q,i=cKDTree(p,boxsize=1).query(np.stack([x%1,y%1],-1).reshape(-1,2)%1,2);return (q[:,1]-q[:,0]).reshape(n,n),i[:,0].reshape(n,n)
ss=lambda a,b,x:(lambda k:k*k*(3-2*k))(np.clip((x-a)/(b-a),0,1))
def _sauve(a,f,q=88):Image.fromarray((np.clip(a,0,1)*255+.5).astype('u1')).save(TEX+f,**({'quality':q} if f.endswith('jpg') else {'optimize':True}))
def _pierre(n,seed):   # hauteur et teinte d'une pierre usée, piquée, fendue
    a,b=_nuage(n,2.6,seed),_nuage(n,1.5,seed+1);w=(_nuage(n,2.4,seed+2),_nuage(n,2.4,seed+3));c1,_=_cellules(n,26,seed,w,.35);c2,_=_cellules(n,150,seed+5,w,.25);choix=ss(.52,.62,_nuage(n,2.6,seed+7))
    fente=(1-ss(.0,.010,c1))*.9*ss(.35,.55,_nuage(n,2.5,seed+8))+(1-ss(0,.006,c2))*.5*choix;trous=ss(.64,.74,_nuage(n,1.1,seed+9,bas=18))*.5;eclat=ss(.5,.56,a)*.16
    h=np.clip(.55*a+.25*b+eclat-.34*fente-.20*trous+.14,0,1);cav=h-flou_(h,9,mode='wrap');t=.60+(a-.5)*.45+(b-.5)*.35+cav*1.5-.34*fente-.12*trous;return h,np.clip(t,0,1)
def _motif(d,x,y,w,h,ep):   # une lancette gothique à trèfle, tracée en creux
    r=w*.62;p=[(x+w*.5-w*.5*math.cos(a),0) for a in(0,)];cx=x+w/2;R=(w*w/4+(w*.95)**2)/w;pts=[]
    for i in range(13):a=i/12;zz=a*w*.95;pts.append((cx-(math.sqrt(R*R-zz*zz)-(R-w/2)),y+w*.95-zz))
    pts+=[(2*cx-q,z) for q,z in pts[::-1]];d.line([(x,y+h)]+pts+[(x+w,y+h)],fill=255,width=ep,joint='curve')
def _estampe(b,cx,y0,y1):   # bas-relief : le gardien vu de face, écrasé dans la porte
    T=_gardien();V=np.concatenate(T.V);Q=np.concatenate(T.F[4]);k=np.linspace(0,1,7);P=np.concatenate([(V[Q[:,0]]*(1-u)+V[Q[:,1]]*u)*(1-v)+(V[Q[:,3]]*(1-u)+V[Q[:,2]]*u)*v for u in k for v in k]);e=(y1-y0)/4.9;x=np.round(cx+P[:,0]*e).astype(int);y=np.round(y1-P[:,2]*e).astype(int);h=np.clip((-P[:,1]+.25)/1.15,0,1);m=(x>=0)&(x<b.shape[1])&(y>=0)&(y<b.shape[0]);np.maximum.at(b,(y[m],x[m]),.25+.75*h[m])
def fabrique_textures(force=False):
    os.makedirs(TEX,exist_ok=True);n=1024
    if not force and all(os.path.exists(TEX+f) for f in('pierre.jpg','mur.jpg','frise.jpg','battant.jpg','banniere.png','fumee.jpg')):return
    h,t=_pierre(n,11);tc=t[...,None]*np.array([.95,.98,1.0])+(_nuage(n,2.2,40)[...,None]-.5)*np.array([.10,.03,-.06]);_sauve(tc*.82,'pierre.jpg');_sauve(h,'pierre-h.jpg',90)
    # mur appareillé : 8 rangs de 50 cm pour 4 m, blocs inégaux, arêtes ébréchées
    g=np.random.default_rng(5);y,x=np.mgrid[0:n,0:n]/n;e=(_nuage(n,1.9,61)-.5);yy=y*8+e*.07;rang=np.floor(yy)%8;v=yy%1;du=np.zeros((n,n));idb=np.zeros((n,n),int);ba=(_nuage(n,1.9,62)-.5)*.010
    for k in range(8):
        c=np.cumsum(g.uniform(.7,1.4,4));c=(c/c[-1]+g.random())%1;c.sort();m=rang==k;xx=((x+ba)%1)[m];i=np.searchsorted(c,xx)%4;lo=c[i-1];hi=c[i];a=(xx-lo)%1;b=(hi-xx)%1;du[m]=np.minimum(a,b)*8;idb[m]=k*4+i
    dist=np.minimum(du,np.minimum(v,1-v));ec=ss(.50,.80,_nuage(n,1.9,63))*.13;bl=ss(.006,.050,dist-ec*ss(.0,.25,.25-dist));ton=g.uniform(-1,1,32)[idb];dh=g.uniform(0,1,32)[idb];H=np.clip(bl*(.55+.22*dh)+.30*(h-.35)*bl+.05,0,1)
    coul=ss(.48,.80,_nuage(n,2.0,64,ax=.6,ay=5.));T=np.clip(t*(.88+.22*ton)*(.40+.60*bl)*(1-.50*coul),0,1);_sauve(T[...,None]*np.array([.95,.98,1.0])*.82,'mur.jpg');_sauve(H,'mur-h.jpg',90)
    # frise sculptée : lancettes, quatre-feuilles, torsades
    s=2;im=Image.new('L',(n*s,n*s),0);d=ImageDraw.Draw(im);N_=n*s
    for i in range(8):
        w=N_/8;_motif(d,i*w+w*.10,N_*.23,w*.80,N_*.44,int(w*.10));_motif(d,i*w+w*.27,N_*.31,w*.46,N_*.36,int(w*.06));cx=i*w+w/2;cy=N_*.16
        for a in range(4):x0=cx+math.cos(a*pi/2)*w*.17;y0=cy+math.sin(a*pi/2)*w*.17;d.ellipse([x0-w*.17,y0-w*.17,x0+w*.17,y0+w*.17],outline=255,width=int(w*.07))
        d.ellipse([cx-w*.44,cy-w*.44,cx+w*.44,cy+w*.44],outline=255,width=int(w*.06));d.ellipse([cx-w*.08,cy-w*.08,cx+w*.08,cy+w*.08],fill=255)
        for j in range(3):xx=i*w+j*w/3;d.polygon([(xx,N_*.97),(xx+w*.16,N_*.76),(xx+w*.30,N_*.76),(xx+w*.14,N_*.97)],fill=255)
    for yy_ in(.02,.055,.28-.025,.70,.735,.985):d.rectangle([0,yy_*N_-10,N_,yy_*N_+10],fill=255)
    m=np.asarray(im.resize((n,n),Image.LANCZOS))>110;r=np.sqrt(np.clip(edt(np.tile(m,(1,3)))[:,n:2*n]/9,0,1));F=np.clip(flou_(r,1.2,mode='wrap')*.72+.28*h-.25*ss(.6,.72,_nuage(n,2.2,71))*r,0,1);_sauve(F,'frise.jpg',90)
    # battant de la porte : panneaux, clous, et la légende (une fente, sept braises, des chevaliers à genoux)
    W,Hh=384,1024;im=Image.new('L',(W*2,Hh*2),0);d=ImageDraw.Draw(im);u=2
    def r_(x0,y0,x1,y1,f=255,w=0):d.rectangle([x0*u,y0*u,x1*u,y1*u],**({'outline':f,'width':w*u} if w else {'fill':f}))
    r_(0,0,W,Hh,0);r_(4,4,W-5,Hh-5,170,22)
    for k,(y0,y1) in enumerate([(40,250),(276,560),(586,780),(806,984)]):
        r_(38,y0,W-39,y1,255,9);r_(56,y0+18,W-57,y1-18,120,4);cx,cy=W/2,(y0+y1)/2
        if k in(1,2):continue
        if k==0:
            for a in range(7):q=-pi*.95+a*pi*.9/6+.07;x0,y_=cx+math.cos(q)*92,cy+56+math.sin(q)*104;d.ellipse([(x0-15)*u,(y_-15)*u,(x0+15)*u,(y_+15)*u],fill=255)
            d.polygon([(cx*u,(cy-34)*u),((cx+10)*u,(cy+28)*u),(cx*u,(cy+84)*u),((cx-10)*u,(cy+28)*u)],fill=255)
        else:
            for a in range(5):_motif(d,(58+a*54)*u,(y0+34)*u,46*u,(y1-y0-60)*u,10)
    for y_ in(262,572,792):
        r_(6,y_-15,W-7,y_+15,215)
        for a in range(9):x0=24+a*42;d.ellipse([(x0-9)*u,(y_-9)*u,(x0+9)*u,(y_+9)*u],fill=255)
    a=np.asarray(im.resize((W,Hh),Image.LANCZOS)).astype(float)/255;b=np.minimum(a,np.sqrt(np.clip(edt(a>.12)/7,0,1)))
    for cx,y0,y1 in((192,312,538),(96,606,764),(192,600,764),(288,606,764)):_estampe(b,cx,y0,y1)
    for cx,y0,w in((192,296,128),(96,598,72),(192,592,72),(288,598,72)):im=Image.new('L',(W*2,Hh*2),0);_motif(ImageDraw.Draw(im),(cx-w/2)*2,y0*2,w*2,(545 if w>100 else 768)*2-y0*2,9);b=np.maximum(b,np.asarray(im.resize((W,Hh),Image.LANCZOS))/255.*.8)
    _sauve(np.clip(flou_(b,1.1)*.8+.2*h[:Hh,:W]-.08*ss(.6,.7,_nuage(n,2.,77)[:Hh,:W]),0,1),'battant.jpg',90)
    # bannière : toile usée, emblème des sept braises, bas en lambeaux
    W,Hh=384,1024;y,x=np.mgrid[0:Hh,0:W];xx,yy=x/W,y/Hh;k1=_nuage(n,2.2,81)[:Hh,:W];k2=_nuage(n,1.2,82,ax=3.,ay=.5)[:Hh,:W];k3=_nuage(n,1.6,83,ax=.35,ay=7.)[:Hh,:W];im=Image.new('L',(W,Hh),0);d=ImageDraw.Draw(im);cx,cy=W/2,330
    d.polygon([(cx,cy-120),(cx+20,cy),(cx,cy+190),(cx-20,cy)],fill=255);d.rectangle([14,0,20,Hh],fill=200);d.rectangle([W-21,0,W-15,Hh],fill=200)
    for a in range(7):q=-pi*1.08+a*pi*1.16/6;x0,y_=cx+math.cos(q)*118,cy+math.sin(q)*132;d.ellipse([x0-15,y_-15,x0+15,y_+15],fill=255)
    e=flou_(np.asarray(im)/255.,.8)*ss(.30,.52,k1*.6+k2*.4);trame=.9+.1*np.sin(x*2.1)*np.sin(y*2.1);c=(np.array([.115,.118,.130])*(1-e[...,None])+np.array([.50,.47,.42])*e[...,None])*(.55+.9*k1[...,None])*trame[...,None]
    bas=.97-.75*np.clip(k3-.40,0,1)-.20*ss(.5,.8,k1)-.09*np.abs(np.sin(xx*9.3));A=ss(.0,.006,bas-yy)*(1-ss(.690,.700,k1*.6+k3*.4+.10*yy));A*=ss(.0,.012,xx-.012-.03*k3)*ss(.0,.012,.988-.03*k2-xx);_sauve(np.dstack([c*1.5,A]),'banniere.png')
    a=_nuage(512,3.0,91);b=_nuage(512,2.2,92);_sauve(ss(.30,.78,a*.7+b*.3),'fumee.jpg',86)
# ───────────────────────── formes
def objet(nom,V,Fs,mt=None,lisse_=True,angle=.62,col=None):   # maillage rapide ; Fs : un tableau de faces, ou une liste de tableaux (triangles, carrés, listes)
    Fs=[Fs] if isinstance(Fs,np.ndarray) else Fs;li=[];nb=[]
    for F in Fs:
        if isinstance(F,np.ndarray):
            if len(F):li.append(F.ravel());nb.append(np.full(len(F),F.shape[1]))
        else:
            for p in F:li.append(np.asarray(p));nb.append(np.array([len(p)]))
    li=np.concatenate(li).astype('i4');nb=np.concatenate(nb);V=np.asarray(V,'f4');me=bpy.data.meshes.new(nom);me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel());me.loops.add(len(li));me.loops.foreach_set('vertex_index',li);me.polygons.add(len(nb));me.polygons.foreach_set('loop_start',np.concatenate([[0],np.cumsum(nb)[:-1]]).astype('i4'));me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth',np.full(len(nb),lisse_))
    if lisse_ and angle:me.set_sharp_from_angle(angle=angle)
    o=bpy.data.objects.new(nom,me);bpy.context.scene.collection.objects.link(o)
    if mt:me.materials.append(mt)
    return o
def copie(o,pos=(0,0,0),rz=0.,ech=1.,rot=None,nom=None):   # même maillage, autre place (ne coûte presque rien)
    c=bpy.data.objects.new(nom or o.name,o.data);bpy.context.scene.collection.objects.link(c);c.location=pos;c.rotation_euler=rot if rot is not None else (0,0,rz);c.scale=(ech,)*3 if np.isscalar(ech) else ech;return c
class Tas:   # réunit plusieurs morceaux en un seul objet
    def __init__(s):s.V=[];s.F={};s.n=0
    def plus(s,V,Fs,pos=(0,0,0),rz=0.,M=None):
        V=np.asarray(V,float)
        if M is not None:V=V@np.asarray(M).T
        if rz:c,q=math.cos(rz),math.sin(rz);V=np.stack([V[:,0]*c-V[:,1]*q,V[:,0]*q+V[:,1]*c,V[:,2]],1)
        s.V.append(V+np.asarray(pos,float))
        for F in([Fs] if isinstance(Fs,np.ndarray) else Fs):
            if isinstance(F,np.ndarray):s.F.setdefault(F.shape[1],[]).append(F+s.n)
            else:
                for p in F:s.F.setdefault(len(p),[]).append(np.asarray(p)[None]+s.n)
        s.n+=len(V);return s
    def objet(s,nom,mt=None,lisse_=True,angle=.62):return objet(nom,np.concatenate(s.V),[np.concatenate(f) for f in s.F.values()],mt,lisse_,angle)
CUBE=(np.array([[a,b,c] for a in(-.5,.5) for b in(-.5,.5) for c in(-.5,.5)]),np.array([[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]]))
def pave(d,ch=0.):   # boîte aux arêtes cassées
    d=np.asarray(d,float)
    if not ch:return CUBE[0]*d,CUBE[1]
    from scipy.spatial import ConvexHull
    s=np.array([[a,b,c] for a in(-1,1) for b in(-1,1) for c in(-1,1)],float);P=np.concatenate([s*(d/2-np.array(e)*ch) for e in((0,1,1),(1,0,1),(1,1,0))]);F=[]
    for a in range(3):
        for g in(-1,1):b,c=[(1,2),(2,0),(0,1)][a];F.append([8*a+int(np.flatnonzero((s[:,a]==g)&(s[:,b]==x)&(s[:,c]==y))[0]) for x,y in((-1,-1),(1,-1),(1,1),(-1,1))][::g])
    for a,b in((0,1),(1,2),(2,0)):
        c=3-a-b
        for x in(-1,1):
            for y in(-1,1):i=[int(np.flatnonzero((s[:,a]==x)&(s[:,b]==y)&(s[:,c]==z))[0]) for z in(-1,1)];F.append([8*a+i[0],8*a+i[1],8*b+i[1],8*b+i[0]])
    T=np.array([[i,8+i,16+i] for i in range(8)]);return P,[np.array(F),T]
def tube(P,r,n=8,ferme=False):   # tube le long d'une ligne ; r : rayon ou liste de rayons
    P=np.asarray(P,float);m=len(P);r=np.broadcast_to(np.asarray(r,float),(m,));T=np.gradient(P,axis=0) if not ferme else np.roll(P,-1,0)-np.roll(P,1,0);T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9;u=np.cross(T[0],[0,0,1.]);u=u if np.linalg.norm(u)>.1 else np.cross(T[0],[1.,0,0]);U=[]
    for t in T:u=u-t*(u@t);u=u/(np.linalg.norm(u)+1e-9);U.append(u)
    U=np.array(U);W=np.cross(T,U);a=np.arange(n)/n*2*pi;V=(P[:,None]+r[:,None,None]*(np.cos(a)[None,:,None]*U[:,None]+np.sin(a)[None,:,None]*W[:,None])).reshape(-1,3);i,j=np.meshgrid(np.arange(m if ferme else m-1),np.arange(n),indexing='ij');q=lambda a,b:((a%m)*n+b%n).ravel();F=np.stack([q(i,j),q(i+1,j),q(i+1,j+1),q(i,j+1)],1);return V,([F] if ferme else [F,[list(range(n))[::-1],list(range((m-1)*n,m*n))]])
def balaye(P,prof,N):   # moulure : un profil (écart, saillie) poussé le long d'une ligne plane de normale N
    P=np.asarray(P,float);N=np.asarray(N,float);T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);E=np.cross(T,N);prof=np.asarray(prof,float);n=len(prof);m=len(P);V=(P[:,None]+E[:,None]*prof[None,:,:1]+N[None,None]*prof[None,:,1:]).reshape(-1,3);i,j=np.meshgrid(np.arange(m-1),np.arange(n),indexing='ij');q=lambda a,b:(a*n+b%n).ravel();return V,[np.stack([q(i,j),q(i+1,j),q(i+1,j+1),q(i,j+1)],1),[list(range(n)),list(range((m-1)*n,m*n))]]
def revolution(R,Z,nt):   # R(theta,z) tableau (len(Z), nt)
    a=np.arange(nt)/nt*2*pi;V=np.stack([R*np.cos(a),R*np.sin(a),np.repeat(np.asarray(Z)[:,None],nt,1)],-1).reshape(-1,3);i,j=np.meshgrid(np.arange(len(Z)-1),np.arange(nt),indexing='ij');q=lambda a,b:(a*nt+b%nt).ravel();return V,[np.stack([q(i,j),q(i,j+1),q(i+1,j+1),q(i+1,j)],1),[list(range((len(Z)-1)*nt,len(Z)*nt))]]
def ogive(x,z,a,h,z0):   # arc brisé : distance au bord, positive à l'intérieur ; a demi-largeur, h hauteur de la pointe au-dessus de z0
    R=(a*a+h*h)/(2*a);c=R-a;x=np.abs(x);return np.where(z<z0,a-x,R-np.hypot(x+c,np.maximum(z-z0,0)))
def arc(a,h,z0,n=14):   # la ligne du même arc
    R=(a*a+h*h)/(2*a);c=R-a;t=np.linspace(0,math.atan2(h,c),n);g=np.stack([-(R*np.cos(t)-c),z0+R*np.sin(t)],1);return np.concatenate([g,(g*[-1,1])[::-1][1:]])
def voute_z(x,a,h,z0):R=(a*a+h*h)/(2*a);c=R-a;return z0+np.sqrt(np.maximum(R*R-(np.abs(x)+c)**2,0))
def panneau(f,u0,u1,v0,v1,pas,ep,casse=None):   # mur découpé : plein là où f(u,v)>0 ; casse(u,v) retire des blocs. Dans le plan x,z, épaisseur selon y
    nu,nv=round((u1-u0)/pas),round((v1-v0)/pas);u=np.linspace(u0,u1,nu+1);v=np.linspace(v0,v1,nv+1);cu,cv=np.meshgrid((u[1:]+u[:-1])/2,(v[1:]+v[:-1])/2,indexing='ij');ok=f(cu,cv)>0;br=np.zeros_like(ok) if casse is None else casse(cu,cv)&ok;ok&=~br;P=np.stack(np.meshgrid(u,v,indexing='ij'),-1)
    def coins(m):q=np.zeros((nu+1,nv+1),int);[q.__setitem__((slice(a,nu+a),slice(b,nv+b)),q[a:nu+a,b:nv+b]+m) for a in(0,1) for b in(0,1)];return q
    bord=(coins(ok)>0)&(coins(~ok)>0)&(coins(br)==0);bord[[0,-1]]=False;bord[:,[0,-1]]=False;p=P[bord];p0=p.copy();e=pas*.05
    for _ in range(4):w=f(p[:,0],p[:,1]);g=np.stack([f(p[:,0]+e,p[:,1])-f(p[:,0]-e,p[:,1]),f(p[:,0],p[:,1]+e)-f(p[:,0],p[:,1]-e)],1)/(2*e);p=p-g*(w/np.maximum((g**2).sum(1),.2))[:,None]*.9
    l=np.linalg.norm(p-p0,axis=1,keepdims=True);P[bord]=p0+(p-p0)*np.minimum(1,pas*.75/np.maximum(l,1e-9));n=(nu+1)*(nv+1);I=np.arange(n).reshape(nu+1,nv+1);A,B_,C,E=I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:];F=[np.stack([A[ok],B_[ok],C[ok],E[ok]],1),np.stack([A[ok],E[ok],C[ok],B_[ok]],1)+n];K=np.pad(ok,1)
    for (da,db),(s,t) in {(-1,0):(A,E),(1,0):(C,B_),(0,-1):(B_,A),(0,1):(E,C)}.items():m=ok&~K[1+da:nu+1+da,1+db:nv+1+db];F.append(np.stack([s[m],t[m],t[m]+n,s[m]+n],1))
    V=np.concatenate([np.stack([P[...,0].ravel(),np.full(n,y),P[...,1].ravel()],1) for y in(-ep/2,ep/2)]);F=np.concatenate(F);u,i=np.unique(F,return_inverse=True);return V[u],i.reshape(F.shape)
def blocs(seuil,ch=.5,l=1.,seed=0):   # casse par blocs entiers de maçonnerie : seuil(u,v) entre 0 (intact) et 1 (arraché)
    def f(u,v):r=np.floor(v/ch);c=np.floor(u/l+(r%2)*.5);h=np.abs(np.sin(r*127.1+c*311.7+seed*17.3)*43758.5)%1;return seuil((c+.5-(r%2)*.5)*l,(r+.5)*ch)>.25+.5*h
    return f
def roche(seed,n=13,plat=(1,1,1)):   # éclat de pierre anguleux, taille ~1
    from scipy.spatial import ConvexHull
    g=np.random.default_rng(seed);p=g.uniform(-1,1,(n,3));p/=np.maximum(np.abs(p).max(1,keepdims=True),.55)*2;p*=np.array(plat);h=ConvexHull(p);return p,h.simplices.copy()
def fends(poly,g,jeu=.10):   # coupe une dalle en deux par une cassure irrégulière
    poly=np.asarray(poly);n=len(poly);l=np.linalg.norm(np.roll(poly,-1,0)-poly,axis=1);i,j=sorted(g.choice(n,2,False,l/l.sum()));pt=lambda k:poly[k]+(poly[(k+1)%n]-poly[k])*g.uniform(.25,.75);a,b=pt(i),pt(j);t=np.linspace(0,1,7)[1:-1,None];d=b-a;c=a+d*t+np.array([-d[1],d[0]])*g.normal(0,jeu,(5,1));return np.concatenate([[a],c,[b],poly[j+1:],poly[:i+1]]),np.concatenate([poly[i+1:j+1],[b],c[::-1],[a]])
def dalles(polys,g,tas,ep=.25,joint=.012,chant=.018,dz=.010,pente=.006):   # pose des dalles biseautées, un peu de travers
    for p in polys:
        n=len(p);c=p.mean(0);t=np.roll(p,-1,0)-np.roll(p,1,0);N=np.stack([t[:,1],-t[:,0]],1);N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
        if ((p-c)*N).sum()<0:N=-N
        z=g.normal(0,dz)+((p-c)@g.normal(0,pente,2));V=np.concatenate([np.c_[p-N*joint,z-ep],np.c_[p-N*joint,z-chant],np.c_[p-N*(joint+chant),z]]);k=np.arange(n);r=(k+1)%n;tas.plus(V,[np.concatenate([np.stack([k,r,r+n,k+n],1),np.stack([k+n,r+n,r+2*n,k+2*n],1)]),[list(range(2*n,3*n))]])
# ───────────────────────── noeuds écrits comme des formules, brume, matières
class Formule:
    def __init__(s,N,L):s.N,s.L=N,L
    def met(s,e,v):
        if isinstance(v,bpy.types.NodeSocket):s.L.new(v,e)
        elif v is not None:e.default_value=v
    def m(s,op,a,b=None,c=None,borne=False):n=s.N.new('ShaderNodeMath');n.operation=op;n.use_clamp=borne;[s.met(n.inputs[i],v) for i,v in enumerate((a,b,c))];return n.outputs[0]
    def v(s,op,a,b=None,k=None):n=s.N.new('ShaderNodeVectorMath');n.operation=op;s.met(n.inputs[0],a);s.met(n.inputs[1],b);s.met(n.inputs[3],k);return n.outputs[1 if op in('DOT_PRODUCT','LENGTH','DISTANCE') else 0]
    def rampe(s,x,a,b,c=0.,d=1.):n=s.N.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';[s.met(n.inputs[i],q) for i,q in enumerate((x,a,b,c,d))];return n.outputs[0]
    def xyz(s,v):n=s.N.new('ShaderNodeSeparateXYZ');s.L.new(v,n.inputs[0]);return n.outputs
    def vec(s,x,y,z):n=s.N.new('ShaderNodeCombineXYZ');[s.met(n.inputs[i],q) for i,q in enumerate((x,y,z))];return n.outputs[0]
    def mel(s,f,a,b,mode='MIX'):n=s.N.new('ShaderNodeMix');n.data_type='RGBA';n.blend_type=mode;s.met(n.inputs[0],f);[s.met(n.inputs[i],(*q,1) if isinstance(q,tuple) and len(q)==3 else q) for i,q in((6,a),(7,b))];return n.outputs[2]
    def bruit(s,v,ech,det=3.,rug=.5,w=None,dist=0.):
        n=s.N.new('ShaderNodeTexNoise');n.noise_dimensions='3D' if w is None else '4D';s.met(n.inputs['Vector'],v);s.met(n.inputs['Scale'],ech);s.met(n.inputs['Detail'],det);s.met(n.inputs['Roughness'],rug);s.met(n.inputs['Distortion'],dist)
        if w is not None:s.met(n.inputs['W'],w)
        return n.outputs[0]
    def coord(s,q='Object'):return s.N.new('ShaderNodeTexCoord').outputs[q]
    def tex(s,f,v,ech=1.,srgb=True,boite_=True):
        t=img(s.N,f,srgb);t.interpolation='Linear'
        if boite_:t.projection='BOX';t.projection_blend=.25
        s.L.new(s.v('MULTIPLY',v,(ech,)*3) if ech!=1 else v,t.inputs[0]);return t.outputs
    def val(s,nom,x):n=s.N.new('ShaderNodeValue');n.name=n.label=nom;n.outputs[0].default_value=x;return n.outputs[0]
def brume(nom,couleur,densite,bas=1.5,hbas=4.,plafond=.95,halos=()):
    """Brume sans volume, calculée dans les matières : aucun bruit, presque gratuite. halos : (nom, position, couleur, force, rayon mini, aplatissement vertical[, portée en m]) = lumière diffusée par la brume autour d'une source."""
    g=bpy.data.node_groups.new(nom,'ShaderNodeTree')
    for io in('INPUT','OUTPUT'):g.interface.new_socket('Shader',in_out=io,socket_type='NodeSocketShader')
    N,L=g.nodes,g.links;F=Formule(N,L);e=N.new('NodeGroupInput');s=N.new('NodeGroupOutput');lp=N.new('ShaderNodeLightPath').outputs;ge=N.new('ShaderNodeNewGeometry').outputs;P=ge['Position'];T=lp['Ray Length'];O=F.v('ADD',P,F.v('SCALE',ge['Incoming'],k=T));vu=F.m('MAXIMUM',lp['Is Camera Ray'],lp['Is Glossy Ray'])
    zm=F.m('MULTIPLY',F.m('ADD',F.xyz(P)[2],F.xyz(O)[2]),-.5/hbas);k=F.m('MULTIPLY',F.val('densite',densite),F.m('ADD',1.,F.m('MULTIPLY',F.m('MINIMUM',F.m('EXPONENT',zm),1.3),bas)));f=F.m('MULTIPLY',F.m('MINIMUM',F.m('SUBTRACT',1.,F.m('EXPONENT',F.m('MULTIPLY',F.m('MULTIPLY',k,T),-1.))),plafond),vu)
    em=N.new('ShaderNodeEmission');em.name='couleur';em.inputs[0].default_value=(*couleur,1);mx=N.new('ShaderNodeMixShader');L.new(f,mx.inputs[0]);L.new(e.outputs[0],mx.inputs[1]);L.new(em.outputs[0],mx.inputs[2]);r=mx.outputs[0]
    for n,pos,c,fo,rm,ap,*po in halos:   # somme exacte de la lumière diffusée le long du rayon par une source ponctuelle (étirée en hauteur)
        ec=(1,1,ap);co=N.new('ShaderNodeCombineXYZ');co.name=n+'.pos';[setattr(co.inputs[i],'default_value',pos[i]) for i in range(3)];o=F.v('MULTIPLY',F.v('SUBTRACT',co.outputs[0],O),ec);p=F.v('MULTIPLY',F.v('SUBTRACT',P,O),ec);t=F.v('LENGTH',p);b=F.m('DIVIDE',F.v('DOT_PRODUCT',o,p),t);h=F.m('SQRT',F.m('ADD',F.m('MAXIMUM',F.m('SUBTRACT',F.v('DOT_PRODUCT',o,o),F.m('MULTIPLY',b,b)),0.),rm*rm));i=F.m('DIVIDE',F.m('ADD',F.m('ARCTANGENT',F.m('DIVIDE',F.m('SUBTRACT',t,b),h)),F.m('ARCTANGENT',F.m('DIVIDE',b,h))),h)
        w=N.new('ShaderNodeEmission');w.inputs[0].default_value=(*c,1);i=F.m('MULTIPLY',i,F.rampe(h,po[0],0.)) if po else i;L.new(F.m('MULTIPLY',F.m('MULTIPLY',i,F.val(n,fo)),vu),w.inputs[1]);a=N.new('ShaderNodeAddShader');L.new(r,a.inputs[0]);L.new(w.outputs[0],a.inputs[1]);r=a.outputs[0]
    L.new(r,s.inputs[0]);return g
def embrume(m,g):   # ajoute la brume à n'importe quelle matière (aussi celles des personnages)
    if not m or not m.use_nodes or any(n.type=='GROUP' and n.node_tree and n.node_tree.name.startswith('brume') for n in m.node_tree.nodes):return m
    N,L=m.node_tree.nodes,m.node_tree.links;o=next((n for n in N if n.type=='OUTPUT_MATERIAL' and n.inputs[0].links),None)
    if o:q=N.new('ShaderNodeGroup');q.node_tree=g;L.new(o.inputs[0].links[0].from_socket,q.inputs[0]);L.new(q.outputs[0],o.inputs[0])
    return m
def m_pierre(nom,tex='pierre',ech=.3,teinte=(.42,.44,.48),force=1.,dist=.03,cendre=.5,frise=0.,macro=.07,rugueux=.86,hasard=True,humide=0.):
    """Pierre : texture projetée sur les trois faces, grandes taches, cendre posée sur ce qui regarde le ciel."""
    m,N,L,b=mat(nom,Roughness=rugueux,Specular_IOR_Level=.35);F=Formule(N,L);c=F.coord();p=c
    if hasard:p=F.v('ADD',c,F.v('SCALE',(3.1,5.7,0. if tex=='mur' else 2.3),k=N.new('ShaderNodeObjectInfo').outputs['Random']))
    t=F.tex(tex+'.jpg',p,ech);q=F.mel(1.,t[0],teinte,'MULTIPLY');ta=F.tex('pierre-h.jpg',p,macro,False)[0];q=F.mel(1.,q,F.vec(*[F.rampe(ta,.25,.8,.45,1.55)]*3),'MULTIPLY');h=F.tex(tex+'-h.jpg',p,ech,False)[0];n=relief(N,L,b,h,min(1,force),dist)
    if frise:fr=F.tex('frise.jpg',c,frise,False)[0];n=relief(N,L,b,fr,1.,.10,n);q=F.mel(1.,q,F.vec(*[F.rampe(fr,.0,.7,.55,1.15)]*3),'MULTIPLY')
    if cendre:k=F.rampe(F.m('ADD',F.xyz(N.new('ShaderNodeNewGeometry').outputs['Normal'])[2],F.m('MULTIPLY',F.m('SUBTRACT',ta,.5),.9)),.95-cendre*.55,1.05-cendre*.25);q=F.mel(k,q,(.13,.134,.145));L.new(F.m('ADD',F.m('MULTIPLY',k,.1),rugueux),b.inputs['Roughness'])
    L.new(q,b.inputs['Base Color']);return m
def m_cendre(nom='cendre',c=(.046,.048,.054)):
    m,N,L,b=mat(nom,Roughness=.97,Specular_IOR_Level=.1);F=Formule(N,L);p=F.coord();a=F.tex('pierre-h.jpg',p,.35,False)[0];d=F.tex('pierre-h.jpg',p,1.7,False)[0];L.new(F.mel(F.rampe(a,.3,.7),tuple(x*.45 for x in c),tuple(x*1.25 for x in c)),b.inputs['Base Color']);n=relief(N,L,b,a,.6,.06);relief(N,L,b,d,.7,.012,n);return m
def m_carte(nom,couleur,force,f_alpha,additif=True):   # carte transparente qui émet un peu : f_alpha(F,uv) donne l'opacité
    m,N,L,b=mat(nom);o=next(n for n in N if n.type=='OUTPUT_MATERIAL');N.remove(b);F=Formule(N,L);a=f_alpha(F,F.coord('UV'));e=N.new('ShaderNodeEmission');e.inputs[0].default_value=(*couleur,1);t=N.new('ShaderNodeBsdfTransparent');fo=F.val('force',force);vue=N.new('ShaderNodeLightPath').outputs['Is Camera Ray']
    if additif:x=N.new('ShaderNodeAddShader');L.new(F.m('MULTIPLY',F.m('MULTIPLY',a,fo),vue),e.inputs[1]);L.new(t.outputs[0],x.inputs[0]);L.new(e.outputs[0],x.inputs[1])
    else:x=N.new('ShaderNodeMixShader');L.new(fo,e.inputs[1]);L.new(F.m('MULTIPLY',a,vue),x.inputs[0]);L.new(t.outputs[0],x.inputs[1]);L.new(e.outputs[0],x.inputs[2])
    L.new(x.outputs[0],o.inputs[0]);return m
def carte(nom,V,mt):   # quatre coins (bas gauche, bas droite, haut droite, haut gauche) ; n'éclaire rien, n'ombre rien
    o=maille(nom,V,[[0,1,2,3]],[(0,0),(1,0),(1,1),(0,1)],mt,0,False);o.visible_shadow=o.visible_diffuse=o.visible_glossy=o.visible_transmission=False;return o
# ───────────────────────── ce que renvoie un décor
_FACE=[]   # cartes à tourner vers la caméra juste avant chaque image : (objet, axe fixe ou None)
def _tourne(*_):
    sc=bpy.context.scene;cam=sc.camera
    if cam is None:return
    C=cam.matrix_world.translation if cam.parent else cam.location
    for o,ax in _FACE:
        try:p=o.location
        except ReferenceError:continue
        v=(C-p)
        if ax is None:z=v.normalized();x=Vector((0,0,1)).cross(z).normalized();y=z.cross(x)
        else:y=-Vector(ax);x=y.cross(v).normalized();z=x.cross(y)
        r=o.get('rouli',0.);M=Matrix((x,y,z)).transposed()@Matrix.Rotation(r,3,'Z');o.rotation_mode='QUATERNION';o.rotation_quaternion=M.to_quaternion()
    sc.cycles.transparent_max_bounces=max(sc.cycles.transparent_max_bounces,24);sc.cycles.use_light_tree=sum(o.type=='LIGHT' and not o.hide_render for o in sc.objects)>6
def _branche():
    _FACE[:]=[q for q in _FACE if _vivant(q[0])]
    for h in(bpy.app.handlers.render_pre,):
        if _tourne not in h:h.append(_tourne)
def _vivant(o):
    try:o.name;return True
    except ReferenceError:return False
_ETAT={}   # décor courant, et objets animés créés au premier appel (cendres, faille…)
class Decor:
    """Repères + groupes d'objets. cache('voutes','porte') / montre(...) ; tranche(y0,y1) ne garde que ce qui est entre ces deux profondeurs ; hors_sol(lampe, …) empêche des lampes ajoutées par un plan de blanchir le sol ; embrume() étend la brume à tous les objets de la scène (à appeler après avoir créé les personnages)."""
    def __init__(s,nom):s.nom=nom;s.g={};s.brume=None;_branche();_ETAT.clear();_ETAT['decor']=s
    def groupe(s,nom):
        class G:
            def __enter__(q):q.a=set(bpy.data.objects.keys())
            def __exit__(q,*_):s.g.setdefault(nom,[]).extend(o for o in bpy.data.objects if o.name not in q.a)
        return G()
    def cache(s,*n,v=True):[o.__setattr__('hide_render',v) for k in n for o in s.g[k] if _vivant(o)]
    def montre(s,*n):s.cache(*n,v=False)
    def tranche(s,y0,y1,garde=('lumieres','ciel')):
        bpy.context.view_layer.update()
        for k,l in s.g.items():
            if k not in garde:
                for o in l:y=[(o.matrix_world@Vector(c)).y for c in o.bound_box];o.hide_render=max(y)<y0 or min(y)>y1
    def embrume(s):[embrume(m,s.brume) for m in bpy.data.materials if m.users and not m.name.startswith(('rai','nappe','ciel','souffle','halo'))]
    def hors_sol(s,*lampes,groupes=('sol','gradins')):   # ces lampes éclairent les personnages et l'architecture, mais plus le sol
        c=bpy.data.collections.get('hors sol') or bpy.data.collections.new('hors sol')
        for k in groupes:
            for o in s.g.get(k,[]):
                if o.type=='MESH' and o.name not in c.objects:c.objects.link(o)
        for e in c.collection_objects:e.light_linking.link_state='EXCLUDE'
        for l in lampes:l.light_linking.receiver_collection=c
    def halo(s,nom,force,pos=None):
        if nom in s.brume.nodes:
            s.brume.nodes[nom].outputs[0].default_value=force
            if pos is not None:[setattr(s.brume.nodes[nom+'.pos'].inputs[i],'default_value',pos[i]) for i in range(3)]
# ───────────────────────── la salle
FROID=(.62,.77,1.);BRAISE=(1.,.34,.07);OR=(1.,.60,.22)
XP=7.6;ALLEE=3.2;YP=-30.;YT=30.   # axe des piliers, demi-allée, mur de la porte, mur du trône
SOLEIL=Vector((-.40,-.40,-.82)).normalized()
def _pilier():
    nt=176;a=np.arange(nt)/nt*2*pi;fut=np.full(nt,.70)
    for k in range(8):
        d=(a-k*pi/4+pi)%(2*pi)-pi;rs=.24 if k%2==0 else .17;c=.72;s_=c*np.sin(d);m=(np.abs(s_)<rs)&(np.cos(d)>0);fut[m]=np.maximum(fut[m],(c*np.cos(d)+np.sqrt(np.maximum(rs*rs-s_*s_,0)))[m])
    octo=lambda r:r*math.cos(pi/8)/np.cos((a+pi/8)%(pi/4)-pi/8);rond=lambda r:np.full(nt,r);fr=np.asarray(Image.open(TEX+'frise.jpg')).astype(float)/255;Z=[];R=[]
    def n(z,r):Z.append(z);R.append(r)
    for z,r in((-.3,1.28),(.75,1.28),(.80,1.20),(.95,1.20)):n(z,octo(r))
    for t in np.linspace(0,1,7):n(.95+t*.22,rond(1.03+.09*math.sin(t*pi)))
    for t in np.linspace(0,1,58):   # tambour sculpté : lancettes et quatre-feuilles
        u=(a/(2*pi)*1024).astype(int)%1024;v=int((1-t)*1023);n(1.2+t*2.3,.94+.11*flou_(fr[v],1.)[u])
    for t in np.linspace(0,1,9):n(3.5+t*.30,rond(.98+.15*math.sin(t*pi)*(1 if t<.5 else .8)))
    n(3.82,fut);n(6.,fut)
    for zc in(9.3,):
        for t in np.linspace(0,1,9):n(zc+t*.34,fut*(1+.13*math.sin(t*pi)))
    for t in np.linspace(0,1,12):n(7.3+t*.9,None) if 0 else None
    n(13.3,fut)
    for t in np.linspace(0,1,7):n(13.35+t*.16,rond(.96+.10*math.sin(t*pi)))
    for t in np.linspace(0,1,22):n(13.55+t*1.1,(.92+.48*t**2.2)*(1+.085*np.cos(12*a+(t>.5)*pi)*math.sin(min(1,t*1.15)*pi)**.7+.05*np.cos(24*a)*math.sin(t*pi)))
    for z,r in((14.7,1.50),(15.05,1.50),(15.1,1.36),(15.3,1.36)):n(z,octo(r))
    return revolution(np.array(R),Z,nt)
def _gardien(tete=True):   # chevalier en robe, adossé au pilier, mains sur l'épée ; 5 m, regarde vers -y
    T=Tas();nz,nt=90,96;z=np.linspace(0,1,nz);a=np.arange(nt)/nt*2*pi;X=np.interp(z,[0,.06,.35,.58,.72,.82,.90,.955,1],[.80,.74,.60,.52,.60,.76,.74,.42,.26]);Y=np.interp(z,[0,.3,.6,.8,.95,1],[.52,.44,.40,.42,.34,.24])
    am=np.interp(z,[0,.5,.62,1],[.085,.05,.012,.02])[:,None];pl=np.abs(np.sin(a*7+.8*np.sin(z*3)[:,None]+.5*np.sin(a*3)))**.7;R=1/np.sqrt((np.cos(a)/X[:,None])**2+(np.sin(a)/Y[:,None])**2)*(1-am*1.6+am*2.4*pl);V,F=revolution(R,z*4.05,nt);T.plus(V,F)
    if tete:   # capuche au visage vide
        nz=34;t=np.linspace(0,1,nz);r=np.interp(t,[0,.15,.45,.75,.92,1],[.36,.38,.35,.27,.13,.02])[:,None];d=(a+pi/2+pi)%(2*pi)-pi;creux=np.exp(-(d/.55)**4)*np.interp(t,[0,.10,.2,.62,.74,1],[0,.4,1,1,0,0])[:,None];R=r*(1+.10*np.exp(-((np.abs(d)-.72)/.16)**2)*(creux.max(1,keepdims=True)>.3))*(1-.62*creux);V,F=revolution(np.broadcast_to(R,(nz,nt)).copy(),3.88+t*.98,nt);V[:,1]-=.06;T.plus(V,F)
    for s in(-1,1):   # manches et mains
        P=np.array([[.66,0,3.45],[.80,-.10,3.0],[.72,-.34,2.66],[.42,-.58,2.62],[.10,-.66,2.72]])*[s,1,1];q=np.linspace(0,4,18);P=np.stack([np.interp(q,range(5),P[:,k]) for k in range(3)],1);P=flou_(P,(1.2,0),mode='nearest');T.plus(*tube(P,np.interp(q,[0,1,2,3.2,3.4,4],[.24,.23,.24,.27,.12,.11]),12))
    for d,c in(((.20,.10,2.55),(0,-.72,1.20)),((.86,.14,.14),(0,-.72,2.36)),((.11,.11,.42),(0,-.72,2.62)),((.24,.20,.20),(0,-.72,2.88))):V,F=pave(d,.03);T.plus(V,F,c)
    V,F=revolution(np.array([[.12]*8,[.60]*8,[.98]*8,[1.0]*8]),[-1.1,-.55,-.2,0],8);T.plus(V,F);return T
def _chaine(T,p0,p1,mou,l=.34):   # grosse chaîne qui pend entre deux points
    p0,p1=np.array(p0,float),np.array(p1,float);t=np.linspace(0,1,120);P=p0+(p1-p0)*t[:,None];P[:,2]-=4*mou*t*(1-t);s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]);n=max(2,int(s[-1]/(l*.74)));Q=np.stack([np.interp((np.arange(n)+.5)/n*s[-1],s,P[:,k]) for k in range(3)],1);a=np.linspace(0,2*pi,12,endpoint=False);base=np.stack([np.cos(a)*l*.30,np.zeros(12),np.sin(a)*l*.5+np.sign(np.sin(a))*l*.05],1);V0,F0=tube(base,l*.085,5,True)
    for i,q in enumerate(Q):
        d=(Q[min(i+1,n-1)]-Q[max(i-1,0)]);d/=np.linalg.norm(d)+1e-9;x=np.cross(d,[.3,1,.1]);x/=np.linalg.norm(x);y=np.cross(d,x);c,s_=(1,0) if i%2 else (0,1);T.plus(V0,F0,q,M=np.stack([x*c+y*s_,y*c-x*s_,d],1))
def _gravats(types,pts,g,t0,t1,mt=None,enfonce=.25):   # éclats posés au sol ; beaucoup d'objets, un seul maillage chacun
    for x,y,z in pts:e=t0*(t1/t0)**(g.random()**2.2);o=copie(types[g.integers(len(types))],(x,y,z+e*(.5-enfonce)*.6),rot=tuple(g.uniform(0,2*pi,3)),ech=(e,e*g.uniform(.6,1),e*g.uniform(.5,.9)),nom='gravat')
def _feu(pos,T,g):   # vasque de fer, braises mourantes
    a=np.array;V,F=revolution(np.stack([np.full(20,r) for r in(.10,.30,.52,.60,.62,.55,.50,.30,.02)]),[0,.05,.20,.38,.44,.44,.34,.26,.24],20);T.plus(V,F,a(pos)+[0,0,.95])
    for k in range(3):q=k*2*pi/3+.4;T.plus(*tube([[math.cos(q)*.62,math.sin(q)*.62,0],[math.cos(q)*.30,math.sin(q)*.30,.55],[math.cos(q)*.50,math.sin(q)*.50,1.12],[math.cos(q)*.74,math.sin(q)*.74,1.52]],[.05,.04,.04,.015],6),a(pos))
def m_braises(nom='braises',force=6.):
    m,N,L,b=mat(nom,Base_Color=(.02,.018,.017),Roughness=1.);F=Formule(N,L);p=F.coord();k=F.m('POWER',F.rampe(F.bruit(p,7.,4.,.65),.47,.72),1.6);L.new(F.mel(k,(.55,.05,.005),(1.,.42,.09)),b.inputs['Emission Color']);L.new(F.m('MULTIPLY',k,F.val('force',force)),b.inputs['Emission Strength']);return m
def salle(porte=0.,feux=1.,ruine=7,sieges=True):
    """Salle immense sous la Faille. x=0 : allée ; porte en y=-30, trône en y=+25. porte : 0 fermée … 1 ouverte (les battants s'ouvrent vers l'extérieur, la lumière de la Faille entre). feux : force des braises des vasques.
    Renvoie un Decor : .trone .trone_pied .devant_trone .statues .porte(dict) .vasques ; .regle_porte(k) .regle_feux(f) .derive(t) .sans_vasque(pos,r=2.5) ; groupes : sol, gradins, piliers, gardiens, murs, voutes, fond, porte, trone, bas_cotes, gravats, chaines, bannieres, rais, nappes, lumieres, ciel."""
    fabrique_textures();d=Decor('salle');g=np.random.default_rng(ruine)
    d.brume=br=brume('brume salle',(.026,.034,.048),.0125,1.1,5.,.93,(('fenetre',(0,33,16),(.60,.76,1.),.36,2.0,.8),('seuil',(0,-34,3),BRAISE,0.,.6,.5,5.)))
    MUR=embrume(m_pierre('mur','mur',.25,(.44,.46,.50),1.,.05,.35,macro=.045),br);PI=embrume(m_pierre('pilier','pierre',.42,(.46,.475,.50),1.,.035,.5),br);DA=embrume(m_pierre('dalle','pierre',.37,(.095,.101,.115),1.,.022,.15,macro=.09,rugueux=.46),br);NOIRE=embrume(m_pierre('basalte','pierre',.5,(.20,.205,.22),1.,.03,.42,rugueux=.55),br);FR=embrume(m_pierre('frise','pierre',.42,(.44,.455,.48),.8,.03,.4,frise=.27),br);CE=embrume(m_cendre(),br)
    m,N,L,b=mat('fer',Base_Color=(.05,.045,.042),Metallic=.85,Roughness=.62);F=Formule(N,L);L.new(F.mel(F.rampe(F.tex('pierre-h.jpg',F.coord(),.9,False)[0],.4,.7),(.055,.052,.05),(.11,.060,.035)),b.inputs['Base Color']);FER=embrume(m,br)
    POLI=m_pierre('basalte poli','pierre',.5,(.095,.099,.112),.7,.014,.10,macro=.09,rugueux=.3);N,L=POLI.node_tree.nodes,POLI.node_tree.links;b=N['Principled BSDF'];F=Formule(N,L);a=F.tex('pierre-h.jpg',F.coord(),.17,False)[0];L.new(F.rampe(a,.25,.75,.13,.50),b.inputs['Roughness']);b.inputs['Specular IOR Level'].default_value=.5;POLI=embrume(POLI,br)
    TY=[]
    with d.groupe('types'):
        for k in range(7):V,F_=roche(ruine*10+k,12+k,(1,.8,.62));o=objet('roche',V,F_,PI,False);o.hide_render=True;TY.append(o)
    # — sol : dalles posées une à une, fendues, et cendre accumulée
    with d.groupe('sol'):
        T=Tas();A=Tas();pas=1.25
        for i in range(-9,9):
            for j in range(int(60/pas)):
                x0,x1=i*pas,(i+1)*pas;y0=YP+(j+(.5 if i%2 else 0))*pas;y1=y0+pas
                if x1<-11.2 or x0>11.2:continue
                if -ALLEE-.1<(x0+x1)/2<ALLEE+.1:continue
                P=[np.array([[x0,y0],[x1,y0],[x1,y1],[x0,y1]])]
                if g.random()<.20:P=list(fends(P[0],g))
                dalles(P,g,T)
        lg=ALLEE*2/3
        for j in range(int(60/1.9)+1):   # l'allée : grandes dalles plus sombres
            for i in range(3):
                y0=YP+j*1.9+(.95 if i==1 else 0)-.6;x0=-ALLEE+i*lg;P=[np.array([[x0,y0],[x0+lg,y0],[x0+lg,y0+1.9],[x0,y0+1.9]])]
                if g.random()<.42:
                    P=list(fends(P[0],g))
                    if g.random()<.6:P=[P[0]]+list(fends(P[1],g,.14))
                dalles(P,g,A,dz=.014,pente=.010)
        d.dalles=[T.objet('dalles',DA),A.objet('dalles allee',POLI)];boite('dessous',(0,0,-.35),(24,62,.1),NOIRE)
        n=_nuage(256,2.6,301);n2=_nuage(256,1.7,302);xs=np.arange(-11,11.01,.2);ys=np.arange(YP,YT+.01,.25);X,Y=np.meshgrid(xs,ys,indexing='ij');q=lambda t,e:t[((Y/e*256).astype(int))%256,((X/e*256).astype(int))%256]
        bord=np.minimum.reduce([np.abs(np.abs(X)-ALLEE)*1.1,np.abs(np.abs(X)-11)*1.,np.hypot(np.abs(X)-XP,(Y-YP+3)%6-3)-1.1]);Z=-.215+.26*q(n,17.)+.075*q(n2,7.)+.27*np.exp(-np.maximum(bord,0)/.50)*q(n,9.)*1.6-.03*np.exp(-(X/1.6)**2);Z=flou_(Z,.8)
        i,j=np.meshgrid(np.arange(len(xs)-1),np.arange(len(ys)-1),indexing='ij');k=lambda a,b:(a*len(ys)+b).ravel();d.cendre=objet('cendre au sol',np.stack([X,Y,Z],-1).reshape(-1,3),np.stack([k(i,j),k(i+1,j),k(i+1,j+1),k(i,j+1)],1),CE,True,None)
    # — gradins et places des cent chevaliers
    d.statues=[];ys=np.linspace(-24.4,17.6,25)
    for s in(-1,1):
        for x,z in((ALLEE+.95,.45),(ALLEE+2.55,1.10)):d.statues+=[(Vector((s*x,y,z)),-s*pi/2) for y in ys]
    with d.groupe('gradins'):
        T=Tas()
        for s in(-1,1):
            for x0,x1,z in((ALLEE,ALLEE+1.62,.45),(ALLEE+1.62,ALLEE+3.15,1.10)):
                y=-25.6
                while y<18.6:l=min(g.uniform(1.5,2.6),18.7-y);V,F_=pave((x1-x0-.02,l-.025,z),.04);T.plus(V+g.normal(0,.006,V.shape),F_,(s*(x0+x1)/2+g.normal(0,.012),y+l/2,z/2+g.normal(0,.008)));y+=l
        T.objet('gradins',NOIRE)
        if sieges:
            T=Tas();dos_=[panneau(lambda u,v:np.minimum(np.minimum(.46-np.abs(u),(2.25-.10*k-v)*.38-np.abs(u)+.02),-np.maximum(np.where(v>.9,ogive(u,v,.17,.34,1.28),-1),.085-np.hypot(u,v-1.83+.05*k))),-.5,.5,0,2.3,.05,.15) for k in(0,1)]
            for p,c in d.statues:   # stalles de pierre : assise à 50 cm, dossier en ogive
                s=-np.sign(p.x);V,F_=pave((.56,.90,.50),.03);T.plus(V,F_,(p.x-s*.20,p.y,p.z+.25));V,F_=dos_[int(g.random()<.5)];T.plus(V,F_,(p.x-s*.52,p.y,p.z),pi/2+g.normal(0,.015))
            T.objet('sieges',NOIRE,False)
    # — piliers, gardiens sculptés
    yp=[YP+6*k for k in range(11)]
    with d.groupe('piliers'):
        V,F_=_pilier();o=objet('pilier',V,F_,PI,True,.7)
        for s in(-1,1):
            for k,y in enumerate(yp):copie(o,(s*XP,y,0),g.integers(8)*pi/4)
        bpy.data.objects.remove(o)
    with d.groupe('gardiens'):
        G=[_gardien(t).objet('gardien',PI,True,.9) for t in(True,False)]
        for s in(-1,1):
            for k,y in enumerate(yp[1:-1]):
                if g.random()>.13:copie(G[int(g.random()<.16)],(s*(XP-.98),y,4.9),-s*pi/2+g.normal(0,.02))
        for o in G:bpy.data.objects.remove(o)
    # — murs de la nef : arcades, petite galerie, hautes fenêtres ; et ce qui s'est écroulé
    ouvertes={1:(2,4,5,7),-1:(1,3,4,6,8)};ecroule={1:(7,),-1:(3,4)}
    fen=lambda u,v:np.where(v>14.55,ogive(u,v,1.45,2.9,17.9),-1)
    def nef(u,v):return np.minimum.reduce([ogive(u,v,3.02,9.6,15.),-ogive(u,v,2.05,3.4,8.1),-np.where(v>14.55,ogive(u,v,1.45,2.9,17.9),-(14.55-v))])
    def grille(u,v):r=np.hypot(u,v-18.7);l=[ogive(u-s*.72,v,.60,1.0,16.9) for s in(-1,1)];return np.where(fen(u,v)>-.1,-np.maximum.reduce([*l,.50-r,np.where(v<14.9,-1,-1)]),-1)
    with d.groupe('murs'):
        gr=objet('grille',*panneau(grille,-1.5,1.5,14.5,21.,.10,.22),FR,False);gal=objet('galerie',*panneau(lambda u,v:-ogive((u+3)%.75-.375,v,.27,.42,12.95),-3,3,12.1,13.9,.09,.22),PI,False);T=Tas()
        for z,e in((11.75,.16),(14.05,.20)):T.plus(*balaye([[-3,0,z],[0,0,z],[3,0,z]],[(-.13,0),(-.10,-e),(.02,-e-.06),(.10,-e*.5),(.14,0)],(0,1,0)))
        T.plus(*balaye(np.insert(arc(2.05,3.4,8.1),1,0,1)*[1,0,1]+[0,-.55,0],[(0,0),(.05,-.16),(.20,-.20),(.28,-.10),(.42,-.16),(.50,0)],(0,1,0)));T.plus(*balaye(np.insert(arc(1.45,2.9,17.9),1,0,1)*[1,0,1]+[0,-.45,0],[(0,0),(.04,-.12),(.18,-.14),(.26,0)],(0,1,0)));mou=T.objet('moulures',PI,True,.5)
        for s in(-1,1):
            for k in range(10):
                y=YP+3+6*k;r=s*pi/2;c=None
                if k in ecroule[s]:z0=16.4 if k!=4 else 13.2;c=blocs(lambda u,v,z0=z0:np.clip((v-z0+.9*np.sin(u*1.1+k))/2.2,0,1),.5,1.,k)
                copie(objet('mur nef',*panneau(nef,-3,3,7.5,24.75,.25,1.0,c),MUR,False),(s*XP,y,0),-r);bpy.data.objects.remove(bpy.data.objects['mur nef'])
                copie(mou,(s*XP,y,0),-r if s>0 else pi/2);copie(gal,(s*(XP-.50),y,0),r)
                if k not in ecroule[s] and g.random()<.75:copie(gr,(s*XP,y,0),r)
                if k not in ouvertes[s] and k not in ecroule[s]:
                    v=carte('vitrail',[(s*(XP+.1),y-1.6,14.3),(s*(XP+.1),y+1.6,14.3),(s*(XP+.1),y+1.6,21),(s*(XP+.1),y-1.6,21)],embrume(mat('verre mort',Base_Color=(.02,.025,.03),Roughness=.3)[0],br) if 'verre mort' not in bpy.data.materials else bpy.data.materials['verre mort']);v.visible_shadow=True
        for o in(gr,gal,mou):bpy.data.objects.remove(o)
    # — voûtes : nervures entières, remplissage crevé
    troue={2:.25,4:1.,5:.9,7:.6}
    with d.groupe('voutes'):
        T=Tas();prof=[(-.34,.24),(-.34,-.10),(-.16,-.30),(0,-.38),(.16,-.30),(.34,-.10),(.34,.24)];x=np.linspace(-XP,XP,45);pr=[(-.30,-.34),(.06,-.34),(.30,-.20),(.44,0),(.30,.20),(.06,.34),(-.30,.34)]
        for k,y in enumerate(yp):T.plus(*balaye(np.stack([x,np.full(45,y),voute_z(x,XP,9.7,15.)-.15],1)[::-1],[(-a,b) for a,b in pr],(0,1,0)))
        for k in range(10):
            if k==4:continue
            for s in(-1,1):t=np.linspace(-1,1,45);P=np.stack([t*XP,(YP+3+6*k)+s*t*3.,np.maximum(voute_z(t*XP,XP,9.7,15.),voute_z(t*3.,3.,9.6,15.))-.12],1);n=np.cross([XP,s*3.,0],[0,0,1.]);T.plus(*balaye(P[::-1],[(-a*.7,b*.7) for a,b in pr],n/np.linalg.norm(n)))
        T.objet('nervures',PI,True,.6);T=Tas()
        for k in range(10):
            xs=np.linspace(-XP,XP,49);ys_=np.linspace(-3,3,21);X,Y=np.meshgrid(xs,ys_,indexing='ij');Z=np.maximum(voute_z(X,XP,9.7,15.),voute_z(Y,3.,9.6,15.))+.12;cx,cy=(X[1:,1:]+X[:-1,:-1])/2,(Y[1:,1:]+Y[:-1,:-1])/2;ok=np.ones(cx.shape,bool)
            if k in troue:c=(g.uniform(-2,2),g.uniform(-.8,.8));r=np.hypot((cx-c[0])/5.6,(cy-c[1])/3.1)+.35*(np.abs(np.sin(np.floor(cx/.6)*12.9+np.floor(cy/.45)*78.2+k)*43758.5)%1-.5);ok=r>troue[k]
            n=X.size;V=np.concatenate([np.stack([X,Y+YP+3+6*k,Z],-1).reshape(-1,3),np.stack([X*1.01,Y+YP+3+6*k,Z+.38],-1).reshape(-1,3)]);I=np.arange(n).reshape(X.shape);Q=[I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]];F_=[np.stack([q[ok] for q in Q],1),np.stack([q[ok] for q in Q[::-1]],1)+n];K=np.pad(ok,1,constant_values=True)
            for (da,db),(s,t) in {(-1,0):(3,0),(1,0):(1,2),(0,-1):(0,1),(0,1):(2,3)}.items():m_=ok&~K[1+da:49+da,1+db:21+db];F_.append(np.stack([Q[s][m_],Q[t][m_],Q[t][m_]+n,Q[s][m_]+n],1))
            T.plus(V,np.concatenate(F_))
        T.objet('remplissage',MUR,True,.5)
    # — bas-côtés
    with d.groupe('bas_cotes'):
        for s in(-1,1):
            w=objet('mur',*panneau(lambda u,v:-np.where(v>3.2,ogive((u%6)-3,v,.55,1.3,7.2),-1),-30,30,0,12,.25,.8),MUR,False);w.rotation_euler[2]=pi/2;w.location=(s*11.3,0,0);boite('plafond',(s*9.5,0,12.1),(4.2,60,.4),MUR)
            T=Tas();[T.plus(*balaye(np.stack([np.linspace(-1.7,1.7,15),np.full(15,y),voute_z(np.linspace(-1.7,1.7,15),1.7,2.6,9.2)],1)[::-1],[(-a*.8,b*.8) for a,b in pr],(0,1,0)),(s*9.4,0,0)) for y in yp];T.objet('arcs',PI,True,.6)
    # — mur du fond : la grande fenêtre brisée
    def remplage(u,v):
        r=np.hypot(u,v-15.9);t=np.arctan2(v-15.9,u);l=[np.abs(r-3.25)*-1+.17,np.abs(r-1.)*-1+.13];n=12;a=(t+pi/n)%(2*pi/n)-pi/n;l.append(np.where((r>1)&(r<3.25),.085-np.abs(r*np.sin(a)),-1));pr_=(t%(2*pi/n))-pi/n;l.append(.075-np.abs(np.hypot(r*np.cos(pr_)-2.62,r*np.sin(pr_))-.50))
        b_=-np.maximum.reduce([ogive(u-c,v,.98,1.7,10.4) for c in(-3.45,-1.15,1.15,3.45)]);l.append(np.where(v<12.95,np.minimum(b_,12.95-v),-1));l.append(np.where(r>3.25,np.minimum(r-3.25,.9-np.abs(np.hypot(np.abs(u)-3.5,v-13.6)-.9)*3),-1)*.0-1);l.append(np.where((v>12.9)&(r>3.2),np.maximum(.10-np.abs(np.abs(u)-3.9+(v-13)*.12),.10-np.abs(v-13.9)),-1));return np.minimum(np.maximum.reduce(l),ogive(u,v,4.75,8.6,13.6)+.25)
    with d.groupe('fond'):
        V,F_=panneau(lambda u,v:np.minimum(-np.where(v>7.4,ogive(u,v,4.65,8.6,13.6),-(7.4-v)),ogive(u,v,XP+.2,9.9,15.)),-7.8,7.8,0,24.8,.2,1.5);o=objet('mur du fond',V,F_,MUR,False);o.location=(0,YT+.6,0)
        cas=blocs(lambda u,v:np.clip(1.25-np.hypot((u+2.6)/2.6,(v-17.9)/2.9),0,1)+np.clip(1.15-np.hypot((u-1.6)/1.3,(v-9.6)/2.6),0,1),.45,.6,3);V,F_=panneau(remplage,-4.8,4.8,7.3,22.4,.085,.42,cas);o=objet('remplage',V,F_,PI,False);o.location=(0,YT+.45,0);T=Tas()
        for e,y in((0,-.20),(.42,-.42),(.95,-.58)):T.plus(*balaye(np.insert(arc(4.65+e,8.6+e,13.6,20),1,YT+.1+y,1),[(0,.3),(.0,0),(.10,-.14),(.26,-.14),(.36,0),(.36,.3)],(0,1,0)))
        for s in(-1,1):
            for e,y in((0,-.20),(.42,-.42),(.95,-.58)):T.plus(*tube([[s*(4.83+e),YT+.1+y,7.2],[s*(4.83+e),YT+.1+y,13.7]],.16,10))
        T.plus(*balaye([[-XP,YT-.1,7.2],[0,YT-.1,7.2],[XP,YT-.1,7.2]],[(-.2,0),(-.16,-.3),(.06,-.42),(.14,-.2),(.2,0)],(0,1,0)));T.objet('cadre',PI,True,.5);o=objet('soubassement',*panneau(lambda u,v:np.ones_like(u),-6.3,6.3,2.2,6.8,.5,.2),FR,False);o.location=(0,YT-.22,0)
        for s in(-1,1):boite('mur',(s*9.6,YT+.3,6),(4.2,1,12.4),MUR)
    # — trône : marches, siège de pierre, dossier percé de la Fente et des sept braises
    with d.groupe('trone'):
        T=Tas();H=7
        for k in range(H):
            w=5.9-k*.42;y0=19.6+k*.46;x=-w
            while x<w-.05:l=min(g.uniform(1.3,2.4),w-x);V,F_=pave((l-.02,YT-y0,.30),.03);T.plus(V,F_,(x+l/2,(y0+YT)/2,.15+k*.28+g.normal(0,.004)));x+=l
        z0=H*.28+.02;yt=25.2;T.objet('marches',NOIRE);T=Tas()
        for dd,c in(((3.9,3.3,.45),(0,yt+.3,z0+.22)),((3.3,2.7,1.15),(0,yt+.4,z0+1.0)),((.62,2.5,1.25),(-1.52,yt+.25,z0+2.1)),((.62,2.5,1.25),(1.52,yt+.25,z0+2.1)),((.80,.8,.30),(-1.52,yt-.85,z0+2.85)),((.80,.8,.30),(1.52,yt-.85,z0+2.85)),((4.6,.9,1.2),(0,yt+1.95,z0+.6))):V,F_=pave(dd,.06);T.plus(V,F_,c)
        T.objet('siege du trone',NOIRE,False)
        def dos(u,v):t=[.20-np.hypot(u-math.cos(q)*1.02,v-z0-6.35-math.sin(q)*1.18) for q in(-pi*.10+k*pi*1.2/6 for k in range(7))];fente=.26*(1-np.abs(v-z0-6.1)/1.75)-np.abs(u);return np.minimum(ogive(u,v,1.95,3.3,z0+5.9),-np.maximum.reduce([*t,fente]))
        o=objet('dossier',*panneau(dos,-2,2,z0+1.,z0+9.3,.07,.55),NOIRE,False);o.location=(0,yt+1.85,0);T=Tas();T.plus(*balaye(np.insert(arc(1.95,3.3,z0+5.9,16),1,yt+1.55,1),[(-.05,.3),(-.02,-.12),(.14,-.18),(.24,0),(.24,.5)],(0,1,0)))
        for s in(-1,1):
            for x,h in((2.12,10.6),(2.62,7.9),(3.08,5.6)):   # pinacles
                V,F_=pave((.34,.34,h-1.6),.05);T.plus(V,F_,(s*x,yt+1.9,z0+(h-1.6)/2));V,F_=revolution(np.array([[.27]*8,[.27]*8,[.17]*8,[.02]*8]),[0,.14,.2,1.7],8);T.plus(V,F_,(s*x,yt+1.9,z0+h-1.6))
        T.objet('pinacles',PI,True,.5);d.trone=Vector((0,yt-.1,z0+1.57));d.trone_pied=Vector((0,yt-1.25,z0));d.devant_trone=Vector((0,17.,0))
    # — la porte
    W,P0,HP=3.3,7.6,4.6;yd=YP-.45
    with d.groupe('porte'):
        V,F_=panneau(lambda u,v:np.minimum(-ogive(u,v,W,HP,P0),ogive(u,v,XP+.2,9.9,15.)),-7.8,7.8,0,24.8,.2,1.3);o=objet('mur de la porte',V,F_,MUR,False);o.location=(0,YP-.3,0);T=Tas();prm=[(0,-.35),(0,0),(.08,.14),(.24,.18),(.34,.04),(.42,.0),(.42,-.35)]
        for e,y in((0,0.),(.46,.28),(.98,.56),(1.55,.80)):
            T.plus(*balaye(np.insert(arc(W+e,HP+e*1.1,P0,22),1,YP+.35+y,1),prm,(0,1,0)))
            for s in(-1,1):V,F_=revolution(np.array([[.30]*12,[.30]*12,[.20]*12,[.20]*12,[.31]*12,[.31]*12]),[0,.5,.62,P0-.55,P0-.15,P0+.02],12);T.plus(V,F_,(s*(W+e+.2),YP+.35+y,0))
        T.objet('portail',PI,True,.5)
        for s in(-1,1):boite('mur',(s*9.6,YP-.3,6),(4.2,1,12.4),MUR);o=objet('soubassement',*panneau(lambda u,v:np.ones_like(u),-1.05,1.05,1.2,6.,.5,.2),FR,False);o.location=(s*6.35,YP+.46,0)
        im=np.asarray(Image.open(TEX+'battant.jpg')).astype(float)/255;nu,nv=84,300;u=np.linspace(.02,W-.02,nu);v=np.linspace(.03,P0+HP-.1,nv);U,Z=np.meshgrid(u,v,indexing='ij');lim=(W*W+HP*HP)/(2*W);top=P0+np.sqrt(np.maximum(lim*lim-(U+lim-W)**2,0))-.05;Zb=np.minimum(Z,top);h=im[((1-np.clip(Zb/(P0+HP),0,1))*1023).astype(int),((U/W)*383).astype(int)];cadre_=ss(.34,.28,top-Zb)*.9;h=np.maximum(h*(top-Zb>.02),cadre_);V=np.stack([U,.10+.13*h,Zb],-1).reshape(-1,3);I=np.arange(nu*nv).reshape(nu,nv);F_=np.stack([q.ravel() for q in(I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1])],1);ok=~(np.ptp(Zb.ravel()[F_],axis=1)<1e-4);F_=F_[ok]
        m,N,L,b=mat('bois de fer',Roughness=.5,Metallic=.55,Specular_IOR_Level=.5);F=Formule(N,L);c=F.coord();a=F.tex('pierre-h.jpg',c,.45,False)[0];f=F.tex('pierre-h.jpg',F.v('MULTIPLY',c,(2.4,2.4,.25)),1.,False)[0];yy_=F.rampe(F.xyz(c)[1],.11,.20);q=F.mel(F.rampe(a,.35,.72),(.030,.027,.026),(.085,.058,.042));L.new(F.mel(F.m('MULTIPLY',yy_,F.rampe(f,.3,.6)),q,(.20,.18,.16)),b.inputs['Base Color']);L.new(F.rampe(a,.3,.7,.38,.75),b.inputs['Roughness']);n=relief(N,L,b,f,.7,.02);relief(N,L,b,a,.6,.02,n);BF=embrume(m,br);d._battants=[]
        for s in(-1,1):   # s=1 : battant droit ; charnière en x=s*W
            o=objet('battant',(V-[W,0,0])*[1 if s>0 else -1,1,1]*[-1,1,1]*[-1,1,1],F_ if s<0 else F_[:,::-1],BF,True,.8);T=Tas();T.plus(*pave((W-.04,.20,P0+.02),0),(-s*W/2,0,P0/2));o2=objet('ame du battant',*panneau(lambda a_,b_:ogive(a_,b_,W,HP,P0)-.04,0 if s>0 else -W,W if s>0 else 0,0,P0+HP,.15,.20),BF,False);o2.data.transform(Matrix.Translation((-s*W,0,0)))
            a_=np.linspace(0,2*pi,28,endpoint=False);V2,F2=tube(np.stack([np.cos(a_)*.30,np.full(28,.34),np.sin(a_)*.30],1),.042,8,True);T=Tas();T.plus(V2,F2,(-s*(W-.62),0,1.62));V3,F3=revolution(np.array([[.16]*12,[.13]*12,[.05]*12]),[0,.10,.18],12);T.plus(V3,F3,(-s*(W-.62),.16,1.95),M=[[1,0,0],[0,0,1],[0,-1,0]]);o3=T.objet('anneau',FER)
            o.data.transform(Matrix.Translation((0,0,0)));d._battants.append((s,[o,o2,o3]))
            for q_ in(o,o2,o3):q_.location=(s*W,yd,0)
    with d.groupe('porte'):   # butée de pierre : cache le jour en haut quand les battants tournent
        o=objet('butee',*panneau(lambda u,v:np.minimum(ogive(u,v,W,HP,P0)+.12,-ogive(u,v,W-.30,HP-1.0,P0)),-W-.2,W+.2,0,P0+HP+.2,.1,.26),PI,False,.5);o.location=(0,yd+.40,0)
    d.porte=dict(y=yd+.24,poings=(Vector((-.28,yd+.26,1.42)),Vector((.28,yd+.26,1.42))),face=Vector((0,yd+.75,0)),cap=0.,fente=Vector((0,yd,1.6)),hauteur=P0+HP,largeur=2*W,anneaux=[Vector((s*.62,yd+.34,1.5)) for s in(-1,1)])
    with d.groupe('ciel'):
        m,N,L,b=mat('ciel',Base_Color=(0,0,0));F=Formule(N,L);dr=F.v('NORMALIZE',N.new('ShaderNodeNewGeometry').outputs['Position']);z=F.xyz(dr)[2];n=F.bruit(F.v('MULTIPLY',dr,(1,1,2.2)),2.6,5.,.6,dist=.4);L.new(F.mel(F.m('MULTIPLY',F.rampe(n,.35,.72),F.rampe(z,-.1,.5,1.,.75)),(.10,.15,.23),(.52,.66,.86)),b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=.62
        V,F_=revolution(np.array([[90*math.cos(t)]*32 for t in np.linspace(-.35,1.5,14)]),[90*math.sin(t) for t in np.linspace(-.35,1.5,14)],32);o=objet('ciel',V,F_,m,True,None);o.visible_shadow=o.visible_diffuse=o.visible_glossy=False
        m,N,L,b=mat('seuil',Base_Color=(0,0,0));F=Formule(N,L);p=F.coord('UV');x,y,_=F.xyz(p);n=F.bruit(F.v('MULTIPLY',p,(9.,2.,1)),2.,4.,.6);n2=F.bruit(F.v('MULTIPLY',p,(30.,3.2,1)),1.3,4.,.55,dist=.9);ch=F.m('MULTIPLY',F.m('ADD',F.m('MULTIPLY',F.rampe(n,.32,.68),.55),F.m('MULTIPLY',F.rampe(n2,.34,.68),.60)),F.rampe(F.m('ABSOLUTE',F.m('SUBTRACT',x,.5)),.62,.02,.45,1.));L.new(F.mel(F.rampe(ch,.62,1.15),F.mel(F.rampe(ch,.08,.62),(.30,.016,.002),(1.,.20,.022)),(1.,.44,.10)),b.inputs['Emission Color']);L.new(F.m('MULTIPLY',F.m('ADD',.12,F.m('POWER',ch,1.6)),F.val('force',0.)),b.inputs['Emission Strength']);d._seuil=m;carte('seuil',[(-13,-41,-1),(13,-41,-1),(13,-41,30),(-13,-41,30)],m)
    # — gravats, tambours tombés, chaînes, bannières
    with d.groupe('gravats'):
        pts=[]
        for _ in range(420):
            s=g.choice((-1,1));y=g.uniform(YP+.8,19);k=g.random()
            if k<.34:x=s*(ALLEE-abs(g.normal(0,.35)))
            elif k<.42:x=g.uniform(-2.6,2.6)
            else:x=s*g.uniform(6.6,10.7)
            pts.append((x,y,0))
        _gravats(TY,pts[:300],g,.05,.28);_gravats(TY,[p for p in pts[300:] if abs(p[0])>6],g,.3,1.1)
        for c,n_,et in(((-8.9,-9.6,0),60,1.3),((-9.2,-4.5,0),70,1.5),((8.9,14,0),60,1.4),((-5.4,20.6,.0),34,.9),((4.9,-27.6,0),30,.8),((-5.3,-27.2,0),26,.8)):   # éboulis
            P=g.normal(0,et*.55,(n_,2));_gravats(TY,[(c[0]+p[0],c[1]+p[1],max(0,et*.55-np.hypot(*p)*.5)) for p in P if abs(c[0]+p[0])<10.9 and (abs(c[0]+p[0])>ALLEE+.2)],g,.12,.95)
        V,F_=_pilier();z=V[:,2];
        for (zz,hh),pos,rot in(((4.2,2.2),(-5.15,-27.3,.72),(pi/2,.06,.9)),((6.,2.9),(9.3,-18.5,.8),(pi/2,0,.3)),((11.,1.9),(-9.2,9.5,.7),(pi/2,.1,1.9)),((14.1,1.3),(5.2,21.2,.95),(pi*.56,.2,2.3))):
            q=V.copy();nt=176;lv=np.unique(np.round(z,4));t=np.linspace(0,hh,9);R0=np.hypot(V[:,0],V[:,1]).reshape(-1,nt);zl=z.reshape(-1,nt)[:,0];R1=np.stack([np.stack([np.interp(zz+tt,zl,R0[:,a]) for a in range(0,nt,2)]) for tt in t]);ca=np.sin(np.arange(nt//2)/(nt//2)*2*pi*3+zz)*.16+np.sin(np.arange(nt//2)/(nt//2)*2*pi*7)*.07;V1,F1=revolution(R1,t-hh/2,nt//2);V1=V1.reshape(9,nt//2,3);V1[-1,:,2]+=ca;V1[0,:,2]+=ca[::-1];o=objet('tambour',V1.reshape(-1,3),[F1[0],[list(range(8*(nt//2),9*(nt//2))),list(range(nt//2))[::-1]]],PI,True,.7);o.location=pos;o.rotation_euler=rot
    with d.groupe('chaines'):
        T=Tas();_chaine(T,(-4.6,-13,21),(3.2,-7,22.5),4.2);_chaine(T,(-2.9,-19.5,23),(-2.9,-19.5,10.5),0);_chaine(T,(4.4,2,21.5),(-1.5,11,23.5),3.);_chaine(T,(2.4,13.6,23.),(2.4,13.6,7.5),0);_chaine(T,(5.6,-22,19.5),(5.6,-22,8.5),0,.28)
        c=Vector((0,-2.,11.8));a_=np.linspace(0,2*pi,40,endpoint=False);K=Tas();K.plus(*tube(np.stack([np.cos(a_)*2.3,np.sin(a_)*2.3,0*a_],1),.085,8,True));K.plus(*tube(np.stack([np.cos(a_)*1.5,np.sin(a_)*1.5,0*a_+.45],1),.06,8,True))   # grand lustre de fer, de travers
        for k in range(12):q=k*pi/6;K.plus(*tube([[math.cos(q)*2.3,math.sin(q)*2.3,-.25],[math.cos(q)*2.3,math.sin(q)*2.3,.25],[math.cos(q)*2.3,math.sin(q)*2.3,.75]],[.02,.09,.012],6));K.plus(*tube([[math.cos(q)*2.3,math.sin(q)*2.3,0],[math.cos(q)*1.5,math.sin(q)*1.5,.45],[math.cos(q)*.1,math.sin(q)*.1,.9]],.035,5))
        o=K.objet('lustre',FER);o.location=c;o.rotation_euler=(.20,.13,.4);R_=Matrix.Rotation(.4,3,'Z')@Matrix.Rotation(.13,3,'Y')@Matrix.Rotation(.20,3,'X')
        for k in(0,4,8):q=k*pi/6+.1;_chaine(T,c+R_@Vector((math.cos(q)*2.3,math.sin(q)*2.3,0)),c+Vector((0,0,4.4)),.15,.24)
        _chaine(T,c+Vector((0,0,4.3)),(0,-2,24),0);T.objet('chaine',FER,True,.9)
    with d.groupe('bannieres'):
        m,N,L,b=mat('banniere',Roughness=.95,Sheen_Weight=.25);t=img(N,'banniere.png');L.new(t.outputs[0],b.inputs['Base Color']);F=Formule(N,L);tl=N.new('ShaderNodeBsdfTranslucent');L.new(t.outputs[0],tl.inputs[0]);mx=N.new('ShaderNodeMixShader');mx.inputs[0].default_value=.35;o=next(n for n in N if n.type=='OUTPUT_MATERIAL');L.new(b.outputs[0],mx.inputs[1]);L.new(tl.outputs[0],mx.inputs[2]);tr=N.new('ShaderNodeBsdfTransparent');m2=N.new('ShaderNodeMixShader');L.new(F.m('GREATER_THAN',t.outputs[1],.5),m2.inputs[0]);L.new(tr.outputs[0],m2.inputs[1]);L.new(mx.outputs[0],m2.inputs[2]);L.new(m2.outputs[0],o.inputs[0]);BA=embrume(m,br)
        for k,(s,y,w,h,zt) in enumerate(((-1,-18,2.1,7.2,12.6),(1,-12,2.1,6.4,12.6),(-1,0,2.2,7.6,12.8),(1,6,2.1,7.4,12.5),(-1,12,2.1,6.,12.6),(1,18,2.1,7.,12.6))):
            nu,nv=14,48;u,v=np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nv),indexing='ij');o_=.10*np.sin(u*9+k)*(.3+v)+.16*np.sin(v*5+u*2+k*2)*v;V=np.stack([(u-.5)*w*(1-.12*v),o_,-v*h+.18*np.sin(u*pi)*(1-v)],-1).reshape(-1,3);I=np.arange(nu*nv).reshape(nu,nv);F_=np.stack([q.ravel() for q in(I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:])],1);o=objet('banniere',V,F_,BA,True,None);uv=np.stack([u.ravel(),1-v.ravel()],1);l=o.data.uv_layers.new();l.data.foreach_set('uv',uv[F_.ravel()].astype('f4').ravel());o.location=(s*(XP-1.25),y,zt);o.rotation_euler=(0,0,s*(-.62));T=Tas();T.plus(*tube([[-w*.56,0,.06],[w*.56,0,.06]],.045,8));_chaine(T,(-w*.5,0,.08),(0,.1,1.2),0,.16);_chaine(T,(w*.5,0,.08),(0,.1,1.2),0,.16);o2=T.objet('hampe',FER);o2.location=o.location;o2.rotation_euler=o.rotation_euler
    # — vasques de braise
    d.vasques=[Vector((s*(ALLEE-.55),y,0)) for y in(18.7,7.6,-3.5,-14.6,-25.9) for s in(-1,1)]
    with d.groupe('vasques'):
        d._braises=embrume(m_braises(),br);d._vq=[];V0,F0=roche(5,14)
        for p in d.vasques:   # une vasque = des objets à part, pour pouvoir l'enlever
            T=Tas();B_=Tas();_feu(p,T,g)
            for _ in range(26):r=.40*math.sqrt(g.random());q=g.random()*2*pi;e=g.uniform(.10,.2);B_.plus(V0*e,F0,(p.x+r*math.cos(q),p.y+r*math.sin(q),1.32+.10*(1-r/.4)),g.random()*6)
            d._vq.append([T.objet('vasques',FER),B_.objet('charbons',d._braises,False)])
        def fl(F,uv):   # petite flamme : se tord et s'effile vers le haut
            x,y,_=F.xyz(uv);ph=F.m('MULTIPLY',N_O(F),9.);te=F.val('temps',0.);n=F.bruit(F.vec(F.m('ADD',F.m('MULTIPLY',x,2.6),ph),F.m('SUBTRACT',F.m('MULTIPLY',y,1.7),F.m('MULTIPLY',te,1.9)),F.m('MULTIPLY',te,.5)),1.5,3.,.55);xx=F.m('ABSOLUTE',F.m('ADD',F.m('SUBTRACT',x,.5),F.m('MULTIPLY',F.m('MULTIPLY',F.m('SUBTRACT',n,.5),y),.9)));w=F.m('MULTIPLY',F.m('MULTIPLY',F.m('SUBTRACT',1.,y),F.rampe(n,.30,.62,.10,.50)),F.rampe(y,-.15,.12));return F.m('MULTIPLY',F.m('POWER',F.rampe(F.m('SUBTRACT',w,xx),-.05,.20),1.5),F.rampe(y,1.,.35))
        N_O=lambda F:F.N.new('ShaderNodeObjectInfo').outputs['Random'];d._flamme=m_carte('halo flamme',(1.,.36,.075),5.,fl);d._lueurs=m_carte('halo vasque',(1.,.32,.07),.16,lambda F,uv:F.m('POWER',F.rampe(F.v('LENGTH',F.v('SUBTRACT',uv,(.5,.5,0.))),.5,0.),3.))
        for k,p in enumerate(d.vasques):
            o=carte('flamme',[(-.46,0,0),(.46,0,0),(.46,.95,0),(-.46,.95,0)],d._flamme);o.location=p+Vector((0,0,1.30));_FACE.append((o,Vector((0,0,-1))));d._vq[k].append(o);o=carte('lueur',[(-1.5,-1.5,0),(1.5,-1.5,0),(1.5,1.5,0),(-1.5,1.5,0)],d._lueurs);o.location=p+Vector((0,0,1.6));_FACE.append((o,None));d._vq[k].append(o)
    # — rais de lumière et nappes
    with d.groupe('rais'):
        def al(F,uv):x,y,_=F.xyz(uv);n=F.bruit(F.vec(F.m('MULTIPLY',x,7.),F.m('MULTIPLY',y,.5),N_:=0.) if 0 else F.v('MULTIPLY',uv,(6.,.55,1.)),1.6,3.,.6);p=F.m('MULTIPLY',F.rampe(x,0.,.42),F.rampe(x,1.,.58));return F.m('MULTIPLY',F.m('MULTIPLY',F.m('POWER',p,1.4),F.rampe(n,.28,.72,.25,1.)),F.m('MULTIPLY',F.rampe(y,0.,.45),F.rampe(y,1.,.93)))
        RA=m_carte('rai',(.68,.83,1.),.19,al);d._rai=RA
        for k in ouvertes[1]:o=carte('rai',[(-1.35,-24.5,0),(1.35,-24.5,0),(1.35,.4,0),(-1.35,.4,0)],RA);o.location=(XP,YP+3+6*k,17.6);_FACE.append((o,SOLEIL))
        for k,w in((4,2.5),(5,1.9)):o=carte('rai',[(-w,-27.,0),(w,-27.,0),(w,.4,0),(-w,.4,0)],RA);o.location=(1.,YP+3+6*k,24.);_FACE.append((o,SOLEIL))
    with d.groupe('nappes'):
        def al(F,uv):x,y,_=F.xyz(uv);f=F.tex('fumee.jpg',F.v('ADD',F.v('MULTIPLY',uv,(1.15,.55,1)),F.vec(F.val('temps',0.),0.,0.)),1.,False,False)[0];return F.m('MULTIPLY',F.m('MULTIPLY',F.rampe(f,.15,.95),F.rampe(y,.0,.10)),F.m('MULTIPLY',F.rampe(y,1.,.12),.55))
        d._nappes=[]
        for k,(y,h,c,f) in enumerate(((-9.,4.,(.050,.064,.088),.45),(5.,5.,(.075,.097,.135),.5),(27.9,7.5,(.15,.20,.28),.75))):NA=m_carte(f'nappe{k}',c,1.,lambda F,uv,f=f:F.m('MULTIPLY',al(F,uv),f),False);carte('nappe',[(-11,y,-.1),(11,y,-.1),(11,y,h),(-11,y,h)],NA);d._nappes.append(NA)
        NA=m_carte('nappe cote',(.088,.115,.160),1.,lambda F,uv:F.m('MULTIPLY',al(F,F.v('MULTIPLY',uv,(1.,1.,1.))) if 0 else F.m('MULTIPLY',F.rampe(F.tex('fumee.jpg',F.v('ADD',F.v('MULTIPLY',uv,(4.5,.8,1)),F.vec(F.val('temps',0.),0.,0.)),1.,False,False)[0],-.2,.9,.35,1.),F.rampe(F.xyz(uv)[1],1.,.25)),.80),False);d._nappes.append(NA)
        for s in(-1,1):carte('nappe cote',[(s*9.9,YP,-.1),(s*9.9,YT,-.1),(s*9.9,YT,11.5),(s*9.9,YP,11.5)],NA)
    # — lumières
    with d.groupe('lumieres'):
        l=bpy.data.lights.new('lune','SUN');l.energy=15.;l.angle=.022;l.color=(.80,.89,1.);o=bpy.data.objects.new('lune',l);bpy.context.scene.collection.objects.link(o);o.rotation_euler=SOLEIL.to_track_quat('-Z','Y').to_euler();d.lune=o
        d.contre=aire((0,29.2,16.),(0,2,2.5),8,11,(.70,.83,1.),2600);d.cote=aire((6.7,-2,18.5),(-5.2,-4.5,3.5),44,4,(.66,.80,1.),2900);d.cote.data.spread=1.9;d.rasante=aire((-6.2,-24.5,13.5),(1.2,-30.6,5.),2.2,2.2,(.74,.85,1.),620);d.rasante.data.spread=.9;d.zenith=aire((0,-2,24.3),(0,-2,0),7,34,(.56,.70,.94),320);d.contours=[aire((s*10.9,-1,6.2),(0,-1,2.2),56,5,(.68,.82,1.),1000) for s in(-1,1)];d._lseuil=aire((0,-34.2,3.6),(0,-20.5,-.6),4.6,4.6,(1.,.27,.045),0);d._lseuil.data.spread=.62;d._lvasques=[]
        for p in d.vasques:l=bpy.data.lights.new('vasque','POINT');l.shadow_soft_size=.25;l.color=(1.,.36,.09);l.energy=0;o=bpy.data.objects.new('vasque',l);bpy.context.scene.collection.objects.link(o);o.location=p+Vector((0,0,1.75));d._lvasques.append(l);d._vq[d.vasques.index(p)].append(o)
        fond((.040,.054,.080),.42)
    def regle_porte(k,force=1.):   # 0 fermée … 1 ouverte ; la lumière orange suit
        for s,obs in d._battants:
            for o in obs:o.rotation_euler[2]=s*k*1.72
        e=min(1,k*6)*force;d._lseuil.data.energy=430*e;d._lseuil.hide_render=e==0;d._seuil.node_tree.nodes['force'].outputs[0].default_value=1.6*min(1.15,e);d.halo('seuil',.05*min(1,k*1.6)*force)
    def regle_feux(f):
        d._feux=f
        for l in d._lvasques:l.energy=130*f
        d._braises.node_tree.nodes['force'].outputs[0].default_value=7*f;d._flamme.node_tree.nodes['force'].outputs[0].default_value=5*f;d._lueurs.node_tree.nodes['force'].outputs[0].default_value=.16*f
    def derive(t):   # les nappes de brume glissent, les flammes vacillent
        d._flamme.node_tree.nodes['temps'].outputs[0].default_value=t
        for k,l in enumerate(d._lvasques):l.energy=130*d._feux*(1+.14*math.sin(t*9.1+k*2.3)*math.sin(t*3.7+k))
        for k,m in enumerate(d._nappes):m.node_tree.nodes['temps'].outputs[0].default_value=t*(.010+.004*k)*(-1)**k
    def sans_vasque(pos,r=2.5):   # enlève les vasques trop proches d'un point (caméra, combat)
        for p,l in zip(d.vasques,d._vq):
            if math.hypot(p.x-pos[0],p.y-pos[1])<r:
                for o in l:o.hide_render=True
    d.regle_porte,d.regle_feux,d.derive,d.sans_vasque=regle_porte,regle_feux,derive,sans_vasque;regle_porte(porte);regle_feux(feux)
    return d
# ───────────────────────── la rue et la Faille
ROUGE=(1.,.03,.015)
def _immeuble(w,nx,nz,hz,style,g,vit):   # façade tournée vers -y, pied en z=0 ; vit : listes de vitres (sombre, allumée)
    T=Tas();M=Tas();pas=w/nx;h0=4.1;H=h0+nz*hz;lf=pas*(.46 if style!=1 else .74);hf=hz*(.66 if style==0 else .56);b=lambda d,c,t=T,ch=0.:t.plus(*pave(d,ch),c)
    for i in range(nx+1):x=-w/2+i*pas;l=pas-lf if 0<i<nx else (pas-lf)/2;b((l,.40,H-h0),(x+(l/2 if i==0 else -l/2 if i==nx else 0),.20,(H+h0)/2))
    for k in range(nz+1):z=h0+k*hz;b((w,.40,hz-hf),(0,.20,z+(hz-hf)*(.0 if k else .5)-(0 if k<nz else .25)))
    b((w+.24,.62,.34),(0,.02,h0+.05),T,.05);b((w+.2,.75,.42),(0,-.05,H+.1),T,.06);b((w,8,.5),(0,4.2,H-.1));b((w*.98,.3,.9),(0,.4,H+.6))
    if style==0:b((w,.22,.12),(0,-.06,h0+hz*2+.05));b((w,.22,.12),(0,-.06,h0+hz*(nz-1)+.05))
    for k in range(nz):
        for i in range(nx):
            x=-w/2+(i+.5)*pas;z=h0+k*hz+(hz-hf)*.5+hf/2;b((lf+.16,.56,.09),(x,.04,z-hf/2-.03));q=g.random();L_=vit[1] if q<.045 else vit[0];a,c=g.normal(0,.012,2);L_.append(([[x+sx*lf/2,.34+a*sx+c*sz,z+sz*hf/2] for sx,sz in((-1,-1),(1,-1),(1,1),(-1,1))]))
            for dx in((-lf/2+.03,0,lf/2-.03) if style!=1 else (-lf/2+.03,-lf/6,lf/6,lf/2-.03)):b((.055,.07,hf),(x+dx,.30,z),M)
            for dz in((-hf/2+.03,hf*.18,hf/2-.03) if style!=1 else (-hf/2+.03,hf/2-.03)):b((lf,.07,.055),(x,.30,z+dz),M)
            if style==0:
                for s in(-1,1):b((lf*.46,.05,hf+.05),(x+s*lf*.75,-.03,z),M)
                if k in(1,nz-2) or g.random()<.2:
                    b((lf+.55,.5,.10),(x,-.20,z-hf/2-.06),T);b((lf+.5,.035,.045),(x,-.42,z-hf/2+.95),M)
                    for j in range(11):b((.02,.02,.95),(x-(lf+.45)/2+j*(lf+.45)/10,-.42,z-hf/2+.47),M)
            elif g.random()<.16:b((.8,.34,.58),(x+lf*.1,-.16,z-hf/2-.45),M,.04)
    n=max(2,round(w/3.4));l=w/n   # rez-de-chaussée : rideaux baissés, vitrines noires
    for i in range(n+1):b((.45,.5,h0),(-w/2+i*l+(.2 if i==0 else -.2 if i==n else 0),.16,h0/2))
    for i in range(n):
        x=-w/2+(i+.5)*l;b((l,.34,.75),(x,.15,h0-.45),M);q=g.random()
        if q<.5:
            for j in range(15):b((l-.4,.05,.17),(x,.30+.02*(j%2),.12+j*.195),M)
        else:vit[0].append([[x+sx*(l/2-.2),.36,z] for sx,z in((-1,.35),(1,.35),(1,3.2),(-1,3.2))]);b((l-.3,.3,.35),(x,.2,.17));b((.06,.08,3.),(x+g.uniform(-.5,.5),.33,1.7),M)
        if q>.62:V=np.array([[-l/2+.15,.0,3.3],[l/2-.15,.0,3.3],[l/2-.15,-1.15,2.72],[-l/2+.15,-1.15,2.72],[-l/2+.15,-1.15,2.5],[l/2-.15,-1.15,2.5]])+[x,0,0];M.plus(V,np.array([[0,1,2,3],[3,2,5,4]]))
    return T,M,H
def _voiture(g,peinture,verre,noir,chrome):   # berline simple, avant vers -y, 4,4 m
    st=np.array([[-2.20,.30,.62,.55],[-2.14,.25,.74,.72],[-1.9,.20,.83,.80],[-1.3,.19,.88,.88],[-.75,.19,.90,.95],[0,.19,.905,.97],[.8,.19,.90,.98],[1.4,.20,.88,1.0],[1.85,.22,.84,1.0],[2.12,.28,.76,.93],[2.20,.34,.68,.74]]);ys=np.linspace(-2.2,2.2,40);zl,w,zt=[np.interp(ys,st[:,0],st[:,k]) for k in(1,2,3)];zl,w,zt=[flou_(q,.9,mode='nearest') for q in(zl,w,zt)]
    pr=[(0,1,.03),(.55,1,.025),(.86,1,0),(.965,.93,0),(1.,.80,0),(.985,.62,0),(1.,.44,0),(.985,.2,0),(.90,.04,0),(.6,0,0),(0,0,0)];pr=pr+[(-a,b,c) for a,b,c in pr[-2:0:-1]];V=np.array([[a*w[i],y,zl[i]+(zt[i]-zl[i])*b+c] for i,y in enumerate(ys) for a,b,c in pr]);n=len(pr);i,j=np.meshgrid(np.arange(len(ys)-1),np.arange(n),indexing='ij');q=lambda a,b:(a*n+b%n).ravel();os_=[objet('caisse',V,[np.stack([q(i,j),q(i+1,j),q(i+1,j+1),q(i,j+1)],1),[list(range(n)),list(range(n*(len(ys)-1),n*len(ys)))]],peinture,True,.9)]
    def serre(y0,y1,y2,y3,z0,z1,w0,w1,m,nom,e=0):V=np.array([[sx*(w0 if k in(0,3) else w1),y,z] for k,(y,z) in enumerate(((y0,z0),(y1,z1),(y2,z1),(y3,z0))) for sx in(-1,1)],float);return objet(nom,V,[np.array([[0,1,3,2],[2,3,5,4],[4,5,7,6]]),[[0,2,4,6],[1,7,5,3]]],m,False)
    c=serre(-1.02,-.25,1.05,1.78,.93,1.415,.80,.60,verre,'vitres');z=c.modifiers.new('b','BEVEL');z.width=.05;z.segments=3;c.data.polygons.foreach_set('use_smooth',[True]*5);os_.append(c);T=Tas();T.plus(*pave((1.17,1.28,.05),.02),(0,.40,1.425))
    for s in(-1,1):
        for a,b_ in(((.80,-1.02,.93),(.60,-.25,1.42)),((.80,1.78,.95),(.60,1.05,1.42)),((.80,.42,.95),(.61,.40,1.42))):T.plus(*tube([[s*a[0],a[1],a[2]],[s*b_[0],b_[1],b_[2]]],.033,6))
        T.plus(*pave((.20,.12,.14),.04),(s*.99,-.82,1.0))
    os_.append(T.objet('toit',peinture,True,.6));N_=Tas();C=Tas()
    for s in(-1,1):
        for y in(-1.36,1.36):R=[[0,0,.43],[0,0,.43]];V,F=revolution(np.array([[.385]*24,[.385]*24]),[-.1,.10],24);N_.plus(V,F,(s*.845,y,.345),M=[[0,0,1],[0,1,0],[-1,0,0]]);V,F=revolution(np.stack([np.full(24,q) for q in(.20,.315,.325,.30,.21,.20,.05)]),[-.11,-.10,.06,.10,.10,.06,.075],24);N_.plus(V,F,(s*.86,y,.325),M=[[0,0,s],[0,1,0],[-s,0,0]]);V,F=revolution(np.stack([np.full(24,.20)*(1-.25*(np.arange(24)%5<2)),np.full(24,.05)]),[.07,.10],24);C.plus(V,F,(s*.875,y,.325),M=[[0,0,s],[0,1,0],[-s,0,0]])
    N_.plus(*pave((1.5,.06,.20),.02),(0,-2.17,.42));N_.plus(*pave((1.4,.05,.14),.02),(0,2.18,.42));C.plus(*pave((.5,.03,.11),0),(0,2.215,.66));os_+=[N_.objet('roues',noir,True,.6),C.objet('jantes',chrome,True,.6)];return os_
def m_sol_mouille(nom='bitume',flaques=.465):
    m,N,L,b=mat(nom,Specular_IOR_Level=.55);F=Formule(N,L);p=F.coord();x,y,_=F.xyz(p);a=F.bruit(p,.30,4.,.55);fl=F.rampe(a,flaques,flaques+.10);bord=F.rampe(F.m('ABSOLUTE',x),4.3,5.3);fl=F.m('MAXIMUM',fl,F.m('MULTIPLY',bord,F.rampe(a,.36,.5)));g=F.tex('pierre-h.jpg',p,1.9,False)[0];t=F.tex('pierre-h.jpg',p,.13,False)[0];sec=F.mel(F.rampe(t,.25,.8),(.010,.0105,.012),(.030,.031,.034))
    # marquages usés : passage piéton, bande
    use=F.rampe(F.tex('pierre-h.jpg',p,.55,False)[0],.28,.46);pp=F.m('MULTIPLY',F.m('GREATER_THAN',F.m('SINE',F.m('MULTIPLY',x,2*pi/1.0)),.0),F.m('LESS_THAN',F.m('ABSOLUTE',F.m('ADD',y,5.6)),1.7));pp=F.m('MULTIPLY',pp,F.m('LESS_THAN',F.m('ABSOLUTE',x),4.6));bd=F.m('MULTIPLY',F.m('MULTIPLY',F.m('LESS_THAN',F.m('ABSOLUTE',x),.07),F.m('GREATER_THAN',F.m('SINE',F.m('MULTIPLY',y,2*pi/4.5)),.1)),F.m('GREATER_THAN',F.m('ABSOLUTE',F.m('ADD',y,5.6)),2.6));ma=F.m('MULTIPLY',F.m('MAXIMUM',pp,bd),use);L.new(F.mel(F.m('MULTIPLY',ma,.9),sec,(.34,.34,.33)),b.inputs['Base Color'])
    L.new(F.mel(fl,F.vec(*[F.rampe(t,.2,.8,.15,.36)]*3),(.025,.025,.025)),b.inputs['Roughness']);n=relief(N,L,b,F.m('MULTIPLY',g,F.m('SUBTRACT',1.,fl)),.55,.012);L.new(F.m('MULTIPLY',fl,.35),b.inputs['Coat Weight']);b.inputs['Coat Roughness'].default_value=.02;return m
def rue(graine=4,y_faille=12.):
    """Rue de ville évacuée, la nuit, après la pluie. x=0 : milieu de la chaussée ; la Faille est en (0,y_faille). Appeler ensuite faille(t). Repères : .faille .voiture .barrieres .feux ; groupes : sol, immeubles, mobilier, barrieres, voiture, lumieres, ciel."""
    fabrique_textures();d=Decor('rue');g=np.random.default_rng(graine);d.faille=Vector((0,y_faille,0))
    d.brume=br=brume('brume rue',(.034,.047,.068),.0105,.9,5.,.93,(('faille',(0,y_faille,7.),(1.,.33,.075),0.,.55,.27),))
    e=lambda m:embrume(m,br);MU=[e(m_pierre('pierre de taille','pierre',.22,(.44,.41,.37),.8,.02,0.,macro=.06,rugueux=.7)),e(m_pierre('beton','pierre',.16,(.33,.34,.36),.9,.02,0.,macro=.05,rugueux=.6)),e(m_pierre('brique','mur',.95,(.42,.25,.20),.9,.012,0.,macro=.06,rugueux=.65))]
    NO=e(mat('metal sombre',Base_Color=(.018,.019,.021),Metallic=.3,Roughness=.38)[0]);VE=e(mat('vitre',Base_Color=(.006,.007,.009),Roughness=.06,Specular_IOR_Level=.8)[0]);AC=e(mat('acier',Base_Color=(.34,.35,.37),Metallic=1.,Roughness=.34)[0]);m,N,L,b=mat('fenetre allumee',Base_Color=(0,0,0));F=Formule(N,L);L.new(F.mel(F.rampe(F.bruit(F.coord(),.9,2.),.35,.65),(.55,.24,.09),(1.,.62,.32)),b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=.55;AL=e(m)
    RF=e(lueur(ROUGE,22.));RP=e(mat('rouge',Base_Color=(.45,.02,.015),Roughness=.3)[0]);BL=e(mat('blanc',Base_Color=(.55,.55,.54),Roughness=.35)[0])
    with d.groupe('sol'):
        xs=np.linspace(-5.5,5.5,45);ys=np.linspace(-36,76,449);X,Y=np.meshgrid(xs,ys,indexing='ij');Z=.07*(1-(X/5.5)**2)+.02*np.sin(X*1.3+Y*.31)*np.sin(Y*.17);k=lambda a,b:(a*len(ys)+b).ravel();i,j=np.meshgrid(np.arange(len(xs)-1),np.arange(len(ys)-1),indexing='ij');d.route=objet('route',np.stack([X,Y,Z],-1).reshape(-1,3),np.stack([k(i,j),k(i+1,j),k(i+1,j+1),k(i,j+1)],1),e(m_sol_mouille()),True,None);T=Tas();B_=Tas();TR=e(m_pierre('trottoir','pierre',.5,(.17,.175,.185),.7,.012,0.,macro=.12,rugueux=.30))
        for s in(-1,1):
            for j in range(112):
                y=-36+j;B_.plus(*pave((.24,.985,.30),.02),(s*5.62,y+.5,.03))
                for i in range(3):P=np.array([[5.75+i*.95,y],[6.69+i*.95,y],[6.69+i*.95,y+.99],[5.75+i*.95,y+.99]]);P[:,0]*=s;dalles([P],g,T,.2,.004,.006,.003,.002)
        T.objet('trottoir',TR);B_.objet('bordure',TR)
        for x,y in((1.9,-8.5),(-2.4,2.5),(.6,-17)):V,F=revolution(np.array([[.36]*28,[.36]*28,[.33]*28,[.33]*28,[.06]*28]),[-.02,.012,.012,.004,.006],28);o=objet('plaque',V,F,AC,True,.5);o.location=(x,y,.068)
    with d.groupe('immeubles'):
        vit=([],[]);
        for s in(-1,1):
            y=-36.;k=0
            while y<74:
                w=float(g.choice([9.,11.,13.5]));st=int(g.choice([0,0,1,2]));nz=int(g.integers(5,8)) if abs(y+w/2-y_faille)>9 else 7;v=([],[]);T,M,H=_immeuble(w,max(3,round(w/(2.7 if st!=1 else 3.3))),nz,3.15 if st else 3.45,st,g,v);rz=s*pi/2*-1 if s<0 else -pi/2;rz=pi/2 if s<0 else -pi/2;re=g.uniform(0,.25);P=(s*(8.6+re),y+w/2,0);o=T.objet('immeuble',MU[st],False);o.location=P;o.rotation_euler[2]=rz;o=M.objet('menuiserie',NO,False);o.location=P;o.rotation_euler[2]=rz
                for q,m_ in((0,VE),(1,AL)):
                    if v[q]:o=objet('vitres',np.array(v[q]).reshape(-1,3),np.arange(len(v[q])*4).reshape(-1,4),m_,False);o.location=P;o.rotation_euler[2]=rz
                y+=w;k+=1
        for x,w,nz in((-9,13.5,8),(4.5,13.5,6),(17,11,9)):   # la rue se ferme au loin
            v=([],[]);T,M,H=_immeuble(w,4,nz,3.3,1,g,v);o=T.objet('immeuble',MU[1],False);o.location=(x,74,0);o=M.objet('menuiserie',NO,False);o.location=(x,74,0);o=objet('vitres',np.array(v[0]).reshape(-1,3),np.arange(len(v[0])*4).reshape(-1,4),VE,False);o.location=(x,74,0)
    with d.groupe('mobilier'):
        d.feux=[]
        def tricolore(x,y,s,rz):
            T=Tas();Z0=2.45 if s else 5.15
            if s:T.plus(*tube([[x,y,0],[x,y,3.5]],[.075,.055],10));T.plus(*pave((.30,.22,.30),.03),(x,y,.15))
            for z0 in(Z0,):
                c,q=math.cos(rz),math.sin(rz);T.plus(*pave((.30,.22,.90),.04),(x,y,z0+.35),rz);T.plus(*pave((.40,.03,1.02),.02),(x-q*-.10,y+c*.10,z0+.35),rz)
                for k in range(3):
                    V,F=revolution(np.stack([np.full(16,.105),np.full(16,.115)]),[0,.16],16);V=V[V[:,1]>-9];T.plus(V,[F[0]],(x+q*.11,y-c*.11,z0+.07+k*.28),M=[[c,0,q],[q,0,-c],[0,1,0]])
                    V,F=revolution(np.stack([np.full(16,.095),np.full(16,.05),np.full(16,.005)]),[0,.03,.04],16);T2=Tas();T2.plus(V,F,(x+q*.115,y-c*.115,z0+.07+k*.28),M=[[c,0,q],[q,0,-c],[0,1,0]]);T2.objet('feu',RF if k==2 else NO)
            T.objet('mat',NO,True,.6);d.feux.append(Vector((x+.11*math.sin(rz),y-.11*math.cos(rz),Z0+.63)))
        T=Tas();T.plus(*tube([[6.1,1.2,0],[6.1,1.2,5.9],[5.9,1.2,6.25],[5.4,1.2,6.4],[1.5,1.2,6.55]],[.13,.09,.085,.08,.05],10));T.plus(*pave((.4,.4,.35),.03),(6.1,1.2,.15));T.plus(*pave((.06,.06,.35),0),(2.1,1.2,6.35));T.objet('potence',NO,True,.6);tricolore(2.1,1.2,0,0.);
        tricolore(5.95,-8.2,1,0.);tricolore(-5.95,-3.0,-1,0.);tricolore(-5.95,31.,-1,0.);tricolore(5.95,31,1,0.)
        for s,y in((-1,-14),(1,-2),(-1,9),(1,21),(-1,33),(1,45)):T=Tas();P=np.array([[6.3,0,0],[6.3,0,6.2],[6.15,0,6.9],[5.6,0,7.25],[4.4,0,7.35]])*[s,1,1]+[0,y,0];T.plus(*tube(P,[.10,.065,.055,.05,.045],8));T.plus(*pave((.9,.26,.12),.03),(s*4.1,y,7.34));T.objet('reverbere',NO,True,.6)
        T=Tas()
        for y,z in((-11,9.5),(-1.5,10.5),(6.5,9.8),(27,10.5),(39,9.7)):t=np.linspace(-1,1,24);T.plus(*tube(np.stack([t*8.5,np.full(24,y)+t*.8,z-.9*(1-t*t)],1),.016,4))
        for s in(-1,1):
            for y in np.arange(-20,8,3.):V,F=revolution(np.stack([np.full(10,q) for q in(.06,.06,.075,.075,.03)]),[0,.78,.80,.90,.95],10);T.plus(V,F,(s*5.95,y+.9,.15))
        for x,y,r_ in((6.9,-11.2,.2),(-7.2,-6.4,1.1),(7.1,3.5,.5)):V,F=revolution(np.stack([np.full(16,q) for q in(.26,.30,.31,.31,.25)]),[0,.75,.78,.84,.86],16);T.plus(V,F,(x,y,.15))
        T.objet('mobilier',NO,True,.6)
        PA=e(mat('papier',Base_Color=(.20,.20,.20),Roughness=.35)[0]);T=Tas()   # papiers et affaires laissées là
        for _ in range(70):a=g.uniform(.07,.12);x=g.uniform(-7.5,7.5);V=np.array([[-a,-a*1.4,0],[a,-a*1.4,0],[a,a*1.4,0],[-a,a*1.4,0]])+np.c_[np.zeros((4,2)),g.uniform(0,.035,4)];T.plus(V,np.array([[0,1,2,3]]),(x,g.uniform(-20,9),.16 if abs(x)>5.5 else .085+.0*x),g.random()*6)
        T.objet('papiers',PA,False);T=Tas()
        for x,y,a in((2.6,-9.4,.5),(2.95,-9.1,1.4),(-3.4,-5.2,.2)):T.plus(*pave((.46,.24,.66),.06),(x,y,.42 if a<1 else .2),a) if a<1 else T.plus(*pave((.66,.46,.24),.06),(x,y,.2),a)
        T.objet('valises',e(mat('cuir',Base_Color=(.05,.022,.015),Roughness=.45)[0]),True,.5)
    with d.groupe('barrieres'):
        T=Tas();x=np.array([[-1.05,0,.18],[-1.05,0,1.02],[-.97,0,1.10],[.97,0,1.10],[1.05,0,1.02],[1.05,0,.18]]);T.plus(*tube(x,.021,8,False));T.plus(*tube([[-1.05,0,.24],[1.05,0,.24]],.017,6));[T.plus(*tube([[q,0,.24],[q,0,1.10]],.0085,5)) for q in np.linspace(-.92,.92,14)];[T.plus(*tube([[s*.8,-.32,.02],[s*.8,-.05,.20],[s*.8,.05,.20],[s*.8,.32,.02]],.016,6)) for s in(-1,1)];B0=T.objet('barriere',AC,True,.8);d.barrieres=[]
        for x,y,rz,ch in((-4.35,-1.6,.10,0),(-2.15,-1.35,-.05,0),(2.35,-1.5,.07,0),(4.5,-1.8,-.12,0),(.15,-2.6,.9,1)):o=copie(B0,(x,y,.06 if not ch else .09),rot=(pi/2*.985 if ch else 0,0,rz));d.barrieres.append(o)
        bpy.data.objects.remove(B0);T,T2=Tas(),Tas()
        for x0,x1,y0,y1 in((-5.4,-3.2,-1.72,-1.50),(-3.2,-1.1,-1.50,-1.42),(1.3,3.4,-1.58,-1.45),(3.4,5.6,-1.66,-1.95)):   # ruban rouge et blanc
            for k in range(12):t=np.array([k,k+1])/12;X_=x0+(x1-x0)*t;Y_=y0+(y1-y0)*t-.03;Z_=.98-.16*4*t*(1-t);V=np.array([[X_[0],Y_[0],Z_[0]],[X_[1],Y_[1],Z_[1]],[X_[1],Y_[1]+.01,Z_[1]+.075],[X_[0],Y_[0]+.01,Z_[0]+.075]]);(T if k%2 else T2).plus(V,np.array([[0,1,2,3]]))
        T.objet('ruban rouge',RP,False);T2.objet('ruban blanc',BL,False);V,F=revolution(np.stack([np.full(32,q) for q in(.30,.30,.01)]),[0,.02,.021],32);o=objet('disque',V,F,RP,True,.5);o.location=(-2.15,-1.42,.78);o.rotation_euler=(pi/2,0,-.05);boite('sens interdit',(-2.15,-1.447,.78),(.42,.012,.09),BL,0,-.05)
        T,T2=Tas(),Tas()
        for x,y,a in((-3.3,-3.1,0),(3.3,-2.9,0),(1.5,-3.6,1)):
            M=np.eye(3) if not a else np.array([[0,0,1.],[0,1,0],[-1,0,0]]);V,F=revolution(np.stack([np.full(18,q) for q in(.14,.10,.065,.03,.03)]),[.03,.2,.4,.62,.63],18);c=np.array([x,y,.07 if not a else .2]);T.plus(V,F,c,M=M);V,F=revolution(np.stack([np.full(18,q) for q in(.108,.078)]),[.19,.34],18);T2.plus(V,[F[0]],c,M=M);T.plus(*pave((.36,.36,.03),.01),c+M@np.array([0,0,.015]),M=M)
        T.objet('cone',e(mat('cone',Base_Color=(.42,.06,.02),Roughness=.5)[0]),True,.6);T2.objet('cone bande',BL)
    with d.groupe('voiture'):
        o_=_voiture(g,e(mat('peinture',Base_Color=(.030,.036,.045),Metallic=.4,Roughness=.25,Coat_Weight=1.,Coat_Roughness=.04)[0]),VE,NO,AC);pv=Vector((-3.35,-6.1,.05));T=Tas();[T.plus(*pave((.34,.05,.13),.02),(s*.58,2.13,.80)) for s in(-1,1)];o_.append(T.objet('feux arriere',RF));T=Tas();T.plus(*pave((.05,1.02,.62),.02),(.02,.50,.58));T.plus(*tube([[0,.05,.92],[-.14,.32,1.36],[-.16,.9,1.38],[-.02,1.0,.92]],.022,6));p=T.objet('portiere',bpy.data.materials['peinture'],True,.5);p.location=(.90,-.62,.0);p.rotation_euler[2]=-1.0;o_.append(p);V=Matrix.Translation(pv)@Matrix.Rotation(pi+.16,4,'Z')
        for o in o_:o.matrix_world=V@o.matrix_basis
        d.voiture=pv
    with d.groupe('ciel'):
        m,N,L,b=mat('ciel',Base_Color=(0,0,0));F=Formule(N,L);dr=F.v('NORMALIZE',N.new('ShaderNodeNewGeometry').outputs['Position']);n=F.bruit(F.v('MULTIPLY',dr,(1,1,2.6)),2.4,6.,.62,dist=.5);L.new(F.mel(F.rampe(n,.38,.72),(.006,.009,.016),(.035,.042,.058)),b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=1.;V,F_=revolution(np.array([[140*math.cos(t)]*32 for t in np.linspace(-.1,1.5,12)]),[140*math.sin(t) for t in np.linspace(-.1,1.5,12)],32);o=objet('ciel',V,F_,embrume(m,br),True,None);o.visible_shadow=o.visible_diffuse=False
    with d.groupe('lumieres'):
        l=bpy.data.lights.new('lune','SUN');l.color=(.60,.75,1.);l.energy=1.5;l.angle=.03;o=bpy.data.objects.new('lune',l);bpy.context.scene.collection.objects.link(o);o.rotation_euler=Vector((.42,.50,-.76)).to_track_quat('-Z','Y').to_euler();d.lune=o;aire((-3,-30,24),(1,0,4),18,10,(.56,.71,1.),11000);l=bpy.data.lights.new('feu','POINT');l.color=ROUGE;l.energy=26;l.shadow_soft_size=.1;o=bpy.data.objects.new('feu',l);bpy.context.scene.collection.objects.link(o);o.location=d.feux[0]+Vector((0,-.25,0));fond((.010,.015,.028),.7)
    return d
def faille(t,ouverture=1.,pos=None,h=15.,nom='faille'):
    """La Faille au temps t (secondes). ouverture : 0 fermée … 1. Crée tout au premier appel, met à jour ensuite (forme, lumière, brume, débris en lévitation)."""
    dec=_ETAT.get('decor');pos=Vector(pos if pos is not None else getattr(dec,'faille',(0,0,0)));E=_ETAT.get(nom);nz,NP=170,5;s=np.linspace(0,1,nz)
    if E is None:
        g=np.random.default_rng(12);E=_ETAT[nom]=dict(o=[],g=g);br=dec.brume if dec else None;eb=lambda m:embrume(m,br) if br else m
        def peau(k):   # lambeaux d'air brûlé : bord vif, intérieur de plus en plus chaud
            m,N,L,b=mat(f'peau{k}',Base_Color=(.004,.003,.003),Roughness=.9);F=Formule(N,L);x,y,_=F.xyz(F.coord('UV'));n=F.bruit(F.vec(F.m('MULTIPLY',x,2.2),F.m('MULTIPLY',y,16.),F.val('temps',0.)),1.,5.,.62,dist=.6);d_=F.m('ADD',x,F.m('MULTIPLY',F.m('SUBTRACT',n,.5),.9));v=F.m('ADD',F.m('MULTIPLY',F.m('POWER',F.rampe(d_,.42,-.12),3.),.55),F.m('EXPONENT',F.m('MULTIPLY',x,-26.)));q=k/(NP-1);L.new(F.mel(F.rampe(v,.05,1.1),(.75,.045,.004),(1.,.36+.22*q,.07+.14*q)),b.inputs['Emission Color']);L.new(F.m('MULTIPLY',F.m('ADD',v,.006+.035*q*q),F.val('force',2.4+2.6*q)),b.inputs['Emission Strength']);return eb(m)
        for k in range(NP):
            nu=7;V=np.zeros((2*nz*nu,3));I=np.arange(nz*nu).reshape(nz,nu);q=np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4);F_=np.concatenate([q,q+nz*nu]);o=objet('faille peau',V,F_,peau(k),True,None);uv=np.tile(np.stack([np.tile(np.linspace(0,1,nu),nz),np.repeat(s,nu)],1),(2,1));uv[nz*nu:,1]+=3.3;l=o.data.uv_layers.new();l.data.foreach_set('uv',uv[F_.ravel()].astype('f4').ravel());E['o'].append(o)
        m,N,L,b=mat('coeur',Base_Color=(0,0,0));F=Formule(N,L);x,y,_=F.xyz(F.coord('UV'));te=F.val('temps',0.);xa=F.m('ABSOLUTE',x);n=F.bruit(F.vec(F.m('MULTIPLY',x,1.1),F.m('SUBTRACT',F.m('MULTIPLY',y,5.2),te),F.m('MULTIPLY',te,.4)),1.5,6.,.60,dist=1.1);n2=F.bruit(F.vec(F.m('MULTIPLY',x,2.6),F.m('SUBTRACT',F.m('MULTIPLY',y,1.6),F.m('MULTIPLY',te,1.3)),7.),2.1,4.,.6);ch=F.m('ADD',F.m('MULTIPLY',F.rampe(n,.30,.72),.75),F.m('MULTIPLY',F.rampe(F.m('ADD',xa,F.m('MULTIPLY',F.m('SUBTRACT',n2,.5),1.1)),.62,.02),.62));co=F.mel(F.rampe(ch,.05,.60),(.55,.05,.006),(1.,.30,.05));co=F.mel(F.rampe(ch,.55,1.25),co,(1.,.66,.30));L.new(co,b.inputs['Emission Color']);L.new(F.m('MULTIPLY',F.m('ADD',.10,F.m('POWER',ch,1.9)),F.val('force',6.)),b.inputs['Emission Strength']);E['coeur']=m;I=np.arange(nz*3).reshape(nz,3);F_=np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4);o=objet('faille coeur',np.zeros((nz*3,3)),F_,eb(m),True,None);uv=np.stack([np.tile([-1.,0,1.],nz),np.repeat(s,3)],1);o.data.uv_layers.new().data.foreach_set('uv',uv[F_.ravel()].astype('f4').ravel());E['o'].append(o);E['plan']=o
        T_=[(-.95,.20,4.1),(-.38,.13,6.9),(.12,.24,5.2),(.62,.12,8.3),(1.05,.25,4.6),(-1.5,.3,3.1),(1.6,.3,3.6)];fl=lambda u,v:np.minimum(np.maximum.reduce([np.minimum(l-np.abs(u-c),np.where(v>hh_*.55,(hh_-v)*l/(hh_*.45)-np.abs(u-c),1.)) for c,l,hh_ in T_]+[1.9+.25*np.sin(u*9)-v]),.52+.10*v-np.abs(u));m,N,L,b=mat('fleches',Base_Color=(0,0,0));b.inputs['Emission Color'].default_value=(1.,.13,.018,1);b.inputs['Emission Strength'].default_value=.30;o=objet('faille fleches',*panneau(fl,-2.2,2.2,0,8.4,.06,.05),eb(m),False);o.location=pos;E['o'].append(o);E['fl']=o
        for o in E['o']:o.visible_diffuse=o.visible_shadow=False
        # filaments
        E['nf'],E['mf']=15,20;a=np.zeros((E['mf'],3));a[:,2]=np.arange(E['mf']);V0,F0=tube(a,.01,4);T=Tas();[T.plus(V0,F0) for _ in range(E['nf'])];o=T.objet('filaments',eb(lueur((1.,.42,.10),16.)),True,None);o.visible_diffuse=o.visible_shadow=False;E['fil']=o
        # débris en lévitation
        TY=[]
        for k in range(8):V,F_=roche(70+k,13,(1,.75,.5));o=objet('roche',V,F_,eb(m_pierre('bitume arrache','pierre',.9,(.10,.10,.11),1.,.03,0.,rugueux=.6)) if k==0 else TY[0].data.materials[0],False);o.hide_render=True;TY.append(o)
        E['deb']=[]
        for k in range(150):
            q=g.random();r=1.5+6.2*q**1.3;e=(.05+.62*g.random()**4.5)*(1.25-.5*q);o=copie(TY[k%8],nom='debris');o.scale=(e,e*g.uniform(.6,1),e*g.uniform(.6,1));E['deb'].append((o,g.uniform(0,2*pi),r,h*.72*g.random()**1.7+.25,g.uniform(.05,.16)*(1.6-q),g.uniform(.05,.3),g.uniform(0,6.28,3),g.normal(0,.35,3)))
        # sol fendu, lumière dans les fissures
        T=Tas();T2=Tas()
        for k in range(15):
            a=k/15*2*pi+g.normal(0,.13);l=g.uniform(2.,6.8)*(.62+.38*abs(math.cos(a)) if 0 else 1);n=int(l*4)+3;t_=np.linspace(0,1,n);r=.2+l*t_;dv=np.cumsum(g.normal(0,.085,n))*t_**.5;P=np.stack([np.cos(a+dv)*r,np.sin(a+dv)*r],1);tg=np.gradient(P,axis=0);tg/=np.linalg.norm(tg,axis=1,keepdims=True);nn=np.stack([-tg[:,1],tg[:,0]],1);w=(.085*(1-t_)**.8+.004)*g.uniform(.6,1.4,n)
            for w_,z_,T_ in((w,.022,T),(w*2.6+.03,.014,T2)):V=np.concatenate([np.c_[P-nn*w_[:,None],np.full(n,z_)],np.c_[P+nn*w_[:,None],np.full(n,z_)]]);i=np.arange(n-1);T_.plus(V,np.stack([i,i+1,i+1+n,i+n],1))
        m=lueur((1.,.36,.07),11.);E['fis']=m;E['sol']=[T.objet('fissures',eb(m),False),T2.objet('fissures noires',eb(mat('brule',Base_Color=(.006,.005,.005),Roughness=.9)[0]),False)]
        T=Tas()
        for k in range(26):a=g.uniform(0,2*pi);r=g.uniform(.7,2.6);c,q=math.cos(a),math.sin(a);V,F_=pave((g.uniform(.5,1.1),g.uniform(.4,.9),.16),.03);ti=g.uniform(.25,.95)*(1.2-r*.25);R_=np.array(Matrix.Rotation(a,3,'Z')@Matrix.Rotation(ti,3,'Y')@Matrix.Rotation(g.normal(0,.25),3,'X'));T.plus(V,F_,(c*r,q*r,.16*ti+.08),M=R_)
        E['sol'].append(T.objet('plaques',TY[0].data.materials[0],False))
        def al(F,uv):   # rayons qui s'échappent
            p=F.v('SUBTRACT',uv,(.5,.5,0.));x,y,_=F.xyz(p);y2=F.m('MULTIPLY',F.m('SIGN',y),F.m('MAXIMUM',F.m('SUBTRACT',F.m('ABSOLUTE',y),.13),0.));r=F.v('LENGTH',F.vec(x,y2,0.));a=F.m('ARCTAN2',y2,x);n=F.bruit(F.vec(F.m('COSINE',a),F.m('SINE',a),F.val('temps',0.)),3.1,5.,.66);f=F.tex('fumee.jpg',F.v('MULTIPLY',uv,(1.6,1.6,1.)),1.,False,False)[0];return F.m('MULTIPLY',F.m('MULTIPLY',F.m('MULTIPLY',F.rampe(n,.40,.86),F.rampe(f,.0,.8,.35,1.)),F.m('POWER',F.rampe(r,.50,.0),1.6)),F.rampe(r,.0,.06))
        m=m_carte('rai faille',(1.,.33,.07),.9,al);E['rai']=m;o=carte('rai faille',[(-20,0,-20),(20,0,-20),(20,0,20),(-20,0,20)],m);E['carte']=o
        E['lum']=[];f_=set(bpy.data.objects.keys())
        for sg in(-1,1):o=aire(pos+Vector((0,sg*.35,h*.5)),pos+Vector((0,sg*9,h*.33)),1.5,h*.8,(1.,.40,.11),0);o.visible_glossy=False;E['lum'].append(o)
        o=aire(pos+Vector((0,0,.9)),pos+Vector((0,0,-5)),2.2,2.2,(1.,.36,.09),0);o.visible_glossy=False;E['lum'].append(o)
        if dec:dec.g['faille']=[*E['o'],E['fil'],*E['sol'],E['carte']];dec.g['debris']=[q[0] for q in E['deb']];dec.g['lumieres']=dec.g.get('lumieres',[])+E['lum']
    ou=max(0.,ouverture);bat=1+.10*math.sin(t*7.3)*math.sin(t*3.1+1)+.07*math.sin(t*17.9+.6)*math.sin(t*5.3);g=np.random.default_rng(3)
    def brume1(x,ph,w=1.):return np.interp((x*w+ph)%64,np.arange(65),np.append(_ETAT.setdefault('tab',np.random.default_rng(8).normal(0,1,64)),_ETAT['tab'][0]))
    dent=lambda z,ph,f:brume1(z*f,ph+.35*math.sin(t*.9+ph))*.5+brume1(z*f*2.7,ph*2+t*.25)*.3+np.abs(brume1(z*f*7.1,ph*3+t*.4))*.28-.1
    hh=h*(.25+.75*min(1,ou)) if ou<1 else h*(1+.3*(ou-1));env=np.sin(np.clip(s,0,1)**.80*pi)**.62;env=np.where(s<.25,np.maximum(env,.46+.6*s),env);axe=.34*(brume1(s*3.2,5.)+.5*brume1(s*8.1,9.+t*.12))*np.sin(s*pi)**.5
    for k,o in enumerate(E['o'][:NP]):
        q=k/(NP-1);nu=7;V=[]
        for sg in(-1,1):
            w=(1.42-.72*q)*env*ou*bat*(1+.34*dent(s*h,10*k+3*sg+20,.55))+.0;w=np.maximum(w,.0);ecl=np.clip(brume1(s*h*1.25,31*k+7*sg)-.55,0,2)*.95;large=(.16+.05*q+.16*np.abs(dent(s*h,31*k+7*sg,1.4))+ecl)*(env*.8+.2)*min(1,ou*1.4);u=np.linspace(0,1,nu);X=(axe*(1-.25*q))[:,None]+sg*(w[:,None]+large[:,None]*u);Y=(.02+k*.42)+.55*u[None]**1.5*(-1 if k==0 else -.25)*(.6+.4*np.sin(s*23+sg+k))[:,None]*(1 if k else .6);Zs=np.repeat((s*hh)[:,None],nu,1)+u[None]**1.2*(ecl*brume1(s*2.3,13*k+5*sg)*1.5)[:,None]-.05;V.append(np.stack([X,Y,Zs],-1).reshape(-1,3))
        V=np.concatenate(V);o.data.vertices.foreach_set('co',V.astype('f4').ravel());o.data.update();o.location=pos;o.data.materials[0].node_tree.nodes['temps'].outputs[0].default_value=t*.55+k*3
    w=(.80*env*ou*bat+.10*min(1,ou))*1.25;X=axe*.75;V=np.stack([np.stack([X-w,X,X+w],1),np.full((nz,3),NP*.42+.5),np.repeat((s*hh)[:,None],3,1)],-1).reshape(-1,3);E['plan'].data.vertices.foreach_set('co',V.astype('f4').ravel());E['plan'].data.update();E['plan'].location=pos;E['fl'].location=pos+Vector((0,NP*.42+.3,-.2));E['fl'].scale=(max(.01,min(1,ou)),1,hh/15*1.05);E['fl'].hide_render=ou<.5;E['coeur'].node_tree.nodes['temps'].outputs[0].default_value=t*.8;E['coeur'].node_tree.nodes['force'].outputs[0].default_value=6*bat
    V=[];mf=E['mf']   # filaments : ils naissent, claquent et se retirent
    for k in range(E['nf']):
        per=.5+.9*g.random();ph=g.random()*per;c=int((t+ph)/per);q=((t+ph)%per)/per;r=np.random.default_rng(1000*k+c);z=r.uniform(.06,.94);sg=r.choice((-1,1));l=(.35+3.4*r.random()**2.2)*math.sin(q*pi)**.5*ou;x0=np.interp(z,s,axe)+sg*1.25*np.interp(z,s,env)*ou;a=r.uniform(-.9,.9);u=np.linspace(0,1,mf);P=np.stack([x0+sg*np.cos(a)*l*u,-.3-.6*u*r.uniform(-1,1.5),z*hh+np.sin(a)*l*u+.35*l*u*u],1);P[1:]+=np.cumsum(r.normal(0,.075,(mf-1,3)),0)*np.array([1,.6,1]);P[:,2]=np.maximum(P[:,2],.05);V.append(tube(P,.013*(1-u)**.7*min(1,l)+.0012,4)[0])
    E['fil'].data.vertices.foreach_set('co',np.concatenate(V).astype('f4').ravel());E['fil'].data.update();E['fil'].location=pos
    for o,a,r,z,v,am,ph,w in E['deb']:
        q=a+t*v;zz=z+am*math.sin(t*.9+ph[0]);o.location=pos+Vector((math.cos(q)*r,math.sin(q)*r*.8,max(.1,zz)*min(1,ou*1.1)+.05));o.rotation_euler=tuple(ph+w*t)
    for o in E['sol']:o.location=pos+Vector((0,0,.07));o.scale=(max(.01,min(1,ou)),)*2+(1,)
    E['fis'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=10*bat*min(1,ou);c=E['carte'];c.location=pos+Vector((0,NP*.42+.3,hh*.47));E['rai'].node_tree.nodes['temps'].outputs[0].default_value=t*.22;E['rai'].node_tree.nodes['force'].outputs[0].default_value=.20*bat*min(1.2,ou)
    for o,p in zip(E['lum'],(11000,8000,420)):o.data.energy=p*bat*min(1.5,ou)*(h/15)**2;o.hide_render=ou<=0
    if dec and dec.brume:dec.halo('faille',.17*bat*min(1.4,ou),pos+Vector((0,0,hh*.46)))
    return E
# ───────────────────────── le vide
def vide(graine=2):
    """Le noir de l'entre-deux : sol de cendre qui se perd dans la nuit. Éclairer avec braise(pos,force)."""
    fabrique_textures();d=Decor('vide');g=np.random.default_rng(graine);d.brume=br=brume('brume vide',(.0010,.0013,.0020),.05,.6,2.,.97,(('braise',(0,0,1),(1.,.34,.07),0.,.035,1.,.22),))
    with d.groupe('sol'):
        n=260;a=np.linspace(-1,1,n);a=np.sign(a)*np.abs(a)**1.7*16;X,Y=np.meshgrid(a,a,indexing='ij');k1,k2=_nuage(512,2.4,201),_nuage(512,1.5,202);q=lambda k,e:k[((Y/e*512).astype(int))%512,((X/e*512).astype(int))%512];Z=.34*(q(k1,11.)-.5)*ss(.6,3.5,np.hypot(X,Y))+.055*(q(k1,3.1)-.5)+.022*(q(k2,1.3)-.5);I=np.arange(n*n).reshape(n,n);d.sol=objet('sol de cendre',np.stack([X,Y,flou_(Z,.7)],-1).reshape(-1,3),np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4),embrume(m_cendre('cendre',(.085,.086,.090)),br),True,None)
        m=embrume(m_pierre('eclat','pierre',1.2,(.25,.25,.27),1.,.01,.4),br);TY=[]
        for k in range(5):V,F_=roche(k+40,11,(1,.7,.35));o=objet('roche',V,F_,m,False);o.hide_render=True;TY.append(o)
        _gravats(TY,[(x,y,-.01) for x,y in g.normal(0,1.9,(140,2))],g,.008,.10)
    with d.groupe('ciel'):V,F_=revolution(np.array([[38*math.cos(t)]*24 for t in np.linspace(-.1,1.5,8)]),[38*math.sin(t) for t in np.linspace(-.1,1.5,8)],24);o=objet('ciel',V,F_,embrume(mat('ciel',Base_Color=(0,0,0),Roughness=1.,Specular_IOR_Level=0.)[0],br),True,None);o.visible_shadow=o.visible_diffuse=o.visible_glossy=False
    with d.groupe('lumieres'):d.froid=aire((-4.,9.,3.2),(0,0,.6),5,1.2,(.60,.75,1.),60);fond((.0006,.0008,.0012),1.)
    return d
def braise(pos,force=1.,t=0.,nom='braise',taille=1.,portee=1.15):
    """Braise flottante : petit charbon incandescent, sa lumière et son halo. Rappeler à chaque image avec sa nouvelle position. portee : distance (m) où sa lumière s'éteint."""
    E=_ETAT.get(nom);pos=Vector(pos);dec=_ETAT.get('decor')
    if E is None:
        V,F_=roche(91,15,(1,.8,.7));m,N,L,b=mat('charbon ardent',Base_Color=(.01,.008,.007),Roughness=1.);F=Formule(N,L);n=F.bruit(F.coord(),2.1,5.,.65,F.val('temps',0.));k=F.rampe(n,.36,.60);L.new(F.mel(k,(.8,.07,.006),(1.,.55,.16)),b.inputs['Emission Color']);L.new(F.m('MULTIPLY',F.m('ADD',.12,k),F.val('force',18.)),b.inputs['Emission Strength']);o=objet('braise',V,F_,m,False);o.visible_diffuse=o.visible_shadow=False;l=bpy.data.lights.new('braise','POINT');l.color=(1.,.42,.12);l.shadow_soft_size=.03;l.use_nodes=True;nt=l.node_tree;F2=Formule(nt.nodes,nt.links);nt.links.new(F2.rampe(F2.m('DIVIDE',nt.nodes.new('ShaderNodeLightPath').outputs['Ray Length'],F2.val('portee',portee)),1.,.26),nt.nodes['Emission'].inputs['Strength']);lo=bpy.data.objects.new('braise',l);bpy.context.scene.collection.objects.link(lo)
        h=m_carte('halo braise',(1.,.36,.08),1.,lambda F,uv:F.m('POWER',F.rampe(F.v('LENGTH',F.v('SUBTRACT',uv,(.5,.5,0.))),.5,0.),7.));c=carte('halo braise',[(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],h);_FACE.append((c,None));E=_ETAT[nom]=dict(o=o,l=lo,m=m,h=h,c=c)
    bat=1+.07*math.sin(t*5.1)+.05*math.sin(t*12.7+1);f=force*bat;E['o'].location=E['l'].location=pos;E['o'].scale=(.022*taille,)*3;E['o'].rotation_euler=(t*.5,t*.33,t*.7);E['c'].location=pos;E['c'].scale=(.24*taille*(.6+.4*min(2,f)),)*3;E['l'].data.energy=21*f**.8*taille**2;E['l'].hide_render=E['o'].hide_render=E['c'].hide_render=f<=0;E['m'].node_tree.nodes['force'].outputs[0].default_value=18*f;E['m'].node_tree.nodes['temps'].outputs[0].default_value=t*.6;E['h'].node_tree.nodes['force'].outputs[0].default_value=.45*f
    E['l'].data.node_tree.nodes['portee'].outputs[0].default_value=portee
    if dec and dec.brume:dec.halo('braise',.0032*f**.7,pos)
    return E
# ───────────────────────── ce qui flotte
def cendres(t,n=600,centre=(0,0,2),taille=(6,6,5),vent=(.10,-.05,-.28),part_braise=.1,grosseur=1.,graine=0,nom=None):
    """Cendres et braises en suspension dans une boîte. Ne dépend que de t ; une cendre qui sort revient de l'autre côté en s'effaçant. grosseur 1 : flocons de 4 à 16 mm."""
    nom=nom or f'cendres{graine}';E=_ETAT.get(nom);dec=_ETAT.get('decor')
    if E is None or E['n']!=n:
        g=np.random.default_rng(graine+70);b=np.array([[-1,-.55,0],[0,-.8,.25],[.95,-.5,-.05],[1,.45,.1],[.1,.75,.35],[-.9,.6,0]]);S=b[None]*g.uniform(.45,1.15,(n,6,1))*np.array([1,.8,.8]);r=4e-3*(1+3.*g.random(n)**2.6);e=np.arange(n)<round(n*part_braise);r[e]*=.62;F_=np.concatenate([np.array([[0,1,4,5],[1,2,3,4]])+6*i for i in range(n)]);C_=mat('cendre volante',Base_Color=(.20,.20,.21),Roughness=1.,Specular_IOR_Level=.1)[0];m,N,L,bb=mat('braise volante',Base_Color=(.01,.01,.01));F=Formule(N,L);a=F.coord('UV');x,y,_=F.xyz(a);k=F.m('ADD',.62,F.m('MULTIPLY',F.m('SINE',F.m('ADD',F.m('MULTIPLY',F.val('temps',0.),F.m('ADD',2.,F.m('MULTIPLY',x,6.))),F.m('MULTIPLY',y,40.))),.38));L.new(F.mel(x,(1.,.22,.03),(1.,.52,.16)),bb.inputs['Emission Color']);L.new(F.m('MULTIPLY',k,F.val('force',14.)),bb.inputs['Emission Strength'])
        if dec and dec.brume:embrume(C_,dec.brume);embrume(m,dec.brume)
        o=objet('cendres',np.zeros((n*6,3)),F_,C_,False);o.data.materials.append(m);o.data.polygons.foreach_set('material_index',np.repeat(e,2).astype('i4'));u=np.repeat(g.random((n,2)),8,0).astype('f4');o.data.uv_layers.new().data.foreach_set('uv',u.ravel());o.visible_shadow=o.visible_diffuse=False;ax=g.normal(size=(n,3));ax/=np.linalg.norm(ax,axis=1,keepdims=True);E=_ETAT[nom]=dict(n=n,o=o,m=m,S=S*r[:,None,None],e=e,p=g.random((n,3)),v=g.uniform(.55,1.35,(n,1)),ax=ax,w=g.uniform(.5,3.2,n),ph=g.uniform(0,6.28,(n,3)),fr=g.uniform(.25,.9,(n,3)))
        if dec:dec.g.setdefault('cendres',[]).append(o)
    c=np.array(centre,float);T=np.array(taille,float);W=np.array(vent,float);mo=np.where(E['e'],-.35,1.)[:,None]*np.array([0,0,1.])+np.array([1,1,0]);p=E['p']*T+W*E['v']*mo*t+.16*np.sin(t*E['fr']*2+E['ph'])+.05*np.sin(t*E['fr']*5.3+E['ph'][:,::-1]);p=(p-c+T/2)%T;fo=np.clip(np.minimum(p,T-p)/(T*.07),0,1).min(1);p=p-T/2+c
    a=E['ph'][:,0]+t*E['w'];K=E['ax'];S=E['S']*(grosseur*fo)[:,None,None];ca,sa=np.cos(a)[:,None,None],np.sin(a)[:,None,None];k=K[:,None];V=S*ca+np.cross(np.broadcast_to(k,S.shape),S)*sa+k*(S*k).sum(-1,keepdims=True)*(1-ca)+p[:,None];E['o'].data.vertices.foreach_set('co',V.astype('f4').ravel());E['o'].data.update();E['m'].node_tree.nodes['temps'].outputs[0].default_value=t;return E['o']
def poussiere(t0,t,pos,force=1.,graine=0,sens=None,teinte=(.24,.245,.26)):
    """Choc à l'instant t0 : couronne basse de poussière (centre dégagé), éclats de pierre. force 1 : environ 3 m. Invisible avant t0 et après ~4 s. sens : direction (x,y) vers laquelle la poussière part surtout."""
    nom=f'poussiere{graine}';E=_ETAT.get(nom);dec=_ETAT.get('decor');NC,NE=11,70;pos=Vector(pos);d=t-t0
    if E is None:
        g=np.random.default_rng(graine+500);m,N,L,b=mat('souffle');o_=next(n for n in N if n.type=='OUTPUT_MATERIAL');N.remove(b);F=Formule(N,L);uv=F.coord('UV');info=N.new('ShaderNodeObjectInfo').outputs;f=F.tex('fumee.jpg',F.v('ADD',F.v('MULTIPLY',uv,(.62,.62,1)),F.vec(info['Random'],F.m('MULTIPLY',info['Random'],7.3),0.)),1.,False,False)[0];r=F.v('LENGTH',F.v('SUBTRACT',uv,(.5,.5,0.)));a=F.m('MULTIPLY',F.m('MULTIPLY',F.rampe(F.m('ADD',r,F.m('MULTIPLY',F.m('SUBTRACT',f,.5),.22)),.47,.08),F.rampe(f,.0,.85,.30,1.)),info['Alpha'],borne=True) if 0 else F.m('MULTIPLY',F.m('MULTIPLY',F.rampe(F.m('ADD',r,F.m('MULTIPLY',F.m('SUBTRACT',f,.5),-.22)),.47,.06),F.rampe(f,.0,.85,.30,1.)),info['Alpha']);di=N.new('ShaderNodeBsdfDiffuse');di.inputs[0].default_value=(*teinte,1);tl=N.new('ShaderNodeBsdfTranslucent');tl.inputs[0].default_value=(*teinte,1);x=N.new('ShaderNodeMixShader');x.inputs[0].default_value=.5;L.new(di.outputs[0],x.inputs[1]);L.new(tl.outputs[0],x.inputs[2]);em=N.new('ShaderNodeEmission');em.inputs[0].default_value=(*teinte,1);em.inputs[1].default_value=.02;ad=N.new('ShaderNodeAddShader');L.new(x.outputs[0],ad.inputs[0]);L.new(em.outputs[0],ad.inputs[1]);tr=N.new('ShaderNodeBsdfTransparent');y=N.new('ShaderNodeMixShader');L.new(a,y.inputs[0]);L.new(tr.outputs[0],y.inputs[1]);L.new(ad.outputs[0],y.inputs[2]);L.new(y.outputs[0],o_.inputs[0]);C=[]
        for k in range(NC):
            o=carte('souffle',[(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],m);_FACE.append((o,None));o['rouli']=g.uniform(-3,3);col=k>=10;a=k/10*2*pi+g.normal(0,.2);v=np.array([math.cos(a),math.sin(a),.05])*g.uniform(1.25,1.7) if not col else np.array([.3,.5,.55])
            if sens is not None and not col:v[:2]=v[:2]*.6+np.array(sens,float)[:2]*1.1
            C.append((o,v,g.uniform(.62,.95),g.uniform(.50,.72)*(.45 if col else 1)))
        S=[roche(graine*9+600+k,8,(1,.8,.6)) for k in range(6)];T=Tas();sh=[];
        for k in range(NE):V,F_=S[k%6];e=.03+.24*g.random()**4;T.plus(V*e,F_);sh.append((V*e,))
        MA=m_pierre('eclats de pierre','pierre',1.,(.34,.35,.38),1.,.02,0.);MA=embrume(MA,dec.brume) if dec and dec.brume else MA;o=T.objet('eclats',MA,False);a=g.uniform(0,2*pi,NE);h=g.uniform(.5,3.4,NE);VV=np.stack([np.cos(a)*h,np.sin(a)*h,g.uniform(1.6,6.5,NE)],1)
        if sens is not None:VV[:,:2]+=np.array(sens,float)[:2]*g.uniform(.5,3,(NE,1))
        ax=g.normal(size=(NE,3));ax/=np.linalg.norm(ax,axis=1,keepdims=True);E=_ETAT[nom]=dict(C=C,o=o,sh=[q[0] for q in sh],V=VV,ax=ax,w=g.uniform(3,14,NE))
        if dec:dec.g.setdefault('poussiere',[]).extend([c[0] for c in C]+[o])
    vis=0<=d<4.5
    for o,v,s,al in E['C']:
        k=1-math.exp(-2.6*max(d,0));R=1.45*force*k;e=force*s*(.30+.80*k+.14*max(d,0));o.location=pos+Vector(v*(R+.35*force))+Vector((0,0,e*.34+.05*max(d,0)));o.scale=(e*1.35,e*.62,e);a=al*min(1,max(d,0)/.06+.35)*math.exp(-.75*max(d,0))*(1-min(1,max(0,(d-3)/1.5)));o.color=(1,1,1,a);o.hide_render=not vis or a<.01
    V=[];g_=9.8
    for S,v,ax,w in zip(E['sh'],E['V'],E['ax'],E['w']):v=v*[force**.5]*3;tl=(v[2]+math.sqrt(v[2]**2+2*g_*.05))/g_;u=min(max(d,0),tl);p=np.array([v[0]*u,v[1]*u,.05+v[2]*u-g_*u*u/2]);a=w*u;V.append(S@np.array(Matrix.Rotation(a,3,Vector(ax))).T+p)
    E['o'].data.vertices.foreach_set('co',(np.concatenate(V)+np.array(pos)).astype('f4').ravel());E['o'].data.update();E['o'].hide_render=d<0;return E
def cratere(pos,k=1.,taille=1.,lueur_=0.,graine=0,mt=None):
    """Impact : le sol s'enfonce et les dalles se soulèvent en étoile. k : 0 intact … 1 ; taille 1 : 2,6 m de rayon ; lueur_ : braise entre les dalles."""
    nom=f'cratere{graine}';E=_ETAT.get(nom);dec=_ETAT.get('decor');pos=Vector(pos)
    if E is None:
        g=np.random.default_rng(graine+900);br=dec.brume if dec else None;mt=mt or bpy.data.materials.get('basalte') or bpy.data.materials.get('bitume arrache') or m_pierre('basalte','pierre',.5,(.20,.205,.22),1.,.03,.2,rugueux=.6);L_=[];ray=np.array([.05,.55,1.25,2.0,2.75])*taille
        for a in range(4):
            n=(6,9,13,17)[a];b=np.sort((np.arange(n)+g.uniform(-.3,.3,n))/n*2*pi)
            for i in range(n):
                a0,a1=b[i],b[(i+1)%n]+(2*pi if i==n-1 else 0);r0,r1=ray[a],ray[a+1]*g.uniform(.86,1.14)
                if a==3 and g.random()<.45:continue
                m=np.linspace(a0,a1,4);P=np.concatenate([np.stack([np.cos(m)*r1,np.sin(m)*r1],1)*g.uniform(.93,1.07,(4,1)),np.stack([np.cos(m[::-1])*r0,np.sin(m[::-1])*r0],1)[[0,-1]]]);c=P.mean(0);T=Tas();dalles([P-c],g,T,.20*taille,.012,.02,0.,0.);V=np.concatenate(T.V);am=(a0+a1)/2
                incl={0:-.10,1:-.52,2:.50,3:.16}[a]*g.uniform(.6,1.3);z={0:-.52,1:-.20,2:.14,3:.01}[a]*taille*g.uniform(.75,1.25);L_.append((V,np.array([*c,0]),am,incl,z,g.normal(0,.10),T.F))
        T=Tas();[T.plus(q[0],[np.concatenate(f) for f in q[6].values()]) for q in L_];o=T.objet('cratere',mt,False);V,F_=revolution(np.stack([np.full(40,r)*taille for r in(2.3,1.5,.8,.02)]),[.02,-.28*taille,-.60*taille,-.70*taille],40);m,N,L,b=mat('fond du cratere',Base_Color=(.02,.018,.018),Roughness=1.);F=Formule(N,L);q=F.m('MULTIPLY',F.rampe(F.bruit(F.coord(),2.6,5.,.65),.44,.66),F.rampe(F.v('LENGTH',F.coord()),1.75*taille,1.1*taille));b.inputs['Emission Color'].default_value=(1.,.33,.06,1);L.new(F.m('MULTIPLY',q,F.val('force',0.)),b.inputs['Emission Strength']);c=objet('fond du cratere',V,F_,embrume(m,br) if br else m,True,None);TY=[]
        for i in range(5):V,F_=roche(graine*7+800+i,12,(1,.8,.6));r=objet('roche',V,F_,mt,False);r.hide_render=True;TY.append(r)
        G=[]
        for i in range(70):a=g.uniform(0,2*pi);r=taille*(1.1+abs(g.normal(0,1.1)));e=taille*(.04+.26*g.random()**3);q=copie(TY[i%5],ech=e,rot=tuple(g.uniform(0,6,3)),nom='gravat');G.append((q,a,r,e))
        sols=[q for q in bpy.data.objects if q.name.split('.')[0] in('dalles','dalles allee','route','sol de cendre','cendre au sol')];R0={}
        for q in sols:v=np.empty(len(q.data.vertices)*3,'f4');q.data.vertices.foreach_get('co',v);R0[q.name]=v.reshape(-1,3)
        E=_ETAT[nom]=dict(L=L_,o=o,c=c,m=m,G=G,sols=sols,R0=R0)
        if dec:dec.g.setdefault('cratere',[]).extend([o,c]+[q[0] for q in G])
    V=[]
    for S,c,am,incl,z,rl,_ in E['L']:ax=Vector((-math.sin(am),math.cos(am),0));R=np.array(Matrix.Rotation(incl*k,3,ax)@Matrix.Rotation(rl*k,3,Vector((math.cos(am),math.sin(am),0)))).T;V.append(S@R+c+[0,0,z*k+.015])
    E['o'].data.vertices.foreach_set('co',(np.concatenate(V)+np.array(pos)).astype('f4').ravel());E['o'].data.update();E['o'].hide_render=E['c'].hide_render=k<=0;E['c'].location=pos;E['m'].node_tree.nodes['force'].outputs[0].default_value=9*lueur_*k
    for q,a,r,e in E['G']:q.location=pos+Vector((math.cos(a)*r*(.5+.5*k),math.sin(a)*r*(.5+.5*k),e*.25));q.hide_render=k<=0
    for q in E['sols']:
        v=E['R0'][q.name].copy();r=np.hypot(v[:,0]-pos.x,v[:,1]-pos.y)/taille;m=r<2.35;v[m,2]-=(.9*taille*ss(2.35,1.6,r[m])+.25*taille)*min(1,k*3);q.data.vertices.foreach_set('co',v.ravel());q.data.update()
    return E
# ───────────────────────── aperçus
def silhouette(pos,cap=0.,T=1467,peau=None):   # un passant de 1,8 m, pour l'échelle
    m=peau or bpy.data.materials.get('passant') or mat('passant',Base_Color=(.035,.036,.040),Roughness=.7)[0];a=Corps(D+'perso/noe.npz',dict.fromkeys(['corps','top','bottom','shoes','hair'],m));a.place(BVH(D+'../cinema/marche.bvh'),T,pos,cap);return a
APERCUS=('salle','bas','porte','rue','vide')
def _noe(pos,cap,geste,t):   # le vrai Noé s'il est disponible, sinon un passant
    try:
        import humains as HU,gestes as GE;n=HU.Noe(False);n.place(GE.geste(geste),GE.T(geste,t),pos,cap,plus=GE.plus(geste,t,None),ancre=0,t=t);return n
    except Exception as e:print('sans Noé :',e);return silhouette(pos,cap)
def apercu(nom):
    """Monte un décor avec sa caméra d'aperçu ; sert aussi d'exemple d'utilisation."""
    nouvelle()
    if nom in('salle','bas','porte'):
        d=salle(porte=.20 if nom=='porte' else 0.)
        if nom=='porte':silhouette((.95,-27.6,0),-.25,1500)
        else:[silhouette((x,y,0),pi+.1*x,T) for x,y,T in((.55,-14,1467),(-.7,-12.4,1500),(1.45,-11.2,1480))]
        if nom=='bas':silhouette((.5,16.6,0),pi,1500)
        cendres(1.,900,(0,-22 if nom=='salle' else 12 if nom=='bas' else -24,4),(10,16,9),part_braise=.05,grosseur=1.3);d.embrume()
        if nom=='salle':camera((.35,-28.2,1.1),(-.1,0,7.6),21)
        if nom=='bas':d.cache('porte');camera((-1.9,8.,.35),(.25,25,6.9),24)
        if nom=='porte':d.cache('fond','trone');camera((1.3,-18.2,.9),(-.15,-30,6.3),24)
    elif nom=='rue':
        d=rue();faille(1.);[silhouette((x,y,.07),pi,T) for x,y,T in((-.9,-3.4,1467),(.5,-4.6,1500),(1.5,-3.9,1480),(.1,-9.3,1510))];cendres(1.,900,(0,-2,4),(14,26,9),part_braise=.25,grosseur=1.6);d.embrume();camera((.75,-17.5,.62),(-.1,12,6.3),29)
    else:
        d=vide();n=_noe((0,0,0),0.,'couche',.5);c=n.point('head') if hasattr(n,'i') else Vector((0,0,.2));d.froid.data.energy=150;aire(c+Vector((1.2,.9,1.1)),c,.5,.5,FROID,11);braise(c+Vector((-.12,-.30,.52)),.5,1.,taille=.9,portee=1.3);cendres(1.,700,c+Vector((0,0,1.1)),(3,3.4,2.6),part_braise=.05,grosseur=.8);d.embrume();a=Vector((c.x,c.y,0));v=Vector((1.35,-1.15,0));camera(a+v+Vector((0,0,.62)),a+Vector((-.02,-.12,.50)),40,c,2.8)
    return d
if __name__=='__main__':
    sys.modules.setdefault('decors',sys.modules['__main__']);noms=[a for a in sys.argv[1:] if a in APERCUS] or APERCUS;nb=[int(a) for a in sys.argv[1:] if a.isdigit()]+[60,8];nb=nb if len(nb)==4 else [60,8];S_=os.environ.get('SORTIE','/tmp/claude-0/s/589975577628/scratchpad/an/decors/')
    for n in noms:t=time.time();apercu(n);print('DECOR',n,round(time.time()-t,1),'s',flush=True);rendu(f'{S_}{n}.png',nb[0],nb[1]);Image.open(f'{S_}{n}.png')
