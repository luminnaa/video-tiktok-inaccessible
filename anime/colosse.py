# LE COLOSSE : gardien de pierre et de cendre (4,5 m). Tout est créé par code (aucun élément téléchargé).
# python colosse.py fabrique          -> retaille les blocs (perso/colosse.npz) et les textures (tex/colosse_*), environ 2 min
# python colosse.py SORTIE vues pct ech -> images d'aperçu (oeil,debout,frappe,fendu,...)
from commun import *
from scipy.ndimage import gaussian_filter,map_coordinates
from scipy.spatial import cKDTree
NPZ=D+'perso/colosse.npz'
# ======================= TEXTURES (numpy, se répètent sans couture) =======================
def _spectre(n,pente,g,etire=(1,1),bas=1.):   # bruit fractal périodique
    r=np.random.default_rng(g);f=np.fft.fftfreq(n)*n;y,x=np.meshgrid(f*etire[1],f*etire[0],indexing='ij');k=np.hypot(x,y);k[0,0]=1;a=np.where(k<bas,0,k**-pente);a[0,0]=0
    h=np.fft.ifft2(np.fft.fft2(r.standard_normal((n,n)))*a).real;return h/h.std()
def _bords(n,nb,g,ondule=.02,k=3):   # distance au bord des cellules (fissures), périodique
    r=np.random.default_rng(g);p=r.random((nb,2));u=(np.arange(n)+.5)/n;X=np.stack(np.meshgrid(u,u),-1).reshape(-1,2);X=X+np.stack([_spectre(n,1.7,g+5).ravel(),_spectre(n,1.7,g+6).ravel()],1)*ondule
    d,i=cKDTree(p,boxsize=1).query(X%1,k=k);return ((d[:,1]-d[:,0])/2).reshape(n,n),d[:,0].reshape(n,n),i[:,0].reshape(n,n)
def _eclats(n,nb,g,ondule):   # petites facettes de pierre cassée, périodiques
    r=np.random.default_rng(g);p=r.random((nb,2));a=r.random(nb)*6.283;u=(np.arange(n)+.5)/n;X=np.stack(np.meshgrid(u,u),-1).reshape(-1,2)+np.stack([_spectre(n,1.5,g+5).ravel(),_spectre(n,1.5,g+6).ravel()],1)*ondule;_,i=cKDTree(p,boxsize=1).query(X%1);d=(X-p[i]+.5)%1-.5;h=(d[:,0]*np.cos(a[i])+d[:,1]*np.sin(a[i]))*(.4+r.random(nb)[i])+.25*(r.random(nb)[i]-.5)/nb**.5;h=h.reshape(n,n);return h/h.std()
def _s(a,b,x):k=np.clip((x-a)/(b-a),0,1);return k*k*(3-2*k)
def textures(n=1024):
    from PIL import Image,ImageDraw,ImageFilter
    # pierre : R = hauteur, V = teinte, B = petites veines
    gros=_spectre(n,1.5,1);moyen=_spectre(n,1.05,2,bas=6);fin=_spectre(n,.45,3,bas=60);e1,_,_=_bords(n,34,4,.030);e2,_,_=_bords(n,150,5,.014);_,t1,_=_bords(n,2600,6,.001,2);_,t2,_=_bords(n,420,7,.004,2)
    ou1=_s(-.2,1.0,_spectre(n,1.6,8));ou2=_s(.1,1.2,_spectre(n,1.6,9));cr1=np.exp(-(e1/(.0016+.0022*ou1))**2)*ou1;cr2=np.exp(-(e2/.0013)**2)*ou2
    trous=_s(.0062,.0015,t1)*_s(.2,1.1,_spectre(n,1.3,10))+.9*_s(.013,.004,t2)*_s(.5,1.4,_spectre(n,1.3,11))
    ciseau=(_spectre(n,1.0,12,(1,.16),9)*_s(-.3,.9,_spectre(n,1.7,13))+_spectre(n,1.0,14,(.16,1),9)*_s(.3,1.2,_spectre(n,1.7,15)))   # coups de ciseau dans deux sens
    ecl=.62*_eclats(n,260,40,.016)+.38*_eclats(n,1700,41,.007);me=_s(-.5,.6,_spectre(n,1.5,42));H=.15*gros+.11*moyen+.035*fin+.040*ciseau+.15*ecl*me-1.15*cr1-.6*cr2-.62*trous;H=_s(-1.35,1.0,H)
    C=.55*_spectre(n,1.3,16)+.30*moyen+.22*ecl*me+.15*fin+.45*_s(1.3,2.4,_spectre(n,.25,17,bas=90))-.9*trous-1.1*cr1;C=_s(-2.6,2.6,C)
    f1,_,_=_bords(n,60,18,.035);f2,_,_=_bords(n,240,19,.02);V=np.maximum(np.exp(-(f1/.0034)**2)*_s(-.7,.6,_spectre(n,1.6,20)),.75*np.exp(-(f2/.0022)**2)*_s(0,1,_spectre(n,1.6,21)))
    Image.fromarray((np.stack([H,C,V],-1)*255).clip(0,255).astype('u1')).save(D+'tex/colosse_pierre.jpg',quality=90,subsampling=0)
    # gravures : moitié haute = plastron (1,8 x 0,9 m), moitié basse = deux frises (0,8 x 0,2 m) ; blanc = creusé
    q=2;W=1024*q;im=Image.new('L',(W,W),0);dr=ImageDraw.Draw(im);P=lambda x,y:(W/2+x*W/1.8,W/4-y*W/1.8)   # x,y en mètres depuis le centre du plastron
    def tr(pts,e):dr.line([P(*p) for p in pts],fill=255,width=int(e*W/1.8),joint='curve')
    def rond(x,y,r,e=0):
        a,b=P(x-r,y+r),P(x+r,y-r);dr.ellipse([*a,*b],outline=255,width=int(e*W/1.8)) if e else dr.ellipse([*a,*b],fill=255)
    t=np.linspace(0,1,60)
    for s in(-1,1):
        for de,ep in((0,.020),(.045,.009)):tr([(s*(.80-de)*math.sin(a*math.pi/2)**.55,.40-de-(.80-2*de)*(1-math.cos(a*math.pi/2))**.9) for a in t],ep);tr([(0,.40-de),(s*(.02),.40-de)],ep)
        for i in range(6):   # flammes-ailes de chaque côté de l'épée
            a0=.30+i*.17;L=.46-.030*i;tr([(s*(.075+L*u*math.cos(a0*(1-.35*u))*1.15),-.20+.07*i*.9+L*u*math.sin(a0*(1-.35*u)+.25)*.62) for u in t],.013-.001*i)
    dr.polygon([P(-.034,.16),P(.034,.16),P(.026,-.30),P(0,-.37),P(-.026,-.30)],fill=255);dr.polygon([P(-.006,.14),P(.006,.14),P(.004,-.28),P(-.004,-.28)],fill=0);tr([(-.15,.172),(-.07,.19),(.07,.19),(.15,.172)],.026);tr([(0,.19),(0,.30)],.020);rond(0,.318,.026)
    for i in range(7):   # les sept braises
        a=math.pi*(.5+(i-3)*.118);x,y=.60*math.cos(a)*1.02,-.27+.60*math.sin(a)*1.03
        if i==3:continue
        rond(x,y,.040,.012);rond(x,y,.014)
    f=W/.8;y0=W*.5;h=W*.25   # frise A : tresse
    for j in range(3):tr2=[((x/400)*W,y0+h*.5+math.sin(x/400*math.pi*2*4+j*2*math.pi/3)*h*.20) for x in range(-8,409)];dr.line(tr2,fill=255,width=int(h*.055),joint='curve')
    for j in range(24):dr.ellipse([((j+.5)/24)*W-h*.022,y0+h*.5-h*.022,((j+.5)/24)*W+h*.022,y0+h*.5+h*.022],fill=255)
    for y in(.10,.17,.83,.90):dr.line([(0,y0+h*y),(W,y0+h*y)],fill=255,width=int(h*(.045 if y in(.10,.90) else .022)))
    y0=W*.75   # frise B : dents et losanges
    for j in range(12):
        x0=j/12*W;w=W/12;dr.polygon([(x0+w*.08,y0+h*.24),(x0+w*.92,y0+h*.24),(x0+w*.5,y0+h*.56)],fill=255);dr.polygon([(x0+w*.35,y0+h*.28),(x0+w*.65,y0+h*.28),(x0+w*.5,y0+h*.40)],fill=0);dr.line([(x0,y0+h*.34),(x0-w*0+w*.0,y0+h*.34)],fill=255);dr.line([(x0,y0+h*.74),(x0+w*.25,y0+h*.62),(x0+w*.5,y0+h*.74),(x0+w*.75,y0+h*.62),(x0+w,y0+h*.74)],fill=255,width=int(h*.03))
    for y in(.10,.17,.84,.91):dr.line([(0,y0+h*y),(W,y0+h*y)],fill=255,width=int(h*(.045 if y in(.10,.91) else .022)))
    im=im.filter(ImageFilter.GaussianBlur(4)).resize((1024,1024),Image.LANCZOS);im.save(D+'tex/colosse_grave.png',optimize=True)
    # oeil : vu de face, rayon 1 = bord du globe ; R = chaleur, V = relief
    m=768;u=(np.arange(m)+.5)/m*2-1;X,Y=np.meshgrid(u,-u);a=np.arctan2(Y,X);r=np.hypot(X,Y);g=np.random.default_rng(9)
    def per(nb,g):z=np.random.default_rng(g).standard_normal(nb);z=gaussian_filter(z,1.2,mode='wrap');z/=z.std();return lambda t,dec=0:np.interp(((t/(2*np.pi)+dec)%1)*nb,np.arange(nb+1),np.r_[z,z[0]])
    b2=_spectre(1024,1.4,30)[:m,:m];b3=_spectre(1024,.9,31,bas=8)[:m,:m];aw=a+b2*.018*(r*2)
    fib=.5*per(420,1)(aw+.02*np.sin(r*40))+.35*per(150,2)(aw)+.35*per(900,3)(aw);bord=.50+.018*per(60,4)(a)+.008*b3;fente=np.abs(X)/(.052*np.sqrt(np.clip(1-(np.abs(Y)/.40)**2,1e-4,1))+1e-4)+(np.abs(Y)>.40)*9+.10*b3
    iris=_s(0,-.05,r-bord);dp=np.clip((fente-1)*.05,0,1);ch=.50+.16*fib+.50*np.exp(-dp/.045)+.26*np.exp(-((r-.30-.02*per(80,5)(a))/.030)**2)-.50*_s(.34,.52,r);ch*=iris*_s(.8,1.5,fente)
    ec,_,_=_bords(1024,90,33,.03);ec=ec[:m,:m];sclere=np.exp(-(ec/.0042)**2)*(.34+.34*_s(.95,.50,r))*_s(.0,.06,r-bord);ch=np.maximum(ch,sclere)
    rel=.5+.10*fib*iris-.35*np.exp(-(ec/.006)**2)*(1-iris)+.06*b3-.3*np.exp(-((r-bord)/.02)**2);Image.fromarray((np.stack([ch.clip(0,1),rel.clip(0,1),ch*0],-1)*255).astype('u1')).save(D+'tex/colosse_oeil.jpg',quality=92,subsampling=0)
# ======================= SCULPTURE : champs de distance taillés puis maillés =======================
# repère de chaque os : x = sa gauche, -y = devant, z = haut ; les membres pendent vers -z
_BR=None
def bruit(P,f,g=0,oc=1):   # bruit lisse 3D, écart-type 1, f bosses par mètre
    global _BR
    if _BR is None:v=gaussian_filter(np.random.default_rng(7).standard_normal((96,)*3),2.,mode='wrap').astype('f4');_BR=v/v.std()
    o=0;a=1
    for i in range(oc):o=o+a*map_coordinates(_BR,(P*(f*10*2**i)+np.random.default_rng([g,i]).random(3)*96).T,order=1,mode='grid-wrap');a*=.5
    return o
def cellules(P,t,g):   # éclats : cellules irrégulières, chacune avec son orientation
    n=int(2/t)+1;ax=np.arange(-n,n+1)*t;S=np.stack(np.meshgrid(ax,ax,ax,indexing='ij'),-1).reshape(-1,3);r=np.random.default_rng([g,int(t*1000)]);S=S+r.uniform(-.48,.48,S.shape)*t;U=r.standard_normal(S.shape);U/=np.linalg.norm(U,axis=1,keepdims=True)
    q=((S>P.min(0)-2*t)&(S<P.max(0)+2*t)).all(1);S,U=S[q],U[q];d,i=cKDTree(S).query(P,k=2,workers=4);e=(d[:,1]**2-d[:,0]**2)/(2*np.linalg.norm(S[i[:,0]]-S[i[:,1]],axis=1));i=i[:,0];return d[:,0],e,((P-S[i])*U[i]).sum(1)   # distance à la graine, distance au bord, hauteur de l'éclat
def tourne(x=0,y=0,z=0):return np.array(Matrix.Rotation(math.radians(z),3,'Z')@Matrix.Rotation(math.radians(y),3,'Y')@Matrix.Rotation(math.radians(x),3,'X'))
def taille(P,c,demi,g,n=14,a=.72,b=.95,R=None):   # bloc équarri dont les coins ont sauté
    q=P-np.array(c,'f4');q=q@np.asarray(R,'f4') if R is not None else q;h=np.array(demi,'f4');d=(np.abs(q)-h).max(1);r=np.random.default_rng([g,77]);U=r.standard_normal((n,3));U/=np.linalg.norm(U,axis=1,keepdims=True)
    for u,k in zip(U,r.uniform(a,b,n)):d=np.maximum(d,q@u.astype('f4')-k*np.abs(u)@h)
    return d
def ell(P,c,r):r=np.array(r,'f4');return (np.linalg.norm((P-np.array(c,'f4'))/r,axis=1)-1)*r.min()
def fut(P,K,p=3.):   # colonne de section variable : lignes (z, rayon x, rayon y, décalage x, décalage y)
    K=np.array(sorted(K),float);z=P[:,2];rx,ry,cx,cy=[np.interp(z,K[:,0],K[:,j]) for j in(1,2,3,4)];d=(((np.abs(P[:,0]-cx)/rx)**p+(np.abs(P[:,1]-cy)/ry)**p)**(1/p)-1)*np.minimum(rx,ry);return np.maximum(d,np.maximum(z-K[-1,0],K[0,0]-z))
def doux(a,b,k):h=np.clip(.5+.5*(b-a)/k,0,1);return b+(a-b)*h-k*h*(1-h)
bosse=lambda x,l:np.exp(-(x/l)**2)
scie=lambda z,h,e:e*(1-(z/h)%1)   # plaques qui se recouvrent
plan=lambda P,n,o:P@np.array(n,'f4')-o
BLOCS=[]
class Bloc:
    """os, forme f(P), faces, graine, casse 0..1 (taillé -> brut), fiss (présence des fissures), tf (taille des fissures), coupes [(normale, décalage, sens, jeu, graine)], uv(P)->(u,v,masque), coeur(P)->0..1"""
    def __init__(s,nom,os,f,faces,g,casse=.5,fiss=0.,tf=.5,coupes=(),uv=None,coeur=None,pas=.014,amp=1.,prof=.014):s.__dict__.update(locals());BLOCS.append(s)
    def coupe(s,P):
        r=None
        for n,o,sens,jeu,g in s.coupes:n=np.array(n,'f4');c=P@(n/np.linalg.norm(n))-o+.055*bruit(P,.9,g,2)+.22*cellules(P,.26,g)[2]+.008*bruit(P,6,g+1);c=c*sens+jeu/2;r=c if r is None else np.maximum(r,c)
        return r
    def finition(s,P,d,tout=False):
        g=s.g;k=s.amp;m=_s(-.3,.5,bruit(P,.8,g,2)+2.4*(s.casse-.5));_,_,e1=cellules(P,.30,g);_,_,e2=cellules(P,.115,g+1);d=d+k*(m*(.016+.30*e1+.26*e2)+.005*bruit(P,2.2,g+2,2)+.0028*bruit(P,8,g+3))
        if s.uv:
            u,v,q=s.uv(P);d=d+s.prof*q*(1-.8*m)*map_coordinates(s.grave(),[(1-v)%1*1023,u%1*1023],order=1,mode='grid-wrap')
        _,e,_=cellules(P+.05*np.stack([bruit(P,1.6,g+i) for i in(5,6,7)],1)+.012*np.stack([bruit(P,7,g+i) for i in(5,6,7)],1),s.tf,g+4);pr=_s(.15,1.15,bruit(P,.7,g+8,2)+s.fiss);w=(.007+.009*pr*(1+.3*bruit(P,3,g+9)))*(.30+.70*k);d=d+.055*k*pr*np.exp(-(e/w)**2)
        return (d,pr*np.exp(-(e/w)**2),pr*np.exp(-(e/.065)**2),m,e) if tout else d
    _gr=None
    def grave(s):
        if Bloc._gr is None:
            from PIL import Image;Bloc._gr=np.asarray(Image.open(D+'tex/colosse_grave.png').convert('L'),'f4')/255
        return Bloc._gr
def filet(C,mn,pas):   # surface d'un champ de distance (surface nets)
    sh=np.array(C.shape)-1;nc=int(sh.prod());pos=np.zeros((3,nc));nb=np.zeros(nc);Q=[];st=np.array([sh[1]*sh[2],sh[2],1])
    for ax in range(3):
        o=[ax,(ax+1)%3,(ax+2)%3];A=np.transpose(C,o);I=np.argwhere((A[:-1]<0)!=(A[1:]<0));I=I[(I[:,1:]>0).all(1)&(I[:,1]<A.shape[1]-1)&(I[:,2]<A.shape[2]-1)];v0=A[tuple(I.T)];v1=A[I[:,0]+1,I[:,1],I[:,2]];t=v0/(v0-v1);ids=[]
        for dj,dk in((1,1),(0,1),(0,0),(1,0)):
            c=np.zeros_like(I);c[:,o[0]]=I[:,0];c[:,o[1]]=I[:,1]-dj;c[:,o[2]]=I[:,2]-dk;k=c@st;ids.append(k);nb+=np.bincount(k,minlength=nc)
            for j,x in zip(o,(I[:,0]+t,I[:,1],I[:,2])):pos[j]+=np.bincount(k,x,nc)
        q=np.stack(ids,1);q[v0>=0]=q[v0>=0][:,::-1];Q.append(q)
    Q=np.concatenate(Q);u=np.unique(Q);inv=np.zeros(nc,int);inv[u]=np.arange(len(u));return (pos[:,u]/nb[u]).T*pas+mn,inv[Q]
def normales(V,F):
    n=np.zeros_like(V);f=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])
    for j in range(3):np.add.at(n,F[:,j],f)
    return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-9)
def sculpte(b,fin=1.):
    from scipy.ndimage import label
    def brut(P):
        d=b.f(P).astype('f4')
        if b.coupes:
            q=d<.16;d[q]=np.maximum(d[q],b.coupe(P[q]))
        return d
    ax=np.arange(-1.95,1.96,.065,'f4');G=np.stack(np.meshgrid(ax,ax,ax,indexing='ij'),-1).reshape(-1,3);q=G[brut(G)<.065];pas=b.pas/fin**.5;mn=q.min(0)-.10;mx=q.max(0)+.10;n=np.ceil((mx-mn)/pas).astype(int)+1
    P=np.stack(np.meshgrid(*[mn[i]+np.arange(n[i])*pas for i in range(3)],indexing='ij'),-1).reshape(-1,3).astype('f4');C=b.f(P).astype('f4');q=np.abs(C)<.15;C[q]=b.finition(P[q],C[q])
    if b.coupes:q=C<.10;C[q]=np.maximum(C[q],b.coupe(P[q]))
    C=C.reshape(n);l,nl=label(C<0)
    if nl>1:k=np.bincount(l.ravel())[1:].argmax()+1;C[(l>0)&(l!=k)]=.02
    l,nl=label(C>=0)
    if nl>1:C[(l>0)&(l!=l[0,0,0])]=-.02   # pas de trous à l'intérieur
    V,Q=filet(C,mn,pas);me=bpy.data.meshes.new('t');me.from_pydata(V,[],Q);o=bpy.data.objects.new('t',me);bpy.context.scene.collection.objects.link(o);z=o.modifiers.new('d','DECIMATE');z.ratio=min(1,b.faces*.785*fin/(2*len(Q)));z.use_collapse_triangulate=True
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();V=np.zeros(len(e.vertices)*3,'f4');e.vertices.foreach_get('co',V);V=V.reshape(-1,3);e.calc_loop_triangles();F=np.zeros(len(e.loop_triangles)*3,'i4');e.loop_triangles.foreach_get('vertices',F);F=F.reshape(-1,3);bpy.data.objects.remove(o);bpy.data.meshes.remove(me)
    # attributs par sommet : (feu, arête/creux, cendre) (gravure u, v, masque) (halo des fissures, plaie ouverte, casse)
    d0=b.f(V);N=normales(V.astype(float),F);_,feu,halo,m,e=b.finition(V,d0,True);rase=1-_s(.55,.9,np.abs(b.finition((V-.02*N).astype('f4'),d0,True)[4]-e)/.02);feu=feu*rase;pl=0*d0;lis=gaussian_filter(np.clip(C,-.09,.09),.028/pas);arete=map_coordinates(lis,((V-mn)/pas).T,order=1)/.028
    if b.coupes:pl=np.maximum(pl,_s(.06,.24,-d0))
    if b.coeur:pl=np.maximum(pl,b.coeur(V))
    cen=_s(.35,.95,N[:,2]+.22*bruit(V,2.5,b.g+20,2));u,v,q=b.uv(V) if b.uv else (0*d0,0*d0,0*d0);return V,F,np.stack([feu,np.clip(arete*.5+.5,0,1),cen,u,v,q*(1-.8*m),halo,pl,m],1).astype('f4')
# --- les blocs
def blocs():
    BLOCS.clear();x_=lambda P:P[:,0];y_=lambda P:P[:,1];z_=lambda P:P[:,2];az=lambda P,cx=0,cy=0:np.arctan2(P[:,0]-cx,-(P[:,1]-cy))
    # torse : cuirasse sculptée, fendue en trois
    KT=[(-.14,.46,.34,0,.02),(.15,.60,.46,0,0),(.5,.80,.57,0,-.02),(.9,.98,.61,0,-.03),(1.2,.93,.55,0,0),(1.42,.58,.38,0,.04)]
    def torse(P):
        x,y,z=P.T;av=_s(.1,-.15,y);d=fut(P,KT,2.5);li=.34+.16*np.abs(x);d=d-av*(.055*bosse(x,.09)+.030*bosse(z-li,.032)-.035*_s(li,li-.03,z)+.022*bosse(z-li+.17,.022)+.03*bosse(np.abs(x)-.42,.20)*_s(.5,.8,z));return np.maximum(d,-ell(P,(0,-.42,1.30),(.44,.46,.46)))
    uvT=lambda P:(P[:,0]/1.8+.5,.75+(P[:,2]-.80)/1.8,_s(.0,-.2,P[:,1])*_s(.34,.40,P[:,2])*_s(1.24,1.18,P[:,2])*_s(.88,.8,np.abs(P[:,0])))
    F1=((.875,0,-.4845),-.262);F2=((.10,.1,1),.60)
    Bloc('torse_d','torse',torse,7000,11,.20,-.1,.55,[(*F1,1,.05,31)],uvT,pas=.0135);Bloc('torse_g','torse',torse,5200,12,.45,.2,.45,[(*F1,-1,.05,31),(*F2,-1,.06,32)],uvT,pas=.0135);Bloc('torse_b','torse',lambda P:torse(P-np.array([.035,-.03,-.02],'f4')),3600,13,.40,.3,.4,[(*F1,-1,.05,31),(*F2,1,.06,32)],uvT,pas=.0135)
    # col brisé derrière la tête
    def col(P):
        x,y,z=P.T;y=y+.20;r=np.hypot(x,y);a=np.abs(np.arctan2(x,y));h=1.86-.50*_s(.5,1.7,a)+.05*np.round(3*np.sin(a*5+1));R=.60+.24*(z-1.1);return np.maximum.reduce([np.abs(r-R)-.10-.02*bosse(z-h+.07,.05),z-h,.92-z,(a-2.0)*.6])
    uvC=lambda P:(az(P,0,-.2)*.62/.8,.375+(P[:,2]-1.36)/.8,_s(-.1,.1,P[:,1]+.15)*0+_s(.10,.06,np.abs(P[:,2]-1.36)))
    Bloc('col_d','torse',col,2600,14,.40,-.3,.5,[((1,.25,.12),.06,1,.05,33)],uvC);Bloc('col_g','torse',lambda P:np.maximum(col(P),plan(P,(.35,0,.94),1.62)),1900,15,.60,0,.45,[((1,.25,.12),.06,-1,.05,33)],uvC)
    # dos : dalles empilées
    Bloc('dos_d','torse',lambda P:taille(P,(-.34,.46,1.02),(.46,.27,.62),41,16,.74,.95,tourne(-16,-8,6)),2600,16,.75,0,.5);Bloc('dos_g','torse',lambda P:taille(P,(.42,.42,.80),(.38,.26,.50),42,16,.72,.95,tourne(-10,14,-8)),2000,17,.85,.1,.45)
    # grande épaule : coque à lames, fendue, plus un éclat dressé
    AX=np.array([-.42,-.08,.90],'f4');AX/=np.linalg.norm(AX)
    def epD(P):
        q=P-np.array([-.12,0,.08],'f4');d=np.maximum(ell(q,(0,0,0),(.78,.74,.72)),taille(q,(0,0,0),(.76,.72,.70),43,20,.80,.97)-.02);co=(q@AX)/(np.linalg.norm(q,axis=1)+1e-6);th=np.arccos(np.clip(co,-1,1));d=d-scie(-th+2.02,.50,.075)-.022*bosse((th+.02)%.50-.05,.035);return np.maximum.reduce([d,-.40-P[:,2]+.25*P[:,0],plan(P,(1,0,.1),.46)])
    def uvE(P,c=(-.12,0,.08),r=.78,t0=1.30):
        q=P-np.array(c,'f4');n=np.linalg.norm(q,axis=1)+1e-6;th=np.arccos(np.clip(q@AX/n,-1,1));e1=np.cross(AX,[0,1,0]);e1/=np.linalg.norm(e1);e2=np.cross(AX,e1);a=np.arctan2(q@e1.astype('f4'),q@e2.astype('f4'));return a*r/.8,.125+(t0-th)*r/.8,_s(.115,.10,np.abs(t0-th))*_s(3.0,2.7,np.abs(a))
    Bloc('epD_av','epD',epD,5200,18,.28,.0,.55,[((.25,1,.12),.02,1,.05,34),((-.55,-.2,.8),.50,1,.05,35)],uvE);Bloc('epD_ar','epD',epD,3600,19,.55,.1,.5,[((.25,1,.12),.02,-1,.05,34)],uvE);Bloc('epD_haut','epD',lambda P:np.maximum(epD(P-np.array([-.03,-.02,.05],'f4')),.28-P[:,2]),2400,20,.55,.3,.4,[((.25,1,.12),.02,1,.05,34),((-.55,-.2,.8),.50,-1,.05,35)],uvE)
    Bloc('epD_pic','epD',lambda P:np.maximum.reduce([taille(P,(-.10,.30,.72),(.34,.20,.72),44,10,.80,.97,tourne(-9,-13,10)),plan(P,(.62,0,.78),.98),plan(P,(-.90,.1,.42),.52)]),2200,21,.62,-.1,.5)
    # petite épaule : à moitié arrachée
    def epG(P):q=P-np.array([.07,0,.05],'f4');d=np.maximum(ell(q,(0,0,0),(.54,.55,.52)),taille(q,(0,0,0),(.53,.53,.50),45,18,.78,.96)-.015);th=np.arccos(np.clip(q[:,2]/(np.linalg.norm(q,axis=1)+1e-6),-1,1));d=d-scie(-th+2.1,.52,.055);return np.maximum.reduce([d,-.32-P[:,2],plan(P,(-1,0,.1),.36)])
    def uvG(P):q=P-np.array([.07,0,.05],'f4');n=np.linalg.norm(q,axis=1)+1e-6;th=np.arccos(np.clip(q[:,2]/n,-1,1));a=np.arctan2(q[:,0],-q[:,1]);return a*.55/.8,.125+(1.35-th)*.55/.8,_s(.16,.14,np.abs(1.35-th))*_s(3.,2.7,np.abs(a))
    Bloc('epG_av','epG',epG,3000,22,.40,.1,.45,[((-.3,1,.25),.05,1,.05,36)],uvG);Bloc('epG_ar','epG',lambda P:np.maximum(epG(P),plan(P,(.5,.1,.86),.30)),2000,23,.75,.2,.4,[((-.3,1,.25),.05,-1,.05,36)])
    # ventre, bassin, pagne de pierre
    Bloc('ventre','ventre',lambda P:fut(P,[(-.20,.50,.38,0,0),(.05,.46,.36,0,0),(.42,.50,.38,0,0),(.60,.52,.40,0,0)],2.5)-scie(-P[:,2]+.04,.20,.05)*_s(.1,-.1,P[:,1]),2400,24,.45,.3,.40,coeur=lambda P:.7*_s(.36,.28,np.hypot(P[:,0]/1.35,P[:,1]))*_s(.3,.45,P[:,2]))
    Bloc('bassin','bassin',lambda P:np.minimum(fut(P,[(-.30,.44,.34,0,0),(-.05,.62,.42,0,0),(.18,.58,.42,0,0),(.27,.50,.38,0,0)],3)-.03*bosse(P[:,2]-.10,.06),ell(P,(0,-.43,.09),(.17,.08,.17))),2600,25,.42,.0,.45,uv=lambda P:(az(P)*.55/.8,.375+(P[:,2]-.10)/.8,_s(.085,.07,np.abs(P[:,2]-.10))*_s(.16,.20,np.abs(P[:,0]))*_s(.1,-.05,P[:,1])))
    def pagne(P):
        x,y,z=P.T;k=-z/1.05;y=y+.05*k*np.sin(x*23+2.2*np.sin(z*2.1)+.6)+.02*np.sin(x*47+z*3);return np.maximum.reduce([np.abs(x-.02*np.sin(z*5))-(.27+.05*k),np.abs(y)-.075,z-.05,-z-1.02-.55*x+.06*np.round(2*np.sin(x*13))])
    Bloc('pagne','pagne',pagne,2600,26,.18,-.4,.5,uv=lambda P:(P[:,0]/.8+.5,.125-.03+(-.72-P[:,2]+.02)/.8*-1,_s(.10,.085,np.abs(P[:,2]+.70))*_s(.05,-.02,P[:,1])),amp=.8)
    # tête : heaume de pierre à croix, fente, orbite arrachée
    OE=np.array([.118,-.335,.365],'f4');KC=np.array([(-.62,.10,.27),(-.50,.165,.335),(-.30,.235,.42),(-.10,.285,.47),(.06,.315,.455),(.17,.33,.405),(.27,.325,.40),(.36,.29,.325),(.45,.20,.20),(.52,.06,.03)]).T
    def crane(P,ser=1.):   # heaume pointu : section en ogive, museau de visière, crâne fuyant
        x,y,z=np.abs(P[:,0]),P[:,1]+.12,P[:,2]-.20;w=np.interp(z,KC[0],KC[1])*ser;f=np.interp(z,KC[0],KC[2])*(.5+.5*ser);a=.20;av=np.hypot(x+a,y*np.sqrt((w+a)**2-a*a)/f)-(w+a);bk=.34*np.clip((w/.33),.2,1)**.6;ar=((x/w)**2.6+(np.abs(y)/bk)**2.6)**(1/2.6)*w-w;return np.maximum(np.where(y<0,av,ar)*.85,np.maximum(z-.515,-.61-z))
    def dents(x,L):return np.max([l*np.clip(1-np.abs(x-c)/w,0,1)**.7 for c,w,l in L],0)
    DH=((-.205,.030,.060),(-.145,.034,.100),(-.078,.036,.055),(-.020,.030,.120),(.045,.036,.075),(.118,.032,.110),(.182,.034,.045),(.225,.02,.05));DB=((-.225,.03,.05),(-.172,.032,.085),(-.110,.034,.060),(-.050,.028,.095),(.012,.032,.050),(.082,.032,.100),(.150,.030,.060),(.205,.030,.085));bouche=lambda x:-.075-.55*x*x
    def tete(P):
        x,y,z=P[:,0],P[:,1]+.12,P[:,2]-.20;ax=np.abs(x);av=_s(.02,-.08,y);d0=crane(P);d=d0-av*(.060*bosse(z-.250-.62*ax+1.1*ax**2,.034)+.018*bosse(x,.030)*_s(.30,.16,z)+.020*bosse(z+.03+.35*ax,.020))   # arcade froncée, arête du nez, bord de visière
        for s_ in(-1,1):d=np.maximum(d,-ell(P,(s_*.345,-.24,.12),(.10,.15,.09)))   # joues creuses
        o=P-OE;ro=np.hypot(o[:,0]*.92,o[:,2]*1.06);ob=np.maximum(ro-.142-.42*np.maximum(0,-o[:,1]-.09)-.014*bruit(P,4,90,2),np.linalg.norm(o,axis=1)*(o[:,1]>-.05)-.158);d=np.maximum(d,-np.maximum(ob,o[:,1]-.02))   # orbite vivante
        q=(P-np.array([-.135,-.44,.355],'f4'))@tourne(0,-17,0).astype('f4');d=np.maximum(d,-ell(q,(0,0,0),(.105,.16,.040)))   # orbite morte
        d=np.maximum(d,-taille(P,(-.30,-.10,.66),(.17,.24,.17),46,8,.7,.95,tourne(0,-28,14)))   # morceau arraché
        d=np.minimum(d,np.maximum.reduce([np.abs(x+.01*np.sin(y*20))-.030,d0-.075-.045*bruit(P*np.array([0,1,0],'f4'),2.6,92,2),.20-z,-y-.33]))   # cimier brisé
        zb=bouche(x)-dents(x,DH);d=np.maximum(d,-np.maximum.reduce([z-zb,ax-.245-.03*_s(0,-.1,z),y-.0,-y-.7]));d=np.maximum(d,-np.maximum.reduce([z-zb-.11,d0+.045,y-.10,-z-.5]));d=np.maximum(d,-.30-z)
        cou=ell(P,(0,.06,-.02),(.24,.26,.36));return doux(d,cou,.05)
    def chaudT(P):o=np.linalg.norm(P-OE,axis=1);z=P[:,2]-.20;return np.maximum(.50*_s(.170,.140,o)*_s(-.02,.06,P[:,1]-OE[1]),.85*_s(-.06,-.15,crane(P))*_s(.0,-.10,z)*_s(.16,.02,P[:,1]))
    Bloc('tete','tete',tete,9800,50,.34,.1,.34,coeur=chaudT,pas=.0080,amp=.42)
    def machoire(P):
        Q=P+np.array([0,.03,-.10],'f4');x,y,z=Q[:,0],Q[:,1]+.12,Q[:,2]-.20;ax=np.abs(x);d0=crane(Q,.93);zb=bouche(x)+.012+dents(x,DB);zb=np.where(y<.02,zb-.10*_s(-.12,.0,y),-.17);d=np.maximum(d0-.024*bosse(z+.50,.05)*_s(0,-.1,y)-.016*bosse(z+.155+.55*x*x,.018)*_s(0,-.1,y),(z-zb)*.8)
        inte=np.maximum(d0+.055,-.47-z);d=np.maximum(d,-inte);k=(ax-.022)/.052;fe=np.maximum.reduce([np.abs(k%1-.5)*.052-.0095,np.abs(z+.30+.05*np.floor(k))-.085+.018*np.floor(k),ax-.022-.052*3,.022-ax,y+.05]);return np.maximum.reduce([d,-fe,y-.10])
    Bloc('machoire','machoire',machoire,4300,51,.30,.0,.30,coeur=lambda P:.9*_s(-.035,-.06,crane(P+np.array([0,.03,-.10],'f4'),.93))*_s(-.60,-.55,P[:,2]),pas=.0080,amp=.40)
    def paup(P,h):   # paupières de pierre, repère = centre de l'oeil
        r=np.linalg.norm(P,axis=1);b=P[:,2]*h-.006*bruit(P*np.array([1,0,0],'f4'),9,60)-(.002+.016*_s(.02,.11,np.abs(P[:,0]))*(1 if h>0 else -1));return np.maximum.reduce([r-.139-.004*bosse(b-.010,.010),.1075-r,-b,P[:,1]-.05])
    Bloc('paupiere_h','paupiere_h',lambda P:paup(P,1),2600,52,.35,-.2,.16,pas=.0045,amp=.14);Bloc('paupiere_b','paupiere_b',lambda P:paup(P,-1),2000,53,.35,-.1,.16,pas=.0045,amp=.14)
    # grand bras
    Bloc('brasD','brasD',lambda P:np.maximum(fut(P,[(-1.12,.24,.26,0,0),(-.70,.31,.33,0,0),(-.30,.35,.36,0,0),(.12,.33,.33,0,0)],2.6),taille(P,(0,0,-.5),(.36,.37,.64),48,18,.72,.9)-.02)-scie(P[:,2],.27,.035),2600,27,.55,.2,.45)
    def avD(P):
        x,y,z=P.T;d=fut(P,[(-1.17,.40,.36,0,0),(-1.02,.47,.43,0,0),(-.80,.44,.41,0,0),(-.35,.33,.33,0,0),(0,.27,.28,0,0),(.12,.22,.24,0,0)],2.8);d=d-.035*bosse(z+1.02,.05)-.028*bosse(z+.62,.03)-.03*bosse(x,.06)*_s(0,-.1,y);co=np.maximum(ell(P,(0,.06,.02),(.33,.34,.30)),taille(P,(0,.06,.02),(.32,.33,.29),49,14,.8,.95));pi=np.maximum(taille(P,(0,.38,.10),(.065,.34,.22),54,10,.62,.9,tourne(28,0,0)),plan(P,(0,.55,.83),.42));return np.minimum(np.minimum(d,co),pi)
    uvA=lambda P:(az(P)*.45/.8,.375+(P[:,2]+.82)/.8,_s(.115,.10,np.abs(P[:,2]+.82))*_s(3.0,2.75,np.abs(az(P))))
    FA=((1,.35,.05),.02);Bloc('avD_e','avD',avD,4600,28,.25,.1,.5,[(*FA,1,.045,37)],uvA);Bloc('avD_i','avD',avD,3600,29,.48,.35,.42,[(*FA,-1,.045,37)],uvA)
    def main(P,L,l,e,g,nb,xs,r):
        x,y,z=P.T;d=taille(P,(0,.01,-L*.52),(l,e,L*.54),g,16,.78,.97);d=np.maximum(d,np.abs(x)-l*(.62+.48*np.clip(-z/L,0,1)));d=d-scie(z,L*.34,.030*l/.44)*_s(0,-e*.5,y)
        for i,a in enumerate(xs):d=np.minimum(d,np.maximum(taille(P,(a,-e*.30,-L*.97),(r*1.12,r*1.30,r*1.45),g+40+i,10,.66,.9),-z-L-r*.9))
        return doux(d,ell(P,(0,0,0),(l*.62,e*1.15,l*.55)),.04)
    XD=(-.335,-.112,.112,.335);Bloc('mainD','mainD',lambda P:main(P,.70,.45,.20,55,4,XD,.108),4600,30,.45,.45,.36,pas=.0125,coeur=lambda P:.75*_s(.0,.12,P[:,1])*_s(.30,.05,np.abs(P[:,0]-.03))*_s(.25,.05,np.abs(P[:,2]+.36))*_s(-.2,.8,bruit(P,3,61,2)))
    def doigt(L,r,g,bout):   # phalange de gantelet : plaque anguleuse, garde de jointure, griffe au bout
        def f(P):
            x,y,z=P.T;K=[(-L,r*.34,r*.26,0,r*.42),(-L*.70,r*.66,r*.60,0,r*.20),(-L*.35,r*.95,r*.95,0,0)] if bout else [(-L,r*.92,r*.94,0,r*.06),(-L*.5,r*.90,r*.93,0,0)];d=fut(P,K+[(0,r*1.06,r*1.06,0,0),(r*.7,r*.7,r*.75,0,0)],2.5);d=np.maximum(d,taille(P,(0,r*.05,-L*.42),(r*1.10,r*1.12,L*.64+r*.3),g,16,.64,.90)-.004)
            pl=np.maximum(taille(P,(0,-r*.38,-r*.10),(r*1.16,r*.98,r*1.05),g+200,10,.66,.90),-(y*.3-z*.95)-r*1.1);d=np.minimum(d,pl);return d-.15*r*_s(-L*.44,-L*.50,z)*_s(0,-r*.4,y)*_s(-L*.97,-L*.88,z)*(not bout)-.18*r*bosse(x,r*.22)*_s(0,-r*.5,y)*_s(-L*.9,-L*.6,z)
        return f
    fac=(.92,1.04,1.,.80)
    for i in range(4):
        for j,(L,r) in enumerate(((.40,.118),(.32,.107),(.33,.097))):Bloc(f'dD{i}{j}',f'dD{i}{j}',doigt(L*fac[i],r*(.9 if i==3 else 1),60+i*3+j,j==2),950,60+i*3+j,.5,.15 if j else .4,.22,pas=.009,amp=.38)
    for j,(L,r) in enumerate(((.34,.135),(.36,.114))):Bloc(f'dD4{j}',f'dD4{j}',doigt(L,r,74+j,j==1),1100,74+j,.5,.3,.24,pas=.0095,amp=.4)
    # petit bras : plus brisé
    Bloc('brasG','brasG',lambda P:np.maximum(fut(P,[(-.78,.18,.19,0,0),(-.40,.235,.24,0,0),(.10,.23,.23,0,0)],2.6),taille(P,(0,0,-.34),(.25,.26,.46),56,16,.70,.9)-.015),1700,31,.75,.35,.35,pas=.012,amp=.75)
    def avG(P):x,y,z=P.T;d=fut(P,[(-.78,.25,.23,0,0),(-.66,.30,.27,0,0),(-.35,.235,.23,0,0),(0,.20,.21,0,0),(.10,.17,.17,0,0)],2.7);d=d-.028*bosse(z+.66,.04)-.02*bosse(z+.36,.025);return np.minimum(d,np.maximum(ell(P,(0,.04,.02),(.24,.26,.23)),taille(P,(0,.04,.02),(.23,.25,.22),57,12,.8,.95)))
    Bloc('avG','avG',avG,2800,32,.48,.25,.4,uv=lambda P:(az(P)*.28/.8,.125+(P[:,2]+.51)/.8,_s(.115,.10,np.abs(P[:,2]+.51))*_s(3.,2.7,np.abs(az(P)))),pas=.012,amp=.75)
    Bloc('mainG','mainG',lambda P:main(P,.40,.225,.115,58,3,(-.145,0,.145),.072),1800,33,.5,.3,.28,pas=.0095,amp=.5)
    for i in range(3):Bloc(f'dG{i}','dG',(lambda a,k,f1,f2:lambda P:np.minimum(f1(P-np.array([a,0,0],'f4')),f2((P-np.array([a,math.sin(.9)*0,-.21*k],'f4'))@np.array(tourne(38,0,0),'f4'))))((-.145,0,.145)[i],(1,1.05,.85)[i],doigt(.21*(1,1.05,.85)[i],.073,80+i,False),doigt(.20*(1,1.05,.85)[i],.064,84+i,True)),1100,80+i,.5,.1,.2,pas=.0075,amp=.3)
    Bloc('dG3','dG3',doigt(.27,.080,88,True),800,88,.5,.1,.2,pas=.0075,amp=.3)
    # jambes
    for s_,c,g in((-1,'D',90),(1,'G',94)):
        Bloc('cuisse'+c,'cuisse'+c,(lambda s_,g:lambda P:np.minimum(np.maximum(fut(P,[(-.86,.24,.25,0,0),(-.45,.31,.33,0,0),(.0,.36,.37,0,0),(.16,.28,.30,0,0)],2.7),taille(P,(0,0,-.36),(.36,.37,.54),g,16,.74,.93)-.01),np.maximum(taille(P,(s_*.20,-.16,-.16),(.24,.22,.34),g+1,10,.8,.97,tourne(4,-s_*12,s_*28))-scie(P[:,2],.20,.03),-np.inf)))(s_,g),2900,g,.50,.1,.45,uv=(lambda s_:lambda P:(az(P)*.4/.8,.125+(P[:,2]+.38)/.8,_s(.115,.10,np.abs(P[:,2]+.38))*_s(1.5,1.3,np.abs(az(P)-s_*.5))))(s_))
        def tib(P):
            x,y,z=P.T;d=fut(P,[(-.80,.31,.33,0,-.02),(-.62,.30,.33,0,0),(-.30,.25,.28,0,.02),(0,.23,.24,0,0),(.10,.18,.20,0,0)],2.7);d=d-.045*bosse(x,.05)*_s(.05,-.1,y)-.03*bosse(z+.74,.05)-.02*bosse(z+.20,.025);ge=np.maximum(ell(P,(0,-.07,.02),(.31,.31,.27)),taille(P,(0,-.07,.02),(.30,.29,.26),95,12,.82,.96))-.035*bosse(x,.04)*_s(0,-.1,y);return np.minimum(d,ge)
        Bloc('tibia'+c,'tibia'+c,tib,3300,g+2,.42,-.15,.62,uv=lambda P:(az(P)*.33/.8,.375+(P[:,2]+.52)/.8,_s(.115,.10,np.abs(P[:,2]+.52))*_s(3.,2.7,np.abs(az(P)))))
        def pied(P):x,y,z=P.T;k=np.clip(-y/.7,0,1);d=np.maximum.reduce([np.abs(x)-.33+.10*k**2,-y-.80+.9*np.abs(x)**1.6,y-.34,-.27-z,z-.10+.26*_s(-.05,.75,-y),np.abs(x)*.6+z*.8-.19+.10*k]);d=d-scie(y,.20,.035)*_s(-.2,-.1,z)*_s(.1,-.05,y);return doux(d,ell(P,(0,0,.02),(.27,.28,.22)),.05)
        Bloc('pied'+c,'pied'+c,pied,2600,g+3,.45,.0,.45)
    return BLOCS
def fabrique(noms=None,fin=1.):   # taille tous les blocs et les range dans perso/colosse.npz
    o={k:v for k,v in np.load(NPZ).items()} if noms and os.path.exists(NPZ) else {};t=time.time();tot=0
    for b in blocs():
        if noms and not any(b.nom.startswith(q) for q in noms):continue
        V,F,A=sculpte(b,fin);mn,mx=V.min(0),V.max(0);amn,amx=A.min(0),A.max(0)+1e-6;n=b.nom;o[n+'/V']=((V-mn)/(mx-mn)*65535).round().astype('u2');o[n+'/B']=np.stack([mn,mx]);o[n+'/F']=F.astype('u2');o[n+'/A']=((A-amn)/(amx-amn)*65535).astype('u2');o[n+'/R']=np.stack([amn,amx]);o[n+'/os']=np.array(b.os);tot+=len(F);print(n,len(F),round(time.time()-t,1),'s',flush=True)
    np.savez_compressed(NPZ,**o);print('total',tot,'faces')
# ======================= SQUELETTE ET POSES =======================
PENTE=.42   # le plan de coupe penche vers l'avant (radians)
G9=9.81;FOULEE=2.7;GM=1.22;TAILLE=1.05   # GM : agrandissement de la main géante
#  # FOULEE : mètres parcourus par cycle de marche (k avance de 1 = deux pas)
OE=(.118,-.335,.365);XD=(-.335,-.112,.112,.335);FAC=(.92,1.04,1.,.80)
OS={'bassin':(None,(0,0,0)),'pagne':('bassin',(0,-.47,-.08)),'ventre':('bassin',(0,0,.24)),'torse':('ventre',(0,-.02,.46)),'tete':('torse',(0,-.44,1.02)),'machoire':('tete',(0,.03,-.10)),'paupiere_h':('tete',OE),'paupiere_b':('tete',OE),'globe':('tete',OE),
'epD':('torse',(-.90,0,.92)),'brasD':('epD',(-.20,0,-.04)),'epG':('torse',(.88,0,.90)),'brasG':('epG',(.14,0,-.03)),'mainD':('avD',(0,0,-1.20)),'mainG':('avG',(0,0,-.80)),'dG':('mainG',(0,-.02,-.40)),'dG3':('mainG',(-.20,.02,-.12)),'dD40':('mainD',(.40,.03,-.24)),'dD41':('dD40',(0,0,-.34))}
for i in range(4):OS[f'dD{i}0']=('mainD',(XD[i],-.03,-.70));OS[f'dD{i}1']=(f'dD{i}0',(0,0,-.40*FAC[i]));OS[f'dD{i}2']=(f'dD{i}1',(0,0,-.32*FAC[i]))
# un état = positions (m) et angles (degrés) dans le repère du Colosse. Angle x > 0 : vers l'avant.
E0=dict(bp=(0,.24,1.76),br=(9,0,0),vr=(12,0,2),tr=(21,0,-5),hr=(-32,0,5),mach=(0,),eD=(0,0,0),eG=(0,0,0),mD=(-1.46,-.98,1.20),pD=(-.7,1,.15),hD=(4,0,0),cD=(.75,.9,.92,.94,.96),mG=(1.22,-.42,1.50),pG=(.55,1,0),hG=(12,0,0),cG=(.35,.35),aD=(-.64,.22,.27),rD=(0,0,-16),gD=(-.35,-1,0),aG=(.62,-.30,.27),rG=(0,0,18),gG=(.35,-1,0),secousse=(0,))
def _e(b=None,**k):d={q:np.array(v,float) for q,v in (b or E0).items()};d.update({q:np.array(v,float) for q,v in k.items()});return d
POSES={'debout':_e()}
POSES['dort']=_e(bp=(0,.92,.56),br=(-16,0,3),vr=(26,0,3),tr=(34,3,-4),hr=(-22,0,7),mD=(-1.42,-.30,.84),pD=(-1,.8,.45),hD=(-62,0,10),cD=(.3,.38,.42,.45,.5),mG=(1.02,-.05,.50),pG=(1,.5,.3),hG=(-55,0,0),cG=(.5,.5),aD=(-.66,-.22,.27),aG=(.62,-.40,.27),rD=(0,0,-22),rG=(0,0,20),gD=(-.55,-.6,1),gG=(.5,-.6,1),eD=(0,-6,0),eG=(0,8,0))
_l1=_e(POSES['dort'],hr=(-24,0,6),tr=(34,0,-4),mD=(-1.34,-.85,1.20),pD=(-1,.8,.5),hD=(4,0,0),cD=(.75,.9,.92,.94,.96),mG=(.85,-.45,.95),eD=(0,8,0))
_l2=_e(_l1,bp=(-.10,.55,.98),br=(24,0,0),vr=(18,0,2),tr=(22,0,-6),hr=(-34,0,6),mD=(-1.38,-1.05,1.16),mG=(.95,-.62,1.00),aD=(-.64,.10,.27),eD=(0,16,0))
_l3=_e(bp=(-.06,.28,1.42),br=(20,0,0),vr=(14,0,2),tr=(18,0,-6),hr=(-30,0,5),mD=(-1.44,-.95,1.18),mG=(1.10,-.62,1.22),eD=(0,10,0))
_r1=_e(bp=(0,.16,1.60),br=(12,0,0),vr=(14,0,0),tr=(22,0,0),hr=(16,0,0),mD=(-1.42,-.80,1.22),mG=(.95,-.65,1.35),cG=(.9,.9),eD=(0,6,0),eG=(0,-6,0))
_r2=_e(bp=(0,.30,1.66),br=(12,0,0),vr=(6,0,0),tr=(2,0,-3),hr=(-34,0,-4),mach=(36,),mD=(-2.55,-.45,2.05),pD=(-.5,1,.35),hD=(-16,0,0),cD=(.15,.30,.34,.32,.26),eD=(0,24,0),mG=(1.95,-.35,2.05),pG=(.5,1,.3),hG=(-10,0,0),cG=(.3,.3),eG=(0,-22,0),aD=(-.78,.34,.27),aG=(.80,-.30,.27),secousse=(1,))
_a1=_e(bp=(.05,.12,1.66),br=(10,0,-6),vr=(8,0,-8),tr=(12,4,-14),hr=(-22,0,20),mD=(-2.0,-.15,2.0),pD=(-.9,1,-.2),hD=(0,0,0),cD=(.9,1,1,1,1),eD=(0,20,0),mG=(1.15,-.85,1.55))
POSES['arme']=_e(bp=(.06,.24,1.80),br=(-4,0,-8),vr=(-6,3,-8),tr=(-8,8,-16),hr=(6,-6,24),mD=(-1.25,.10,4.55),pD=(-1,.35,.25),hD=(18,0,0),cD=(.95,1,1,1,1),eD=(0,44,0),mG=(1.10,-1.15,1.85),pG=(.9,.6,0),cG=(.25,.25),eG=(0,4,0),aG=(.66,-.62,.27))
_f0=_e(bp=(.02,.02,1.66),br=(12,0,2),vr=(12,0,2),tr=(14,2,4),hr=(-20,0,6),mD=(-1.05,-2.15,3.1),pD=(-1,.4,.5),hD=(8,0,0),cD=(1,1,1,1,1),eD=(0,26,0),mG=(1.20,-.20,1.70),aG=(.68,-.80,.27))
_f1=_e(bp=(-.05,-.30,1.30),br=(30,0,8),vr=(18,0,6),tr=(20,0,10),hr=(-38,0,-8),mD=(-.62,-2.05,1.06),pD=(-1,.5,.9),hD=(20,0,0),cD=(1,1,1,1,1),eD=(0,2,0),mG=(1.30,.10,1.55),pG=(.8,1,.3),cG=(.2,.2),aD=(-.66,.55,.40),rD=(14,0,-16),aG=(.70,-.85,.27),gG=(.5,-1,0))
POSES['frappe']=_e(_f1,bp=(-.05,-.26,1.34),hr=(-34,0,-4),mD=(-.62,-2.05,1.08))
POSES['bloque']=_e(bp=(-.02,-.10,1.58),br=(20,0,4),vr=(13,0,4),tr=(14,2,6),hr=(-26,0,-4),mD=(-.55,-2.10,2.65),pD=(-1,.35,.9),hD=(24,0,0),cD=(1,1,1,1,1),eD=(0,18,0),mG=(1.25,-.15,1.60),pG=(.8,1,.2),cG=(.9,.9),aD=(-.66,.45,.34),rD=(8,0,-16),aG=(.70,-.82,.27),secousse=(.5,))
# enchaînements : (instant, état, allure du trajet qui y mène : 'mou', 'chute' ou (état de passage, 'chute'))
CLES={'debout':('debout',[(1,'debout','mou')]),'dort':('debout',[(1,'dort','mou')]),'leve':('dort',[(.20,_l1,'mou'),(.48,_l2,'mou'),(.74,_l3,'mou'),(1,'debout','mou')]),'rugit':('debout',[(.36,_r1,'mou'),(.56,_r2,'elan'),(1,_r2,'mou')]),'arme':('debout',[(.45,_a1,'mou'),(1,'arme','mou')]),
'frappe':('arme',[(.30,(_f0,_f1),'chute'),(.42,_e(_f1,bp=(-.05,-.34,1.22),tr=(23,0,10)),'elan'),(1,'frappe','mou')]),'bloque':('arme',[(.38,(_f0,_e(POSES['bloque'],mD=(-.55,-2.10,2.58))),'chute'),(1,'bloque','mou')])}
def _marche(k):   # cycle de marche pesant ; k = 1 : deux pas
    a=2*math.pi*k;s_=math.sin;c=math.cos;e=_e();A=FOULEE/2
    for q,ph,x in(('D',0,-.60),('G',math.pi,.60)):
        u=((k+ph/(2*math.pi))%1)
        if u<.62:y=-A*.62+A*1.24*(u/.62);z=.27;r=0
        else:w=(u-.62)/.38;ww=lisse(0,1,w);y=A*.62-A*1.24*ww;z=.27+.34*s_(math.pi*w);r=26*s_(math.pi*w)*(1-w)*1.4
        e['a'+q]=np.array([x,y,z]);e['r'+q]=np.array([r,0,-14 if q=='D' else 14])
    b=abs(s_(a+.5));e['bp']=np.array([-.13*c(a-1.0),-.05,1.60+.08*b]);e['br']=np.array([10,4*c(a-1),7*s_(a)]);e['vr']=np.array([11,-3*c(a-1),-6*s_(a)]);e['tr']=np.array([19,-5*c(a-1),-8*s_(a)]);e['hr']=np.array([-30+2*b,4*c(a-1),8*s_(a)])
    e['mD']=np.array([-1.50,-.45-.55*c(a+math.pi+.4),1.24+.16*max(0,s_(a+.5))]);e['hD']=np.array([6+14*s_(a),0,0]);e['cD']=np.array([.6,.75,.78,.8,.82]);e['mG']=np.array([1.28,-.35-.50*c(a+.4),1.38+.10*c(2*a)]);e['eD']=np.array([0,5*s_(a),0]);e['eG']=np.array([0,5*s_(a),0]);return e
def _melange(a,b,k):return {q:a[q]+(b[q]-a[q])*k for q in a}
def _etat(n,k=1.,depuis=None):   # état brut d'une pose, sans souffle
    if n=='marche':
        b=_marche(k);return b if depuis is None else _melange(_etat(*depuis) if isinstance(depuis,tuple) else _etat(depuis),b,lisse(0,.35,k))
    k=min(1,max(0,k));dep,L=CLES[n];A=_etat(*depuis) if isinstance(depuis,tuple) else POSES[depuis or dep] if (depuis or dep) in POSES else _etat(depuis);t0=0
    for t1,B_,al in L:
        by=None
        if isinstance(B_,tuple):by,B_=B_
        B_=POSES[B_] if isinstance(B_,str) else B_
        if k<=t1:
            u=(k-t0)/(t1-t0);u=u*u*(3-2*u) if al=='mou' else u**2.3 if al=='chute' else 1-(1-u)**2.6
            return _melange(A,B_,u) if by is None else _melange(_melange(A,by,u),_melange(by,B_,u),u)
        A=B_;t0=t1
    return A
def _eul(r):return np.array(Matrix.Rotation(math.radians(r[2]),3,'Z')@Matrix.Rotation(math.radians(r[1]),3,'Y')@Matrix.Rotation(math.radians(r[0]),3,'X'))
def _m(R=None,t=(0,0,0)):m=np.eye(4);m[:3,3]=t;m[:3,:3]=np.eye(3) if R is None else R;return m
def _membre(S,W,a,b,pole,bras):   # deux os qui vont de S à W, pliés vers pole
    d=W-S;L=np.linalg.norm(d);u=d/L;L=min(max(L,abs(a-b)+.06),(a+b)*.996);c=(a*a+L*L-b*b)/(2*a*L);p=pole-(pole@u)*u;p/=np.linalg.norm(p);E=S+u*a*c+p*a*math.sqrt(max(0,1-c*c));W=S+u*L;x=np.cross(u,p) if bras else np.cross(p,u);x/=np.linalg.norm(x);R=[]
    for q in(E-S,W-E):z=-q/np.linalg.norm(q);R.append(np.stack([x,np.cross(z,x),z],1))
    return R[0],R[1],E,W
def squelette(e,t=0.,ouv=1.,vie=1.):   # état -> matrice de chaque os dans le repère du Colosse
    sn=lambda f,p=0:math.sin(2*math.pi*(f*t+p));q=e['secousse'][0];tr=lambda f,p:q*(sn(f,p)+.6*sn(f*1.7,p+.3));M={};A=lambda n,R:M.__setitem__(n,M[OS[n][0]]@_m(R,OS[n][1]))
    M['bassin']=_m(_eul(e['br']+[tr(5.3,.1)*.25,0,0]),e['bp']+[0,0,.012*vie*sn(.22)]);zh=(M['bassin']@np.array([0,-.47,-.08,1]))[2];A('pagne',_eul((-e['br'][0]-7-math.degrees(math.acos(min(1,max(0,(zh-.08)/1.26))))+1.5*vie*sn(.3),0,0)));A('ventre',_eul(e['vr']+[.5*vie*sn(.22,.05),0,0]));A('torse',_eul(e['tr']+[-1.7*vie*sn(.22,.10)+tr(7.1,.4)*.5,tr(6.3,.2)*.4,0]));A('tete',_eul(e['hr']+[1.4*vie*sn(.22,.02)+tr(8.7,.7)*1.1,0,1.5*vie*sn(.09)+tr(7.9,.5)*.8]));A('machoire',_eul((e['mach'][0]+1.2*vie*(1+sn(.22,.3))+abs(tr(9.1,.2))*1.5,0,0)))
    A('paupiere_h',_eul((-54*ouv,6*ouv-3,0)));A('paupiere_b',_eul((30*ouv,-4*ouv,0)));A('globe',None);A('epD',_eul(e['eD']+[0,1.5*vie*sn(.22,.15),0]));A('epG',_eul(e['eG']+[0,-1.5*vie*sn(.22,.18),0]))
    for c,a,b in(('D',1.10,1.20),('G',.76,.80)):
        Z=M['ep'+c]@_m(None,OS['bras'+c][1]);W=e['m'+c]+[0,0,.02*vie*sn(.22,.12) if W_libre(e,c) else 0]+np.array([tr(8.3,.1),tr(7.7,.6),tr(9.3,.3)])*.010;R1,R2,E,W=_membre(Z[:3,3],W,a,b,e['p'+c],True);M['bras'+c]=_m(R1,Z[:3,3]);M['av'+c]=_m(R2,E);M['main'+c]=_m(R2@_eul(e['h'+c])*(GM if c=='D' else 1),W)
        H=M['bassin']@_m(None,(-.40 if c=='D' else .40,0,-.10));R1,R2,E,W=_membre(H[:3,3],e['a'+c],.86,.82,e['g'+c],False);M['cuisse'+c]=_m(R1,H[:3,3]);M['tibia'+c]=_m(R2,E);M['pied'+c]=_m(_eul(e['r'+c]),W)
    for i in range(4):
        c=e['cD'][i+1];ec=(i-1.5)*(1-c)*6
        for j,(a,b) in enumerate(((6,78),(8,88),(6,62))):A(f'dD{i}{j}',_eul((a+b*c,0,0))@(_eul((0,ec,0)) if j==0 else np.eye(3)))
    c=e['cD'][0];A('dD40',_eul((18+34*c,-48+22*c,0))@_eul((0,0,-70*c-20)));A('dD41',_eul((10+52*c,0,0)));A('dG',_eul((10+70*e['cG'][1],0,0)));A('dG3',_eul((14+30*e['cG'][0],40-20*e['cG'][0],0))@_eul((0,0,40)));return M
W_libre=lambda e,c:e['m'+c][2]>1.15 if c=='D' else e['m'+c][2]>.7
# ======================= LE PERSONNAGE =======================
def _noeud(N,L,t,e={},**k):   # petit raccourci : crée un noeud et branche ses entrées
    n=N.new('ShaderNode'+t)
    for a,v in k.items():setattr(n,a,v)
    for i,v in e.items():
        if isinstance(v,bpy.types.NodeSocket):L.new(v,n.inputs[i])
        else:n.inputs[i].default_value=v
    return n
def _outils(N,L):
    M=lambda op,a,b=0.,c=0.,cl=False:_noeud(N,L,'Math',{0:a,1:b,2:c},operation=op,use_clamp=cl).outputs[0];V=lambda op,a,b=(0,0,0):_noeud(N,L,'VectorMath',{0:a,1:b},operation=op).outputs[0]
    S=lambda x,a,b,c=0.,d=1.:_noeud(N,L,'MapRange',{0:x,1:a,2:b,3:c,4:d},interpolation_type='SMOOTHSTEP').outputs[0]
    def mx(k,a,b):n=_noeud(N,L,'Mix',data_type='RGBA');[L.new(v,n.inputs[i]) if isinstance(v,bpy.types.NodeSocket) else setattr(n.inputs[i],'default_value',v) for i,v in((0,k),(6,a),(7,b))];return n.outputs[2]
    def rampe(x,pts):
        r=_noeud(N,L,'ValToRGB',{0:x});el=r.color_ramp.elements
        while len(el)<len(pts):el.new(.5)
        for q,(p_,c) in zip(el,pts):q.position=p_;q.color=(*c,1)
        return r.outputs[0]
    return M,V,S,mx,rampe
BRAISE=[(0,(0,0,0)),(.20,(.04,.003,.0)),(.45,(.38,.045,.002)),(.74,(1,.27,.012)),(1,(1,.56,.085))]
CHALEUR=dict(pau=.0,tet=.75,mac=.8,col=.45,epD=.8,epG=.6,dos=.5,pag=.3,tib=.8,pie=.6,bra=.8)   # part de braise par bloc (3 premières lettres)
class Colosse:
    """Gardien de pierre de 4,5 m. pose(nom,k,depuis) puis place(pos,cap) ; oeil(force,ouverture) ; fissures(force) ; tranche(k,angle)."""
    def __init__(s,lumieres=True):
        if not os.path.exists(D+'tex/colosse_grave.png'):textures()
        if not os.path.exists(NPZ):fabrique()
        s.col=bpy.data.collections.new('colosse');bpy.context.scene.collection.children.link(s.col);s.t=None;s.vie=1.;s.activite=None;s.ouv=1.;s.f_oeil=s.f_fis=1.;s.regard=(0,0);s.monde=Matrix.Scale(TAILLE,4);s.ech=TAILLE;s.v={};s._coupe=None;s.etat=E0;s.nom='debout';s.k=1.
        s.pierre=s._m_pierre();s.fer=s._m_fer();s.m_oeil=s._m_oeil();d=np.load(NPZ);s.ob={};s.os={};s.geo={};r=np.random.default_rng(3)
        for n in sorted({q.split('/')[0] for q in d.files}):
            B_=d[n+'/B'].astype(float);R_=d[n+'/R'].astype(float);V=d[n+'/V']/65535*(B_[1]-B_[0])+B_[0];A=d[n+'/A']/65535*(R_[1]-R_[0])+R_[0];F=d[n+'/F'].astype(int);ch=CHALEUR.get(n[:3],1.);A[:,0]=np.clip(A[:,0]*1.3-.34,0,1)*ch;A[:,6]*=ch;o=s._maille(n,V,F,A,s.pierre);g=r.random();o.color=(*r.random(3),g);s.ob[n]=o;s.os[n]=str(d[n+'/os']);s.geo[n]=(V,F,A)
        s._globe();s._epees();s._chaines();s._debris();s._poudre();s.lum={};s.lum_={}
        if lumieres:
            for n,os_,pos,c,P,ray in(('oeil','tete',(.118,-.66,.33),(1,.30,.05),1.3,.04),('gueule','machoire',(0,-.20,-.12),(1,.26,.05),0,.08),('coeur','torse',(.05,-1.0,.55),(1,.25,.05),16,.25)):l=bpy.data.lights.new(n,'POINT');l.color=c;l.energy=P;l.shadow_soft_size=ray;o=bpy.data.objects.new('colosse_'+n,l);s.col.objects.link(o);o.visible_camera=o.visible_glossy=False;s.lum[n]=(o,os_,np.array(pos),P)
        s.pose('debout');s.oeil(1,1);s.fissures(1)
    def _maille(s,nom,V,F,A=None,mt=None,angle=.66):
        me=bpy.data.meshes.new(nom);me.from_pydata(np.asarray(V,float),[],F.tolist() if isinstance(F,np.ndarray) else F);me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool));me.set_sharp_from_angle(angle=angle)
        if A is not None:
            for j,q in enumerate('agc'):me.attributes.new(q,'FLOAT_VECTOR','POINT').data.foreach_set('vector',A[:,j*3:j*3+3].astype('f4').ravel())
        o=bpy.data.objects.new(nom,me);s.col.objects.link(o)
        if mt:me.materials.append(mt)
        return o
    def _val(s,N,n,v):x=N.new('ShaderNodeValue');x.outputs[0].default_value=v;s.v.setdefault(n,[]).append(x.outputs[0]);return x.outputs[0]
    def regle(s,n,v):
        for x in s.v.get(n,[]):x.default_value=v
    def _m_pierre(s,section=False):
        m,N,L,b=mat('colosse_section' if section else 'colosse_pierre',Roughness=.9,Specular_IOR_Level=.35);M,V,S,mx,rampe=_outils(N,L);co=N.new('ShaderNodeTexCoord').outputs['Object'];al=N.new('ShaderNodeObjectInfo').outputs['Color'];at=lambda n:_noeud(N,L,'SeparateXYZ',{0:_noeud(N,L,'Attribute',attribute_name=n).outputs['Vector']}).outputs
        def tex(ech,dec):
            p=V('ADD',V('SCALE',co),V('ADD',al,dec));p.node.inputs[0].links[0].from_node.inputs['Scale'].default_value=ech;t=img(N,'colosse_pierre.jpg',False);t.projection='BOX';t.projection_blend=.25;L.new(p,t.inputs[0]);return _noeud(N,L,'SeparateColor',{0:t.outputs[0]}).outputs
        h1,c1,v1=tex(1/1.25,(0,0,0));h2,c2,v2=tex(1/.27,(.31,.17,.53));a=at('a');g=_noeud(N,L,'Attribute',attribute_name='g').outputs['Vector'];gs=_noeud(N,L,'SeparateXYZ',{0:g}).outputs;c=at('c');FEU=s._val(N,'feu',1.);CEN=s._val(N,'cendre',1.);gr=img(N,'colosse_grave.png',False);L.new(g,gr.inputs[0]);gv=M('MULTIPLY',gr.outputs[0],gs[2])
        h=M('MULTIPLY_ADD',h2,.42,h1)   # relief complet
        t=M('ADD',M('MULTIPLY',c1,.62),M('MULTIPLY',c2,.38));t=M('ADD',t,M('MULTIPLY',M('SUBTRACT',a[1],.5),.75));t=M('SUBTRACT',t,M('MULTIPLY',gv,.35));base=rampe(t,[(.18,(.010,.010,.0105)),(.42,(.055,.055,.058)),(.62,(.125,.122,.120)),(.88,(.30,.29,.275))])
        base=mx(M('MULTIPLY',S(c[0],.15,.9),.75),base,(.006,.005,.005,1))   # pierre brûlée autour des fissures
        q=M('ADD',M('MULTIPLY',a[2],CEN),M('MULTIPLY',M('SUBTRACT',h,.80),.9));q=M('SUBTRACT',q,M('MULTIPLY',a[0],.6));cm=S(q,.42,.80);base=mx(cm,base,rampe(c2,[(.2,(.17,.165,.16)),(.8,(.40,.39,.375))]));L.new(base,b.inputs['Base Color']);L.new(S(M('ADD',h1,M('MULTIPLY',cm,.5)),.2,1.,.58,.95),b.inputs['Roughness'])
        # braise : fissures taillées, petites veines autour, coeur à vif dans les cassures
        veine=M('MULTIPLY',M('MAXIMUM',v1,M('MULTIPLY',v2,.8)),S(c[0],.05,.75));croute=M('MAXIMUM',M('MAXIMUM',v1,M('MULTIPLY',v2,.75)),M('MULTIPLY',S(h,.95,.45),.62));heat=M('MAXIMUM',M('MULTIPLY',a[0],M('ADD',.62,M('MULTIPLY',c2,.55))),M('MAXIMUM',M('MULTIPLY',veine,.60),M('MULTIPLY',c[1],M('MULTIPLY_ADD',croute,.74,.06))))
        if section:   # plan de coupe : métal en fusion qui refroidit
            CP=s._val(N,'coupe',1.);heat=M('ADD',M('MULTIPLY',CP,M('MULTIPLY_ADD',croute,.55,.48)),M('MULTIPLY',croute,.25))
        else:   # liseré brûlant le long du trait de lame : distance au plan, 10 = loin
            CP=s._val(N,'coupe',0.);dt=_noeud(N,L,'Attribute',attribute_name='trait').outputs['Fac'];heat=M('MAXIMUM',heat,M('MULTIPLY',CP,M('POWER',dt,20.)))
        heat=heat if section else M('MULTIPLY',heat,S(FEU,-.05,.9,.55,1.05));L.new(rampe(heat,BRAISE),b.inputs['Emission Color']);L.new(M('MULTIPLY',M('ADD',CP,.05) if section else M('MAXIMUM',FEU,M('MULTIPLY',CP,M('POWER',dt,20.))),M('MULTIPLY_ADD',heat,3.4,.5)),b.inputs['Emission Strength'])
        r1=relief(N,L,b,M('MULTIPLY',gv,-1.),1.,.016);relief(N,L,b,h,1.,.020,r1);return m
    def _m_fer(s):
        m,N,L,b=mat('colosse_fer',Metallic=1.,Specular_IOR_Level=.5);M,V,S,mx,rampe=_outils(N,L);co=N.new('ShaderNodeTexCoord').outputs['Object'];t=img(N,'colosse_pierre.jpg',False);t.projection='BOX';t.projection_blend=.2;p=V('SCALE',co);p.node.inputs['Scale'].default_value=2.1;L.new(p,t.inputs[0]);c=_noeud(N,L,'SeparateColor',{0:t.outputs[0]}).outputs;r=S(c[1],.38,.62);L.new(mx(r,(.16,.155,.15,1),(.050,.022,.011,1)),b.inputs['Base Color']);L.new(S(c[1],.38,.62,1.,.1),b.inputs['Metallic']);L.new(S(c[1],.3,.65,.38,.9),b.inputs['Roughness']);relief(N,L,b,c[0],.7,.006);return m
    def _m_oeil(s):
        m,N,L,b=mat('colosse_oeil',Base_Color=(.010,.008,.007),Roughness=.45,Coat_Weight=.7,Coat_Roughness=.12);M,V,S,mx,rampe=_outils(N,L);q=_noeud(N,L,'SeparateXYZ',{0:N.new('ShaderNodeTexCoord').outputs['Object']}).outputs;uv=_noeud(N,L,'CombineXYZ',{0:M('MULTIPLY_ADD',q[0],.5,.5),1:M('MULTIPLY_ADD',q[2],.5,.5)}).outputs[0];t=img(N,'colosse_oeil.jpg',False);t.extension='EXTEND';L.new(uv,t.inputs[0]);c=_noeud(N,L,'SeparateColor',{0:t.outputs[0]}).outputs;F=s._val(N,'oeil',1.);av=S(q[1],.1,-.25)
        h=M('MULTIPLY',M('MULTIPLY',c[0],av),S(F,0.,1.,.25,1.));L.new(rampe(h,[(0,(0,0,0)),(.20,(.04,.002,0)),(.42,(.42,.045,.002)),(.66,(1,.30,.010)),(.88,(1,.56,.055)),(1,(1,.74,.18))]),b.inputs['Emission Color']);L.new(M('MULTIPLY',F,M('MULTIPLY_ADD',h,2.5,.4)),b.inputs['Emission Strength']);relief(N,L,b,c[1],.8,.05);return m
    def _globe(s):
        n,k=64,40;V=[(0,-1,0)];F=[]
        for i in range(1,k+1):
            a=i/k*2.2;V+=[(math.sin(a)*math.cos(2*math.pi*j/n),-math.cos(a),math.sin(a)*math.sin(2*math.pi*j/n)) for j in range(n)]
        F=[[0,1+(j+1)%n,1+j] for j in range(n)];F=F+[[1+i*n+j,1+i*n+(j+1)%n,1+(i+1)*n+(j+1)%n] for i in range(k-1) for j in range(n)]+[[1+i*n+j,1+(i+1)*n+(j+1)%n,1+(i+1)*n+j] for i in range(k-1) for j in range(n)];F=[f[::-1] for f in F];o=s._maille('globe',V,F,None,s.m_oeil,3);s.ob['globe']=o;s.os['globe']='globe';s.r_oeil=.105
    def _epees(s):   # épées rouillées des anciens adversaires, plantées dans son dos
        def epee(L=.95):
            V=[];F=[]
            def pris(c,z0,z1,a0,a1,n,ph=0):
                i0=len(V);[V.append((c[0]+r[0]*math.cos(2*math.pi*(j+ph)/n),c[1]+r[1]*math.sin(2*math.pi*(j+ph)/n),z)) for z,r in((z0,a0),(z1,a1)) for j in range(n)];F.extend([[i0+j,i0+(j+1)%n,i0+n+(j+1)%n,i0+n+j] for j in range(n)]+[[i0+j for j in range(n)][::-1],[i0+n+j for j in range(n)]])
            pris((0,0),-.25,L,(.018,.006),(.030,.008),4);pris((0,0),L,L+.035,(.13,.018),(.14,.020),4,.5);pris((0,0),L+.035,L+.25,(.015,.015),(.013,.013),8);pris((0,0),L+.25,L+.30,(.030,.024),(.020,.018),8);return np.array(V),F
        for i,(os_,p,d,tw,L) in enumerate((('torse',(-.30,.55,1.45),(-.35,.55,1),.4,.78),('torse',(.30,.50,1.12),(.45,.50,.95),1.9,.70),('torse',(-.02,.55,1.10),(.10,.95,.75),1.1,.85),('epD',(-.45,.32,.55),(-.75,.35,.70),2.4,.66),('epG',(.25,.20,.42),(.55,.45,.85),.2,.60))):
            V,F=epee(L);z=np.array(d,float);z/=np.linalg.norm(z);x=np.cross(z,(0,1,0) if abs(z[1])<.9 else (1,0,0));x/=np.linalg.norm(x);R=np.stack([x,np.cross(z,x),z],1)@np.array(tourne(0,0,math.degrees(tw)));V=V@R.T+np.array(p);o=s._maille(f'epee{i}',V,F,None,s.fer,.3);s.ob[f'epee{i}']=o;s.os[f'epee{i}']=os_
    def _chaines(s):   # fer de prisonnier au grand poignet et au torse : maillons brisés
        def tore(R,r,n,m,et=0.):
            V=[];F=[]
            for i in range(n):
                a=2*math.pi*i/n;c=np.array([R[0]*math.cos(a),R[1]*math.sin(a),0]);u=np.array([math.cos(a),math.sin(a),0]);c[1]+=et*np.sign(math.sin(a))*(abs(math.sin(a))>.01)
                V+=[c+r*(u*math.cos(b_)+np.array([0,0,1])*math.sin(b_)) for b_ in np.arange(m)*2*math.pi/m]
            F=[[i*m+j,((i+1)%n)*m+j,((i+1)%n)*m+(j+1)%m,i*m+(j+1)%m] for i in range(n) for j in range(m)];return np.array(V),F
        V,F=tore((.47,.43),.050,28,8);V[:,2]*=1.5;V[:,2]-=1.00;s.ob['fers']=s._maille('fers',V,F,None,s.fer,.9);s.os['fers']='avD';V,F=tore((.050,.050),.020,14,7,.055);s.mail=s._maille('maillon',V[:,[0,2,1]],F,None,s.fer,1.);me=s.mail.data;s.mail.hide_render=True;s.maillons=[]
        for os_,p,n,ph in(('avD',(-.50,-.10,-1.02),8,0.),('avD',(.30,-.40,-1.02),5,.4),('torse',(.52,-.60,.98),6,.7)):
            for i in range(n):o=bpy.data.objects.new('maillon',me);s.col.objects.link(o);s.maillons.append((o,os_,np.array(p),i,ph))
    def _debris(s):
        r=np.random.default_rng(21);s.src=[]
        noms=[n for n in s.geo if not n.startswith(('dD','paup','dG'))];s.n_cail,s.n_grain=90,1400
        def tire(n):
            o=[]
            for i in range(n):b=noms[r.integers(len(noms))];V=s.geo[b][0];o.append((b,V[r.integers(len(V))]))
            return o
        s.src_c=tire(s.n_cail);s.src_g=tire(s.n_grain);T=np.array([[1,1,1],[1,-1,-1],[-1,1,-1],[-1,-1,1]],float)*.6;O=np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]],float);FO=[[0,2,4],[2,1,4],[1,3,4],[3,0,4],[2,0,5],[1,2,5],[3,1,5],[0,3,5]]
        s.cail=np.stack([O*r.uniform(.6,1.25,(6,1))*(.012+.045*r.random()**3) for _ in range(s.n_cail)]);s.grain=np.stack([T*(.0022+.006*r.random()**3) for _ in range(s.n_grain)]);s.rg=r.random((s.n_grain,6));s.rc=r.random((s.n_cail,6))
        F=[[a+6*i for a in f] for i in range(s.n_cail) for f in FO];k=6*s.n_cail;F+=[[a+4*i+k for a in f] for i in range(s.n_grain) for f in((0,1,2),(0,3,1),(0,2,3),(1,3,2))];V=np.zeros((k+4*s.n_grain,3));m,N,L,b=mat('colosse_debris',Base_Color=(.16,.155,.15),Roughness=.95);s.deb=s._maille('colosse_debris',V,F,None,m,.2)
    def _poudre(s):   # nuages de poussière (plans tournés vers la caméra), flocons et tas de cendre
        m,N,L,b=mat('colosse_nuage');M,V,S,mx,rampe=_outils(N,L);N.remove(b);co=N.new('ShaderNodeTexCoord').outputs['Object'];oi=N.new('ShaderNodeObjectInfo');c=_noeud(N,L,'SeparateColor',{0:oi.outputs['Color']}).outputs;q=_noeud(N,L,'SeparateXYZ',{0:co}).outputs;d=M('SQRT',M('ADD',M('MULTIPLY',q[0],q[0]),M('MULTIPLY',q[1],q[1])))
        n=_noeud(N,L,'TexNoise',{'Vector':_noeud(N,L,'CombineXYZ',{0:M('MULTIPLY_ADD',q[0],1.,M('MULTIPLY',c[1],40.)),1:q[1],2:M('MULTIPLY',c[2],3.)}).outputs[0],'Scale':1.7,'Detail':5.,'Roughness':.62}).outputs[0];al=M('MULTIPLY',S(M('ADD',M('SUBTRACT',n,M('MULTIPLY',d,.62)),.12),.0,.55),c[0]);al=M('MULTIPLY',al,S(d,1.,.55))
        di=_noeud(N,L,'BsdfDiffuse',{'Color':(.30,.29,.28,1)});tr=_noeud(N,L,'BsdfTranslucent',{'Color':(.34,.33,.32,1)});a=_noeud(N,L,'MixShader',{0:.6,1:di.outputs[0],2:tr.outputs[0]});f=_noeud(N,L,'MixShader',{0:al,1:_noeud(N,L,'BsdfTransparent').outputs[0],2:a.outputs[0]});L.new(f.outputs[0],N['Material Output'].inputs[0]);s.nu=[]
        for i in range(12):o=s._maille('nuage',np.array([[-1,-1,0],[1,-1,0],[1,1,0],[-1,1,0]],float),[[0,1,2,3]],None,m);o.hide_render=True;o.visible_shadow=False;s.nu.append(o)
        m,N,L,b=mat('colosse_cendre',Roughness=1.);M,V,S,mx,rampe=_outils(N,L);co=N.new('ShaderNodeTexCoord').outputs['Object'];p=V('SCALE',co);p.node.inputs['Scale'].default_value=1.3;t=img(N,'colosse_pierre.jpg',False);L.new(p,t.inputs[0]);c=_noeud(N,L,'SeparateColor',{0:t.outputs[0]}).outputs;L.new(rampe(c[1],[(.2,(.10,.098,.095)),(.8,(.33,.32,.31))]),b.inputs['Base Color']);relief(N,L,b,c[0],.6,.03)
        n=70;u=np.linspace(-1,1,n);X,Y=np.meshgrid(u,u);P=np.stack([X.ravel(),Y.ravel(),0*X.ravel()],1);d=np.hypot(X,Y).ravel();h=np.clip(1-d*(1+.10*bruit(P,.9,3)),0,1)**1.5*(.8+.22*bruit(P,1.1,5,3))+.05*bruit(P,3.5,6,2)*_s(1,.6,d)-.06*_s(.55,1.,d);P=P*[2.3,1.9,0]+np.c_[0*h,0*h,h];s.tas=s._maille('cendre',P,[[i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j] for i in range(n-1) for j in range(n-1)],None,m,3);s.tas.hide_render=True
    def _nuages(s,L):   # L : (position monde, rayon, opacité, numéro, âge)
        cam=bpy.context.scene.camera
        for i,o in enumerate(s.nu):
            o.hide_render=i>=len(L) or L[i][2]<.01 or cam is None
            if o.hide_render:continue
            p,ra,a,g,u=L[i];p=Vector(p);o.matrix_world=Matrix.Translation(p)@(cam.location-p).to_track_quat('Z','Y').to_matrix().to_4x4()@Matrix.Scale(ra*s.ech,4);o.color=(min(1,a),(g*.618)%1,(u*.25)%1,1)
    def _souffle(s,t):   # poussière selon la pose
        L=[];A=s._force_debris();rg=np.random.default_rng(4);f=s._monde_pts(s.src_c[:12])
        if s.nom=='frappe' and s.k>.30:
            u=(s.k-.30)/.7;c=s.poing()
            for i in range(10):a=i*2.4+.3;R=(.55+1.9*(1-math.exp(-3.2*u))*(1-.35*(i%3)/2))*s.ech;L.append(((c.x+R*math.cos(a),c.y+R*math.sin(a),(.22+.45*u*(1+i%2))*s.ech),.55+1.25*(1-math.exp(-3*u)),.50*(1-u)**1.3*min(1,u*14),i,u*3))
        elif A>.15:
            for i in range(8):
                T=1.6+.1*i;c,u=divmod(t/T+i*.381,1);P=f[i];L.append(((P[0],P[1],max(.25,P[2]-1.9*u*T*.55)),.30+.75*u,.42*A*math.sin(math.pi*u),i+int(c),u*2))
        s._nuages(L)
    # ---------- commandes
    def pose(s,nom,k=1.,depuis=None):
        """nom : dort, debout, leve, rugit, marche, arme, frappe, bloque. k : avancement 0..1 (marche : nombre de cycles). depuis : pose de départ 'nom' ou ('nom',k). Le souffle, les tremblements et les débris suivent s.t (secondes ; par défaut image/24)."""
        s.nom,s.k=nom,k;s.etat=_etat(nom,k,depuis);s._tr=None;s._applique();return s
    def place(s,pos=(0,0,0),cap=0.,echelle=1.):
        s.monde=Matrix.Translation(Vector(pos))@Matrix.Rotation(cap,4,'Z')@Matrix.Scale(echelle*TAILLE,4);s.ech=echelle*TAILLE;tr=s._tr;s._applique()
        if tr:s.tranche(*tr)
        return s.monde
    def oeil(s,force=1.,ouverture=1.,regard=None):
        """force : éclat de la braise (0 éteint, 1 normal, 3 fureur) ; ouverture des paupières 0..1 ; regard : (gauche-droite, haut-bas) en degrés."""
        s.f_oeil,s.ouv=force,min(1,max(0,ouverture));s.regard=regard or s.regard;s.regle('oeil',force);s._applique()
    def fissures(s,force=1.):s.f_fis=force;s.regle('feu',force);s._eclaire()
    def point(s,os_,d=(0,0,0)):return s.monde@Vector((s.M[os_]@np.array([*d,1.]))[:3])
    def vue_oeil(s):
        """(centre de l'oeil, direction vers laquelle il regarde, haut), en monde, pour la pose en cours. Caméra conseillée : centre + direction * 2.2."""
        c=s.point('tete',OE);o=np.array(OE);return c,(s.point('tete',o+[.05,-1,-.04])-c).normalized(),(s.point('tete',o+[0,0,1])-c).normalized()
    def poing(s):return s.point('mainD',(0,.07,-.62))
    def dessous(s):   # point le plus bas du grand poing (là où quelqu'un l'arrête)
        o=[s.point(s.os[n],s.geo[n][0][j]) for n in s.geo if n.startswith(('mainD','dD')) for j in range(0,len(s.geo[n][0]),9)];return min(o,key=lambda v:v.z)
    def hauteur(s):return max((s.monde@Matrix(s.M[s.os[n]])@Vector(V)).z for n,(W,_,_) in s.geo.items() for V in W[::25])
    def _temps(s):return s.t if s.t is not None else bpy.context.scene.frame_current/24
    def _applique(s):
        t=s._temps();s.M=M=squelette(s.etat,t,s.ouv,s.vie*(.35 if s.nom=='dort' else 1));s._coupe_off()
        for n,o in s.ob.items():
            m=s.monde@Matrix(M[s.os[n]])
            if n=='globe':m=m@Matrix.Rotation(math.radians(s.regard[0]),4,'Z')@Matrix.Rotation(math.radians(s.regard[1]),4,'X')@Matrix.Scale(s.r_oeil,4)
            o.matrix_world=m
        s._eclaire();s._pend(t);s._tombe(t);s._souffle(t)
    def _eclaire(s,k=1.):
        for n,(o,os_,p,P) in s.lum.items():o.matrix_world=Matrix.Translation(s.point(os_,p));o.data.energy=s.ech**2*k*(P*s.f_oeil*s.ouv if n=='oeil' else 22*s.f_fis*min(1,s.etat['mach'][0]/30) if n=='gueule' else P*s.f_fis);o.hide_render=o.data.energy<.01
    def _lame(s,C,P,t):   # lumière de braise qui sort de l'entaille
        if 'lame' not in s.lum_:
            l=bpy.data.lights.new('lame','POINT');l.color=(1,.30,.05);l.shadow_soft_size=.25;o=bpy.data.objects.new('colosse_lame',l);s.col.objects.link(o);o.visible_camera=o.visible_glossy=False;s.lum_['lame']=o
        o=s.lum_['lame'];o.hide_render=P<1;o.data.energy=max(0,P)*s.ech**2
        if C:o.matrix_world=Matrix.Translation(s.monde@Vector(C['P0']+[0,-1.05,.25*0]))
    def _pend(s,t,ancre=None):   # chaînes : suspendues à leur point d'attache, posées si elles touchent le sol
        p=None
        for o,os_,d,i,ph in s.maillons:
            if i==0:p=np.array(s.point(os_,d) if ancre is None else ancre(os_,d));a0=2*math.pi*ph
            L=.118*s.ech;a=(.05+.030*i)*math.sin(2*math.pi*.42*t+ph*6-i*.35);u=np.array([a*math.cos(a0)+.05*math.sin(i*2.1+ph*9),a*math.sin(a0),-1]);u/=np.linalg.norm(u)
            if p[2]+u[2]*L<.03*s.ech:w=np.array([math.cos(a0+.5*math.sin(i*1.7)),math.sin(a0+.5*math.sin(i*1.7)),0]);h=max(0,p[2]-.03*s.ech);u=w*math.sqrt(max(0,1-min(1,h/L)**2))+np.array([0,0,-min(1,h/L)])
            c=p+u*L*.5;q=Vector(u).to_track_quat('Z','Y').to_matrix().to_4x4();o.matrix_world=Matrix.Translation(Vector(c))@q@Matrix.Rotation(math.pi/2*(i%2)+ph*3+.2*i,4,'Z')@Matrix.Scale(s.ech,4);p=p+u*L
    def _force_debris(s):
        if s.activite is not None:return s.activite
        k=s.k;return {'leve':.95*lisse(0,.06,k)*(1-.6*lisse(.8,1,k)),'rugit':.8*lisse(.36,.5,k),'frappe':lisse(.28,.32,k)*(1-.5*lisse(.5,1,k))+.25*(k<.3),'marche':.45,'arme':.4,'bloque':.55,'dort':.02}.get(s.nom,.05)
    def _monde_pts(s,src):
        b=sorted({n for n,_ in src});T=np.stack([np.array(s.monde)@s.M[s.os[n]] for n in b]);i=np.array([b.index(n) for n,_ in src]);P=np.array([np.r_[v,1.] for _,v in src]);return np.einsum('nij,nj->ni',T[i],P)[:,:3]
    def _tombe(s,t,force=None,src=None):   # cailloux et grains : position calculée à partir du temps seul
        A=s._force_debris() if force is None else force;al=lambda i,c,q:np.modf(np.abs(np.sin(i*12.9898+c*78.233+q*37.719)*43758.5453))[0];V=np.zeros((len(s.deb.data.vertices),3),'f4');P,G=src or (s._monde_pts(s.src_c),s._monde_pts(s.src_g))
        R=s.rc;n=s.n_cail;i=np.arange(n);T=1.5+1.3*R[:,0];c,u=np.divmod(t+R[:,1]*T,T);ok=(al(i,c,1)<A)[:,None,None];z0=np.maximum(P[:,2],.01);th=np.sqrt(2*z0/G9);ap=np.maximum(0,u-th);vr=.26*G9*th;tf=2*vr/G9;z=np.where(u<th,z0-.5*G9*u*u,np.maximum(0,vr*ap-.5*G9*ap*ap));a=al(i,c,2)*6.283;e=(.15*u+.55*np.minimum(ap,tf+.1))[:,None]*np.stack([np.cos(a),np.sin(a)],1)
        w=(u*(4+9*R[:,2])*(u<th)+th*(4+9*R[:,2])*(u>=th)+3*np.minimum(ap,tf))[:,None,None];x=s.cail;rot=np.stack([x[...,0]*np.cos(w[...,0])-x[...,2]*np.sin(w[...,0]),x[...,1],x[...,0]*np.sin(w[...,0])+x[...,2]*np.cos(w[...,0])],-1);V[:6*n]=(ok*rot*s.ech+np.c_[P[:,:2]+e,z+.012][:,None]).reshape(-1,3)
        R=s.rg;n=s.n_grain;i=np.arange(n);T=2.2+1.8*R[:,0];c,u=np.divmod(t+R[:,1]*T,T);ok=(al(i,c,3)<A*1.1)[:,None,None];vt=.9+2.2*R[:,2];z=P[:,2].clip(.01)*1+0 if False else G[:,2]-vt*(u-(1-np.exp(-5*u))/5);dx=.10*u+.06*np.sin(u*3+R[:,3]*9);a=R[:,4]*6.283;g=np.c_[G[:,0]+dx*np.cos(a),G[:,1]+dx*np.sin(a),np.maximum(z,.004)];V[6*s.n_cail:]=(ok*s.grain*s.ech+g[:,None]).reshape(-1,3)
        s.deb.data.vertices.foreach_set('co',V.ravel());s.deb.data.update()
    # ---------- fendu en deux
    def _coupe_off(s):
        if not getattr(s,'_act',False):return
        s._act=False;s.tas.hide_render=True;s._lame(None,0,0);s.regle('coupe',0.);s.regle('cendre',1.);s.regle('feu',s.f_fis);s.regle('oeil',s.f_oeil)
        for m in s._coupe['mo']:
            if 'neuf' in m:m['o'].hide_render=True
        for n in s.ob:s.ob[n].hide_render=False
    _act=False;_tr=None;duree_tranche=2.6
    def _decoupe(s,angle):   # coupe une fois les blocs traversés par la lame, puis garde le résultat
        import bmesh
        cle=(round(angle,4),s.nom,round(s.k,4),s._temps());  # même pose, même coupe
        if s._coupe and s._coupe['cle'][0]==cle[0] and s._coupe['cle'][1]==s.nom and np.abs(s._coupe['M']-s.M['torse']).max()<.05 and np.abs(s._coupe['MD']-s.M['mainD']).max()<.08:return s._coupe
        if s._coupe:
            for m in s._coupe['neufs']:bpy.data.meshes.remove(m)
        P0=(s.M['torse']@np.array([0,-.1,.35,1]))[:3];n=np.array([-math.sin(angle)*math.cos(PENTE),-math.sin(PENTE),math.cos(angle)*math.cos(PENTE)]);mo=[];neufs=[];sec=getattr(s,'sec',None) or s._m_pierre(True);s.sec=sec
        for nom,o in s.ob.items():
            if nom=='globe':mo.append(dict(o=o,M=s.M['tete']@_m(None,OE),c=(s.M['tete']@np.array([*OE,1]))[:3],r=.1,q=np.zeros((1,3)),g=int((s.M['tete']@np.array([*OE,1]))[:3]@n>P0@n)));continue
            M=s.M[s.os[nom]];V=np.array([v.co[:] for v in o.data.vertices]) if nom not in s.geo else s.geo[nom][0];W=V@M[:3,:3].T+M[:3,3];d=(W-P0)@n
            if nom in s.geo and np.abs(d).min()<.5:
                me=o.data;a=me.attributes.get('trait') or me.attributes.new('trait','FLOAT','POINT');a.data.foreach_set('value',np.clip(1-np.abs(d)/.5,0,1).astype('f4'))
            if d.min()>-.02 or d.max()<.02 or nom not in s.geo:mo.append(dict(o=o,M=M,c=W.mean(0),r=np.linalg.norm(W-W.mean(0),axis=1).mean(),q=(W-W.mean(0))[::5],g=int(d.mean()>0)));continue
            lo=Vector(np.linalg.inv(M[:3,:3])@(P0-M[:3,3]));ln=Vector(M[:3,:3].T@n).normalized()
            for g in(0,1):
                bm=bmesh.new();bm.from_mesh(o.data);r=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=lo,plane_no=ln,clear_outer=g==0,clear_inner=g==1);ed=[e for e in bm.edges if e.is_boundary]
                if not bm.verts:bm.free();continue
                if ed:
                    f=bmesh.ops.triangle_fill(bm,use_beauty=True,edges=ed,normal=ln if g==0 else -ln)['geom']
                    for q in f:
                        if isinstance(q,bmesh.types.BMFace):q.material_index=1;q.smooth=False
                me=bpy.data.meshes.new('morceau');bm.to_mesh(me);bm.free();me.materials.append(s.pierre);me.materials.append(sec);me.set_sharp_from_angle(angle=.66);p=bpy.data.objects.new('morceau',me);p.color=o.color;s.col.objects.link(p);neufs.append(me);X=np.zeros(len(me.vertices)*3);me.vertices.foreach_get('co',X);X=X.reshape(-1,3)@M[:3,:3].T+M[:3,3];c=X.mean(0);mo.append(dict(o=p,M=M,c=c,r=np.linalg.norm(X-c,axis=1).mean(),q=(X-c)[::5],g=g,neuf=nom))
        # trajectoires : chaque bloc quitte sa moitié à son tour, tombe, rebondit une fois ou deux
        r=np.random.default_rng(5);nz=n[2];u=nz*n-np.array([0,0,1.]);u=u/np.linalg.norm(u) if nz<.999 else np.array([-1.,0,0]);ax=np.cross([0,0,1],[u[0],u[1],0] if nz>.05 else [-n[0],0,0]);ax/=np.linalg.norm(ax)
        def groupe(g,t):   # les moitiés s'écartent d'un coup, puis celle du haut glisse le long du plan
            w=max(0,t-.08);e=lisse(.03,.20,t);k=max(.0,nz)**.5
            if g:d=n*(.13*e+.5*(1-k)*w*w)+u*(1.75*k*w*w);a=.24*w*w;piv=P0
            else:d=-n*[1,1,0]*(.05*e+.4*(1-k)*w*w);a=-.07*w*w;piv=np.array([0,0,.3])
            return _m(None,piv+d)@_m(np.array(Matrix.Rotation(a,3,Vector(ax))))@_m(None,-piv)
        for m in mo:
            z=m['c'][2];m['lache']=.84+.42*r.random()+(.06+.26*(1-min(1,z/2.2)) if m['g']==0 else 0)+.08*min(1,np.abs((m['c']-P0)@n));m['ax']=r.standard_normal(3);m['ax']/=np.linalg.norm(m['ax']);m['om']=r.uniform(1.2,3.6)*(.5 if m['r']>.4 else 1);h=r.uniform(0,6.283);m['ec']=np.array([math.cos(h)*.5,math.sin(h)*.45-.25,.25*r.random()])*r.uniform(.5,1.6);al=r.random()
            tl=m['lache'];A=groupe(m['g'],tl);c0=(A@np.r_[m['c'],1])[:3];v=(c0-(groupe(m['g'],tl-.02)@np.r_[m['c'],1])[:3])/.02+m['ec'];chute=lambda zs:(v[2]+math.sqrt(max(0,v[2]**2+2*G9*max(0,c0[2]-zs))))/G9;af=m['om']*(chute(.5*m['r'])+.17);q=m['q']@A[:3,:3].T@np.array(Matrix.Rotation(af,3,Vector(m['ax']))).T   # orientation finale : hauteur exacte de repos
            d0=math.hypot(c0[0]+v[0]*.5-P0[0],c0[1]+v[1]*.5-P0[1]);zs=min(c0[2],-q[:,2].min()-.03+.85*max(0,1-d0/1.7)*min(1,max(0,tl-.85)/.5+.3*al-.15));m.update(A=A,c0=c0,v=v,zs=zs,th=chute(zs),af=af,al=al)
        s._coupe=dict(cle=cle,mo=mo,neufs=neufs,groupe=groupe,M=s.M['torse'].copy(),MD=s.M['mainD'].copy(),P0=P0,n=n,coupes={m.get('neuf') for m in mo});return s._coupe
    def tranche(s,k,angle=.75):
        """k 0..1 sur duree_tranche secondes : trait de lumière, glissement, effondrement. angle : inclinaison du coup en radians (0 = horizontal, pi/2 = vertical), lue sur la pose en cours."""
        s._coupe_off();C=s._decoupe(angle);s._act=True;s._tr=(k,angle);t=k*s.duree_tranche;G=C['groupe'];q=lisse(0,.04,t)*(1-.25*lisse(.2,.6,t))*(1-.88*lisse(1.05,2.3,t));s.regle('coupe',1.5*q);f=(1.-.35*lisse(0,.2,t)-.65*lisse(.7,2.1,t))*s.f_fis;s.regle('feu',f)
        s.regle('oeil',s.f_oeil*(1-lisse(.25,.75,t))*(1 if t<.2 else .6+.4*math.sin(t*61)));s._eclaire(1-lisse(.1,.6,t));s._lame(C,300*q*(1-lisse(.9,1.5,t)),t);pts=[]
        for n,o in s.ob.items():o.hide_render=n in C['coupes'] or n=='globe' and t>.75
        for m in C['mo']:
            o=m['o'];o.hide_render=o.hide_render and 'neuf' not in m;tl=m['lache']
            if 'neuf' in m:o.hide_render=False
            if t<=tl:X=G(m['g'],t)@m['M'];c=(G(m['g'],t)@np.r_[m['c'],1])[:3]
            else:
                A,c0,v,zs,th=m['A'],m['c0'],m['v'],m['zs'],m['th'];w=t-tl;c=c0.copy()
                if w<th:c=c+v*w-np.array([0,0,.5*G9*w*w]);a=w/(th+.17)*m['af']
                else:
                    vz=(G9*th-v[2])*.22;x=w-th;t1=2*vz/G9;vz2=vz*.3;t2=2*vz2/G9;h=v[:2]*(th+.42*min(x,t1)+.18*(1-math.exp(-4*max(0,x-t1)))/4);c[:2]+=h;c[2]=zs+(vz*x-.5*G9*x*x if x<t1 else vz2*(x-t1)-.5*G9*(x-t1)**2 if x<t1+t2 else 0);a=m['af']*(th+.17*(1-math.exp(-x/.17)))/(th+.17)
                R=np.array(Matrix.Rotation(a,3,Vector(m['ax'])));X=_m(None,c)@_m(R)@_m(None,-c0)@A@m['M']
            
            if t>tl+m['th']:e=1-.42*m['al']*lisse(0,1.3,t-tl-m['th']);X=_m(None,[c[0],c[1],c[2]-(1-e)*max(0,c[2])])@np.diag([e,e,e,1.])@_m(None,-c)@X   # s'effrite en touchant le sol
            m['X']=X;o.matrix_world=s.monde@Matrix(X)@(Matrix.Scale(s.r_oeil,4) if o is s.ob['globe'] else Matrix())
        W=np.array(s.monde);D_={};[D_.setdefault(m.get('neuf') or next(n for n,o in s.ob.items() if o is m['o']),m) for m in C['mo']]
        def ancre(os_,d):
            L=[m for n,m in ((m.get('neuf') or next(n for n,o in s.ob.items() if o is m['o']),m) for m in C['mo']) if n==('fers' if os_=='avD' else 'torse_g')];q=(s.M[os_]@np.array([*d,1.]))[:3];m=min(L,key=lambda m:np.linalg.norm(m['c']-q));return (W@m['X']@np.array([*d,1.]))[:3]
        s._pend(s._temps(),ancre)
        def pts(src):return np.array([(W@D_[n]['X']@np.r_[v,1.])[:3] for n,v in src])
        s._tombe(s._temps()+t*.35,1.2*lisse(.2,.6,t),(pts(s.src_c),pts(s.src_g)));s.regle('cendre',1+.9*lisse(.6,2.2,t));q=lisse(.85,2.4,t);s.tas.hide_render=q<=0;P0=C['P0'];s.tas.matrix_world=s.monde@Matrix.Translation((P0[0]+.1,P0[1]+.25,-.02))@Matrix.Diagonal((.55+.45*q,.55+.45*q,.62*q+.001,1));L=[]
        for i in range(12):
            u=(t-1.05-.06*i)/2.2
            if u>0:a=i*2.4;R=(.25+1.7*(1-math.exp(-2.6*u)))*(.5+.5*(i%3)/2);c=s.monde@Vector((P0[0]+R*math.cos(a),P0[1]+R*math.sin(a),max(.35,(2.6-.16*i)*math.exp(-3.5*u)+.30+.35*u)));L.append((c,.6+1.3*(1-math.exp(-2.5*u)),.40*min(1,u*6)*max(0,1-.9*u),i,u*3))
        s._nuages(L)
# ======================= APERÇUS =======================
def _salle():   # salle sombre d'essai : lumière froide d'en haut et de derrière, braise par en dessous
    m,N,L,b=mat('essai_sol',Base_Color=(.05,.05,.052),Roughness=.8);M,V,S,mx,rampe=_outils(N,L);co=N.new('ShaderNodeTexCoord').outputs['Object'];p=V('SCALE',co);p.node.inputs['Scale'].default_value=.42;t=img(N,'colosse_pierre.jpg',False);t.projection='BOX';L.new(p,t.inputs[0]);c=_noeud(N,L,'SeparateColor',{0:t.outputs[0]}).outputs;br=_noeud(N,L,'TexBrick',{'Vector':co,'Scale':.55,'Mortar Size':.012,'Color1':(.9,.9,.9,1),'Color2':(.6,.6,.6,1),'Mortar':(0,0,0,1)});h=_noeud(N,L,'RGBToBW',{0:br.outputs[0]}).outputs[0];L.new(rampe(M('MULTIPLY',c[1],h),[(.1,(.008,.008,.009)),(.7,(.11,.11,.115))]),b.inputs['Base Color']);L.new(S(c[0],.3,.8,.35,.9),b.inputs['Roughness']);relief(N,L,b,M('MULTIPLY_ADD',h,.8,c[0]),1.,.03);boite('sol',(0,4,-.1),(40,40,.2),m)
    P,N,L,b=mat('essai_pilier',Roughness=.9);M,V,S,mx,rampe=_outils(N,L);co=N.new('ShaderNodeTexCoord').outputs['Object'];p=V('SCALE',co);p.node.inputs['Scale'].default_value=.3;t=img(N,'colosse_pierre.jpg',False);t.projection='BOX';L.new(p,t.inputs[0]);c=_noeud(N,L,'SeparateColor',{0:t.outputs[0]}).outputs;L.new(rampe(c[1],[(.2,(.01,.01,.011)),(.8,(.10,.10,.105))]),b.inputs['Base Color']);relief(N,L,b,c[0],1.,.05)
    for x in(-5.2,5.2):
        for i in range(4):o=boite('pilier',(x,3.4+i*3.6,6),(1.3,1.3,12),P,.18);boite('base',(x,3.4+i*3.6,.3),(1.8,1.8,.6),P,.06)
    boite('dossier',(0,4.2,1.7),(2.3,.6,3.4),P,.08);boite('siege',(0,3.3,.55),(2.3,1.5,1.1),P,.08);boite('marche',(0,1.9,.12),(4.5,3.4,.24),P,.05)
    f,N,L,b=mat('essai_fond',Base_Color=(0,0,0));M,V,S,mx,rampe=_outils(N,L);q=_noeud(N,L,'SeparateXYZ',{0:N.new('ShaderNodeTexCoord').outputs['Object']}).outputs;d=M('SQRT',M('ADD',M('POWER',M('MULTIPLY',q[0],.16),2.),M('POWER',M('MULTIPLY',M('SUBTRACT',q[2],.5),.11),2.)));L.new(rampe(d,[(0,(.30,.40,.55)),(.45,(.10,.14,.20)),(1,(.010,.013,.02))]),b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=.55;boite('fond',(0,18,6),(40,.1,24),f)
    fond((.35,.45,.65),.045);aire((-1.8,5.5,10.5),(0,-.3,2.6),3,3,(.58,.74,1),7000);aire((6,2.6,6.),(0,-.3,2.6),1.2,3,(.50,.68,1),2200);aire((-6.5,2.,5.),(-.5,-.5,2.4),1,3,(.50,.68,1),1300);aire((-4.5,-6.5,6.5),(0,-.5,2.2),3,3,(.50,.64,.95),420)
    return aire((.2,-2.6,.12),(0,-.3,2.6),1.6,.5,(1,.30,.07),42)
def _humain(pos,cap,T=1467):
    m=mat('essai_humain',Base_Color=(.05,.052,.06),Roughness=.7)[0];pe=mat('essai_peau',Base_Color=(.42,.27,.20),Roughness=.5)[0];a=Corps(D+'perso/noe.npz',dict(corps=pe,top=m,bottom=m,shoes=m,hair=m,eyebrows=m));mv=BVH(D+'../cinema/marche.bvh');a.place(mv,T,pos,cap);return a
def _vue(c,v,braise):   # place le Colosse et la caméra pour une vue
    camera((0,-9,1.1),(0,0,2.2),40);c._t0=2.
    if v=='oeil':c.pose('dort').place((0,0,0));c.fissures(.55);c.oeil(1.25,.62);e=c.point('tete',OE);n=(c.point('tete',(OE[0]-.06,OE[1]-1,OE[2]-.03))-e);n.normalize();camera(e+n*.92+Vector((0,0,.02)),e+Vector((-.035,0,0)),62,e+n*.10,5.6);braise.hide_render=True
    elif v=='debout':c.pose('debout').place((0,0,0),.10);c.oeil(1.3,.8);camera((1.55,-6.6,.55),(-.12,0,2.28),29,(0,-.6,2.5),8);_humain((1.75,-1.5,0),.5)
    elif v=='face':c.pose('debout').place();camera((0,-10.5,2.1),(0,0,2.25),42)
    elif v=='dos':c.pose('debout').place((0,0,0),math.pi-.5);camera((0,-10.5,2.1),(0,0,2.25),42)
    elif v=='profil':c.pose('debout').place((0,0,0),1.35);camera((0,-10.5,2.1),(0,0,2.25),42)
    elif v=='frappe':c.pose('frappe',.34).place((0,.3,0),.08);c.fissures(1.5);c.oeil(2.,1.);camera((.95,-5.0,.42),(-.30,-1.2,1.62),25,(-.5,-2.0,.9),5.6)
    elif v=='fendu':c.pose('bloque').place((0,0,0),0);c.fissures(1.25);c.oeil(1.5,1.);c.tranche(.35,.80);camera((.4,-7.4,.75),(0,0,2.15),31)
    elif v.startswith('dos0'):   # comme le plan 20 : derrière l'épaule du combattant
        t=int(v[3:])/10;c.pose('arme').place((.15,0,0),0);c.fissures(1.6);c.oeil(3,1);c.tranche(t/c.duree_tranche,.62);_humain((0,-3.6,0),math.pi);camera((-1.55,-7.6,.55),(.10,-1.4,2.35),25)
    elif v.startswith('vo'):   # caméra à centre + direction * 2,2 : vo0_dort, vo1_dort, vo1_debout...
        o,n=v[2:].split('_',1);c.pose(n).place((0,0,0),0);c.oeil(.2+1.3*float(o),float(o));c.fissures(.3);e,d,h=c.vue_oeil();camera(e+d*2.2,e,58,e,2.8);aire(e+Vector((-1.6,-.6,1.8)),e,.6,1.,(.62,.78,1),42);print('oeil',e,d)
    elif v=='chute':c.pose('bloque').place((0,0,0),0);c.fissures(1.25);c.tranche(.55,.80);camera((.4,-7.4,.75),(0,0,2.0),31)
    elif v=='fin':c.pose('bloque').place((0,0,0),0);c.fissures(1.25);c.tranche(1,.80);camera((.4,-7.4,.75),(0,0,1.6),31)
    elif v=='tete':c.pose('rugit').place();c.oeil(2,1);c.fissures(1.3);e=c.point('tete',(0,-.3,.3));camera(e+Vector((.55,-2.6,-.45)),e+Vector((0,0,.0)),48,e,5.6)
    elif v=='main':c.pose('debout').place();e=c.point('mainD',(0,0,-.5));camera(e+Vector((.9,-2.9,.5)),e+Vector((0,0,.2)),40)
    else:
        n,k=(v.split('_')+['1'])[:2];c.pose(n,float(k)).place((0,0,0),.10);c.oeil(.1 if n=='dort' else 1.3,0 if n=='dort' else 1);c.fissures(.15 if n=='dort' else 1.1);camera((1.3,-9.,.9),(0,-.2,2.35),33)
if __name__=='__main__' and len(sys.argv)>1 and sys.argv[1] in('textures','fabrique'):
    if sys.argv[1]=='textures' or not os.path.exists(D+'tex/colosse_grave.png'):textures()
    if sys.argv[1]=='fabrique':nouvelle();fabrique(sys.argv[2].split(',') if len(sys.argv)>2 else None)
    sys.exit()
if __name__=='__main__':
    OUT=sys.argv[1] if len(sys.argv)>1 else '/tmp/colosse';vues=(sys.argv[2] if len(sys.argv)>2 else 'oeil,debout,frappe,fendu').split(',');pct=int(sys.argv[3]) if len(sys.argv)>3 else 30;ech=int(sys.argv[4]) if len(sys.argv)>4 else 6
    nouvelle();t=time.time();braise=_salle();c=Colosse();c.t=3.1;print('construction',round(time.time()-t,1),'s',sum(len(g[1]) for g in c.geo.values()),'faces,',len(c.geo),'blocs')
    for v in vues:
        braise.hide_render=False;braise.data.energy=42;c.oeil(1,1);c.fissures(1);[bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name.split('.')[0] in('corps','top','bottom','shoes','hair','eyebrows')];t=time.time();_vue(c,v,braise);print(v,'pose',round(time.time()-t,2),'s, hauteur',round(c.hauteur(),2),'poing',[round(x,2) for x in c.poing()],'dessous',round(c.dessous().z,2));rendu(f'{OUT}-{v}.png',pct,ech)
        from PIL import Image;Image.open(f'{OUT}-{v}.png').convert('RGB').save(f'{OUT}-{v}.jpg',quality=92);os.remove(f'{OUT}-{v}.png')
