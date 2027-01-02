# LE CHEVALIER DE CENDRE : armure noire brûlée, fissurée de braise, entièrement modelée par code.
#   c=Chevalier(); c.place(mv,T,pos,cap,t=secondes,vent=1.); c.yeux(1.); c.fissures(1.); c.montre(['gantelet.R']); c.visiere(0..1)
#   h=Heaume((x,y,0),cap); s=statue((x,y,0),cap,yeux=0.)   — toutes les pièces sont modelées dans la pose de repos puis accrochées aux os.
from commun import *
from scipy.interpolate import PchipInterpolator as Pchip
from scipy.ndimage import gaussian_filter as flou,distance_transform_edt as edt,label
PI=math.pi;rad=math.radians
# ---------------------------------------------------------------- textures (fabriquées une fois dans tex/)
def _bruit(n,a,graine,coupe=0.):   # bruit fractal qui se répète sans couture, entre 0 et 1
    r=np.random.default_rng(graine);f=np.fft.fftfreq(n)*n;k=np.hypot(*np.meshgrid(f,f));k[0,0]=1;s=np.fft.fft2(r.normal(0,1,(n,n)))*k**-a*(k>=coupe);s[0,0]=0;x=np.fft.ifft2(s).real;x=(x-x.mean())/x.std();return np.clip(.5+x*.2,0,1)
def _ecrit(nom,*c):
    from PIL import Image;Image.fromarray((np.clip(np.stack(c,-1),0,1)*255+.5).astype('u1')).save(D+'tex/'+nom)
def _tex_metal(n=1024):   # R : relief, V : rayures, B : taches
    from PIL import Image,ImageDraw
    R=random.Random(7);ray=Image.new('L',(n*2,n*2),0);d=ImageDraw.Draw(ray)
    for i in range(520):
        x,y=R.random()*2*n,R.random()*2*n;a=R.gauss(.5,.5) if R.random()<.7 else R.random()*PI;l=R.expovariate(1/110)+14;w=1 if R.random()<.86 else R.choice((2,3));g=R.randint(60,255)
        for X in(-2*n,0,2*n):
            for Y in(-2*n,0,2*n):d.line([x+X,y+Y,x+X+l*math.cos(a),y+Y+l*math.sin(a)],fill=g,width=w)
    ray=np.asarray(ray.resize((n,n),Image.LANCZOS),float)/255;piq=_bruit(n,.55,3,12);piq=np.clip((piq-.74)/.12,0,1);gros=_bruit(n,1.7,4,3);fin=_bruit(n,.9,5,20);t=_bruit(n,1.35,6,2)
    _ecrit('chevalier-metal.png',np.clip(.55+(gros-.5)*.55+(fin-.5)*.35-piq*.34-ray*.22,0,1),ray,t)
def _tex_fissures(n=1024):   # fracture qui part du centre : R = coeur, V = lueur autour, B = éclats soulevés
    from PIL import Image,ImageDraw
    R=random.Random(23);k=2;m=Image.new('F',(n*k,n*k),0);d=ImageDraw.Draw(m)
    def branche(x,y,a,l,w,niv):
        while l>0 and w>.30:
            p=R.uniform(10,34);a+=R.gauss(0,.33);X,Y=x+p*math.cos(a),y+p*math.sin(a)
            if not(30<X<n-30 and 30<Y<n-30):return
            q=w*R.uniform(.55,1.25);d.line([x*k,y*k,X*k,Y*k],fill=1.,width=max(1,round(q*k)));d.ellipse([X*k-q*k/2,Y*k-q*k/2,X*k+q*k/2,Y*k+q*k/2],fill=1.)
            if niv<3 and R.random()<.20:branche(X,Y,a+R.choice((-1,1))*R.uniform(.6,1.25),l*R.uniform(.25,.6),w*.62,niv+1)
            x,y=X,Y;l-=p;w*=.962
    for i in range(7):branche(n/2+R.gauss(0,8),n/2+R.gauss(0,8),i*2*PI/7+R.uniform(-.3,.3),n*R.uniform(.34,.56),R.uniform(3.6,6.5),0)
    c=np.asarray(m.resize((n,n),Image.BOX),float);dist=edt(c<.35);w=_bruit(n,1.1,9,4);dd=dist*(.75+.9*w);_ecrit('chevalier-fissures.png',flou(c,.7),np.exp(-dd/7)*.72+np.exp(-dd/24)*.28,np.clip(dist/40,0,1)*.6+.4*w)
def _tex_cicatrice(n=1024,h=256):   # une seule longue fracture, quelques brindilles : R = coeur, V = lueur
    from PIL import Image,ImageDraw
    R=random.Random(11);k=2;m=Image.new('F',(n*k,h*k),0);d=ImageDraw.Draw(m)
    def trait(x,y,a,l,w,niv=0):
        L0=l
        while l>0:
            p=R.uniform(9,40) if niv==0 else R.uniform(6,18);a=(a*.35 if niv==0 else a)+R.gauss(0,.55 if niv==0 else .35)
            X,Y=x+p*math.cos(a),y+p*math.sin(a);e=math.sin(PI*min(1,max(0,1-l/L0)))**.5 if niv==0 else l/L0;q=w*(.18+e)*R.uniform(.5,1.3);d.line([x*k,y*k,X*k,Y*k],fill=1.,width=max(1,round(q*k)));d.ellipse([X*k-q*k/2,Y*k-q*k/2,X*k+q*k/2,Y*k+q*k/2],fill=1.)
            if niv==0 and R.random()<.42:trait(X,Y,a+R.choice((-1,1))*R.uniform(.5,1.2),R.uniform(18,85),w*.42,1)
            x,y=X,Y;l-=p
            if niv==0:a+=(h/2-y)/h*.9
    trait(40,h/2,0,n-90,7.5);c=np.asarray(m.resize((n,h),Image.BOX),float);dd=edt(c<.35)*(.75+.9*_bruit(n,1.1,9,4)[:h]);_ecrit('chevalier-cicatrice.png',flou(c,.7),np.exp(-dd/7)*.72+np.exp(-dd/24)*.28,np.clip(dd/40,0,1)*.6+.2)
def _tex_cape(n=1024):   # s en largeur, t en hauteur (bas de la cape = bas de l'image) : R = tissu présent, V = braise du bord, B = trame usée
    R=np.random.default_rng(12);y,x=np.mgrid[0:n,0:n]/n;b=_bruit(n,1.9,31,3);e=_bruit(n,1.35,32,9);bx=_bruit(n,1.2,33,2)[200]
    f=lambda s:sum(a*np.sin(x*q*2*PI+p) for a,q,p in s)
    bas=.865+.05*f(((.5,1.3,.4),(.6,3.1,1.),(.55,7.3,2.)))+.10*(bx[None]-.5)+.09*(e-.5)+.13*(b-.5)
    for i in range(26):   # longues déchirures verticales
        c=R.uniform(.03,.97);h=R.uniform(.14,.58)*R.uniform(.5,1);lw=R.uniform(.004,.024);cc=c+.018*np.sin(y*R.uniform(8,20)+R.uniform(0,6))+.012*(b-.5);k=np.clip((y-(1-h))/h,0,1);bas=np.minimum(bas,np.where(np.abs(x-cc)<lw*k**.8+.0005*(k>0),y-.01,9))
    d=bas-y+(.0)
    tr=_bruit(n,1.9,35,6)+.10*(e-.5)-np.clip((y-.30)/.60,0,1)*.165;trou=(tr-.050)*.35   # trous de plus en plus nombreux vers le bas
    bord=.006+.010*(e-.5);cote=np.minimum(x-bord,1-x-bord)
    d=np.minimum(np.minimum(d,trou),cote);li,nl=label(d>0);ta=np.bincount(li.ravel());d=np.where((d>0)&(ta[li]<2500),-.01,d);a=np.clip(d*n/2+.5,0,1);di=edt(d>0);br=np.exp(-di/1.9)+.22*np.exp(-di/8);br*=np.clip((b-.50)/.14,0,1)*np.clip((y-.42)/.45,0,1)
    fil=_bruit(n,.7,36,40);_ecrit('chevalier-cape.png',a,br,np.clip(.5+(fil-.5)*.5+(b-.5)*.9,0,1))
def _tex_maille(n=512,k=8):   # anneaux de mailles noires : R = relief, V = trou
    y,x=np.mgrid[0:n,0:n]/n*k;h=np.zeros((n,n))
    for o in(0,1):
        u=(x+o*.5)%1-.5;v=(y+o*.5)%1-.5;r=np.hypot(u,v*1.15);z=np.clip(1-((r-.36)/.13)**2,0,1)**.5;z*=(.72+.28*np.sin(np.arctan2(v,u)+(1.3 if o else -1.3)));h=np.maximum(h,z)
    _ecrit('chevalier-maille.png',h,np.clip(1-h*2.2,0,1),np.zeros((n,n)))
def textures(refaire=False):
    for f,n in((_tex_metal,'metal'),(_tex_fissures,'fissures'),(_tex_cicatrice,'cicatrice'),(_tex_cape,'cape'),(_tex_maille,'maille')):
        if refaire or not os.path.exists(D+f'tex/chevalier-{n}.png'):f()
# ---------------------------------------------------------------- forge : plaques épaisses, bords roulés, usure
FIN=1.   # finesse des maillages (baissée pour les statues)
def bruit3(P,f,graine):   # petit relief irrégulier, entre -1 et 1
    r=np.random.default_rng(graine);K=r.normal(0,1,(9,3));K/=np.linalg.norm(K,axis=1)[:,None];K*=f*r.uniform(.6,1.7,9)[:,None];return np.sin(P@K.T+r.uniform(0,6.28,9)).sum(-1)/4.2
def doux(a,b,x):k=np.clip((x-a)/(b-a),0,1);return k*k*(3-2*k)
def unit(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
DIST={'n':[.0012],'b':[.0008,.0024],'r':[.0009,.0022,.0036,.0052,.0066],'g':[.0009,.0022,.0036,.0052,.0066,.0118,.0132,.0146]}
class Piece:
    """Une pièce d'armure : plusieurs plaques réunies dans un seul objet."""
    def __init__(s):s.V=[];s.F=[];s.U=[];s.X=[];s.us=[];s.su=[];s.m=[];s.n=0;s.g=0
    def ajoute(s,V,F,uv=None,fis=None,us=0.,su=0.,mt=0):
        n=len(V);s.V.append(V);s.F+=[[a+s.n for a in f] for f in F];s.U.append(np.zeros((n,2)) if uv is None else uv);s.X.append(np.full((n,2),-5.) if fis is None else fis);s.us.append(np.broadcast_to(us,n).astype(float));s.su.append(np.broadcast_to(su,n).astype(float));s.m+=[mt]*len(F);s.n+=n
    def miroir(s):
        q=Piece();q.V=[v*[-1,1,1] for v in s.V];q.F=[f[::-1] for f in s.F];q.U=[u+.37 for u in s.U];q.X=[x.copy() for x in s.X];q.us,q.su,q.m,q.n=list(s.us),list(s.su),list(s.m),s.n;return q
    def objet(s,nom,mats,lisse_=True):
        V=np.concatenate(s.V);o=maille(nom,V,s.F,None,None,0,lisse_);me=o.data;I=np.zeros(len(me.loops),'i4');me.loops.foreach_get('vertex_index',I)
        for k,a in(('UVMap',s.U),('fis',s.X)):me.uv_layers.new(name=k).data.foreach_set('uv',np.concatenate(a)[I].astype('f4').ravel())
        for k,a in(('usure',s.us),('suie',s.su)):me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',np.concatenate(a).astype('f4'))
        nz=np.zeros(len(V)*3,'f4');me.vertices.foreach_get('normal',nz);me.attributes.new('haut','FLOAT','POINT').data.foreach_set('value',nz[2::3].copy())
        for m in mats:me.materials.append(m)
        me.polygons.foreach_set('material_index',np.array(s.m,'i4'));me.set_sharp_from_angle(angle=.62);return o
    def plaque(s,S,nu=12,nv=8,bords='rrrr',ep=.0024,rim=.0016,ref=None,plu=(),plv=(),mord=None,fis=None,riv=(),boss=.0009,us=1.,su=0.,mt=0,dans=True,trous=()):
        """S(u,v)->points ; bords : type des côtés u=0,u=1,v=0,v=1 (n caché, b biseau, r roulé, g roulé + filet gravé) ; plu/plv : arêtes vives ; mord=(mm,nb) : côté v=1 ébréché ; fis=(u,v,angle,taille) : fissure de braise ; riv : [(u,v)]."""
        s.g+=1;gr=s.g*17+len(s.V);B_=bords
        if FIN<1:B_='nnnn';nu=max(2,round(nu*FIN));nv=max(2,round(nv*FIN));dans=False;riv=();mord=None;trous=()
        g=np.linspace(0,1,9);P=S(*np.meshgrid(g,g,indexing='ij'));Lu=np.linalg.norm(np.diff(P,axis=0),axis=-1).sum(0).mean();Lv=np.linalg.norm(np.diff(P,axis=1),axis=-1).sum(1).mean()
        def par(n,L,a,b,pl,tr=()):
            q=[(x,0) for x in np.linspace(0,1,n+1)]+[(x,2) for x in(0,1)]
            if FIN==1:q+=[(d/L,1) for d in DIST[a] if d<L*.45]+[(1-d/L,1) for d in DIST[b] if d<L*.45]+[(p+e/L,1) for p in pl for e in(-.0035,-.0012,.0012,.0035)]
            q+=[(p,2) for p in pl]+[(p,2) for p in tr]+[(p+e/L,1) for p in tr for e in(-.0024,-.0009,.0009,.0024)];q.sort();r=[]
            for x,w in q:
                if r and x-r[-1][0]<(.0005 if w and r[-1][1] else .0045)/L*(1 if FIN==1 else 0)+1e-5:
                    if w>r[-1][1]:r[-1]=(x,w)
                else:r.append((x,w))
            return np.array([x for x,_ in r])
        u=par(nu,Lu,B_[0],B_[1],plu,[q for t in trous for q in t[:2]]);v=par(nv,Lv,B_[2],B_[3],plv,[q for t in trous for q in t[2:]])
        if mord:   # brèches dans le bord
            R=np.random.default_rng(gr);c=R.uniform(0,1,mord[1]);w=R.uniform(.003,.011,mord[1])/Lu;h=R.uniform(.2,1,mord[1])**1.5*mord[0]*.001/Lv;br=lambda x,c=c,w=w,h=h:np.max([hh*np.clip(1-np.abs(x-cc)/ww,0,1)**.8 for cc,ww,hh in zip(c,w,h)],0)
            u=np.unique(np.concatenate([u,c,c-w,c+w,c-w/2,c+w/2]).clip(0,1));u=u[np.r_[True,np.diff(u)>.0006/Lu]];S0=S;S=lambda a,b:S0(a,b*(1-br(a)))
        U,W=np.meshgrid(u,v,indexing='ij');e=1e-3;P=S(U,W);Pu=(S(np.minimum(U+e,1),W)-S(np.maximum(U-e,0),W))/(np.minimum(U+e,1)-np.maximum(U-e,0))[...,None];Pv=(S(U,np.minimum(W+e,1))-S(U,np.maximum(W-e,0)))/(np.minimum(W+e,1)-np.maximum(W-e,0))[...,None]
        N=unit(np.cross(Pu,Pv));r=P.reshape(-1,3).mean(0) if ref is None else np.asarray(ref,float);inv=(N*(P-r)).sum(-1).mean()<0
        if inv:N=-N
        lu,lv=np.linalg.norm(Pu,axis=-1),np.linalg.norm(Pv,axis=-1);de=[U*lu,(1-U)*lu,W*lv,(1-W)*lv];d=np.minimum.reduce(de)
        for t in trous:
            dx=np.maximum(np.maximum(t[0]-U,U-t[1]),0)*lu;dy=np.maximum(np.maximum(t[2]-W,W-t[3]),0)*lv;d=np.minimum(d,np.hypot(dx,dy))
        o=-ep*.5*(1-np.clip(d/.0014,0,1))**2;us_=np.exp(-d/.0022);su_=np.zeros_like(d)+su
        for q,t in zip(de,B_):
            if t in'rg':
                z=np.clip(q/.0066,0,1);b=np.sin(PI*z)**.8;o=o+rim*b*(d>=q-.0068);us_=np.maximum(us_,.62*b**3);su_=np.maximum(su_,.8*np.exp(-((q-.0085)/.0028)**2))
            if t=='g':z=np.clip(1-np.abs(q-.0132)/.0014,0,1);o=o-.0009*z;su_=np.maximum(su_,z);us_=np.maximum(us_,.4*np.clip(1-np.abs(np.abs(q-.0132)-.0016)/.001,0,1))
        for p in plu:us_=np.maximum(us_,.85*np.exp(-np.abs(U-p)*lu/.0022))
        for p in plv:us_=np.maximum(us_,.85*np.exp(-np.abs(W-p)*lv/.0022))
        o=o+boss*(bruit3(P,34,gr)*.7+bruit3(P,90,gr+1)*.3);O=P+N*o[...,None];a,b=O.shape[:2];I=np.arange(a*b).reshape(a,b);or_=lambda q:q[:,::-1] if inv else q
        um,vm=np.meshgrid((u[1:]+u[:-1])/2,(v[1:]+v[:-1])/2,indexing='ij');plein=np.ones(um.shape,bool)
        for t in trous:plein&=~((um>t[0])&(um<t[1])&(vm>t[2])&(vm<t[3]))
        F=or_(np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1)[plein]).tolist();uv=np.stack([U*Lu,W*Lv],-1).reshape(-1,2)/.36+np.random.default_rng(gr+5).uniform(0,1,2);fx=None
        if fis:cu,cv,an,ta=fis[:4];x,y=(U.ravel()-cu)*Lu/ta,(W.ravel()-cv)*Lv/ta;fx=np.stack([x*math.cos(an)-y*math.sin(an),x*math.sin(an)+y*math.cos(an)],-1)+.5;fx=(fx-.5)*[1.,4.]+[10.5,.5] if len(fis)>4 else fx   # 5e valeur : cicatrice au lieu de l'étoile
        s.ajoute(O.reshape(-1,3),F,uv,fx,us_.ravel()*us,su_.ravel(),mt)
        if dans:   # tranche et face intérieure
            c=np.concatenate([I[:,0],I[-1,1:],I[:-1,-1][::-1],I[0,1:-1][::-1]]);n=len(c);A=(P-N*ep*.5).reshape(-1,3)[c];C=(P-N*ep).reshape(-1,3)[c];k=np.arange(n);h=(k+1)%n
            s.ajoute(np.concatenate([O.reshape(-1,3)[c],A,C]),or_(np.concatenate([np.stack([h+q*n,k+q*n,k+(q+1)*n,h+(q+1)*n],-1) for q in(0,1)])).tolist(),np.tile(uv[c],(3,1)),None,np.concatenate([np.ones(n),np.full(2*n,.55)])*us,.2,mt)
            if trous:   # parois des fentes et dos percé
                s.ajoute((P-N*ep).reshape(-1,3),[f[::-1] for f in F],uv,None,0.,.9,mt)
                for t in trous:
                    iu=np.flatnonzero((u>=t[0]-1e-7)&(u<=t[1]+1e-7));iv=np.flatnonzero((v>=t[2]-1e-7)&(v<=t[3]+1e-7));c=np.array([I[i,iv[0]] for i in iu]+[I[iu[-1],j] for j in iv[1:]]+[I[i,iv[-1]] for i in iu[::-1][1:]]+[I[iu[0],j] for j in iv[::-1][1:-1]]);n=len(c);k=np.arange(n);h=(k+1)%n;s.ajoute(np.concatenate([O.reshape(-1,3)[c],(P-N*ep).reshape(-1,3)[c]]),or_(np.stack([k,h,h+n,k+n],-1)).tolist(),None,None,.3,.6,mt)
                return
            i=np.unique(np.linspace(0,a-1,max(3,nu//2+1)).round().astype(int));j=np.unique(np.linspace(0,b-1,max(3,nv//2+1)).round().astype(int));Q=(P-N*ep)[np.ix_(i,j)];I=np.arange(len(i)*len(j)).reshape(len(i),len(j));s.ajoute(Q.reshape(-1,3),or_(np.stack([I[:-1,1:],I[1:,1:],I[1:,:-1],I[:-1,:-1]],-1).reshape(-1,4)).tolist(),uv.reshape(a,b,2)[np.ix_(i,j)].reshape(-1,2),None,0.,.85,mt)
        for q in riv:
            x,y=np.array([[q[0]]]),np.array([[q[1]]]);p=S(x,y)[0,0];t1=S(x+e,y)[0,0]-S(x-e,y)[0,0];n=unit(np.cross(t1,S(x,y+e)[0,0]-S(x,y-e)[0,0]));n=-n if inv else n;s.rivet(p,n,q[2] if len(q)>2 else .0036)
    def rivet(s,p,n,r=.0036,us=.75):
        if FIN<1:return
        a=unit(np.cross(n,[.3,.9,.1]));b=np.cross(n,a);V=[p+r*(c*(a*math.cos(k*PI/4)+b*math.sin(k*PI/4))+n*h) for c,h in((1.,-.15),(.92,.35),(.55,.72)) for k in range(8)]+[p+n*r*.84];F=[[q*8+k,q*8+(k+1)%8,q*8+8+(k+1)%8,q*8+8+k] for q in(0,1) for k in range(8)]+[[16+k,16+(k+1)%8,24] for k in range(8)];s.ajoute(np.array(V),F,np.random.default_rng(len(s.V)).uniform(0,1,2)+np.array(V)[:,:2]*3,None,np.r_[np.full(8,.1),np.full(8,.55),np.full(9,us)],np.r_[np.full(8,1.),np.zeros(17)])
class Fut:
    """Surface autour d'un axe A->C. coupes : (t, avant, dehors, arrière, dedans, exposant, décalage vers l'avant). Angle 0 = direction 'face', +90° = 'dehors'."""
    def __init__(s,A,C,face,coupes,dehors=None):
        A,C=np.array(A,float),np.array(C,float);s.A=A;s.L=np.linalg.norm(C-A);s.d=(C-A)/s.L;f=np.array(face,float);s.f=unit(f-s.d*(f@s.d));s.s=np.cross(s.d,s.f)
        if dehors is not None and s.s@np.array(dehors,float)<0:s.s=-s.s
        R=np.array([list(c)+[2.]*(6-len(c))+[0.]*(7-max(6,len(c))) for c in coupes],float);s.q=[Pchip(R[:,0],R[:,k]) for k in range(1,7)]
    def __call__(s,t,th,e=0.):
        t,th=np.broadcast_arrays(t,th);a,b,c,d,p,dec=[q(t) for q in s.q];cs,sn=np.cos(th),np.sin(th);r=(np.abs(cs/np.where(cs>0,a,c))**p+np.abs(sn/np.where(sn>0,b,d))**p)**(-1/p)+e
        return s.A+s.d*(t*s.L)[...,None]+s.f*(dec+r*cs)[...,None]+s.s*(r*sn)[...,None]
def calotte(c,haut,dehors,pole,R):   # lames en arceau : phi tourne de 'haut' vers 'dehors', psi vers 'pole'. R(phi,psi) = rayon
    c,h,d,p=np.array(c,float),unit(np.array(haut,float)),unit(np.array(dehors,float)),unit(np.array(pole,float))
    def S(phi,psi):
        r=R(phi,psi);return c+(r*np.cos(psi)*np.cos(phi))[...,None]*h+(r*np.cos(psi)*np.sin(phi))[...,None]*d+(r*np.sin(psi))[...,None]*p
    return S
# ---------------------------------------------------------------- dessin de l'armure (pose de repos, repère Blender ; côté gauche = +x)
I_=lambda *p:Pchip([a for a,_ in sorted(p)],[b for _,b in sorted(p)])
TORSE=Fut((0,-.02,0),(0,-.02,1),(0,-1,0),[(.70,.17,.25,.20,.25,2.2),(.80,.172,.240,.185,.240,2.2),(.90,.172,.222,.168,.222,2.2),(.98,.164,.200,.148,.200,2.2),(1.05,.140,.164,.112,.164,2.2),(1.10,.126,.146,.094,.146,2.1),(1.15,.127,.139,.086,.139,2.05),(1.20,.142,.147,.089,.147,2.05),(1.25,.162,.164,.098,.164,2.1),(1.31,.177,.184,.107,.184,2.15),(1.37,.174,.200,.112,.200,2.2),(1.43,.156,.206,.113,.206,2.3),(1.49,.122,.190,.106,.190,2.3),(1.55,.090,.165,.096,.165,2.3)],(1,0,0))
def lame(f,t0,t1,a,b,e0=0.,e1=0.,plus=None):   # bande d'une surface : bords t0/t1 = nombres ou fonctions de x (-1..1) ; a,b angles en degrés
    k=lambda q,x:q(x) if callable(q) else q
    def S(u,v):
        x=2*u-1;th=np.radians(a+(b-a)*u);t=k(t0,x)+(k(t1,x)-k(t0,x))*v;e=e0+(e1-e0)*v**1.5
        return f(t,th,e+(plus(x,v,t,th) if plus else 0.))
    return S
def casque_():   # forme du heaume : z selon q (0 bas, .5 tempe, 1 sommet)
    zs=np.array([1.55,1.58,1.62,1.66,1.70,1.74,1.78]);f=[.098,.108,.124,.143,.156,.158,.148];c=[.088,.092,.099,.105,.108,.109,.1075];b=[.108,.108,.110,.114,.119,.123,.124];q=list((zs-1.55)/.46);ph=np.linspace(0,PI/2,13)[1:]
    Z=list(zs)+list(1.78+.132*np.sin(ph));k=np.maximum(np.cos(ph),0)**.86;q+=[.5+.5*p/(PI/2) for p in ph];o=[Pchip(q,Z)]+[Pchip(q,list(r)+list(r[-1]*k)) for r in(f,c,b)]
    def S(q,th,e=0.):
        z,F,C,A=[g(q) for g in o];cs,sn=np.cos(th),np.sin(th);p=np.where(cs>0,1.50+.42*doux(.5,.97,q),2.1);r=(np.abs(cs/np.where(cs>0,F,A))**p+np.abs(sn/C)**p)**(-1/p);hau=np.clip((q-.5)*2,0,1);r=r+.007*np.clip(1-np.abs(th)/.30,0,1)**1.2*(1-hau)+e*np.cos(hau*PI/2);return np.stack([r*sn*.95,-.061-r*cs*.95,1.58+(z-1.600+e*np.sin(hau*PI/2))*.95],-1)
    return S
CASQUE=casque_();QZ=lambda z:(np.asarray(z)-1.55)/.46
def deg(th):return np.abs(np.degrees(th))
SOURCIL=I_((0,1.734),(5,1.740),(12,1.7585),(27,1.7725),(45,1.785),(63,1.793),(80,1.783),(92,1.742),(104,1.690),(128,1.655),(180,1.640))
FENTE=I_((0,1.738),(5,1.738),(12,1.7440),(27,1.7565),(45,1.774),(63,1.791),(90,1.803))
SOUFFLE=[(-36,.30),(-25,.52),(-14,.66),(14,.66),(25,.52),(36,.40),(47,.26)]   # les sept fentes de la visière = les sept braises
def plaque_visiere():
    bas=I_((0,1.642),(20,1.648),(50,1.664),(75,1.695),(90,1.728));p=Piece()
    def S(u,v):
        th0=(2*u-1)*86;d0=np.abs(th0);z=bas(d0)+(FENTE(d0)-bas(d0))*v;th=np.radians(th0*(1-.30*(1-v)*doux(70,20,d0)));d=deg(th);return CASQUE(QZ(z),th,.0055+.027*np.clip(1-d/52,0,1)**1.15*np.sin(PI*np.clip((z-1.615)/.145,0,1))**1.2)
    p.plaque(S,30,8,'rrrr',.0026,.0016,(0,-.05,1.70),plu=(.5,),fis=(.645,.60,1.75,.21,1),boss=.0006,trous=[((a-1.15)/172+.5,(a+1.15)/172+.5,.46-l*.48,.46+l*.52) for a,l in SOUFFLE]);return p
def heaume_():
    P={};h=Piece()
    def T(u,v):
        th=(2*u-1)*PI;d=deg(th);q0=QZ(SOURCIL(d));q=q0+(.994-q0)*v;dz=(q-q0);return CASQUE(q,th,.0075*np.exp(-dz/.045)*doux(112,70,d)+.003*np.exp(-dz/.03)+.006*np.clip(1-np.abs(d-40)/9,0,1)*doux(.0,.16,dz)*doux(.5,.30,dz)-.004*np.clip(1-np.abs(d-20)/14,0,1)*doux(.02,.2,dz)*doux(.5,.3,dz))
    h.plaque(T,56,16,'nnrn',.003,.0018,(0,-.05,1.77),plu=(.5,),fis=(.560,.22,1.45,.36,1),boss=.0008)
    for k in(0,1):   # couvre-nuque
        z1,z0=1.668-.040*k,1.606-.046*k;h.plaque(lambda u,v:CASQUE(QZ(np.maximum(1.551,z1+(z0-z1)*v-.016*(1-np.abs(2*u-1))*v)),np.radians(180+(2*u-1)*(84-6*k)),-.001+.004*k+(.010+.016*k)*v**1.6)+np.stack([0*u,0*u,np.minimum(0,z1+(z0-z1)*v-.016*(1-np.abs(2*u-1))*v-1.551)],-1),22,5,'rrbr',rim=.0016,ref=(0,-.05,1.63),plu=(.5,),riv=((.06,.3),(.94,.3)))
    bas=lambda x:1.590+.012*np.abs(x)
    h.plaque(lambda u,v:CASQUE(QZ(bas(2*u-1)+(I_((0,1.672),(60,1.690),(112,1.70))(112*np.abs(2*u-1))-bas(2*u-1))*v),np.radians((2*u-1)*110),-.0035+.016*np.exp(-v/.22)),26,6,'bbrb',rim=.0018,ref=(0,-.05,1.63),plu=(.5,),riv=((.10,.35),(.90,.35),(.2,.16),(.8,.16)))
    # crête : sept lames couchées vers l'arrière, une brisée
    n=113;a=np.linspace(rad(28),rad(208),n);c0=CASQUE(np.clip(np.where(a<PI/2,.5+a/PI,.5+(PI-a)/PI),.36,1),np.where(a<PI/2,0.,PI));tg=unit(np.gradient(c0,axis=0));nm=np.stack([0*a,-np.cos(a),np.sin(a)],-1);x=np.linspace(0,1,n);den=(x*7)%1;i=np.minimum((x*7).astype(int),6);H=np.array([.018,.027,.036,.044,.030,.050,.040])[i]*(.50+.50*den**1.3)*np.where(den>.93,1-(den-.93)/.07*.45,1);H[i==4]=np.minimum(H[i==4],.019+.005*np.sin(x[i==4]*190));H*=doux(-.02,.05,x)
    lv=[(-.006,.0085),(.0015,.0062),(.5,.0030),(.93,.0011),(1.,.0002)];V=[];F=[];us=[];su=[];uv=[]
    for sg in(1,-1):
        for q,(l,w) in enumerate(lv):b=c0+nm*(l if q<2 else 0)+((nm*H[:,None]+tg*(H*.75)[:,None])*l if q>1 else 0);b[:,0]+=sg*w;V.append(b);us+=[[0,.15,.05,.8,1.][q]]*n;su+=[[.9,.7,.2,0,0][q]]*n;uv.append(np.stack([x*.9,np.full(n,q*.03+.5*(sg>0))],-1))
        o=(0 if sg>0 else 5)*n
        for q in range(4):
            for j in range(n-1):f=[o+q*n+j,o+q*n+j+1,o+q*n+n+j+1,o+q*n+n+j];F.append(f[::-1] if sg>0 else f)
    h.ajoute(np.concatenate(V),F,np.concatenate(uv),None,np.array(us),np.array(su));P['heaume']=(h,('head',))
    for sg in(1,-1):   # ailes de tempe couchées contre le crâne, comme des flammes ; la droite est cassée
        for k_,(a0,a1,z0,mo,la,br) in enumerate(((66,158,1.776,.098,.050,0),(78,150,1.728,.062,.036,0))):
            if sg<0 and k_==0:a1=128
            def aile(u,v,sg=sg):
                a=a0+(a1-a0)*u;z=z0+mo*u**1.5+(la*(1-.0*u)*((1-u)**.8 if sg>0 or k_ else (1-.45*u))+.002)*(v-.35);return CASQUE(QZ(np.minimum(z,1.905)),np.radians(a*sg),.0085+.004*(1-np.abs(2*v-1))+.014*u**2)
            h.plaque(aile,26,7,'bbrr',.0028,.0015,(0,0,1.76),plv=(.5,),riv=((.10,.3),(.10,.7)),mord=(8,5) if sg<0 and k_==0 else None,us=1.1)
    v=plaque_visiere()
    for sg in(-1,1):   # pivots de la visière
        q=CASQUE(QZ(1.772),rad(82*sg),.0105);nn=unit(q-np.array([0,-.061,q[2]]))
        for r,e,us in((.0145,0,.9),(.0075,.0035,1.)):v.rivet(q+nn*e,nn,r,us)
    P['heaume.visiere']=(v,('head',));return P
def torse_():
    P={};zm=I_((1.16,104),(1.30,100),(1.35,86),(1.40,68),(1.45,55),(1.53,46));haut=lambda x:1.474+.046*np.abs(x)**2.2
    quille=lambda th,z,h=.016:h*np.clip(1-np.abs(th)/.42,0,1)**1.35*doux(1.14,1.27,z)*doux(1.51,1.40,z)
    def pl(bas,k,e0,ev):
        def S(u,v):
            x=2*u-1;z=bas(x)+(haut(x)-.004*k-bas(x))*v;th=np.radians(zm(z)*(1-.05*k))*x;return TORSE(z,th,e0+quille(th,z)+ev*np.exp(-v*(haut(x)-bas(x))/.018)+.004*np.sin(PI*np.clip((np.abs(x)-.15)/.75,0,1))*doux(1.28,1.38,z))
        return S
    p=Piece();p.plaque(pl(lambda x:1.188+.052*np.abs(x),0,.004,.007),26,14,'bbgr',.0026,.002,(0,0,1.33),plu=(.5,),fis=(.66,.80,1.25,.42,1),riv=((.07,.12),(.93,.12),(.06,.32),(.94,.32)))
    p.plaque(pl(lambda x:1.262+.150*np.abs(x)**.92,1,.0095,.004),26,12,'rrgr',.0026,.002,(0,0,1.33),plu=(.5,),fis=(.645,.46,.35,.50),riv=((.06,.62),(.94,.62),(.10,.22),(.90,.22)));P['plastron']=(p,('spine01',))
    for k,os_ in enumerate(('spine02','spine03','spine04')):   # lames du ventre en chevrons
        q=Piece();a=1.243-.046*k;b=1.172-.050*k;q.plaque(lame(TORSE,lambda x:a+.022*np.abs(x),lambda x:b+.040*np.abs(x),-106,106,.001,.0075,lambda x,v,t,th:.008*np.clip(1-np.abs(th)/.40,0,1)**1.3),22,5,'bbbr',.0022,.0017,(0,0,1.15),plu=(.5,),riv=((.045,.55),(.955,.55)))
        q.plaque(lame(TORSE,a+.01,b+.008,98,262,-.003,.005),16,4,'bbbr',.0022,.0016,(0,0,1.15));P[f'plastron.{k+1}']=(q,(os_,))
    q=Piece();q.plaque(lame(TORSE,lambda x:1.535-.030*(1-np.abs(x)**2),lambda x:1.168+.03*np.abs(x),92,268,.002,.004,lambda x,v,t,th:.006*np.clip(1-np.abs(th-PI)/.25,0,1)+.010*np.exp(-((np.abs(x)-.45)/.26)**2)*doux(1.25,1.40,t)),26,12,'rrrg',.0026,.0018,(0,0,1.33),plu=(.5,));P['dossiere']=(q,('spine01',))
    for sg in(-1,1):   # sangles de côté, avec boucles
        for z in(1.335,1.262):
            q.plaque(lame(TORSE,z+.011,z-.011,sg*66,sg*118,.0155,.0125),14,2,'bbbb',.0026,.0006,(0,0,z),mt=1,boss=.0012);q.plaque(lame(TORSE,z+.016,z-.016,sg*80,sg*88,.0185,.0185),4,4,'rrrr',.0024,.0016,(0,0,z))
    # ceinture de cuir, boucle, lames de hanche
    c=Piece();c.plaque(lame(TORSE,1.092,1.052,-180,180,.0125,.0145),48,3,'nnbb',.004,.001,(0,0,1.07),mt=1,boss=.0015);[c.plaque(lame(TORSE,1.099,1.045,a-9,a+9,.0172,.019),6,4,'rrrr',.003,.0016,(0,0,1.07),riv=((.2,.5),(.8,.5))) for a in(-62,-31,31,62,95,-95)]
    c.plaque(lambda u,v:TORSE(1.072+.040*(1-np.abs(2*u-1)**1.2)*(2*v-1)+.004*(2*v-1),np.radians((2*u-1)*17),.021+.010*(1-np.abs(2*u-1))*(1-np.abs(2*v-1))),8,8,'rrrr',.003,.002,(0,0,1.07),plu=(.5,),plv=(.5,));P['ceinture']=(c,('spine05',))
    for sg,ra in((-1,.060),(1,.046)):   # rondelles devant les aisselles
        q=Piece();n=unit(np.array([sg*.42,-1.,.10]));tx=unit(np.cross([0,0,1.],n));ty=np.cross(n,tx);c0=np.array([sg*.163,-.158,1.418])
        q.plaque(lambda u,v:c0+((ra*v+.001)*(1+.16*np.cos(4*PI*u)**6*v)*np.cos(2*PI*u))[...,None]*tx+((ra*v+.001)*(1+.16*np.cos(4*PI*u)**6*v)*np.sin(2*PI*u))[...,None]*ty+(.016*(1-v)**1.6+.004*np.cos(PI*v*2))[...,None]*n,32,6,'nnnr',.0028,.002,tuple(c0-n*.1));q.rivet(c0+n*.019,n,.007);P['rondelle.'+('L' if sg>0 else 'R')]=(q,('spine01','clavicle.'+('L' if sg>0 else 'R'),.5))
    for k in range(3):
        q=Piece();a=1.066-.041*k;b=1.010-.043*k;q.plaque(lame(TORSE,lambda x:a+.004*np.abs(x),lambda x:b+.014*np.abs(np.sin(x*PI*1.))-.012*np.clip(1-np.abs(x)/.14,0,1),-180,180,.003+.003*k,.0125+.005*k,lambda x,v,t,th:.005*np.clip(1-np.abs(th)/.3,0,1)),48,4,'nnbr',.0024,.0018,(0,0,1.03),plu=(.5,),riv=[(x,.62) for x in(.12,.3,.7,.88)],mord=(5,7) if k==2 else None);P[f'tassettes.{k}']=(q,('root',))
    return P
def gorgerin_():
    C=Fut((0,-.012,0),(0,-.012,1),(0,-1,0),[(1.44,.150,.165,.130,.165),(1.48,.140,.150,.120,.150),(1.52,.119,.118,.106,.118),(1.56,.106,.0985,.098,.0985),(1.60,.100,.091,.098,.091),(1.66,.101,.090,.103,.090)],(1,0,0));g=Piece()
    g.plaque(lame(C,lambda x:1.566+.022*np.sin(x*PI)**2,lambda x:1.470+.092*np.abs(np.sin(x*PI))**1.5+.006-.016*np.clip(1-np.abs(x)/.2,0,1)-.03*doux(.8,1.,np.abs(x)),-178,178,.001,.0075,lambda x,v,t,th:.008*np.clip(1-np.abs(th)/.3,0,1)+np.sin(x*PI)**2*(.088*v**1.25)),52,8,'nnbg',.0026,.002,(0,0,1.42),plu=(.5,),riv=((.30,.62),(.70,.62),(.38,.78),(.62,.78)))
    h=Piece();h.plaque(lame(C,1.592,lambda x:1.545-.008*np.clip(1-np.abs(x)/.2,0,1),-180,180,-.001,.006,lambda x,v,t,th:.008*np.clip(1-np.abs(th)/.3,0,1)),40,4,'nnrr',.0024,.0016,(0,0,1.57),plu=(.5,));h.plaque(lame(C,1.632,1.580,-180,180,-.005,.001,lambda x,v,t,th:.007*np.clip(1-np.abs(th)/.3,0,1)),40,4,'nnrr',.0024,.0016,(0,0,1.6),plu=(.5,))
    return{'gorgerin':(g,('spine01',)),'gorgerin.1':(h,('spine01','neck01',.5))}
def epaule_(cote):   # « haut » : épaulière du côté bouclier (grande coque + garde-cou) ; « pointes » : trois lames dressées, côté épée
    P={};c=(.232,-.010,1.498);os_=('clavicle.L','upperarm01.L');gauche=cote=='haut'
    def R(a,am,kq=.016,ec=0.):
        return lambda phi,psi:(a+(am-a)*np.sin(psi)**2)+kq*np.clip(1-np.abs(psi)/.55,0,1)**1.25+ec
    def hoop(f0,f1,ps,r,ev=.006,plus=None):
        S0=calotte(c,(0,0,1),(1,0,0),(0,-1,0),r)
        def S(u,v):
            x=2*u-1;a=np.radians(f0(x) if callable(f0) else f0);b=np.radians(f1(x) if callable(f1) else f1);phi=a+(b-a)*v;psi=np.radians(ps)*x;q=S0(phi,psi);n=unit(q-np.array(c));return q+n*(ev*v**3+(plus(x,v) if plus else 0))[...,None]
        return S
    if gauche:
        p=Piece();D0=hoop(lambda x:-52+14*np.abs(x)**2,lambda x:42+18*(1-np.abs(x))**1.2,86,R(.153,.134,.020),.007);p.plaque(D0,28,16,'rrgg',.003,.0022,(.236,0,1.47),plu=(.5,),fis=(.56,.60,.35,.46,1),riv=((.08,.6),(.92,.6),(.08,.3),(.92,.3)),boss=.0011)
        def garde(u,v):   # garde-cou dressé
            x=u*146-66;h=.128*np.clip(1-np.abs((x-14)/62)**2.6,0,1)*(1-.22*np.clip((x-20)/40,0,1))+.010;b=hoop(-27,-26,82,R(.155,.136),0.)(.5+x/164,0*u);return b+(h*v)[...,None]*np.array([-.12,0,.99])+(np.sin(PI*v)*.006+.010*v**3)[...,None]*np.array([-1.,0,.2])
        p.plaque(garde,34,9,'rrbg',.0032,.0022,(.35,0,1.55),mord=(11,7),riv=((.18,.14),(.42,.10),(.66,.12),(.86,.16)));P['epaule.L']=(p,os_+(.20,))
        for k in range(4):
            q=Piece();q.plaque(hoop(lambda x:40+17.5*k+4*(1-np.abs(x)),lambda x:62+18*k+13*(1-np.abs(x))**1.2,81-3*k,R(.147-.0055*k,.127-.0055*k,.018),.006),24,5,'rrbr',.0026,.0018,(.236,0,1.47),plu=(.5,),riv=((.06,.55),(.94,.55)),mord=(6,5) if k==3 else None);P[f'epaule.L.{k+1}']=(q,os_+((.36,.54,.74,.92)[k],))
    else:
        p=Piece();p.plaque(hoop(lambda x:-54+14*np.abs(x)**2,64,84,R(.140,.124,.006)),22,12,'rrrb',.0028,.0018,(.236,0,1.47),plu=(.5,),riv=((.08,.4),(.92,.4)));P['epaule.L']=(p,os_+(.20,))
        for k in range(3):   # lames dressées qui finissent en pointe
            pt=lambda x:np.clip(1-np.abs(x),0,1);q=Piece();q.plaque(hoop(lambda x:-26+34*k-6*pt(x),lambda x:13+35*k+17*pt(x)**1.7,83-4*k,R(.1455-.004*k,.128-.005*k,.014),0.,lambda x,v:v**2.0*(.012+(.082-.014*k)*pt(x)**1.6)),30,9,'rrbg',.003,.002,(.236,0,1.47),plu=(.5,),mord=(7,6) if k!=1 else (13,5),riv=((.07,.35),(.93,.35)),fis=(.5,.55,1.9,.34,1) if k==1 else None);P[f'epaule.L.{k+1}']=(q,os_+((.28,.48,.70)[k],))
        q=Piece();q.plaque(hoop(lambda x:86+4*(1-np.abs(x)),lambda x:116+12*(1-np.abs(x)),72,R(.126,.108,.012)),20,5,'rrbr',.0026,.0018,(.236,0,1.47),plu=(.5,),riv=((.07,.55),(.93,.55)));P['epaule.L.4']=(q,os_+(.92,))
    return P
def bras_(h):
    P={};a,b,w=h('upperarm01.L'),h('lowerarm01.L'),h('wrist.L');d1,d2=unit(b-a),unit(w-b);o=np.array([.757,0,.654])
    B_=Fut(a,b,o,[(.2,.064,.068,.066,.064),(.45,.060,.064,.062,.060),(.7,.057,.060,.060,.057),(.9,.055,.058,.060,.055)],(0,-1,0));p=Piece()
    p.plaque(lame(B_,.44,lambda x:.80+.07*(1-np.abs(x)),-168,168,0,.005),26,7,'rrrr',.0024,.0017,plu=(.5,),riv=((.5,.14),(.3,.14),(.7,.14)));P['bras.L']=(p,('upperarm02.L',))
    e=unit(d1-d2);pole=unit(np.cross(d1,d2));pole=pole if pole[0]>0 else -pole;hh=e;dd=unit(d2-e*(d2@e));c=b-e*.004;q=Piece()   # coudière
    Rr=lambda phi,psi:.066-.004*np.sin(psi)**2+.030*np.clip(1-np.hypot(phi/.75,psi/.62),0,1)**1.5+.004*np.clip(1-np.abs(psi)/.4,0,1)
    C0=calotte(c,hh,dd,pole,Rr);k=lambda f0,f1,ps,ev:lambda u,v:(lambda z,n:z+n*(ev*np.abs(2*v-1)**4)[...,None])(C0(np.radians(f0+(f1-f0)*v),np.radians(ps)*(2*u-1)),unit(C0(np.radians(f0+(f1-f0)*v),np.radians(ps)*(2*u-1))-c))
    q.plaque(k(-46,46,80,.004),22,14,'rrrr',.0028,.002,tuple(c),plu=(.5,),riv=((.1,.5),(.9,.5)))
    for sg in(-1,1):   # lames du coude
        C1=calotte(c,hh,dd,pole,lambda phi,psi:.0635-.004*np.sin(psi)**2);q.plaque(lambda u,v:C1(np.radians(sg*(38+32*v-5*(2*u-1)**2)),np.radians(76)*(2*u-1)),16,4,'rrbr' if sg>0 else 'rrbr',.0022,.0015,tuple(c))
    av=c+pole*.060;tx,ty=unit(d1+d2),e   # aile extérieure
    def aile(u,v):
        an=2*PI*u;r=(.056+.017*np.cos(an-PI*.5)**8+.020*np.clip(np.cos(an),0,1)**3)*v+.002;return av+(r*np.cos(an))[...,None]*unit(ty*.8+tx*.6)+(r*np.sin(an))[...,None]*unit(tx*.8-ty*.6)+(.010*np.cos(PI*np.clip(v*1.2,0,1))-.016*v**3)[...,None]*pole
    q.plaque(aile,26,6,'nnnr',.0026,.0018,tuple(c));q.rivet(av+pole*.009,pole,.008);P['bras.L.1']=(q,('upperarm02.L','lowerarm01.L',.5))
    A_=Fut(b,w,o,[(.05,.068,.060,.060,.060),(.25,.060,.056,.052,.055),(.5,.053,.050,.046,.049),(.75,.045,.044,.041,.043),(1.,.041,.041,.040,.041)],(0,-1,0));p=Piece()   # canon d'avant-bras
    p.plaque(lame(A_,lambda x:.13-.05*(1-np.abs(x))**1.2,.80,-172,172,.007,.001,lambda x,v,t,th:.006*np.clip(1-np.abs(th)/.35,0,1)),28,10,'rrgr',.0026,.0018,plu=(.5,),riv=((.08,.3),(.08,.7),(.92,.3),(.92,.7)))
    p.plaque(lame(A_,lambda x:.20-.02*(1-np.abs(x)),lambda x:.58+.17*(1-np.abs(x))**1.1,-58,58,.0075,.0085,lambda x,v,t,th:.008*np.clip(1-np.abs(th)/.35,0,1)),16,8,'rrrr',.0026,.0019,plu=(.5,),riv=((.16,.16),(.84,.16)));P['avantbras.L']=(p,('lowerarm01.L',));return P
def main_(h):
    f=lambda n:h(n+'.L');w=f('wrist');ac=unit(f('finger2-1')-f('finger5-1'));d=unit(f('finger3-1')-w);n=np.cross(ac,d);n=unit(n if n@np.array([1,0,1.])>0 else -n);p=Piece();A_,b=f('lowerarm01'),w   # n : dos de la main
    M=Fut(A_,b,n,[(.60,.060,.058,.056,.058),(.75,.050,.050,.047,.050),(.9,.0425,.043,.040,.043),(1.06,.040,.042,.038,.042)],tuple(ac));p.plaque(lame(M,lambda x:.60-.09*np.clip(1-np.abs(x),0,1)**1.3,1.02,-178,178,.005,0.,lambda x,v,t,th:.005*np.clip(1-np.abs(th)/.5,0,1)),28,8,'nngb',.0026,.0019,plu=(.5,),riv=((.5,.72),(.34,.72),(.66,.72),(.18,.72),(.82,.72)))
    P={'gantelet.L':(p,('lowerarm02.L','wrist.L',.7))};p=Piece();k2,k5=f('finger2-1')+ac*.010,f('finger5-1')-ac*.010
    def dos(a,b_,ev):
        def S(u,v):
            x=2*u-1;t=a+(b_-a)*v+.05*(1-x*x)*v;B0=w+ac[None]*(x*.030)[...,None]+d*.004;B1=k5+(k2-k5)*((x+1)/2)[...,None];return B0+(B1-B0)*t[...,None]+n*(.0165+.012*(1-np.abs(x)**2.4)+ev*v**2)[...,None]
        return S
    for i in range(4):p.plaque(dos(-.10+.25*i,.26+.25*i,.0035),14,3,'bbbr',.002,.0013,tuple(w-n*.03),riv=((.1,.5,.0026),(.9,.5,.0026)))
    for q in range(2,6):   # noeuds des phalanges
        c=f(f'finger{q}-1')+n*.0075;C0=calotte(c,n,d,ac,lambda a,b_:.0125+.005*np.clip(1-np.hypot(a,b_)/.7,0,1));p.plaque(lambda u,v:C0(np.radians(-62+124*v),np.radians(72)*(2*u-1)),8,6,'bbbb',.0016,.001,tuple(c))
    P['gantelet.L.0']=(p,('wrist.L',))
    for q in range(1,6):
        for j in(1,2,3):
            a=f(f'finger{q}-{j}');b=f(f'finger{q}-{j+1}') if j<3 else a+unit(a-f(f'finger{q}-2'))*(.029 if q>1 else .032);r=(.0122,.0113,.0105)[j-1]*(1.12 if q==1 else 1. if q<5 else .9)
            if q==1 and j==1:r=.0150
            nq=n if q>1 else unit(np.cross(unit(f('finger1-3')-f('finger1-1')),n)*(1)+n*.5);nq=nq if nq@unit(f('finger1-2')-f('finger2-1'))>0 or q>1 else -nq
            p=Piece();cp=[(-.25,r*1.08,r,r*.9,r),(.5,r,r*.94,r*.85,r*.94),(1.2,r*1.02,r*.95,r*.85,r*.95)] if j<3 else [(-.25,r*1.05,r,r*.9,r),(.45,r*.95,r*.88,r*.8,r*.88),(.85,r*.70,r*.62,r*.6,r*.62),(1.25,r*.18,r*.16,r*.2,r*.16)];G_=Fut(a,b,nq,cp,tuple(ac))
            p.plaque(lame(G_,lambda x:-.16-.10*(1-np.abs(x)),(lambda x:.84+.16*(1-np.abs(x))) if j<3 else 1.22,-118,118,.0004,.0012 if j<3 else 0.),8,5,'bbbb',.0014,.001,tuple((a+b)/2-nq*.004),plu=(.5,));P[f'gantelet.L.{q}{j}']=(p,(f'finger{q}-{j}.L',))
    return P
def jambe_(h,cote):
    P={};H,K,C=h('upperleg01.L'),h('lowerleg01.L'),h('foot.L');D0=(1,0,0);p=Piece()
    Q=Fut(H,K,(0,-1,0),[(.05,.138,.076,.09,.118),(.25,.134,.084,.082,.116),(.5,.127,.086,.080,.109),(.7,.110,.080,.076,.096),(.86,.089,.073,.071,.080),(1.,.074,.070,.070,.070)],D0)
    p.plaque(lame(Q,lambda x:.155+.05*np.abs(x),lambda x:.885-.03*np.abs(x),-78,158,.002,.004,lambda x,v,t,th:.008*np.clip(1-np.abs(th-.25)/.35,0,1)),28,12,'rrgg',.0028,.002,tuple((H+K)/2),plu=(.3905,),riv=((.06,.2),(.06,.8),(.94,.2),(.94,.8)),fis=(.60,.50,1.3,.48,1) if cote=='L' else None)
    p.plaque(lame(Q,lambda x:.30+.06*np.abs(x),lambda x:.60+.16*(1-np.abs(x))**1.1,-38,74,.007,.0095,lambda x,v,t,th:.008*np.clip(1-np.abs(th-.25)/.35,0,1)),18,8,'rrrr',.0026,.002,tuple((H+K)/2),plu=(.47,),riv=((.14,.16),(.86,.16)));P['cuisse.L']=(p,('upperleg02.L',))
    c=K+np.array([0,.004,0]);q=Piece();Rr=lambda f,s:.0735-.006*np.sin(s)**2+.040*np.clip(1-np.abs((f-.10)/.80)-np.abs(s/.66),0,1)**1.1+.008*np.clip(1-np.abs(s)/.34,0,1)   # genouillère ; phi>0 = vers le bas
    C0=calotte(c,(0,-1,0),(0,0,-1),D0,Rr);q.plaque(lambda u,v:C0(np.radians(-40+84*v+6*(2*v-1)*(1-np.abs(2*u-1))),np.radians(80)*(2*u-1)),24,16,'rrrr',.003,.0022,tuple(c),plu=(.5,),riv=((.09,.5),(.91,.5)))
    av=c+np.array([.074,-.004,0])
    def aile(u,v):
        an=2*PI*u;r=(.060+.022*np.clip(np.cos(an+.6),0,1)**4+.022*np.clip(np.cos(an-.9),0,1)**4)*v+.002;return av+(r*np.cos(an))[...,None]*np.array([0,.95,0])+(r*np.sin(an))[...,None]*np.array([0,0,1.])+(.009*np.cos(PI*np.clip(v*1.2,0,1))+.004-.014*v**3)[...,None]*np.array([1.,0,0])
    q.plaque(aile,28,6,'nnnr',.0028,.002,tuple(c));q.rivet(av+[.0125,0,0],np.array([1.,0,0]),.009);P['genou.L']=(q,('upperleg02.L','lowerleg01.L',.5))
    for i,(a,b,r,kk) in enumerate(((-66,-32,.0755,.25),(-90,-58,.081,.05),(36,70,.0755,.75),(62,92,.0765,.95))):
        C1=calotte(c,(0,-1,0),(0,0,-1),D0,lambda f,s,r=r:r-.008*np.sin(s)**2+.005*np.clip(1-np.abs(s)/.4,0,1));z=Piece();z.plaque(lambda u,v:C1(np.radians(a+(b-a)*(v if i<2 else 1-v)),np.radians(78)*(2*u-1)),20,4,'rrrb',.0024,.0017,tuple(c),plu=(.5,),riv=((.06,.5),(.94,.5)));P[f'genou.L.{i+1}']=(z,('upperleg02.L','lowerleg01.L',kk))
    G=Fut(K,C,(0,-1,0),[(.05,.072,.070,.088,.066),(.18,.062,.074,.104,.062),(.35,.054,.079,.110,.062),(.55,.048,.070,.094,.055),(.72,.046,.057,.072,.049),(.86,.051,.053,.064,.050),(.97,.064,.060,.072,.057)],D0);p=Piece();ar=lambda x,v,t,th:.009*np.clip(1-np.abs(th)/.40,0,1)
    p.plaque(lame(G,lambda x:.20-.10*(1-np.abs(x))**1.3,lambda x:.93-.05*(1-np.abs(x)),-104,104,.004,.006,ar),26,14,'rrgg',.0028,.002,tuple((K+C)/2),plu=(.5,),riv=((.05,.25),(.05,.75),(.95,.25),(.95,.75)),fis=None if cote=='L' else (.60,.55,1.5,.46,1))
    p.plaque(lame(G,lambda x:.16+.05*(1-np.abs(x)),.92,98,262,.001,.003,lambda x,v,t,th:.004*np.clip(1-np.abs(th-PI)/.3,0,1)),18,10,'bbrr',.0026,.0018,tuple((K+C)/2),plu=(.5,))
    for t in(.34,.60):p.plaque(lame(G,t-.021,t+.021,92,268,.0062,.0062),22,2,'bbbb',.0026,.0006,tuple(K+(C-K)*t),mt=1,boss=.0012);p.plaque(lame(G,t-.031,t+.031,112,128,.0095,.0095),4,4,'rrrr',.0024,.0016,tuple(K+(C-K)*t))
    P['greve.L']=(p,('lowerleg01.L',))
    # soleret : arceaux du cou-de-pied à la pointe
    p=Piece();hz=I_((.07,.062),(.02,.112),(-.03,.108),(-.08,.084),(-.13,.061),(-.18,.045),(-.24,.030),(-.30,.014),(-.325,.004));wx=I_((.07,.040),(.02,.044),(-.03,.047),(-.08,.051),(-.13,.053),(-.18,.050),(-.24,.036),(-.30,.014),(-.325,.002));cx=I_((.07,.205),(-.05,.206),(-.15,.209),(-.325,.200))
    def arc(y0,y1,e,pt=.0):
        def S(u,v):
            an=PI*u;y=y0+(y1-y0)*v-pt*np.sin(an)*v;hh=hz(y)+e;ww=wx(y)+e+.003;k=np.sign(np.cos(an))*np.abs(np.cos(an))**.8;kz=np.sin(an)**.8;return np.stack([cx(y)+ww*k,y,.004+hh*kz+.006*np.clip(1-np.abs(u-.5)/.14,0,1)],-1)
        return S
    for i,(y0,y1) in enumerate(((-.035,-.085),(-.068,-.116),(-.098,-.145),(-.127,-.172),(-.155,-.200))):p.plaque(arc(y0,y1,.010-.0012*i+.0022,.014),20,4,'bbbr',.0024,.0016,(.206,(y0+y1)/2,0),plu=(.5,),riv=((.08,.6),(.92,.6)))
    p.plaque(arc(-.185,-.325,.0035),20,12,'bbrn',.0026,.0016,(.206,-.2,-.02),plu=(.5,));p.plaque(arc(.075,-.050,.0095),20,8,'bbrb',.0026,.0016,(.206,0,0),plu=(.5,));p.plaque(lambda u,v:np.stack([.206+(.052+.012*(1-v))*np.cos(PI*u),.030+(.042+.008*(1-v)-.004*v)*np.sin(PI*u),.006+.110*v],-1),16,6,'bbrr',.0026,.0018,(.206,0,.05),riv=((.1,.8),(.9,.8)))   # talonnière
    p.plaque(lambda u,v:np.stack([cx(.07-.345*v)+(wx(.07-.345*v)+.009)*(2*u-1),.07-.345*v,0*u+.004],-1),2,12,'nnnn',.002,0,(.2,-.1,1),mt=1);P['soleret.L']=(p,('foot.L',))
    # tassettes : plaque en pointe accrochée à la dernière lame de hanche
    T=Fut((0,-.02,0),(0,-.02,1),(0,-1,0),[(.60,.190,.235,.16,.235,2.1),(.72,.196,.240,.17,.240,2.1),(.85,.200,.240,.175,.240,2.15),(1.0,.184,.216,.165,.216,2.2)],D0);L=cote=='L'
    for i,(a,b,z1,z0,pte,kk) in enumerate(((9,64,.962,.905,.016,.45),(10,63,.925,.845,.020,.52),(12,61,.866,.765 if L else .80,.050,.60),(70,122,.962,.895,.014,.40),(72,120,.915,.815 if L else .84,.036,.5))):
        z=Piece();z.plaque(lame(T,z1,lambda x:z0-pte*(1-np.abs(x))**1.2+.004,a,b,.000+.003*(i%3),.008+.003*(i%3),lambda x,v,t,th:.010*np.clip(1-np.abs(x)/.5,0,1)**1.3),16,7,'rrbg' if i in(2,4) else 'rrbr',.0028,.002,(.02,0,.86),plu=(.5,),riv=((.12,.3),(.88,.3)),mord=(14 if not L else 7,5) if i in(2,4) else None);P[f'tassettes.L{i}']=(z,('root','upperleg01.L',kk))
    return P
# ---------------------------------------------------------------- matières
def _val(N,v):q=N.new('ShaderNodeValue');q.outputs[0].default_value=v;return q
def _m(N,L,op,a,b=None,c=None,borne=False):
    q=N.new('ShaderNodeMath');q.operation=op;q.use_clamp=borne
    for i,x in enumerate((a,b,c)):
        if x is None:continue
        if isinstance(x,(int,float)):q.inputs[i].default_value=x
        else:L.new(x,q.inputs[i])
    return q.outputs[0]
def _plage(N,L,x,a,b,c=0.,d=1.,doux_=True):
    q=N.new('ShaderNodeMapRange');q.interpolation_type='SMOOTHSTEP' if doux_ else 'LINEAR';L.new(x,q.inputs[0])
    for i,v in enumerate((a,b,c,d)):q.inputs[i+1].default_value=v
    return q.outputs[0]
def _mix(N,L,f,a,b):
    q=N.new('ShaderNodeMix');q.data_type='RGBA';L.new(f,q.inputs[0])
    for i,x in((6,a),(7,b)):
        if isinstance(x,tuple):q.inputs[i].default_value=(*x,1)
        else:L.new(x,q.inputs[i])
    return q.outputs[2]
def _rampe(N,L,x,*p):
    r=N.new('ShaderNodeValToRGB');L.new(x,r.inputs[0]);e=r.color_ramp.elements
    while len(e)<len(p):e.new(.5)
    for k,(a,c) in zip(e,p):k.position=a;k.color=(*c,1)
    return r.outputs[0]
def _attr(N,n,t='GEOMETRY'):a=N.new('ShaderNodeAttribute');a.attribute_name=n;a.attribute_type=t;return a.outputs['Fac']
def _tex(N,L,f,uv,ech=None,clip=False,dec=None):
    t=img(N,'chevalier-'+f+'.png',False);u=N.new('ShaderNodeUVMap');u.uv_map=uv;v=u.outputs[0]
    if ech:m=N.new('ShaderNodeVectorMath');m.operation='SCALE';L.new(v,m.inputs[0]);m.inputs['Scale'].default_value=ech;v=m.outputs[0]
    if dec:m=N.new('ShaderNodeVectorMath');m.operation='ADD';L.new(v,m.inputs[0]);m.inputs[1].default_value=dec;v=m.outputs[0]
    L.new(v,t.inputs[0]);t.extension='CLIP' if clip else 'REPEAT';s=N.new('ShaderNodeSeparateColor');L.new(t.outputs[0],s.inputs[0]);return s.outputs
BRAISE=((0.,(0,0,0)),(.10,(.10,.003,.0)),(.34,(.70,.050,.002)),(.66,(1.,.17,.012)),(1.,(1.,.46,.09)))
def m_metal(force):   # métal noir brûlé : arêtes usées, rayures, suie, cendre, fissures de braise
    m,N,L,b=mat('chevalier-metal',Metallic=1.);h,ray,ta=_tex(N,L,'metal','UVMap')[:3];co,ha,ec=_tex(N,L,'fissures','fis',None,True)[:3];co2,ha2,ec2=_tex(N,L,'cicatrice','fis',None,True,(-10,0,0))[:3];co=_m(N,L,'ADD',co,co2);ha=_m(N,L,'ADD',ha,ha2);ec=_m(N,L,'ADD',ec,ec2);us=_attr(N,'usure');su=_attr(N,'suie')
    k=_m(N,L,'ADD',_m(N,L,'MULTIPLY',us,1.15),_m(N,L,'MULTIPLY_ADD',ta,.9,-.52));usé=_plage(N,L,k,.30,.95);usé=_m(N,L,'MAXIMUM',usé,_m(N,L,'MULTIPLY',ray,_plage(N,L,ta,.3,.7,.15,.75)));usé=_m(N,L,'MULTIPLY',usé,_m(N,L,'SUBTRACT',1.,ha,None,True))
    fond_=_mix(N,L,_plage(N,L,ta,.30,.72),(.020,.0195,.021),(.058,.055,.054));fond_=_mix(N,L,_plage(N,L,h,.62,.35,0.,.55),fond_,(.040,.024,.016));c=_mix(N,L,usé,fond_,(.40,.375,.35))
    su2=_m(N,L,'MULTIPLY',su,_plage(N,L,ta,.25,.6,.55,1.));c=_mix(N,L,su2,c,(.012,.011,.010));ce=_m(N,L,'MULTIPLY',_plage(N,L,_m(N,L,'MULTIPLY_ADD',ta,.9,_m(N,L,'MULTIPLY',_attr(N,'haut'),1.)),.95,1.55),.62);c=_mix(N,L,ce,c,(.155,.150,.145));L.new(c,b.inputs['Base Color'])
    r=_plage(N,L,ta,.25,.75,.30,.50);r=_m(N,L,'MULTIPLY_ADD',usé,-.10,r);r=_m(N,L,'MULTIPLY_ADD',su2,.38,r);r=_m(N,L,'MULTIPLY_ADD',_plage(N,L,h,.62,.30),.16,r);r=_m(N,L,'MULTIPLY_ADD',ce,.5,r,True);L.new(r,b.inputs['Roughness']);L.new(_m(N,L,'MULTIPLY',_plage(N,L,su2,.2,1.,1.,.35),_m(N,L,'SUBTRACT',1.,ce)),b.inputs['Metallic'])
    p=relief(N,L,b,h,.55,.0011);relief(N,L,b,_m(N,L,'MULTIPLY_ADD',co,-1.,_m(N,L,'MULTIPLY',ec,.35)),.9,.0022,p)
    x=_m(N,L,'ADD',_m(N,L,'MULTIPLY',co,.58),_m(N,L,'MULTIPLY',ha,.42));L.new(_rampe(N,L,x,*BRAISE),b.inputs['Emission Color']);e=_m(N,L,'MULTIPLY',_m(N,L,'POWER',x,1.9),_plage(N,L,ta,.30,.66,.10,1.2));L.new(_m(N,L,'MULTIPLY',_m(N,L,'MULTIPLY',e,4.2),force(N)),b.inputs['Emission Strength']);return m
def m_cuir():
    m,N,L,b=mat('chevalier-cuir',Base_Color=(.016,.012,.010),Roughness=.55,Specular_IOR_Level=.4);h,ray,ta=_tex(N,L,'metal','UVMap')[:3];relief(N,L,b,h,.8,.0016);L.new(_mix(N,L,_plage(N,L,ta,.3,.75),(.010,.008,.007),(.034,.024,.018)),b.inputs['Base Color']);return m
def m_maille(ech):   # cotte de mailles noire (corps)
    m,N,L,b=mat('chevalier-maille',Metallic=.9,Roughness=.42);t=img(N,'chevalier-maille.png',False);u=N.new('ShaderNodeTexCoord');q=N.new('ShaderNodeVectorMath');q.operation='SCALE';q.inputs['Scale'].default_value=ech;L.new(u.outputs['UV'],q.inputs[0]);L.new(q.outputs[0],t.inputs[0]);s=N.new('ShaderNodeSeparateColor');L.new(t.outputs[0],s.inputs[0]);L.new(_mix(N,L,s.outputs[1],(.085,.082,.080),(.002,.002,.002)),b.inputs['Base Color']);relief(N,L,b,s.outputs[0],1.,.0022);return m
def m_cape(force,entier=False):
    m,N,L,b=mat('chevalier-cape',Roughness=.92,Sheen_Weight=.22,Sheen_Roughness=.5,Specular_IOR_Level=.08);a,br,tr=_tex(N,L,'cape','UVMap')[:3];L.new(_mix(N,L,tr,(.007,.007,.008),(.036,.033,.032)),b.inputs['Base Color']);entier or L.new(_plage(N,L,a,.35,.65),b.inputs['Alpha']);h=_tex(N,L,'metal','UVMap',5.)[0];relief(N,L,b,h,.7,.004)
    if entier:return m
    L.new(_rampe(N,L,br,*BRAISE),b.inputs['Emission Color']);L.new(_m(N,L,'MULTIPLY',_m(N,L,'MULTIPLY',_m(N,L,'POWER',br,1.7),2.6),force(N)),b.inputs['Emission Strength']);return m
def m_braise(nom,force,puissance,compte=None):   # braise pure ; attribut « usure » = chaleur ; compte : nombre de braises encore allumées (attribut « suie » = numéro)
    m,N,L,b=mat(nom,Base_Color=(0,0,0),Roughness=1.,Specular_IOR_Level=0.);x=_attr(N,'usure');L.new(_rampe(N,L,x,(0.,(.02,.0,.0)),(.25,(.55,.025,.001)),(.6,(1.,.14,.006)),(1.,(1.,.42,.055))),b.inputs['Emission Color']);e=_m(N,L,'MULTIPLY',_m(N,L,'MULTIPLY',_m(N,L,'POWER',x,1.6),puissance),force(N))
    if compte:e=_m(N,L,'MULTIPLY',e,_m(N,L,'LESS_THAN',_attr(N,'suie'),compte(N)))
    L.new(e,b.inputs['Emission Strength']);return m
class Reglage:   # une valeur partagée par plusieurs matières
    def __init__(s,v):s.v=v;s.n=[]
    def __call__(s,N):q=_val(N,s.v);s.n.append(q);return q.outputs[0]
    def met(s,v):
        s.v=v
        for q in s.n:q.outputs[0].default_value=v
# ---------------------------------------------------------------- pièces ajoutées : intérieur du heaume, yeux, braises, épée
def interieur_():
    p=Piece();u,v=np.meshgrid(np.linspace(0,2*PI,25),np.linspace(.12,1,12),indexing='ij');z=1.565+.30*v;q=QZ(z);P=CASQUE(q,u,-.034+.0*u);I=np.arange(25*12).reshape(25,12);p.ajoute(P.reshape(-1,3),np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4).tolist());return p
def yeux_():
    p=Piece();nu,nv=17,7
    for sg in(-1,1):
        u,v=np.meshgrid(np.linspace(-1,1,nu),np.linspace(-1,1,nv),indexing='ij');d=21.5+13*u;z=(SOURCIL(d)+FENTE(d))/2-.0040+.0012*u+v*.0070*np.sqrt(np.clip(1-u*u,0,1))*(1-.35*u);P=CASQUE(QZ(z),np.radians(d*sg),.0005);c=np.clip(1-np.hypot(u*.97,v*.80),0,1)**.8;I=np.arange(nu*nv).reshape(nu,nv);p.ajoute(P.reshape(-1,3),np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4).tolist(),None,None,c.ravel())
    return p
def souffles_():   # braise derrière chacune des sept fentes ; numéro 0 = centre de la série
    p=Piece()
    for k,(a,l) in enumerate(SOUFFLE):
        u,v=np.meshgrid(np.linspace(-1,1,5),np.linspace(-1,1,9),indexing='ij');v_=.46+l*(.02+v*.50);z=1.650+(FENTE(abs(a))-1.650)*v_;th=np.radians((a+u*3.)*(1-.30*(1-v_)));P=CASQUE(QZ(z),th,-.016+.027*np.clip(1-abs(a)/52,0,1)**1.15*np.sin(PI*np.clip((z-1.615)/.145,0,1))**1.2);c=np.clip(1.05-np.abs(v+.25)**1.5*.75,0,1)*(1-.35*np.abs(u));I=np.arange(45).reshape(5,9);p.ajoute(P.reshape(-1,3),np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4).tolist(),None,None,c.ravel(),float(k))
    return p
def epee_():   # origine = milieu de la main droite, lame vers +z, plat de la lame face à y
    p=Piece();R=np.random.default_rng(5);Lg=1.30;z=np.unique(np.concatenate([np.linspace(0,Lg,70),Lg-np.array([.16,.10,.06,.03,.015,.006])]));br=[(R.uniform(.12,.93)*Lg,R.uniform(.004,.016),R.uniform(.002,.010),s) for s in(-1,1) for _ in range(9)]+[(.83,.030,.019,1),(.47,.022,.014,-1)]
    z=np.unique(np.concatenate([z]+[[c-w,c-w*.3,c,c+w*.45,c+w] for c,w,_,_ in br]).clip(0,Lg));w0=np.interp(z,[0,.05,.16,.19,.23,.95,1.12,Lg],[.022,.024,.027,.0475,.0455,.039,.035,.0006]);k=len(z);zz=z+.115
    prof=[(1,0),(.80,.0021),(.58,.0042),(.235,.0050),(.17,.0026),(0,.0022),(-.17,.0026),(-.235,.0050),(-.58,.0042),(-.80,.0021)];prof+=[(-1,0)]+[(a,-b) for a,b in prof[1:][::-1]];n=len(prof);V=np.zeros((k,n,3));us=np.zeros((k,n))
    for i,(a,b) in enumerate(prof):
        sg=1 if a>0 else -1;e=np.max([np.clip(1-np.abs(z-c)/w,0,1)**.7*d*(s==sg) for c,w,d,s in br],0);x=np.minimum(w0,np.maximum(w0-e,.004))*abs(a) if abs(a)>.5 else w0*abs(a);V[:,i]=np.stack([sg*x*(a!=0),b*np.minimum(1,w0/.030)*np.where(z>1.15,.75,1),zz],-1);us[:,i]=(1. if b==0 else .15 if abs(a)==.80 else .55 if abs(a)==.58 else .45 if abs(a)==.235 else 0)*np.where(z<.18,.6,1)
    I=np.arange(k*n).reshape(k,n);F=[[I[j,i],I[j,(i+1)%n],I[j+1,(i+1)%n],I[j+1,i]] for j in range(k-1) for i in range(n)];uv=np.stack([V[...,0]*3,V[...,2]*2.1],-1).reshape(-1,2);p.ajoute(V.reshape(-1,3),F,uv,None,us.ravel(),np.where(us.ravel()>.5,.1,.55))
    bar=lambda C,hx,hy,nz,us=.7,mt=0:_barre(p,C,hx,hy,nz,us,mt)
    for s in(-1,1):   # garde en griffes et ergots
        t=np.linspace(0,1,9);bar(np.stack([s*(.012+.150*t),0*t,.095+.050*t**2.2+.0*t],-1),.0115*(1-.55*t)+.0015+.006*np.exp(-((t-1)/.10)**2),.0105*(1-.55*t)+.001,(0,0,1))
        t=np.linspace(0,1,5);bar(np.stack([s*(.020+.040*t),0*t,.285+.030*t**1.5],-1),.013*(1-t)+.0008,.0045*(1-t)+.0008,(0,0,1))
    bar(np.array([[0,0,.070],[0,0,.078],[0,0,.096],[0,0,.118],[0,0,.150]]),np.array([.014,.020,.026,.022,.010]),np.array([.014,.017,.019,.016,.007]),(1,0,0))
    nz,na=150,10;t=np.linspace(0,1,nz);a=np.arange(na)/na*2*PI;r=.0138+.0022*np.cos((t-.45)*3)+.0013*np.abs(np.sin(t*PI*27))[:];T_,A_=np.meshgrid(t,a,indexing='ij');rr=(.0138+.002*np.cos((T_-.45)*3))+.0014*np.abs(np.sin((T_*26-A_/(2*PI))*PI));G=np.stack([rr*np.cos(A_),rr*np.sin(A_),.074-.300*T_],-1);I=np.arange(nz*na).reshape(nz,na);p.ajoute(G.reshape(-1,3),[[I[j,i],I[j+1,i],I[j+1,(i+1)%na],I[j,(i+1)%na]] for j in range(nz-1) for i in range(na)],np.stack([A_/6.28*.3,T_*.9],-1).reshape(-1,2),None,0.,0.,1)
    bar(np.array([[0,0,-.222],[0,0,-.232],[0,0,-.252],[0,0,-.276],[0,0,-.300],[0,0,-.318]]),np.array([.015,.021,.030,.031,.018,.005]),np.array([.015,.018,.022,.022,.013,.004]),(1,0,0))
    q=Piece();zl=np.linspace(.17,1.12,150);c=np.clip(1-np.abs(np.linspace(-1,1,150))**6,0,1)*np.clip(.55+.55*np.sin(zl*41)*np.sin(zl*17+1)+.35*np.sin(zl*97+2),.12,1)   # ligne de braise des deux côtés
    for s in(-1,1):
        V=np.stack([np.stack([np.full(150,x),np.full(150,s*(.0030-.0002*abs(i-1))),zl],-1) for i,x in enumerate((-.0026,0,.0026))],1);I=np.arange(450).reshape(150,3);q.ajoute(V.reshape(-1,3),np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4).tolist(),None,None,np.stack([c*.55,c,c*.55],1).ravel())
        for zc,r in((.100,.0085),):V=np.array([[0,s*.0192,zc-r],[r*.62,s*.0188,zc],[0,s*.0192,zc+r],[-r*.62,s*.0188,zc],[0,s*.0205,zc]]);q.ajoute(V,[[0,1,4],[1,2,4],[2,3,4],[3,0,4]],None,None,np.array([.3,.3,.3,.3,1.]))
    return p,q
def _barre(p,C,hx,hy,n,us=.7,mt=0):   # barre à huit pans le long des points C ; hx selon n, hy selon l'autre axe
    C=np.asarray(C,float);t=unit(np.gradient(C,axis=0));n=np.asarray(n,float);a=unit(n-t*(t@n)[:,None]);b=np.cross(t,a);P=[(1,.35),(.45,1),(-.45,1),(-1,.35),(-1,-.35),(-.45,-1),(.45,-1),(1,-.35)];k=len(C);o=[];F=[]
    for i,(x,y) in enumerate(P):   # faces séparées : arêtes vives
        for (X,Y) in((x,y),P[(i+1)%8]):o.append(C+a*(hx*X)[:,None]+b*(hy*Y)[:,None])
    for i in range(8):F+=[[2*i*k+j,(2*i+1)*k+j,(2*i+1)*k+j+1,2*i*k+j+1] for j in range(k-1)]
    F+=[[2*i*k for i in range(8)][::-1],[2*i*k+k-1 for i in range(8)]];V=np.concatenate(o);p.ajoute(V,F,np.stack([V[:,0]+V[:,1],V[:,2]],-1)*2.7,None,us*.62,0.,mt)
def col_():
    p=Piece();nu,nv=90,15;u,v=np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nv),indexing='ij');a=np.radians(56+248*u);b=2*PI*v;fin=np.sin(PI*u)**.42;tr=.5+.5*np.cos(a)   # 1 = devant
    pli=.0055*np.sin(3*b+a*9)+.0042*np.sin(5*b-a*13+1)+.003*np.sin(2*b+a*23);rr=(.030*fin+.004)+pli*fin;R0=.128+.012*np.sin(a)**2-.004*np.cos(a);z0=1.592-.052*tr**1.5+.006*np.sin(a*5)+.016*np.clip(-np.cos(a),0,1)
    V=np.stack([(R0*1.05+rr*1.15*np.cos(b))*np.sin(a),-.010-(R0+rr*1.15*np.cos(b))*np.cos(a),z0+rr*np.sin(b)],-1);I=np.arange(nu*nv).reshape(nu,nv);p.ajoute(V.reshape(-1,3),np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4).tolist(),np.stack([u*3,v*.5],-1).reshape(-1,2));return p
# ---------------------------------------------------------------- poses fixes (s'utilisent comme un mouvement BVH)
CHAINE=[('Hips',None,'root'),('LowerBack','Hips','spine05'),('Spine','LowerBack','spine03'),('Spine1','Spine','spine02'),('Neck','Spine1','neck01'),('Neck1','Neck','neck02'),('Head','Neck1','head')]
for _k,_K in(('L','Left'),('R','Right')):CHAINE+=[(_K+'Shoulder','Spine1','clavicle.'+_k),(_K+'Arm',_K+'Shoulder','upperarm01.'+_k),(_K+'ForeArm',_K+'Arm','lowerarm01.'+_k),(_K+'Hand',_K+'ForeArm','wrist.'+_k),(_K+'UpLeg','Hips','upperleg01.'+_k),(_K+'Leg',_K+'UpLeg','lowerleg01.'+_k),(_K+'Foot',_K+'Leg','foot.'+_k)]
def tourne(x=0,y=0,z=0):return rx(np.array(rad(z)),2)@rx(np.array(rad(y)),1)@rx(np.array(rad(x)),0)   # degrés, repère perso (x gauche du perso, y haut, z devant)
class Pose:
    """Pose écrite à la main : Pose({'LeftArm':(x,y,z),...}) ; angles en degrés par rapport au membre parent, 0 = pose de repos (bras à 45°)."""
    def __init__(s,a=None):
        A=Acteur(D+'perso/nu.npz');h=lambda n:A.h[A.i[n]];s.n=[c[0] for c in CHAINE];s.p=[s.n.index(c[1]) if c[1] else -1 for c in CHAINE];s.off=[h(c[2])-(h(CHAINE[s.p[k]][2]) if c[1] else 0) for k,c in enumerate(CHAINE)];s.M=np.zeros((1,3));s.P=np.zeros((1,len(s.n),3));s.P[0,0]=h('root');s.R=np.zeros((1,len(s.n),3,3))
        for k,p in enumerate(s.p):r=tourne(*(a or {}).get(s.n[k],(0,0,0)));s.R[0,k]=s.R[0,p]@r if p>=0 else r
HEROS={'LeftArm':(4,6,-27),'RightArm':(6,-4,29),'LeftForeArm':(18,0,-6),'RightForeArm':(16,0,8),'LeftUpLeg':(-5,10,5),'RightUpLeg':(4,-14,-6),'LeftLeg':(7,0,0),'RightLeg':(5,0,0),'LeftFoot':(-2,6,-5),'RightFoot':(-9,-4,6),'Spine':(-3,0,0),'Head':(6,0,0),'Hips':(0,-6,0),'Spine1':(0,8,0)}
ASSIS={'LeftUpLeg':(-86,20,0),'RightUpLeg':(-86,-20,0),'LeftLeg':(82,0,0),'RightLeg':(82,0,0),'LeftFoot':(4,-6,0),'RightFoot':(4,6,0),'LowerBack':(5,0,0),'Spine1':(7,0,0),'Head':(-3,0,0),'LeftArm':(-40,-22,-38),'RightArm':(-40,22,38),'LeftForeArm':(-2,-28,-14),'RightForeArm':(-2,28,14)}
# ---------------------------------------------------------------- le chevalier
def _slerp(A,B_,k):
    a=Matrix(A.tolist()).to_quaternion();b=Matrix(B_.tolist()).to_quaternion();return np.array(a.slerp(b,k).to_matrix())
def toutes_pieces(h):
    P={};P|={k:v for k,v in heaume_().items()};P|=gorgerin_()|torse_();G={}
    for sf,bl in(('L',('haut','L')),('R',('pointes','R'))):
        g=epaule_(bl[0])|bras_(h)|main_(h)|jambe_(h,bl[1])
        for k,(p,a) in g.items():P[k.replace('.L','.'+sf)]=(p if sf=='L' else p.miroir(),tuple(q.replace('.L','.'+sf) if isinstance(q,str) else q for q in a))
    return P
class Chevalier(Corps):
    """Le Chevalier de Cendre. pieces : liste de noms (ou débuts de noms) à fabriquer, None = tout."""
    def __init__(s,pieces=None,epee=True,cape=True):
        textures();Acteur.__init__(s,D+'perso/nu.npz');s.ob={};s.use={};s.fo=Reglage(1.);s.oe=Reglage(1.);s.nb=Reglage(7.);s.so=Reglage(.55);s.lame=.35;s.deux_mains=0.;s.poings={'R':1.,'L':.45};s.pieces={};s.vis=1.;s.cache=set();garde=lambda n:pieces is None or any(n.startswith(q) for q in pieces)
        # sous-tenue : le corps, un peu aminci, sans la tête (le heaume est vide)
        m=s.m['corps'];V=m['V'];F=m['F'][:,:,0];a=V[F];n=np.cross(a[:,2]-a[:,0],a[:,3]-a[:,1]);N=np.zeros_like(V);[np.add.at(N,F[:,k],n) for k in range(4)];N=unit(N);ux=m['U'][m['F'][:,:,1]];aire3=np.linalg.norm(n,axis=1).sum()/2;d=ux[:,2]-ux[:,0];e=ux[:,3]-ux[:,1];aireu=np.abs(d[:,0]*e[:,1]-d[:,1]*e[:,0]).sum()/2;ech=math.sqrt(aire3/aireu)/.064
        main=np.abs(V[:,0])>.50;m['V']=V-N*np.where(main,.0005,np.where(V[:,1]>1.52,.008,.006))[:,None];c=a.mean(1);ok=(c[:,1]<1.665)&~((c[:,1]>1.07)&(c[:,1]<1.40)&(np.abs(c[:,0])<.172))&~((c[:,1]>1.49)&(np.abs(c[:,0])<.135));m['F']=m['F'][ok];c=c[ok];s.cuir=m_cuir();s.metal=m_metal(s.fo);s.noir=mat('chevalier-noir',Base_Color=(.0015,.0015,.0015),Roughness=1.,Specular_IOR_Level=0.)[0]
        def part(ok):   # morceau du corps avec ses propres sommets
            F=m['F'][ok];use=np.unique(F[:,:,0]);inv=np.full(len(m['V']),-1);inv[use]=np.arange(len(use));return dict(V=m['V'][use],U=m['U'],F=np.stack([inv[F[:,:,0]],F[:,:,1]],-1),t=m['t'][use],w=m['w'][use],M={})
        g=c[:,0]*np.where(np.abs(c[:,0])>.505,1,0);s.m|={'gantelet.L.cuir':part(g>0),'gantelet.R.cuir':part(g<0),'corps':part(g==0)};mm=m_maille(ech)
        for k,mt in(('corps',mm),('gantelet.L.cuir',s.cuir),('gantelet.R.cuir',s.cuir)):   # mailles noires et gants de cuir
            if garde(k):
                q=s.m[k];F=q['F'];s.use[k]=np.arange(len(q['V']));t=np.ones(F.shape[:2],bool);t[:,3]=F[:,3,0]!=F[:,2,0];s.ob[k]=maille(k,B(q['V']),[f[x] for f,x in zip(F[:,:,0],t)],q['U'][F[:,:,1]][t],mt,0)
        h=lambda n:np.array(B(s.h[s.i[n]]));s.acc={}
        for k,(p,a) in toutes_pieces(h).items():
            if garde(k):s.pieces[k]=p.objet(k,[s.metal,s.cuir]);s.acc[k]=a
        if garde('heaume'):
            for k,p,mt in(('heaume.dedans',interieur_(),s.noir),('heaume.yeux',yeux_(),m_braise('chevalier-yeux',s.oe,5.)),('heaume.souffle',souffles_(),m_braise('chevalier-souffle',s.so,5.,s.nb))):s.pieces[k]=p.objet(k,[mt]);s.acc[k]=('head',);s.pieces[k].visible_shadow=False
            s.lum=[]
            for sg in(-1,1):l=bpy.data.lights.new('oeil','POINT');l.color=(1,.33,.07);l.shadow_soft_size=.006;o=bpy.data.objects.new('oeil',l);bpy.context.scene.collection.objects.link(o);o.visible_camera=False;s.lum.append((o,Vector(CASQUE(np.array(QZ(1.760)),np.array(rad(22*sg)),.014))))
            for a,_ in SOUFFLE[:0]:pass
        s.prise=s._prises()
        if epee and garde('epee'):
            p,q=epee_();s.epee=p.objet('epee',[s.metal,s.cuir]);s.epee2=q.objet('epee.braise',[m_braise('chevalier-lame',s.fo,4.)]);s.pieces['epee']=s.epee;s.pieces['epee.braise']=s.epee2
        if cape and garde('cape'):s._tissus(('cape','toile'));s.pieces['cape.col']=col_().objet('col',[m_cape(s.fo,True)]);s.acc['cape.col']=('spine01',)
        s.yeux(1.)
    def _prises(s):   # axes de chaque main : doigts, paume, travers, axe de pliage, base du majeur
        o={}
        for k in'LR':f=lambda n:s.h[s.i[n+'.'+k]];d=unit(f('finger3-2')-f('finger3-1'));ac=unit(f('finger5-1')-f('finger2-1'));pn=unit(np.cross(ac,d));S1=1 if k=='L' else -1;pn=-pn if pn@np.array([-S1,-1,0])<0 else pn;o[k]=(d,pn,ac,unit(np.cross(d,pn)),f('finger3-1'))
        return o
    # --- réglages
    def yeux(s,force):
        """braise des yeux : 0 = éteints, 1 = normal, 2 = colère."""
        s.oe.met(force)
        for o,_ in getattr(s,'lum',()):o.data.energy=.035*force
    def fissures(s,force):s.fo.met(force)   # 0 = armure morte, 1 = normal, 3 = incandescente
    def braises(s,n,force=None):   # nombre de fentes allumées sur la visière (les sept vies)
        s.nb.met(n-.5)
        if force is not None:s.so.met(force)
    def visiere(s,k):s.vis=k   # 1 = fermée, 0 = levée (pris en compte au prochain place)
    def garde(s,angle,poing_g=None):   # inclinaison de la lame dans le poing (radians : 0 = droite, positif = pointe vers le bas) et fermeture de la main gauche
        s.lame=angle   # s.deux_mains=1. : la main gauche vient aussi tenir la poignée (0..1, pour une transition douce)
        if poing_g is not None:s.poings['L']=poing_g
    def objets(s):return{**s.pieces,**s.ob}
    def montre(s,noms=None):
        """N'affiche que les pièces dont le nom commence par un des noms donnés (None = tout)."""
        for k,o in s.objets().items():v=noms is None or any(k.startswith(n) for n in noms);o.hide_render=o.hide_viewport=not v
        for o,_ in getattr(s,'lum',()):o.hide_render=o.hide_viewport=not(noms is None or any('heaume.yeux'.startswith(n) for n in noms))
    # --- pose
    def _doigts(s,plus):
        o=dict(plus or {})
        for k,f in s.poings.items():
            d,pn,ac,ax,_=s.prise[k];rot=lambda a,x:np.eye(3)+math.sin(a)*(K:=np.array([[0,-x[2],x[1]],[x[2],0,-x[0]],[-x[1],x[0],0]]))+(1-math.cos(a))*K@K
            for q in range(2,6):
                for j in(1,2,3):o.setdefault(f'finger{q}-{j}.{k}',rot(f*(.95,1.15,.85)[j-1],ax))
            S1=1 if k=='L' else -1;f=min(f,1.);o.setdefault(f'finger1-1.{k}',rot(f*.75*S1,d)@rot(f*.25,ax));o.setdefault(f'finger1-2.{k}',rot(f*.45,unit(ax+d*S1*.9)));o.setdefault(f'finger1-3.{k}',rot(f*.75,unit(ax+d*S1*.9)))
        return o
    def _ik(s,mv,T,plus,k,cible,k_=1.,axe=None):   # amène la paume (ou le poignet si axe=None) de la main k sur la cible (repère perso) ; axe = direction de la poignée
        if getattr(s,'b',None) is not mv:s.regle(mv)
        G,P=s.pose(T,plus);i=lambda n:s.i[n+'.'+k];d,pn,ac,_,f3=s.prise[k];A_,E,W=P[i('upperarm01')],P[i('lowerarm01')],P[i('wrist')];l1,l2=np.linalg.norm(E-A_),np.linalg.norm(W-E);Gw=G[i('wrist')];paume=f3+d*.004+pn*.033-s.h[i('wrist')]
        for _ in range(3):
            but=np.asarray(cible,float)-(Gw@paume if axe is not None else 0);but=W+(but-W)*k_;v=but-A_;D_=min(max(np.linalg.norm(v),.15),(l1+l2)*.995);v=unit(v);ca=(l1*l1+D_*D_-l2*l2)/(2*l1*D_);c=E-A_;c=c-v*(c@v)+np.array([0,-.05,0])*(1-abs(v[1]));c=unit(c-v*(c@v));E2=A_+v*(l1*ca)+c*(l1*math.sqrt(max(0,1-ca*ca)));W2=A_+v*D_
            R1,R2=vers(E-A_,E2-A_),vers(W-E,W2-E2);Gw=R2@G[i('wrist')]
            if axe is not None:R3=vers(Gw@(-ac),np.asarray(axe,float));Gw=_slerp(np.eye(3),R3,k_)@Gw
        o=dict(plus)
        for n,g in(('upperarm01',R1),('upperarm02',R1),('lowerarm01',R2),('lowerarm02',R2)):q=i(n);o[n+'.'+k]=o.get(n+'.'+k,np.eye(3))@(G[q].T@g@G[q])
        q=i('wrist');o['wrist.'+k]=o.get('wrist.'+k,np.eye(3))@(G[q].T@Gw);return o
    def _epee_perso(s,mv,T,plus):   # milieu de la main droite et axes de l'épée, repère perso
        if getattr(s,'b',None) is not mv:s.regle(mv)
        G,P=s.pose(T,plus);i=s.i['wrist.R'];d,pn,ac,ax,f3=s.prise['R'];z=-ac;q=s.lame;return P[i]+G[i]@(f3+d*.004+pn*.033-s.h[i]),G[i]@(z*math.cos(q)+d*math.sin(q))
    def matrice(s,a):   # matrice monde d'une pièce accrochée à un os, ou entre deux os
        if len(a)==1:return s.attache(a[0])
        i,j=s.i[a[0]],s.i[a[1]];R=_slerp(s.G[i],s.G[j],a[2]);C=np.array([[1,0,0],[0,0,-1],[0,1,0]],float);R=C@R@C.T;t=B(s.P[j])-R@B(s.h[j]);return s.monde@Matrix([[*R[0],t[0]],[*R[1],t[1]],[*R[2],t[2]],[0,0,0,1]])
    def place(s,mv,T,pos=(0,0,0),cap=0.,plus=None,ancre=None,t=0.,vent=1.,echelle=1.):
        """Comme Corps.place ; t = secondes (cape), vent = force du vent (0 calme, 1 brise, 3 tempête)."""
        plus=dict(plus or {});w=s.deux_mains
        if w>0:f=s.poings['L'];s.poings['L']=f+(1-f)*w
        plus=s._doigts(plus)
        if w>0:s.poings['L']=f;c,z=s._epee_perso(mv,T,plus);plus=s._ik(mv,T,plus,'L',c-z*.155,w,z)
        super().place(mv,T,pos,cap,plus,None,ancre,echelle)
        for k,a in s.acc.items():
            if not s.pieces[k].hide_render:s.pieces[k].matrix_world=s.matrice(a)
        if 'heaume.visiere' in s.pieces and s.vis<1:
            c=Vector((0,-.061,1.743));s.pieces['heaume.visiere'].matrix_world=s.attache('head')@Matrix.Translation(c)@Matrix.Rotation(-(1-s.vis)*rad(78),4,'X')@Matrix.Translation(-c)
            if 'heaume.souffle' in s.pieces:q=s.pieces['heaume.souffle'];q.matrix_world=s.pieces['heaume.visiere'].matrix_world@Matrix.Scale(1e-4 if s.vis<.97 else 1.,4)
        for o,p in getattr(s,'lum',()):o.location=s.attache('head')@p
        if 'epee' in s.pieces:
            d,pn,ac,ax,f3=s.prise['R'];c=f3+d*.004+pn*.033;z=-ac;q=s.lame;Z=z*math.cos(q)+d*math.sin(q);X=d*math.cos(q)-z*math.sin(q);Z,X=unit(B(Z)),unit(B(X));Y=np.cross(Z,X);M=Matrix([[X[i],Y[i],Z[i],B(c)[i]] for i in range(3)]+[[0,0,0,1]]);M=s.attache('wrist.R')@M
            s.epee.matrix_world=M;s.epee2.matrix_world=M;s.mepee=M
        for k in getattr(s,'tissu',()):
            if not s.pieces[k].hide_render:s._drape(k,mv,T,plus,t,vent)
        return s.monde
    def pointe(s,z=1.41):return s.mepee@Vector((0,0,z))   # point de la lame (1,41 = pointe) pour les traînées et les étincelles
    # --- tissus : chaque bande suit son point d'attache avec un peu de retard ; aucune simulation
    def _tissus(s,noms):
        x=np.linspace(-1,1,61);y=np.linspace(-1,1,25);mt=m_cape(s.fo);s.tissu={}
        T={'cape':dict(os='spine01',H=np.stack([.205*np.sin(x*1.35)/math.sin(1.35),1.590+.034*np.abs(x)**2-.022*np.abs(x)**8,-.140+.195*np.abs(x)**2.6],1),L=1.46,nt=54,sens=1,uv=(0,1,0,1),large=.26,plis=1.,seuil=0.),
           'toile':dict(os='root',H=np.stack([.088*y,.990+0*y,.158-.026*y*y],1),L=.56,nt=24,sens=-1,uv=(.36,.64,.40,.98),large=.02,plis=.42,seuil=0.)}
        for k,c in T.items():
            a,b=len(c['H']),c['nt'];I=np.arange(a*b).reshape(b,a);F=np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4);u0,u1,v0,v1=c['uv'];u,v=np.meshgrid(np.linspace(u0,u1,a),1-np.linspace(v0,v1,b));s.pieces[k]=maille(k,np.zeros((a*b,3)),F.tolist(),np.stack([u,v],-1).reshape(-1,2)[F.ravel()],mt,0);s.tissu[k]=c
    def _drape(s,nom,mv,T,plus,t,vent):
        cf=s.tissu[nom];H=cf['H'];a,b=len(H),cf['nt'];sens=cf['sens'];x=np.linspace(-1,1,a);w=np.linspace(0,1,b);Lg=cf['L'];i=s.i[cf['os']];h=s.h[i];ips=120. if len(mv.M)>1 else 1.;LAG=np.array([0,.12,.25,.38,.5])*min(1,Lg/1.2+.2)
        po=s.passe(mv,T,plus,LAG,ips);an=np.stack([P[i]+(H-h)@G[i].T for G,P in po]);ty=unit(an[0][-1]-an[0][0]);ty[1]=0;ty=unit(ty);ar=np.cross(ty,[0,1,0]);ar=-ar if ar@(s.G[i]@np.array([0,0,1.]))*sens>0 else ar   # ar = du côté libre du tissu
        vit=-np.gradient(an.mean(1),LAG,axis=0) if len(mv.M)>1 else np.zeros((5,3));vit[:,1]*=.35;vn=np.linalg.norm(vit,axis=1);vit*=(2.6*np.tanh(vn/2.6)/np.maximum(vn,1e-6))[:,None]
        dos=ar*sens;vw=vent*dos if isinstance(vent,(int,float)) else np.array([(q:=s.monde.to_3x3().inverted()@Vector((vent[0],vent[1],0)))[0],0,-q[1]]);fv=float(np.linalg.norm(vw));P=np.zeros((b,a,3));P[0]=an[0];dl=Lg/(b-1);Lr=Lg/1.46
        for k in range(1,b):
            q=w[k]*Lr;V=np.array([np.interp(.5*q**1.2,LAG,vit[:,c]) for c in range(3)]);on=fv*(.12+.42*q)*np.sin(2*PI*(.62*t-1.05*q)+1.3*x)+fv*.20*q*np.sin(2*PI*(1.13*t-1.9*q)+4.1*x+1.)
            di=np.zeros((a,3));di[:,1]=-1.;di+=(-V*.42*(.35+.65*q))[None]+(vw*(.10+.22*q))[None]+ar*(.03+(.30 if sens>0 else .10)*math.exp(-w[k]/.05))+ar[None]*on[:,None]*.5+ty[None]*(x*(cf['large']*(1-.55*q))+.14*on+.05*fv*math.sin(1.7*t+.5))[:,None];P[k]=P[k-1]+unit(di)*dl
        xx=x if sens>0 else x*.42;onde=lambda a:2*np.abs(np.sin(a/2))**1.3-1.05;pl=onde(xx*10.5+1.1*np.sin(xx*3+1))*.55+onde(xx*19.3+2.+.8*np.sin(xx*5))*.30+np.sin(xx*31.+.7)*.15;am=cf['plis']*(.008+.078*w**.75)[:,None]*(1+.25*np.sin(w*5+1))[:,None];P+=ar*(am*(pl[None]+.35*np.sin(xx[None]*13+w[:,None]*5.5+t*fv*.9)))[...,None]
        g=lambda n,d=(0,0,0):s.P[s.i[n]]+s.G[s.i[n]]@np.array(d,float);C=[(g('spine03'),g('root'),.140)]+([(g('root',(0,-.02,-.005)),g('root',(0,-.08,-.005)),.185)] if sens>0 else [])   # obstacles : torse, épaules, jambes
        if sens>0:C+=[(g('spine01',(0,.02,-.01)),g('spine03'),.150)]
        for k,sg in(('L',1),('R',-1)):
            C+=[(g('upperleg01.'+k),g('lowerleg01.'+k),.150 if sens>0 else .172),(g('lowerleg01.'+k),g('foot.'+k),.125)]
            if sens>0:C+=[(g('spine01',(sg*.09,.06,0)),g('root',(sg*.06,0,0)),.138),(g('upperarm01.'+k,(sg*.015,-.01,-.012)),g('upperarm01.'+k,(sg*.03,-.02,-.012)),.160)]
        D0=P.copy()
        for _ in range(4):
            for A_,B2,r in C:
                e=B2-A_;q=np.clip(((P-A_)@e)/max(e@e,1e-9),0,1);v=P-(A_+q[...,None]*e);dd=np.linalg.norm(v,axis=-1);f=np.clip(r-dd,0,None);di=unit(v/np.maximum(dd,1e-6)[...,None]+ar*.9);P+=di*(f*1.05)[...,None]
            dp=P-D0;dp[1:]=np.stack([flou(dp[...,c],(1.3,1.0),mode='nearest')[1:] for c in range(3)],-1);m_=3 if sens>0 else 8;dp[:m_]*=np.linspace(0,1,m_)[:,None,None];P=D0+dp
        y=P[...,1];s_=np.clip(.014-y,0,None);P[...,1]+=s_;P+=ar*(s_*.8)[...,None]   # le bas traîne au sol
        o=s.pieces[nom];o.data.vertices.foreach_set('co',B(P).astype('f4').ravel());o.data.update();o.matrix_world=s.monde
    def passe(s,mv,T,plus,LAG,ips):return[s.pose(max(T-l*ips,0),plus) for l in LAG]
# ---------------------------------------------------------------- le heaume seul, posé au sol
class Heaume:
    """Le heaume vide, posé au sol : Heaume(pos,cap,roulis,tangage) ; braise(force) = feu intérieur ; visiere(0..1) ; yeux(force) = regard."""
    def __init__(s,pos=(0,0,0),cap=0.,roulis=0.,tangage=.16,force=1.,fissures=.35):
        textures();s.feu=Reglage(force);s.fo=Reglage(fissures);s.oe=Reglage(0.);mt=m_metal(s.fo);cu=m_cuir();s.p={k:p.objet('h.'+k,[mt,cu]) for k,(p,_) in heaume_().items()};q=interieur_();V=q.V[0];q.us=[np.clip(1.15-(V[:,2]-1.56)/.17,.0,1)**1.3*.75]
        s.p['dedans']=q.objet('h.dedans',[m_braise('h-dedans',s.feu,2.2)]);s.p['dedans'].visible_shadow=False;s.p['souffle']=souffles_().objet('h.souffle',[m_braise('h-souffle',s.feu,2.4)]);s.p['souffle'].visible_shadow=False;s.p['yeux']=yeux_().objet('h.yeux',[m_braise('h-yeux',s.oe,9.)]);s.p['yeux'].visible_shadow=False
        l=bpy.data.lights.new('h.feu','POINT');l.color=(1,.34,.08);l.shadow_soft_size=.010;s.l=bpy.data.objects.new('h.feu',l);bpy.context.scene.collection.objects.link(s.l);s.l.visible_camera=False;s.pos=(pos,cap,roulis,tangage);s.v=1.;s.pose();s.braise(force)
    def pose(s,pos=None,cap=None,roulis=None,tangage=None):
        s.pos=tuple(a if b is None else b for a,b in zip(s.pos,(pos,cap,roulis,tangage)));P,c,r,t=s.pos;s.M=Matrix.Translation(Vector(P))@Matrix.Rotation(c,4,'Z')@Matrix.Rotation(t,4,'X')@Matrix.Rotation(r,4,'Y')@Matrix.Translation(Vector((0,.061,-1.60)));bas=min((s.M@v.co).z for k in('heaume','heaume.visiere') for v in s.p[k].data.vertices);s.M=Matrix.Translation(Vector((0,0,P[2]-bas-.002)))@s.M;e=Vector((0,-.061,1.743));s.Mv=s.M@Matrix.Translation(e)@Matrix.Rotation(-(1-s.v)*rad(78),4,'X')@Matrix.Translation(-e)
        for k,o in s.p.items():o.matrix_world=s.Mv if k in('heaume.visiere','souffle') else s.M
        s.l.location=s.M@Vector((0,-.085,1.655))
    def visiere(s,k):s.v=k;s.pose()
    def braise(s,force):s.feu.met(force);s.l.data.energy=.9*force
    def yeux(s,force):s.oe.met(force)
# ---------------------------------------------------------------- les statues assises
_STATUE=None
def m_pierre():   # pierre sombre, poussière claire sur le dessus ; yeux réglés par la couleur de l'objet (o.color[0])
    m,N,L,b=mat('statue',Roughness=.82,Specular_IOR_Level=.3);g=N.new('ShaderNodeTexCoord');oi=N.new('ShaderNodeObjectInfo');ad=N.new('ShaderNodeVectorMath');ad.operation='ADD';L.new(g.outputs['Object'],ad.inputs[0]);sc=N.new('ShaderNodeVectorMath');sc.operation='SCALE';sc.inputs[0].default_value=(9,7,5);L.new(oi.outputs['Random'],sc.inputs['Scale']);L.new(sc.outputs[0],ad.inputs[1])
    t=img(N,'chevalier-metal.png',False);t.projection='BOX';t.projection_blend=.35;e=N.new('ShaderNodeVectorMath');e.operation='SCALE';e.inputs['Scale'].default_value=1.9;L.new(ad.outputs[0],e.inputs[0]);L.new(e.outputs[0],t.inputs[0]);q=N.new('ShaderNodeSeparateColor');L.new(t.outputs[0],q.inputs[0]);h,ray,ta=q.outputs[:3]
    n=N.new('ShaderNodeNewGeometry');z=N.new('ShaderNodeSeparateXYZ');L.new(n.outputs['Normal'],z.inputs[0]);c=_mix(N,L,_plage(N,L,ta,.3,.7),(.026,.027,.030),(.080,.078,.076));c=_mix(N,L,_attr(N,'usure'),c,(.17,.165,.155));po=_plage(N,L,_m(N,L,'MULTIPLY_ADD',ta,.7,z.outputs[2]),.55,1.25);c=_mix(N,L,po,c,(.185,.176,.165));L.new(c,b.inputs['Base Color']);relief(N,L,b,h,1.,.012);return m
def m_yeux_statue():
    m,N,L,b=mat('statue-yeux',Base_Color=(.004,.004,.004),Roughness=1.);oi=N.new('ShaderNodeObjectInfo');s=N.new('ShaderNodeSeparateColor');L.new(oi.outputs['Color'],s.inputs[0]);x=_attr(N,'usure');L.new(_rampe(N,L,x,(0.,(.02,.0,.0)),(.25,(.55,.025,.001)),(.6,(1.,.14,.006)),(1.,(1.,.42,.055))),b.inputs['Emission Color']);L.new(_m(N,L,'MULTIPLY',_m(N,L,'POWER',x,1.3),_m(N,L,'MULTIPLY',s.outputs[0],40.)),b.inputs['Emission Strength']);return m
def _statue_maille():
    global FIN;f=D+'perso/chevalier-statue.npz'
    if not os.path.exists(f):
        FIN=.45
        try:
            A_=Chevalier.__new__(Chevalier);Acteur.__init__(A_,D+'perso/nu.npz');A_.monde=Matrix();mv=Pose(ASSIS);A_.poings={'L':.75,'R':.75};A_.prise=Chevalier._prises(A_);A_.lame=0.;plus=A_._doigts({});A_.regle(mv);hp=1.005
            for k,sg,dh in(('L',1,.030),('R',-1,.0)):plus=A_._ik(mv,0,plus,k,(sg*.030,hp+.050+dh,.455))
            # mains à plat sur le pommeau
            G,P=A_.pose(0,plus)
            for k,sg in(('L',1),('R',-1)):i=A_.i['wrist.'+k];d,pn,ac,_,_=A_.prise[k];v=vers(G[i]@d,np.array([-sg*.45,-.55,.55]));g=v@G[i];plus['wrist.'+k]=plus['wrist.'+k]@(G[i].T@g)
            A_.G,A_.P=A_.pose(0,plus);h=lambda n:np.array(B(A_.h[A_.i[n]]));V,F,U,E=[],[],[],[];n=0
            def met(Vx,Fx,ux,M,y=0):
                nonlocal n
                M=np.array(M);Vx=Vx@M[:3,:3].T+M[:3,3];V.append(Vx);F.extend([[a+n for a in q] for q in Fx]);U.append(np.broadcast_to(ux,len(Vx)));E.extend([y]*len(Fx));n+=len(Vx)
            for k,(p,a) in toutes_pieces(h).items():met(np.concatenate(p.V),p.F,np.concatenate(p.us)*.5,A_.matrice(a))
            for p,y in((interieur_(),1),(yeux_(),1)):met(np.concatenate(p.V),p.F,np.concatenate(p.us),A_.matrice(('head',)),y)
            m=A_.m['corps'];o=maille('tmp',B(A_.peau(A_.G,A_.P,'corps')),[list(dict.fromkeys(f[:,0].tolist())) for f in m['F'] if B(m['V'][f[:,0]])[:,2].max()<1.66],None,None,0);z=o.modifiers.new('d','DECIMATE');z.ratio=.16;dg=bpy.context.evaluated_depsgraph_get();me=o.evaluated_get(dg).to_mesh();W=np.array([v.co for v in me.vertices]);met(W,[list(q.vertices) for q in me.polygons],0.,Matrix());bpy.data.objects.remove(o)
            e,_=epee_();Ve=np.concatenate(e.V);met(Ve*[1.,1.,-1]*[.95,1.,.60]+[0,-.475,hp-.318*.60],[q[::-1] for q in e.F],np.concatenate(e.us)*.4,Matrix())
            zs=float(B(A_.P[A_.i['upperleg01.L']])[2])-.135
            def bloc(c,d,ch=.02):   # bloc de pierre aux arêtes cassées
                x,y,z=[q/2 for q in d];q=[];R=np.random.default_rng(int(abs(c[2]*999+c[0]*77)));g=np.linspace(-1,1,5);f_=[]
                for ax in range(3):
                    for sg in(-1,1):
                        a,b_=np.meshgrid(g,g,indexing='ij');Q=np.zeros((5,5,3));Q[...,ax]=sg;Q[...,(ax+1)%3]=a*sg;Q[...,(ax+2)%3]=b_;o_=len(q)*25;q.append(Q.reshape(-1,3));I=np.arange(25).reshape(5,5)+o_;f_+=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4).tolist()
                Q=np.concatenate(q);co=(np.abs(Q)>.99).sum(1);W=Q*[x,y,z]-np.sign(Q)*(np.abs(Q)>.99)*(ch*np.clip(co-1,0,2)*(.5+.5*bruit3(Q,3.,5))[...])[:,None]+bruit3(Q*[x,y,z],9.,3)[:,None]*.006;met(W+np.array(c),f_,np.clip(co-1,0,1)*.6,Matrix())
            y0=float(B(A_.P[0])[1]);bloc((0,y0+.06,zs/2),(.74,.62,zs));bloc((0,y0+.17,zs+.33),(.74,.16,zs+.98),.035);bloc((0,y0-.20,-.05),(1.0,1.45,.11),.02);[bloc((sg*.42,y0+.06,zs/2+.13),(.13,.60,zs+.26),.03) for sg in(-1,1)]
            V=np.concatenate(V);V[:,1]-=y0;V[:,2]+=.10;q=np.array([(list(f_)+[f_[-1]])[:4] if len(f_)<=4 else f_[:4] for f_ in F]);np.savez_compressed(f,V=V.astype('f4'),F=q.astype('i4'),U=np.concatenate(U).astype('f4'),E=np.array(E,'i1'))
        finally:FIN=1.
    d=np.load(f);F=[list(dict.fromkeys(q)) for q in d['F'].tolist()];E=d['E'];g=[k for k,q in enumerate(F) if len(q)>2];me=bpy.data.meshes.new('statue');me.from_pydata(d['V'].tolist(),[],[F[k] for k in g]);me.polygons.foreach_set('use_smooth',[True]*len(g));me.attributes.new('usure','FLOAT','POINT').data.foreach_set('value',d['U']);me.materials.append(m_pierre());me.materials.append(m_yeux_statue());me.polygons.foreach_set('material_index',E[g].astype('i4'));me.set_sharp_from_angle(angle=.55);return me
def statue(pos=(0,0,0),cap=0.,yeux=0.,echelle=1.12):
    """Chevalier de pierre assis (une seule maille partagée). Renvoie l'objet ; regler l'éclat des yeux plus tard : yeux_statue(o,force)."""
    global _STATUE
    try:_STATUE.name
    except(AttributeError,ReferenceError):textures();_STATUE=_statue_maille()
    o=bpy.data.objects.new('statue',_STATUE);bpy.context.scene.collection.objects.link(o);o.location=pos;o.rotation_euler[2]=cap;o.scale=(echelle,)*3;yeux_statue(o,yeux);return o
def yeux_statue(o,force):o.color=(force,0,0,1)
# ---------------------------------------------------------------- images d'aperçu : chevalier.py DOSSIER [vues] [taille %] [échantillons]
def decor_(piliers=True):
    fond((.010,.016,.030),.55);R=np.random.default_rng(3)
    if 1:
        m,N,L,b=mat('sol',Base_Color=(.013,.014,.016),Specular_IOR_Level=.5);g=N.new('ShaderNodeTexCoord').outputs['Object'];t=img(N,'chevalier-metal.png',False);e=N.new('ShaderNodeVectorMath');e.operation='SCALE';e.inputs['Scale'].default_value=.55;L.new(g,e.inputs[0]);L.new(e.outputs[0],t.inputs[0]);q=N.new('ShaderNodeSeparateColor');L.new(t.outputs[0],q.inputs[0]);L.new(_plage(N,L,q.outputs[2],.35,.65,.20,.62),b.inputs['Roughness']);relief(N,L,b,q.outputs[0],.8,.02);maille('sol',[(-30,-30,0),(30,-30,0),(30,40,0),(-30,40,0)],[[0,1,2,3]],None,m)
    for k,(y,a,h,c) in enumerate(((2.6,.08,3.,(.10,.14,.21)),(3.6,.30,6.,(.09,.13,.205)),(5.5,.20,5.,(.10,.145,.23)),(10.,.42,9.,(.09,.13,.215)),(18.,.9,16.,(.07,.10,.17)),(-5.,.34,6.,(.09,.13,.205)),(-5.5,.10,5.,(.10,.145,.23)),(-8.,.40,9.,(.09,.13,.215)),(-14.,.9,16.,(.07,.10,.17)))):   # brume en couches
        m,N,L,b=mat(f'brume{k}');N.clear();o=N.new('ShaderNodeOutputMaterial');e=N.new('ShaderNodeEmission');e.inputs[0].default_value=(*c,1);e.inputs[1].default_value=.55;t=N.new('ShaderNodeBsdfTransparent');x=N.new('ShaderNodeMixShader');g=N.new('ShaderNodeTexCoord');q=N.new('ShaderNodeSeparateXYZ');L.new(g.outputs['Object'],q.inputs[0]);L.new(_plage(N,L,q.outputs[2],0.,h,a,a*.12),x.inputs[0]);L.new(t.outputs[0],x.inputs[1]);L.new(e.outputs[0],x.inputs[2]);L.new(x.outputs[0],o.inputs[0]);z=maille('brume',[(-26,y,0),(26,y,0),(26,y,24),(-26,y,24)],[[0,1,2,3]],None,m);z.visible_shadow=z.visible_diffuse=z.visible_glossy=False
    pi,N,L,b=mat('pilier',Base_Color=(.045,.047,.053),Roughness=.85);t=img(N,'chevalier-metal.png',False);t.projection='BOX';L.new(N.new('ShaderNodeTexCoord').outputs['Object'],t.inputs[0]);relief(N,L,b,t.outputs[0],1.,.06)
    for x,y,h,l in()if not piliers else((-2.5,4.6,9.,.40),(2.6,5.0,2.3,.44),(-4.6,9.,9.,.6),(4.4,9.5,12.,.6),(-2.6,16.,4.,.7),(3.9,17.,12.,.7),(-1.8,-7.,9.,.5),(3.1,-9.,9.,.6),(-4.8,-12.,3.,.7)):   # colonnes, certaines brisées
        a,v=np.meshgrid(np.linspace(0,2*PI,49),np.linspace(0,1,14),indexing='ij');q=l*(1+.03*np.cos(a*16))*(1+.35*np.exp(-v*h/.18));V=np.stack([x+q*np.cos(a),y+q*np.sin(a),v*h*(1+.16*np.sin(a*2+x)*(v>.95)*(h<6))],-1);I=np.arange(49*14).reshape(49,14);maille('pilier',V.reshape(-1,3),np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4).tolist(),None,pi)
def cendres_(c,d,n=260,graine=1,braise=.10):   # flocons de cendre figés dans l'air
    R=np.random.default_rng(graine);P=np.array(c)+R.uniform(-.5,.5,(n,3))*d;a=R.uniform(.0012,.0052,n)*R.uniform(.5,1,n);u=unit(R.normal(size=(n,3)));v=unit(np.cross(u,R.normal(size=(n,3))));V=np.stack([P+u*a[:,None],P+v*a[:,None]*.6,P-u*a[:,None]*.8,P-v*a[:,None]*.7],1)
    for k,(g,m) in enumerate(((R.random(n)>=braise,mat('cendre',Base_Color=(.16,.155,.15),Roughness=1.)[0]),(None,lueur((1.,.30,.05),9.)))):
        if k==0:sel=g
        else:sel=~sel;m.cycles.emission_sampling='NONE'
        W=V[sel].reshape(-1,3);o=maille('cendre',W,np.arange(len(W)).reshape(-1,4).tolist(),None,m);o.visible_shadow=False
def lumieres_(c=(0,0,1.1),k=1.,face=1.,dy=1):   # nuit froide : deux contours forts, un dessus, grand reflet doux et faible devant ; dy=-1 : caméra derrière
    x,y,z=c;A_=lambda p,w,h,co,P:aire((x+p[0],y+p[1]*dy,z+p[2]),(x,y,z),w*k**.5,h*k**.5,co,P*k)
    A_((2.3,2.1,1.1),.42,2.6,(.62,.78,1.),330);A_((-2.5,1.6,.9),.38,2.6,(.55,.72,1.),250);A_((-.4,1.8,2.9),1.3,.5,(.75,.86,1.),170);A_((-2.4,-3.4,2.6),3.4,3.0,(.50,.66,1.),430*face);A_((2.9,-1.9,.2),.9,2.6,(.50,.66,1.),130*face);A_((.9,-2.4,-.95),1.3,.4,(1.,.42,.12),14*face)
def apercu(vue):
    nouvelle();decor_(vue not in('gros','heaume'));R=1.
    if vue in('face','dos','gros','marche'):
        c=Chevalier()
        if vue=='marche':mv=BVH(D+'../cinema/marche.bvh');c.garde(.95);c.place(mv,1412,(0,0,0),.35,t=2.2,vent=.8)
        else:
            c.garde(1.02);H=dict(HEROS)
            if vue=='gros':H|={'Head':(9,-9,2),'Neck':(4,0,0)}
            c.place(Pose(H),0,(0,0,0),0.,t=3.1,vent=1.3 if vue!='dos' else 1.7)
        bpy.context.view_layer.update();h=c.attache('head')@Vector((0,-.10,1.73))
    if vue=='face':lumieres_();cendres_((0,-.9,1.2),(2.4,2.6,2.6));camera((-.60,-2.40,.24),(.05,0,1.04),31,(0,-.2,1.3),2.8)
    if vue=='dos':lumieres_(dy=-1,face=.55);cendres_((0,1.2,1.2),(2.6,2.6,2.6));camera((1.35,2.65,.62),(.0,.05,1.0),36,(0,.1,1.3),2.8)
    if vue=='gros':c.braises(7,.30);lumieres_(tuple(h),.30,.75);cendres_(tuple(h+Vector((0,-.25,0))),(.7,.5,.9),150,4,.16);camera(h+Vector((-.27,-.93,-.05)),h+Vector((.01,0,.005)),72,h+Vector((0,-.09,.02)),2.8)
    if vue=='marche':lumieres_();cendres_((0,-.9,1.2),(2.4,2.6,2.6));p=c.point('root');camera((p[0]-.9,p[1]-3.5,.75),(p[0]-.05,p[1],1.0),40,(p[0],p[1]-.2,1.3),2.8)
    if vue=='statue':
        for k in range(3):statue((0 if k==0 else 1.75,2.3*k*.9-(.0 if k==0 else .6),0),0.,(.9,0.,.9)[k])
        lumieres_((0,-.1,1.),.9,1.5);cendres_((0,-.9,1.2),(2.4,2.6,2.6));camera((-.95,-3.1,.85),(.16,0,.95),40,(0,-.3,1.2),2.8)
    if vue=='heaume':Heaume((0,0,0),-.30,.03,.165);lumieres_((0,0,.25),.16,.8);cendres_((0,-.3,.3),(1.,.8,.7),120,4,.2);camera((-.30,-1.15,.17),(.0,0,.14),66,(0,-.14,.15),2.8)
if __name__=='__main__':
    OUT=sys.argv[1]+'/';VUES=(sys.argv[2] if len(sys.argv)>2 else 'face,dos,gros,marche,statue,heaume').split(',');PCT=int(sys.argv[3]) if len(sys.argv)>3 else 60;ECHN=int(sys.argv[4]) if len(sys.argv)>4 else 8
    from PIL import Image;import pellicule
    for v in VUES:
        t=time.time();apercu(v);print(v,'prêt en',round(time.time()-t,1),'s',flush=True);rendu(f'{OUT}{v}.png',PCT,ECHN);y=pellicule.finition(pellicule.lis(f'{OUT}{v}.png'),1);Image.fromarray((y*255+.5).astype('u1')).resize((648,1152),Image.LANCZOS).save(f'{OUT}{v}.jpg',quality=93)
