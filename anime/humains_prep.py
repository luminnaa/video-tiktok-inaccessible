# humains_prep.py DOSSIER_TRAVAIL [etapes] : fabrique perso/h-*.npz et tex/h-* pour humains.py, à partir des données CC0 de MakeHuman
# (base et garde-robe : voir corps.py ; peaux 2048, yeux, cils, dents : paquet npm « ara3d-data », CC0 1.0, décompressé dans DOSSIER/an/humains/dl/ara3d-data).
import sys,os,json,gzip,struct,numpy as np
S=sys.argv[1];ETAPES=sys.argv[2:];D=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,D);ARA=S+'/an/humains/dl/ara3d-data/package/assets/';sys.argv=['corps.py',S]
import corps;g=corps.g;CONF=corps.HUMAINS;N,W,names,BF,BU,T_=(g[k] for k in('N','W','names','BF','BU','T'))
from scipy.spatial import cKDTree
from PIL import Image,ImageFilter
# --- expressions en plus
E0=T_+'expression/units/caucasian/';t=lambda *f:sum(g['target'](E0+x+'.target') for x in f);XB=g['BV'][:,0]
EXV=dict(g['EXV'])|{'narine':t('nose-left-dilatation','nose-right-dilatation'),'nezplisse':t('nose-left-elevation','nose-right-elevation'),'plisse':t('eye-left-slit','eye-right-slit'),'cou':t('neck-platysma'),'retrait':t('mouth-retraction'),'grimace':t('mouth-upward-retraction'),'menton':t('mouth-elevation'),'baisse':t('mouth-depression-retraction')}
k_=np.clip(.5+XB/.5,0,1)[:,None];EXV['sourireG']=EXV['sourire']*k_;EXV['plisseG']=EXV['plisse']*k_;EXV['hautsourcilG']=EXV['hautsourcil']*k_
def pack(f):   # lit une maille du paquet ara3d-data
    d=gzip.open(ARA+'proxies/'+f+'.pack').read();n=struct.unpack('<I',d[4:8])[0];h=json.loads(d[8:8+n]);o=(8+n+3)//4*4;r={}
    for a in h['arrays']:r[a['name']]=np.frombuffer(d,{'Uint32Array':'<u4','Float32Array':'<f4','Uint8Array':'u1','Uint16Array':'<u2'}[a['type']],a['length'],o+a['offset'])
    return h['meta'],r
def habit(V,meta,r):   # pose la maille sur le corps V
    I=r['refs'].reshape(-1,3).astype(int);w=r['weights'].reshape(-1,3);o=r['offsets'].reshape(-1,3);s=[abs(V[a,x]-V[b,x])/c for x,(a,b,c) in enumerate(meta['scale'])];return sum(V[I[:,k]]*w[:,k:k+1] for k in range(3))+o*s
def quads(r):
    F=[];i=0
    for n in map(int,r['faceSizes']):F.append([[int(a),int(b)] for a,b in zip(r['faceVerts'][i:i+n],r['faceUVs'][i:i+n])]);i+=n
    return F
def poids(r):I=r['refs'].reshape(-1,3).astype(int);w=np.clip(r['weights'].reshape(-1,3),0,None);w=w/np.maximum(w.sum(1,keepdims=True),1e-9);return sum(W[I[:,k]]*w[:,k:k+1] for k in range(3))
class Perso:
    def __init__(s,nom):
        s.nom=nom;s.conf=CONF[nom];s.V=g['shape'](s.conf);b=sorted({a for q,c in BF if q=='body' for a,_ in c});s.corps=np.array(b);s.y0=s.V[b][:,1].min();s.m={};s.plus={}
        s.pos=lambda V:(V-[0,s.y0,0])*.1;s.P=s.pos(s.V);s.yeux={}
        for k in'lr':
            i=sorted({a for q,c in BF if q==f'helper-{k}-eye' for a,_ in c});e=s.P[i];s.yeux[k]=((e.max(0)+e.min(0))/2,np.ptp(e,axis=0)/2)
        J=g['SK']['joints'];B=g['B'];s.os=[[b,names.index(B[b]['parent']) if B[b]['parent'] else -1,[round(float(x),5) for x in s.P[J[B[b]['head']]].mean(0)],[round(float(x),5) for x in s.P[J[B[b]['tail']]].mean(0)]] for b in names];s.h={o[0]:np.array(o[2]) for o in s.os}
        s.FB=[c for q,c in BF if q=='body'];s.tri=np.array([[c[i][0] for i in t] for c in s.FB for t in((0,1,2),(0,2,3))]);s.nb=g['normals'](s.P,s.FB);s.kd=cKDTree(s.P[s.corps])
    def maille(s,nom,V,U,F,Wv,M=None):   # V en mètres ; Wv : poids (n, os) ; M : déformations
        F=[c for c in F if len(c)>2];F=np.array([c if len(c)==4 else c+[c[-1]] for c in F]);a=np.unique(F[:,:,0]);b=np.unique(F[:,:,1]);ia=np.full(len(V),-1);ia[a]=np.arange(len(a));ib=np.full(len(U),-1);ib[b]=np.arange(len(b));w=Wv[a];t=np.argsort(-w,1)[:,:6];x=np.take_along_axis(w,t,1);x/=np.maximum(x.sum(1,keepdims=True),1e-9)
        s.m[nom]=dict(V=V[a].astype('f4'),U=np.asarray(U)[b].astype('f4'),F=np.stack([ia[F[:,:,0]],ib[F[:,:,1]]],-1).astype('i4'),t=t.astype('i2'),w=x.astype('f4'),M={k:d[a].astype('f4') for k,d in (M or {}).items() if np.abs(d[a]).max()>1e-4})
    def lie(s,P,k=6,zone=None):   # attache des points quelconques à la peau : poids et déformations du voisinage
        zone=s.corps if zone is None else zone;kd=cKDTree(s.P[zone]);d,i=kd.query(P,k);w=1/np.maximum(d,1e-5)**2;w/=w.sum(1,keepdims=True);i=zone[i];return np.einsum('nk,nkb->nb',w,W[i]),{q:np.einsum('nk,nkx->nx',w,e[i])*.1 for q,e in EXV.items()}
    def ecrit(s):
        o={'os':json.dumps(s.os),'yeux':json.dumps({k:[a.tolist(),b.tolist()] for k,(a,b) in s.yeux.items()}),'noms':json.dumps(list(s.m))}
        for k,m in s.m.items():o|={f'{k}/{q}':m[q] for q in'VUFtw'}|{f'{k}/M/{q}':d for q,d in m['M'].items()}
        np.savez_compressed(D+f'perso/{s.nom}.npz',**o,**s.plus);print(s.nom,{k:len(m['F']) for k,m in s.m.items()},{k:v.shape for k,v in s.plus.items()},os.path.getsize(D+f'perso/{s.nom}.npz')//1024,'Ko',flush=True)
def tete(s,garde=None):   # peau, dents, langue, cils
    F=[c for c in s.FB if garde is None or not all(garde[a] for a,_ in c)];s.maille('corps',s.P,BU,F,W,{k:e*.1 for k,e in EXV.items()})
    for n,f in(('dents','teeth_teeth_base'),('langue','tongue_tongue01'),('cils',s.conf.get('cils','eyelashes_eyelashes01'))):
        meta,r=pack(f);V=habit(s.V,meta,r);M={k:(habit(s.V+e,meta,r)-V)*.1 for k,e in EXV.items()}
        if n!='cils':   # la mâchoire du bas et la langue descendent un peu plus
            ba=np.clip(-M['bouche'][:,1]/max(1e-6,np.percentile(-M['bouche'][:,1],95)),0,1)[:,None];M['bouche']=M['bouche']+ba*(np.array([0,-.0050,-.0015]) if n=='dents' else np.array([0,-.0085,-.004]))
        s.maille(n,s.pos(V)-([0,.0024,0] if n=='dents' else 0),r['uvs'].reshape(-1,2),quads(r),poids(r),M)
# --- carte des positions : pour chaque pixel de la texture, le point 3D du corps
def carte(s,n=2048,zone=None):
    P=np.full((n,n,3),np.nan,'f4');UV=BU
    for c in s.FB:
        if zone is not None and not zone(s.P[c[0][0]]):continue
        for t in((0,1,2),(0,2,3)):
            a,b,c_=[UV[c[i][1]]*[n,-n]+[0,n] for i in t];p,q,r=[s.P[c[i][0]] for i in t];x0,y0=np.floor(np.minimum(np.minimum(a,b),c_)).astype(int)-1;x1,y1=np.ceil(np.maximum(np.maximum(a,b),c_)).astype(int)+2;x0,y0=max(x0,0),max(y0,0);x1,y1=min(x1,n),min(y1,n);d=(b[0]-a[0])*(c_[1]-a[1])-(c_[0]-a[0])*(b[1]-a[1])
            if abs(d)<1e-9 or x1<=x0 or y1<=y0:continue
            Y,X=np.mgrid[y0:y1,x0:x1]+.5;u=((X-a[0])*(c_[1]-a[1])-(c_[0]-a[0])*(Y-a[1]))/d;v=((b[0]-a[0])*(Y-a[1])-(X-a[0])*(b[1]-a[1]))/d;m=(u>-.15)&(v>-.15)&(u+v<1.15);P[y0:y1,x0:x1][m]=(p+u[...,None]*(q-p)+v[...,None]*(r-p))[m]
    return P
def flou(a,s_):from scipy.ndimage import gaussian_filter as G;return G(a,(s_,s_,0) if a.ndim==3 else s_)
def bruit(P,f,graine=0,oct=3):   # bruit lisse en 3D (somme de sinus tournés)
    r=np.random.default_rng(graine);o=np.zeros(P.shape[:-1],'f4');A=0
    for k in range(oct):
        for _ in range(7):d=r.normal(size=3);d/=np.linalg.norm(d);o+=np.sin((P@d)*f*2**k*6.283*r.uniform(.7,1.3)+r.uniform(0,6.28))*.55**k;A+=.5*.55**(2*k)
    return o/A**.5
ligne=lambda az:np.interp(az,[0,18,32,42,50,57,63,69,75,80,86,100,112,122,140,180],[.070,.068,.064,.052,.030,.004,-.016,-.018,.000,.020,.026,.022,-.008,-.040,-.066,-.072])
def racines(s,P):   # > 0 : zone des cheveux (distance en m au-dessus de la ligne d'implantation)
    e=(s.yeux['l'][0]+s.yeux['r'][0])/2;q=P-[0,e[1],e[2]-.085];return q[...,1]-ligne(np.degrees(np.arctan2(np.abs(q[...,0]),q[...,2])))
def peau(s,c):   # peint la peau : c = réglages
    n=2048;im=np.asarray(Image.open(ARA+f"textures/skin_{c['peau']}.jpg").convert('RGB'),'f4')/255
    if c.get('mele'):im=mixe(im,np.asarray(Image.open(ARA+f"textures/skin_{c['mele'][0]}.jpg").convert('RGB'),'f4')/255,c['mele'][1])
    P=carte(s);ok=~np.isnan(P[...,0]);P=np.nan_to_num(P,nan=-9);e=s.yeux['l'][0];E=np.stack([np.abs(P[...,0])-e[0],P[...,1]-e[1],P[...,2]-e[2]],-1);tete=(P[...,1]>e[1]-.14)&ok
    g_=lambda cx,cy,sx,sy,cz=None:np.exp(-((np.abs(P[...,0])-cx)/sx)**2-((E[...,1]-cy)/sy)**2)*(P[...,2]>e[2]-.06)*tete
    lum=im@[.3,.59,.11];det=lum-flou(lum,7);fin=lum-flou(lum,2.2)
    gris=lum[...,None];im=mixe(gris,im,c.get('sat',1.))*np.array(c.get('teinte',(1,1,1)))
    br=bruit(P,38,3);rouge=.5*g_(.040,-.030,.020,.016)+.26*g_(0,-.036,.014,.012)+.4*np.exp(-((np.abs(P[...,0])-.078)/.012)**2-((E[...,1]+.005)/.03)**2)*(P[...,2]<e[2]-.05)*tete+.25*g_(0,-.088,.016,.010)
    rouge=rouge*(1+.35*br)*c.get('rouge',1.);im*=1-rouge[...,None]*np.array([.02,.20,.18])
    cer=(.9*np.exp(-((np.abs(P[...,0])-.031)/.017)**2-((E[...,1]+.0165)/.0075)**2)+.8*np.exp(-((np.abs(P[...,0])-.017)/.007)**2-((E[...,1]+.007)/.010)**2)+.35*np.exp(-((np.abs(P[...,0])-.031)/.019)**2-((E[...,1]-.012)/.006)**2))*(P[...,2]>e[2]-.05)*tete*c.get('cernes',0);im*=1-cer[...,None]*np.array([.24,.36,.28])
    lv=np.zeros(P.shape[:2],'f4');lip=s.levres if hasattr(s,'levres') else None
    if c.get('levre'):   # lèvres moins rouges
        r_=np.clip((im[...,0]-im[...,1]*1.55)*7,0,1)*(np.abs(P[...,0])<.034)*(np.abs(E[...,1]+.070)<.022)*(P[...,2]>e[2]-.01)*tete;r_=flou(r_.astype('f4'),2);lv=r_;im=mixe(im,lum[...,None]*np.array(c['levre']),r_[...,None]*.75)
    h=racines(s,P)+.004*bruit(P,60,5);ch=np.clip((h+.002)/.012,0,1)*tete*c.get('crane',1);ch*=~((np.abs(P[...,0])>.0735)&(np.abs(E[...,1]+.005)<.034)&(P[...,2]<e[2]-.055)&(P[...,2]>e[2]-.125));ch=flou(ch.astype('f4'),1.5);im=mixe(im,np.array(c['cheveux'])*(1+.5*np.clip(det*12,-1,1))[...,None],ch[...,None]*.93)
    if c.get('barbe'):   # ombre de barbe
        b=barbe(s,P)*tete;r=np.random.default_rng(2).random(b.shape,'f4');gr=flou((r>.90).astype('f4'),.7)*3.2;im*=1-(b*c['barbe']*(.30+.55*np.clip(gr,0,1)))[...,None]*np.array([1,.96,.88])
    r=np.random.default_rng(c.get('graine',1))
    for x,y,t_ in c.get('grains',[]):   # grains de beauté
        d=np.hypot(P[...,0]-x,E[...,1]-y);k=np.exp(-(d/t_)**2)*(P[...,2]>e[2]-.06)*tete;im*=1-k[...,None]*np.array([.45,.62,.70])
    im=np.clip(im+det[...,None]*c.get('detail',.35),0,1);Image.fromarray((im*255).astype('u1')).save(D+f"tex/{s.nom}-peau.jpg",quality=92)
    # relief (R), rugosité (G), suie (B)
    T=np.exp(-(P[...,0]/.022)**2)*(E[...,1]>-.05)*(P[...,2]>e[2]-.05)*tete+np.exp(-((np.abs(P[...,0])-.036)/.014)**2-((E[...,1]+.024)/.010)**2)*(P[...,2]>e[2]-.04)*tete
    H=np.clip(.5+fin*5+det*2.2,0,1);RU=np.clip(.56-.14*np.clip(T,0,1)-.16*lv+.05*br*tete,0,1)
    b1=bruit(P,22,11,4);b2=bruit(P,62,12,4);su=np.clip(.45+.42*b1+.22*b2,0,1)*np.clip(1.15-.9*np.exp(-((np.abs(P[...,0])-.031)/.016)**2-(E[...,1]/.009)**2)*(P[...,2]>e[2]-.05),0,1);gs=lambda x,y,sx,sy:np.exp(-((np.abs(P[...,0])-x)/sx)**2-((E[...,1]-y)/sy)**2)*(P[...,2]>e[2]-.07);lieu=np.clip(1.05*gs(.046,-.040,.020,.018)+.85*gs(.018,.048,.030,.016)+.9*gs(0,-.022,.008,.020)+.55*gs(.012,-.100,.022,.010)+.45*gs(.060,.030,.014,.022),0,1);su=np.clip(.10+.25*su+lieu*(.20+.45*su),0,1);su=np.where(ok,su,.3)
    Image.fromarray((np.stack([H,RU,su],-1)*255).astype('u1')).resize((1024,1024) if 0 else (2048,2048)).save(D+f"tex/{s.nom}-peau-r.jpg",quality=90,subsampling=0)
mixe=lambda a,b,k:a+(b-a)*k
def barbe(s,P):
    e=s.yeux['l'][0];x=np.abs(P[...,0]);y=P[...,1]-e[1];z=P[...,2]-e[2];haut=np.interp(x,[0,.012,.030,.042,.055,.066,.078],[-.0555,-.055,-.063,-.060,-.045,-.025,-.005]);b=np.clip((haut-y)/.007,0,1)*np.clip((y+.135-.25*np.clip(-z-.02,0,.1))/.012,0,1)*np.clip((z+.080)/.010,0,1);b*=1-np.exp(-(x/.021)**4-((y+.071)/.0085)**4);return b
# --- yeux : boule avec iris creux, et cornée bombée (rayon 1, z vers l'avant)
def yeux(s,ir=.455):
    ns=40;ti=np.arcsin(ir)
    def nappe(th,z):
        V=[[0,0,z[0]]];F=[]
        for k,a in enumerate(th[1:],1):V+=[[np.sin(a)*np.cos(q),np.sin(a)*np.sin(q),z[k]] for q in np.arange(ns)*2*np.pi/ns]
        F=[[0,1+j,1+(j+1)%ns,1+(j+1)%ns] for j in range(ns)]+[[1+(k-1)*ns+j,1+k*ns+j,1+k*ns+(j+1)%ns,1+(k-1)*ns+(j+1)%ns] for k in range(1,len(th)-1) for j in range(ns)];return np.array(V),F
    th=np.r_[np.linspace(0,ti,7),np.linspace(ti*1.06,1.9,11)];z=np.cos(th);q=th<=ti+1e-6;z[q]=np.cos(ti)-.035*(1-(th[q]/ti)**2);V,F=nappe(th,z);s.plus|={'oeil/V':V.astype('f4'),'oeil/F':np.array(F),'oeil/FU':np.array(F)}
    rho=np.hypot(V[:,0],V[:,1]);a=np.arctan2(V[:,1],V[:,0]);r=np.where(rho<=ir,rho/ir*.1165,np.interp(rho,[ir,1],[.1165,.255]));back=V[:,2]<0;r[back]=.262
    for k,(cu,cv) in(('l',(.7055,.7000)),('r',(.2890,.2915))):s.plus['oeil/U'+k]=np.stack([cu+r*np.cos(a),cv+r*np.sin(a)],1).astype('f4')
    th=np.linspace(0,1.75,22);x=np.clip(th/(ti*1.12),0,1);z=np.cos(th)*1.004+.115*(1-x**2)**1.5;V,F=nappe(th,z);V[:,:2]*=1.004;s.plus|={'cornee/V':V.astype('f4'),'cornee/F':np.array(F)}
# --- cheveux, sourcils, barbe : mèches construites par code
def seme(s,n,dens,g_=0):   # points au hasard sur la peau ; dens(P) = densité 0..1 ; renvoie points et normales
    r=np.random.default_rng(g_);T=s.tri;Q=s.P[T];c=Q.mean(1);T=T[(c[:,1]>s.yeux['l'][0][1]-.16)];Q=s.P[T];a=np.linalg.norm(np.cross(Q[:,1]-Q[:,0],Q[:,2]-Q[:,0]),axis=1)*(dens(Q.mean(1))>0);P=[];M=[];m=0
    while m<n:
        k=r.choice(len(T),n*2,p=a/a.sum());u=r.random((n*2,2));f=u.sum(1)>1;u[f]=1-u[f];w=np.c_[1-u.sum(1),u];p=np.einsum('nk,nkx->nx',w,Q[k]);q=np.einsum('nk,nkx->nx',w,s.nb[T[k]]);ok=r.random(len(p))<dens(p);P.append(p[ok]);M.append(q[ok]);m+=ok.sum()
    P=np.concatenate(P)[:n];M=np.concatenate(M)[:n];return P,M/np.linalg.norm(M,axis=1,keepdims=True)
def oreille(s,P):e=s.yeux['l'][0];return (np.abs(P[...,0])>.0735)&(P[...,1]>e[1]-.045)&(P[...,1]<e[1]+.030)&(P[...,2]<e[2]-.055)&(P[...,2]>e[2]-.125)
def pousse(s,surf,Q,d):   # repousse les points à la distance d de la tête
    kd,A,M=surf;_,i=kd.query(Q.reshape(-1,3));i=i.reshape(Q.shape[:-1]);h=((Q-A[i])*M[i]).sum(-1);return Q+np.maximum(0,d-h)[...,None]*M[i],M[i],h
un=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
def cheveux(s,c,nom='cheveux'):
    K=c.get('K',10);r=np.random.default_rng(c.get('graine',0));e=(s.yeux['l'][0]+s.yeux['r'][0])/2;de=lambda P:np.clip((racines(s,P)+.003*bruit(P,90,5))/.006,0,1)*~oreille(s,P)
    A,M=seme(s,40000,lambda P:np.ones(len(P)),9);surf=(cKDTree(A),A,M)
    ng=c['guides'];n=c['n'];G,Ng=seme(s,ng,de,1);loc=G-[0,e[1],e[2]-.085];az=np.degrees(np.arctan2(np.abs(loc[:,0]),loc[:,2]));ht=loc[:,1];dr,L,lift,grav=c['coiffe'](G,Ng,loc,az,ht,r)
    st=L/(K-1);d=un(dr*np.cos(lift)[:,None]+Ng*np.sin(lift)[:,None]);C=[G+Ng*.0005];nz=r.normal(size=(ng,3));ec=r.uniform(.002,c.get('epais',.014),ng)
    for i in range(1,K):
        u=i/(K-1);d=un(c['vers']+[0,e[1],e[2]-.085]-C[-1])*1.5+d*.5 if 'vers' in c else d;d=un(d+np.array([0,-1,0])*(grav*(.35+.65*u))[:,None]+nz*c.get('ondule',.05)+r.normal(size=(ng,3))*c.get('tremble',.03));p=C[-1]+d*st[:,None];p2,m,h=pousse(s,surf,p,ec*min(1,u*2.2)+.0008);p2=p2-m*(np.maximum(0,h-ec*min(1,u*2.2)-.002)*c.get('plaque',0)+np.maximum(0,h-c.get('plafond',1.))*.9)[:,None];t=np.clip((ec*1.2-h)/np.maximum(ec,1e-4),0,1)[:,None];d=un(d-m*np.minimum(0,(d*m).sum(1))[:,None]*t);C.append(p2)
    C=np.stack(C,1);R_,Nr=seme(s,n,de,2);_,gi=cKDTree(G).query(R_);off=R_-G[gi];u=np.linspace(0,1,K)[None]*r.uniform(c.get('court',.72),1,(n,1));x=u*(K-1);i0=np.minimum(x.astype(int),K-2);f=(x-i0)[...,None];base=C[gi[:,None],i0]*(1-f)+C[gi[:,None],i0+1]*f
    cl=c.get('meche',.9)*r.uniform(.8,1.05,ng)[gi][:,None];cl=cl*np.where(r.random((n,1))<c.get('base',.45),r.uniform(.25,.75,(n,1)),1);k_=np.clip(cl*np.linspace(0,1,K)[None]**c.get('profil',.7),0,.985);P=base+off[:,None]*(1-k_)[...,None];fr=np.cumsum(r.normal(size=(n,K,3)),1)*c.get('frise',.00035);fou=r.random(n)<c.get('fous',.04);fr[fou]*=4;P+=fr*np.linspace(0,1,K)[None,:,None]
    P,_,_=pousse(s,surf,P,.0006+.002*np.linspace(0,1,K)[None]);P[:,0]=R_-Nr*.0008
    s.plus|={nom+'/P':P.astype('f2') if 0 else P.astype('f4'),nom+'/R':(c.get('rayon',.00012)*np.interp(np.linspace(0,1,K),[0,.5,1],[1,.85,.25])).astype('f4')}
def poils(s,nom,P,rayon,zone=None):   # poils courts collés à la peau du visage (suivent les expressions) ; P (n,K,3)
    n,K=P.shape[:2];w,M=s.lie(P[:,0],zone=zone);t=np.argsort(-w,1)[:,:6];x=np.take_along_axis(w,t,1);x/=x.sum(1,keepdims=True);rp=lambda a:np.repeat(a,K,0)
    s.plus|={nom+'/V':P.reshape(-1,3).astype('f4'),nom+'/t':rp(t).astype('i2'),nom+'/w':rp(x).astype('f4'),nom+'/K':np.array(K),nom+'/R':np.asarray(rayon,'f4')}|{f'{nom}/M/{k}':rp(d).astype('f4') for k,d in M.items() if np.abs(d).max()>1e-4}
def sourcils(s,c):
    r=np.random.default_rng(4);e=s.yeux['l'][0];n=c.get('n',420);A,M=seme(s,30000,lambda P:(P[:,2]>e[2]-.05)*1.,8);kd=cKDTree(A);out=[]
    for sg in(1,-1):
        u=r.beta(1.15,1.25,n);x=np.interp(u,[0,1],[c.get('x0',.0105),c.get('x1',.0565)]);yc=e[1]+c.get('haut',.0185)+np.interp(u,[0,.25,.62,.85,1],[-.0015,.0008,.0042,.0026,-.0015]);ep=np.interp(u,[0,.12,.5,.8,1],[.0030,.0046,.0036,.0020,.0008])*c.get('epais',1.);y=yc+ep*r.uniform(-1,1,n);p=np.c_[sg*x,y,np.full(n,e[2]+.005)];_,i=kd.query(p[:,:2]*1.) if 0 else cKDTree(A[:,:2]).query(p[:,:2]);p[:,2]=A[i,2];m=M[i]
        an=np.interp(u,[0,.10,.35,1],[1.35,.95,.35,-.28])+.25*(yc-y)/np.maximum(ep,1e-4)+r.normal(0,.16,n);d=np.c_[sg*np.cos(an),np.sin(an),np.zeros(n)];L=r.uniform(.0055,.0092,n)*np.interp(u,[0,.15,1],[.75,1,.8]);Q=[p-m*.0004]
        for k in range(1,5):
            d=d+np.c_[np.zeros(n),-.10*np.ones(n),np.zeros(n)]*0;q=Q[-1]+un(d)*(L/4)[:,None];_,i=cKDTree(A[:,:2]).query(q[:,:2]);q[:,2]=A[i,2];q+=M[i]*.00045*(1+.6*np.sin(k));Q.append(q)
        out.append(np.stack(Q,1))
    poils(s,'sourcils',np.concatenate(out),.000055*np.array([1,1,.9,.6,.2])*c.get('gros',1.))
def barbe_poils(s,n,L=.0035,rayon=.00005):
    P,M=seme(s,n,lambda P:barbe(s,P),6);r=np.random.default_rng(7);d=un(M*.55+np.array([0,-.9,.15])+r.normal(size=P.shape)*.28);l=L*r.uniform(.5,1,(n,1));poils(s,'barbe',np.stack([P-M*.0004,P+d*l*.5,P+un(d-M*.1)*l],1),rayon*np.array([1,.8,.25]))
# --- coiffures
def bataille(G,Ng,loc,az,ht,r):   # cheveux noirs en bataille, mèches sur le front
    ep=np.array([.014,.110,-.055]);d=loc-ep;t=un(d-(d*Ng).sum(1,keepdims=True)*Ng);ba=bruit(G,16,21,2)*.55+r.normal(0,.28,len(G));bt=np.cross(Ng,t);t=un(t*np.cos(ba)[:,None]+bt*np.sin(ba)[:,None])
    haut=np.clip((ht-.030)/.05,0,1);avant=np.clip((loc[:,2]-.015)/.05,0,1)*haut;cote=1-haut;L=.056+.040*haut+.004*avant-.014*np.clip((-.02-ht)/.05,0,1);L*=r.uniform(.78,1.12,len(G));pres=np.clip(np.linalg.norm(d-(d*Ng).sum(1,keepdims=True)*Ng,axis=1)/.045,.15,1);lift=np.radians(np.clip((15+16*haut+9*r.normal(size=len(G))-4*cote)*pres,1,38));return t,L,lift,.26+.20*avant+.14*cote
def arriere(G,Ng,loc,az,ht,r):   # coiffés en arrière
    sg=np.sign(loc[:,0]);haut=np.clip((ht-.022)/.045,0,1);ar=np.clip((-loc[:,2]-.02)/.07,0,1);t=np.c_[sg*.10*(1-ar)-sg*.1*ar,-.55*(1-haut)-.10-1.6*ar,-np.ones(len(G))+.5*ar];t=un(t-(t*Ng).sum(1,keepdims=True)*Ng);ba=r.normal(0,.10,len(G))+.18*bruit(G,20,31,2);bt=np.cross(Ng,t);t=un(t*np.cos(ba)[:,None]+bt*np.sin(ba)[:,None]);av=np.clip((loc[:,2]-.035)/.045,0,1)*haut
    L=(.024+.085*haut-.010*np.clip(-ht/.06,0,1))*r.uniform(.88,1.06,len(G));return t,L,np.radians(5+34*av+8*haut),.16*(1-haut)+.14*haut+.25*ar
COIFFES={'h-noe':dict(coiffe=bataille,plafond=.030,guides=620,n=13500,K=10,epais=.026,ondule=.055,tremble=.035,meche=.93,profil=.62,frise=.00030,rayon=.00013)}
PEAUX={'h-noe':dict(peau='young_caucasian_male2',mele=('young_asian_male',.35),sat=.86,teinte=(1.02,1.0,1.0),cernes=.8,rouge=.9,levre=(1.20,.86,.80),cheveux=(.020,.018,.018),grains=[(.047,-.052,.0011),(-.022,-.095,.0009),(-.058,-.030,.0008)])}
# --- habits : vraie simulation de tissu, dans une pose bras baissés, puis ramenée à la pose de repos
CACHE=S+'/an/humains/cache/';os.makedirs(CACHE,exist_ok=True)
def brut(s,item):   # habit de la garde-robe CC0 posé sur le corps, sommets soudés
    f=__import__('glob').glob(f'{S}/mh/h/data/wardrobe/{item}/*.mhclo')[0];c,R,_=g['mhclo'](f);G,GU,GF=g['obj'](f'{S}/mh/h/data/wardrobe/{item}/'+c['obj_file'][0]);V=s.pos(g['fit'](c,R,s.V));w=np.clip(R[:,3:6],0,None);w/=np.maximum(w.sum(1,keepdims=True),1e-9);I=R[:,:3].astype(int);Wv=sum(W[I[:,k]]*w[:,k:k+1] for k in range(3));Wv/=np.maximum(Wv.sum(1,keepdims=True),1e-9)
    _,a,inv=np.unique(np.round(V,4),axis=0,return_index=True,return_inverse=True);inv=inv.ravel();F=[]
    for _,c in GF:
        q=[int(inv[x[0]]) for x in c];q=[x for j,x in enumerate(q) if x!=q[j-1]]
        if len(q)>2:F.append(q)
    return V[a],F,Wv[a]
def aretes(F):F=np.asarray(F);return np.stack([F,np.roll(F,-1,1)],-1).reshape(-1,2)
def divise(V,F,W_,n=1):   # Catmull-Clark (bords compris) avec les poids
    for _ in range(n):
        E={};nv=len(V);ea=[];NF=[];fc=[];wf=[]
        for c in F:
            c=list(c);c=[x for j,x in enumerate(c) if x!=c[j-1]];m=[]
            for j in range(len(c)):
                k=(c[j],c[(j+1)%len(c)]);k=k if k[0]<k[1] else k[::-1]
                if k not in E:E[k]=len(ea);ea.append(k)
                m.append(E[k])
            fc.append(c);NF.append((c,m))
        ea=np.array(ea);ne=len(ea);VC=np.array([V[c].mean(0) for c in fc]);WC=np.array([W_[c].mean(0) for c in fc]);V2=np.concatenate([V,V[ea].mean(1),VC]);W2=np.concatenate([W_,W_[ea].mean(1),WC]);Q=[]
        for k,(c,m) in enumerate(NF):
            for j in range(len(c)):Q.append([c[j],nv+m[j],nv+ne+k,nv+m[j-1]])
        F=np.array(Q);e=np.sort(aretes(F),1);u,ct=np.unique(e,axis=0,return_counts=True);bo=u[ct==1];cen=V2[F].mean(1);s_=np.zeros_like(V2);va=np.zeros(len(V2))
        for j in range(4):np.add.at(s_,F[:,j],cen);np.add.at(va,F[:,j],1)
        N_=V2+(s_/np.maximum(va,1)[:,None]-V2)*(4/np.maximum(va,1))[:,None];m=V2[bo].mean(1);sb=np.zeros_like(V2);vb=np.zeros(len(V2))
        for j in(0,1):np.add.at(sb,bo[:,j],m);np.add.at(vb,bo[:,j],1)
        b=vb>0;N_[b]=sb[b]/vb[b][:,None];V,W_=N_,W2
    return V,F,W_
def lissage(V,F,n=1,k=.5,garde=None):   # adoucit ; garde : poids 0..1 des points qui bougent
    e=np.unique(np.sort(aretes(F),1),axis=0);e=e[e[:,0]!=e[:,1]];a=np.zeros(len(V));np.add.at(a,e[:,0],1);np.add.at(a,e[:,1],1)
    for _ in range(n):
        s_=np.zeros_like(V);np.add.at(s_,e[:,0],V[e[:,1]]);np.add.at(s_,e[:,1],V[e[:,0]]);d=(s_/np.maximum(a,1).reshape(-1,*[1]*(V.ndim-1))-V)*k;V=V+(d if garde is None else d*garde.reshape(-1,*[1]*(V.ndim-1)))
    return V
def normales(V,F):
    F=np.asarray(F);n=np.zeros_like(V);q=np.cross(V[F[:,2]]-V[F[:,0]],V[F[:,3]]-V[F[:,1]])
    for j in range(4):np.add.at(n,F[:,j],q)
    return un(n)
def pose(s,bras=(.20,-.97,-.02),avant=(.10,-.94,.30),cuisse=(.085,-1,.02),jambe=(.05,-1,-.03)):   # debout, bras le long du corps : mêmes règles que mouv.regle
    from mouv import vers
    n=len(names);G=np.zeros((n,3,3));P=np.zeros((n,3));h=np.array([o[2] for o in s.os]);A={}
    for k,x in(('L',1),('R',-1)):
        d=lambda a,c:s.h[c+'.'+k]-s.h[a+'.'+k];m=lambda v:np.array([x*v[0],v[1],v[2]],float)
        for a,c,v in(('upperarm01','lowerarm01',bras),('lowerarm01','wrist',avant),('upperleg01','lowerleg01',cuisse),('lowerleg01','foot',jambe)):A[a+'.'+k]=A[a.replace('01','02')+'.'+k]=vers(d(a,c),m(v))
        A['wrist.'+k]=A['lowerarm01.'+k];A['foot.'+k]=A['clavicle.'+k]=A['shoulder01.'+k]=np.eye(3)
    for i,o in enumerate(s.os):
        p=o[1];P[i]=h[i] if p<0 else P[p]+G[p]@(h[i]-h[p]);G[i]=A[o[0]] if o[0] in A else (np.eye(3) if p<0 else G[p])
    return G,P-np.einsum('bij,bj->bi',G,h)
def lbs(V,Wv,po,inverse=False):
    G,T=po;M=np.einsum('vb,bij->vij',Wv,G);t=Wv@T;return np.einsum('vij,vj->vi',np.linalg.inv(M),V-t) if inverse else np.einsum('vij,vj->vi',M,V)+t
def simule(s,nom,V,F,Wv,obst=(),serre=None,fixe=None,images=45,agrandi=.06,resserre=.12,tension=18,pli=.5,epais=.003,masse=.3,auto=True,po=None,poids_=1.,corps=True,repos=None,frotte=8,raffine=0):
    """V, F : tissu dans la pose de repos ; serre : 0..1 où le tissu serre (bord-côte) ; fixe : 0..1 points tenus ; obst : [(V posé, F)] obstacles en plus."""
    po=po or pose(s);X=lbs(V,Wv,po)
    def fini(R,Y):
        R_,F_,w_=divise(R,F,Wv,raffine);R0=divise(V,F,Wv,raffine)[0];np.savez_compressed(CACHE+s.nom+'-'+nom,V=R_,X=lbs(R_,w_,po),F=np.asarray(F_),W=w_.astype('f4'),R0=R0);return R_,Y
    if '-faux' in ETAPES:return fini(V,X)
    if 0:np.savez_compressed(CACHE+s.nom+'-'+nom,V=V,X=X,F=F,W=Wv.astype('f4'),R0=V);return V,X
    import bpy;bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;b_=lambda v:np.stack([v[:,0],-v[:,2],v[:,1]],1)
    def ob(n,V,F):me=bpy.data.meshes.new(n);me.from_pydata(b_(V).tolist(),[],[[int(x) for j,x in enumerate(c) if x!=c[j-1]] for c in F]);o=bpy.data.objects.new(n,me);sc.collection.objects.link(o);return o
    C=[]
    if corps:C.append((lbs(s.P,W,po),[[a for a,_ in c] for c in s.FB]))
    for k,(v,f) in enumerate(C+list(obst)):
        o=ob(f'obst{k}',v,f);o.modifiers.new('c','COLLISION');o.collision.thickness_outer=epais;o.collision.thickness_inner=.02;o.collision.cloth_friction=frotte;o.collision.damping=.6
    o=ob('tissu',X,F);o.shape_key_add(name='Basis');k=o.shape_key_add(name='repos');k.data.foreach_set('co',b_(V if repos is None else repos).astype('f4').ravel());k.value=0
    for n_,w in(('serre',serre),('fixe',fixe)):
        vg=o.vertex_groups.new(name=n_)
        if w is not None:[vg.add([int(i)],float(w[i]),'REPLACE') for i in np.where(w>1e-3)[0]]
    m=o.modifiers.new('t','CLOTH');c=m.settings;c.quality=5;c.mass=masse;c.tension_stiffness=c.compression_stiffness=tension;c.shear_stiffness=tension*.35;c.bending_stiffness=pli;c.tension_damping=c.compression_damping=c.shear_damping=8;c.bending_damping=.5;c.air_damping=2;c.rest_shape_key=k;c.shrink_min=-agrandi;c.shrink_max=resserre;c.vertex_group_shrink='serre';c.effector_weights.gravity=poids_
    if fixe is not None:c.vertex_group_mass='fixe';c.pin_stiffness=1.
    q=m.collision_settings;q.distance_min=epais;q.collision_quality=2;q.use_self_collision=auto;q.self_distance_min=.0028;m.point_cache.frame_start=1;m.point_cache.frame_end=images;sc.frame_end=images
    import time;t=time.time()
    for f in range(1,images+1):
        sc.frame_set(f)
        if f in(2,6):print('image',f,round(time.time()-t,1),'s',flush=True)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;Y=np.zeros(len(V)*3,'f4');e.vertices.foreach_get('co',Y);Y=Y.reshape(-1,3);Y=np.stack([Y[:,0],Y[:,2],-Y[:,1]],1).astype(float);print('tissu',nom,len(V),round(time.time()-t,1),'s',round(float(np.abs(Y-X).max()),3),flush=True);return fini(lbs(Y,Wv,po,True),Y)
def allege(s,V,F,w):
    ar=[names.index(q) for q in names if any(x in q for x in('upperarm','lowerarm','wrist','finger','metacarpal'))];ep=[names.index(q) for q in names if 'shoulder01' in q or 'clavicle' in q];A,B_=s.h['upperarm01.L'],s.h['lowerarm01.L'];d=B_-A;M=np.c_[np.abs(V[:,0]),V[:,1:]];u=((M-A)@d)/(d@d);q=np.linalg.norm(M-A-np.clip(u,0,3)[:,None]*d,axis=1)
    sous=np.clip((A[1]-.045-V[:,1])/.07,0,1);pres=np.clip((A[0]+.065-np.abs(V[:,0]))/.05,0,1);torse=np.clip((q-.058)/.045,0,1)*sous*pres;w=w.copy();n0=w.copy();ec=(w[:,ar]*torse[:,None]).sum(1);w[:,ar]*=(1-torse)[:,None];ec+=(w[:,ep]*(.75*torse)[:,None]).sum(1);w[:,ep]*=(1-.75*torse)[:,None];bu=np.zeros(len(names));bu[names.index('spine02')]=.6;bu[names.index('spine01')]=.4;w+=ec[:,None]*bu
    z=np.clip(torse*3,0,1)+np.clip(1-np.abs(q-.075)/.05,0,1)*sous*pres;z=np.clip(z,0,1)[:,None];w=w*(1-z)+lissage(w,F,10,.6)*z;return w/w.sum(1,keepdims=True)
def defroisse(V,F,tours=8,seuil=.62):   # efface les petits plis retournés ou chiffonnés laissés par la simulation
    V=V.copy()
    for _ in range(tours):
        L=lissage(V,F,8,.5);m=((normales(V,F)*normales(L,F)).sum(1)<seuil).astype(float)
        if m.sum()<1:break
        m=np.clip(lissage(m[:,None],F,4,.6)*3,0,1);V=V*(1-m)+L*m
    return V
def cache(s,nom):
    d=np.load(CACHE+s.nom+'-'+nom+'.npz');V,F,W_,X,R0=d['V'].astype(float),d['F'],d['W'].astype(float),d['X'].astype(float),d['R0'].astype(float)
    if nom in('haut','manteau'):W_=allege(s,R0,F,W_)
    if nom in('haut','manteau'):   # le pli du coude est lissé : il casserait bras tendu
        A,B_=s.h['upperarm01.L'],s.h['lowerarm01.L'];d_=B_-A;u=((np.c_[np.abs(R0[:,0]),R0[:,1:]]-A)@d_)/(d_@d_);m=(np.exp(-((u-1.02)/.20)**2)*(np.abs(R0[:,0])>B_[0]-.12)).clip(0,1)[:,None];m=np.clip(m*1.5,0,1)
        for _ in range(4):X=X*(1-m)+lissage(X,F,8,.5)*m
    X=defroisse(X,F);V=lbs(X,W_,pose(s),True)
    return V,F,W_,X,R0
def s_haut(s):   # sweat large
    V,F,w=brut(s,'top/toigo_fisherman_sweater');V,F,w=divise(V,F,w,1);n=normales(V,F);b=w[:,[names.index(x) for x in names if 'arm' in x or 'wrist' in x]].sum(1);bas=V[:,1].min();po=s.h['wrist.L'];sens=un(s.h['wrist.L']-s.h['lowerarm01.L']);al=(np.c_[np.abs(V[:,0]),V[:,1:]]-po)@sens;poignet=np.clip((al+.055)/.012,0,1)*(b>.5);ourlet=np.clip((bas+.055-V[:,1])/.012,0,1)*(b<.5);serre=np.maximum(poignet,ourlet)
    Fb=np.array([[a for a,_ in c] for c in s.FB]);N=normales(s.P,Fb);_,i=cKDTree(s.P[s.corps]).query(V,4);i=s.corps[i];h=((V[:,None]-s.P[i])*N[i]).sum(2).mean(1);A,B_=s.h['upperarm01.L'],s.h['lowerarm01.L'];d=B_-A;u=((np.c_[np.abs(V[:,0]),V[:,1:]]-A)@d)/(d@d);br=b>.5;L_=lambda x,a_,b_:np.clip((x-a_)/(b_-a_),0,1)
    aise=np.where(br,np.interp(u,[.1,.5,1.,1.5],[.010,.013,.018,.017]),np.interp(V[:,1],[bas+.05,bas+.14,1.22,1.32,1.42],[.026,.030,.024,.016,.007]));V=V+n*(lissage((aise-h)[:,None],F,6,.5)[:,0]*(1-serre))[:,None]
    mou=np.where(br,np.clip(1-np.abs(u-1.05)/.45,0,1),L_(1.20,V[:,1],V[:,1]+.0001)*0+np.clip((1.34-V[:,1])/.14,0,1));serre=np.maximum(serre,.36*(1-mou)*(1-serre));col=V[:,1]>V[np.abs(V[:,0])<.03][:,1].max()-.004;e=np.unique(np.sort(aretes(F),1),axis=0,return_counts=True);bord=np.zeros(len(V),bool);bord[e[0][e[1]==1].ravel()]=True;fixe=(bord&(V[:,1]>1.48)).astype(float)
    return simule(s,'haut',V,F,w,serre=serre,fixe=fixe,images=42,agrandi=.085,resserre=.10,raffine=1)
def s_bas(s):   # pantalon de travail ample
    fin_='veilleur' in s.nom;V,F,w=brut(s,'bottom/'+('pants_viking' if fin_ else 'cortu_cargo_pants'));V,F,w=divise(V,F,w,2 if fin_ else 3);n=normales(V,F);haut=V[:,1].max();c=np.clip((V[:,1]-haut+.05)/.02,0,1);V=V+n*((.003 if fin_ else .009)*(1-c))[:,None]
    if not fin_:   # jambes resserrées vers la cheville
        A,B_=s.h['lowerleg01.L'],s.h['foot.L'];sg=np.sign(V[:,0]);t_=(A[1]-V[:,1])/(A[1]-B_[1]);ce=A+(B_-A)*t_[:,None];ce[:,0]*=sg;k=np.interp(t_,[-.8,0,.55,1],[1,.93,.80,.76])[:,None];V[:,[0,2]]=(ce+(V-ce)*k)[:,[0,2]]
    return simule(s,'bas',V,F,w,serre=c*.5,fixe=np.clip((V[:,1]-haut+.035)/.02,0,1),images=40,agrandi=.06,resserre=.0,pli=.8)
# --- capuche baissée, dans la pose bras baissés, posée sur le sweat
def anneau(V,F,choix):   # bord ouvert le plus long parmi les points choisis, dans l'ordre
    e=np.sort(aretes(F),1);u,c=np.unique(e,axis=0,return_counts=True);e=u[c==1];e=e[choix[e[:,0]]&choix[e[:,1]]];A={}
    for a,b in e:A.setdefault(a,[]).append(b);A.setdefault(b,[]).append(a)
    best=[];vu=set()
    for d in A:
        if d in vu:continue
        L=[d];vu.add(d);x=d
        while True:
            q=[y for y in A[x] if y not in vu]
            if not q:break
            x=q[0];vu.add(x);L.append(x)
        if len(L)>len(best):best=L
    return np.array(best)
def s_capuche(s,prof=.115):
    V,F,w,X,_=cache(s,'haut');po=pose(s);an=anneau(X,F,X[:,1]>1.46);R=X[an];c=R.mean(0);a=np.arctan2(R[:,0]-c[0],R[:,2]-c[2]);o=np.argsort(a);nt,np_=144,44;th=np.linspace(-np.pi,np.pi,nt,endpoint=False);N_=np.stack([np.interp(th,a[o],R[o,k],period=2*np.pi) for k in range(3)],1)
    for _ in range(6):N_=(np.roll(N_,1,0)+2*N_+np.roll(N_,-1,0))/4
    k=prof/.165;dos=np.array([(0,0),(.012,-.012),(.028,-.045),(.040,-.100),(.055,-.150),(.080,-.168),(.103,-.145),(.110,-.090),(.106,-.040),(.095,.006),(.080,.026),(.064,.024),(.056,.006)])*[1,k]+np.array([(0,0),(0,0),(0,0),(0,0),(0,0),(0,0),(0,0),(0,0),(0,.006),(0,.012),(0,.014),(0,.014),(0,.012)])
    cote=np.array([(0,0),(.010,.004),(.022,.004),(.036,-.006),(.050,-.014),(.062,-.012),(.068,.002),(.064,.018),(.054,.032),(.042,.038),(.031,.034),(.024,.023),(.021,.012)]);dev=np.array([(0,0),(.005,.003),(.011,.002),(.018,-.005),(.025,-.012),(.031,-.012),(.033,-.002),(.029,.008),(.022,.014),(.015,.015),(.010,.012),(.008,.007),(.007,.003)])
    x=np.linspace(0,1,13);xi=np.linspace(0,1,np_);f=lambda q:np.stack([np.interp(xi,x,q[:,j]) for j in(0,1)],1);A,C_,E_=f(dos),f(cote),f(dev);u=np.abs(th)/np.pi;b=np.clip((u-.5)/.38,0,1);b=b*b*(3-2*b);d=np.clip((.5-u)/.36,0,1);d=d*d*(3-2*d);pr=C_[None]*(1-b-d)[:,None,None]+A[None]*b[:,None,None]+E_[None]*d[:,None,None]
    ray=np.stack([np.sin(th),0*th,np.cos(th)],1);r=np.random.default_rng(3);Q=N_[:,None]+ray[:,None]*pr[...,:1]+np.array([0,1,0])*pr[...,1:]
    br=bruit(Q,14,40,3);Q=Q+ray[:,None]*(br*.006*xi[None])[...,None];nh=normales(X,F);kd=cKDTree(X);gap=.004+.018*np.clip((xi-.38)/.3,0,1)[None]*np.ones((nt,1))
    for _ in range(3):_,i=kd.query(Q.reshape(-1,3));i=i.reshape(nt,np_);h=((Q-X[i])*nh[i]).sum(-1);Q=Q+np.maximum(0,gap-h)[...,None]*nh[i]*.9*np.clip((xi[None,:,None]-.05)/.2,0,1)
    V2=Q.reshape(-1,3);F2=np.array([[a*np_+j,((a+1)%nt)*np_+j,((a+1)%nt)*np_+j+1,a*np_+j+1] for a in range(nt) for j in range(np_-1)]);wh=np.zeros((len(V2),len(names)))
    _,i=cKDTree(X).query(V2,12);wm=w[i].mean(1);bras=[names.index(x) for x in names if 'arm' in x or 'wrist' in x or 'shoulder' in x or 'finger' in x];wm[:,bras]*=.25;wm/=wm.sum(1,keepdims=True);wm=lissage(wm,F2,20,.6);fx=np.repeat((xi<.06).astype(float)[None],nt,0).ravel();V0=lbs(V2,wm,po,True)
    return simule(s,'capuche',V0,F2,wm,obst=[(X,F)],fixe=fx,images=20,agrandi=.0,pli=5.,masse=.4,epais=.004,tension=14)
# --- accessoires : petites fonctions de modelage (dans la pose bras baissés)
class Tas:   # plusieurs morceaux dans une maille ; U = (ton au hasard, usure)
    def __init__(t):t.V=[];t.F=[];t.U=[];t.W=[];t.n=0
    def met(t,V,F,w,ton=.5,use=0.):
        V=np.asarray(V,float);F=np.asarray(F);q=V[F];c=V.mean(0);vol=np.einsum('ni,ni->',np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])+np.cross(q[:,2]-q[:,0],q[:,3]-q[:,0]),q.mean(1)-c);F=F if vol>0 else F[:,::-1];t.V.append(V);t.F.append(F+t.n);t.n+=len(V);t.U.append(np.stack([np.full(len(V),ton),np.broadcast_to(use,len(V))],1));t.W.append(np.broadcast_to(w,(len(V),len(names))).astype(float))
    def pose(t,s,nom,po=None):
        V,F,U,Wv=np.concatenate(t.V),np.concatenate(t.F),np.concatenate(t.U),np.concatenate(t.W);V=lbs(V,Wv,po,True) if po else V;s.maille(nom,V,U,[[[int(a),int(a)] for a in c] for c in F],Wv)
def os_(**k):w=np.zeros(len(names));[w.__setitem__(names.index(q.replace('_','.')),v) for q,v in k.items()];return w/w.sum()
def grille(n,m,ferme=True):return [[i*m+j,(i+1)*m+j,(i+1)*m+(j+1)%m,i*m+(j+1)%m] for i in range(n-1) for j in range(m if ferme else m-1)]
def coussin(c,d,e=(3.2,3.2),n=(22,40),f=None):   # boîte souple (superellipsoïde) ; f(P unité) -> décalage
    v=np.linspace(-np.pi/2,np.pi/2,n[0]);u=np.linspace(-np.pi,np.pi,n[1],endpoint=False);sp=lambda x,p:np.sign(x)*np.abs(x)**(2/p);V=np.array([[sp(np.cos(a),e[0])*sp(np.sin(b),e[1]),sp(np.sin(a),e[0]),sp(np.cos(a),e[0])*sp(np.cos(b),e[1])] for a in v for b in u]);V=V*np.array(d)/2
    return V+np.array(c),grille(n[0],n[1])
def tube(P,r,m=10,bouts=True):   # tuyau le long d'un chemin
    P=np.asarray(P,float);t=un(np.gradient(P,axis=0));r=np.broadcast_to(r,len(P));a=un(np.cross(t[0],[0.1,.9,.3]));V=[];q=np.arange(m)*2*np.pi/m
    for i in range(len(P)):a=un(a-t[i]*(a@t[i]));b=np.cross(t[i],a);V.append(P[i]+r[i]*(np.cos(q)[:,None]*a+np.sin(q)[:,None]*b))
    V=np.concatenate(V);F=grille(len(P),m)
    if bouts:n=len(V);V=np.concatenate([V,[P[0]],[P[-1]]]);F=F+[[n,(j+1)%m,j,j] for j in range(m)]+[[n+1,(len(P)-1)*m+j,(len(P)-1)*m+(j+1)%m,(len(P)-1)*m+(j+1)%m] for j in range(m)]
    return V,F
def courbe(C,n):   # passe en douceur par les points
    from scipy.interpolate import CubicSpline
    C=np.asarray(C,float);u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1)**.7)];return CubicSpline(u,C)(np.linspace(0,u[-1],n))
def sangle(P,N_,large,ep,bord=.25):   # bande plate épaisse : chemin P, normale N_
    P=np.asarray(P,float);t=un(np.gradient(P,axis=0));N_=un(N_-t*(N_*t).sum(1,keepdims=True));b=np.cross(t,N_);large=np.broadcast_to(large,len(P));S_=[(-.5,0),(-.5,.7),(-.5+bord*.3,1),(-.17,1.06),(.17,1.06),(.5-bord*.3,1),(.5,.7),(.5,0),(.17,0),(-.17,0)];V=np.concatenate([P[i]+b[i]*(x*large[i])[:,None] if 0 else np.array([P[i]+b[i]*x*large[i]+N_[i]*y*ep for x,y in S_]) for i in range(len(P))]);m=len(S_);n=len(P);F=grille(n,m);F+=[[j for j in q] for q in([0,1,8,9],[1,2,7,8],[2,3,6,7],[3,4,5,6])]
    k=(n-1)*m;F+=[[k+j for j in q[::-1]] for q in([0,1,8,9],[1,2,7,8],[2,3,6,7],[3,4,5,6])];return V,F
def pave(c,d,R=None,ch=.18):   # petite boîte aux bords cassés
    a=1-ch;V=[];q=np.array([(x,y) for x,y in((-a,-1),(a,-1),(1,-a),(1,a),(a,1),(-a,1),(-1,a),(-1,-a))]);h=np.array(d)/2
    for z,k in((-1,a),(-a,1),(a,1),(1,a)):V+=[[x*k,y*k,z] for x,y in q]
    V=np.array(V)*h;V=V@(np.asarray(R).T) if R is not None else V;F=grille(4,8)+[[0,1,2,3],[0,3,4,7],[4,5,6,7],[24,27,26,25],[24,31,28,27],[28,31,30,29]];return V+np.array(c),F
def repere(t,n):t=un(np.asarray(t,float));n=np.asarray(n,float);n=un(n-t*(n@t));return np.stack([np.cross(t,n),t,n],1)   # colonnes : largeur, longueur, épaisseur
class Surface:   # pour poser des choses sur un habit
    def __init__(s,V,F,w=None,masque=None):
        m=np.arange(len(V)) if masque is None else np.where(masque)[0];s.V=V[m];s.n=lissage(normales(V,F),F,6,.6)[m];s.kd=cKDTree(V[m]);s.w=None if w is None else w[m]
    def colle(s,P,d,force=None):   # ramène les points à la distance d de la surface
        _,i=s.kd.query(P,6);q=s.V[i].mean(1);n=un(s.n[i].mean(1));h=((P-q)*n).sum(1);return P+(d-h)[:,None]*n,n,i[:,0]
# --- le sac de porteur : toile usée, rouleau, gourdes, sangles, boucles, corde
def sac(s,surf,po):
    r=np.random.default_rng(12);T_o=Tas();SA=Tas();ME=Tas();RO=Tas();w=os_(spine01=.55,spine02=.45);z0=-.155   # milieu du sac, en profondeur
    def froisse(V,c,k,ech=9.,g_=0):   # toile qui plisse et s'affaisse
        b=bruit(V*[1,.55,1],ech,50+g_,4);b2=bruit(V*[1.6,.4,1.6],ech*2.6,70+g_,3);n=un((V-np.array(c))*[1,.6,1.2]);return V+n*(k*(b*.6+.45*(1-np.abs(b2)*1.4)))[:,None]
    def toile(c,d,e=(3.,3.),n=(40,64),k=.006,ton=.5,ech=9.,plat=0.):
        V,F=coussin(c,d,e,n);V=froisse(V,c,k,ech,int(ton*99));T_o.met(V,F,w,ton,0);return V
    y0=1.245;V=coussin((0,y0,z0),(.335,.46,.215),(3.6,3.0),(54,84));V0,F=V;u=(V0[:,1]-y0)/.23;V0=V0+np.c_[V0[:,0]*(-.05*u),0*u,-.022*np.clip(-u,0,1)**1.0];V0=froisse(V0,(0,y0,z0),.0075,8.,1)
    av=V0[:,2]>z0+.07;V0[av,2]=z0+.07+(V0[av,2]-z0-.07)*.55;T_o.met(V0,F,w,.50)
    V,F=coussin((0,1.475,z0-.004),(.335,.125,.240),(2.6,3.2),(30,72));V[:,1]-=.018*(np.abs(V[:,0])/.16)**2;V=froisse(V,(0,1.47,z0),.007,10.,2);T_o.met(V,F,w,.42)   # rabat
    V,F=coussin((0,1.505,z0-.012),(.200,.055,.150),(2.6,3.),(18,40));T_o.met(froisse(V,(0,1.5,z0),.004,12.,3),F,w,.36)
    toile((0,1.20,z0-.118),(.225,.235,.085),(3.2,3.2),(34,56),.0055,.58,11.)   # poche arrière
    V,F=coussin((0,1.305,z0-.124),(.232,.060,.092),(2.6,3.2),(16,48));T_o.met(froisse(V,(0,1.3,z0-.12),.003,14.,4),F,w,.40)
    for x in(-1,1):toile((x*.185,1.13,z0),(.075,.19,.135),(2.8,2.8),(26,40),.005,.55,12.)   # poches de côté
    # rouleau (matelas) sous le sac, et couverture roulée dessus
    for y,z,l,R_,g_ in((.985,z0-.02,.44,.062,1),(1.560,z0-.005,.37,.046,2)):
        n,m=46,40;x=np.linspace(-l/2,l/2,n);q=np.arange(m)*2*np.pi/m;ra=R_*(1-.10*np.exp(-((np.abs(x)-l*.27)/.014)**2))[:,None]*(1+.018*np.sin(q*3+g_)+.020*bruit(np.stack(np.broadcast_arrays(x[:,None]*2,np.cos(q)*.1,np.sin(q)*.1),-1),12,80+g_));V=np.stack(np.broadcast_arrays(x[:,None]+0*q,y+ra*np.cos(q)*.94,z+ra*np.sin(q)),-1).reshape(-1,3);F=grille(n,m);RO.met(V,F,w,.3+.4*(g_-1))
        for sg in(-1,1):   # bouts en spirale
            a=np.linspace(0,7*np.pi,110);rr=np.linspace(.006,R_*.97,110);e=sg*(l/2);pr=np.stack([np.full(110,e-.002*sg),y+rr*np.cos(a)*.94,z+rr*np.sin(a)],1);V,F=tube(pr,.0042,6);RO.met(V,F,w,.5+.3*(g_-1));V,F=coussin((e-sg*.006,y,z),(.012,R_*1.80,R_*1.94),(2.,2.),(10,24));RO.met(V,F,w,.15)
        for sg in(-1,1):   # sangles du rouleau
            a=np.linspace(-np.pi,np.pi,40);rr=R_*.935;P=np.stack([np.full(40,sg*l*.27),y+rr*np.cos(a)*.94,z+rr*np.sin(a)],1);V,F=sangle(P,np.stack([0*a,np.cos(a),np.sin(a)],1),.024,.003);SA.met(V,F,w,.3);V,F=pave((sg*l*.27,y+.018,z-R_*1.0),(.036,.030,.007),repere((0,1,.25),(0,.2,-1)));ME.met(V,F,w,.35)
    # gourdes et lampe
    for x,ton,h in((-.187,.62,.235),(.187,.80,.215)):
        y=np.linspace(0,1,26);pr=np.interp(y,[0,.03,.72,.84,.88,.90,.97,1],[.030,.0345,.0345,.020,.016,.020,.020,.014]);P=np.c_[np.full(26,x),1.085+h*y,np.full(26,z0-.004)];V,F=tube(P,pr,24);ME.met(V,F,w,ton);P=np.array([(x-.012,1.085+h*.95,z0-.004),(x-.016,1.085+h*1.06,z0-.004),(x+.016,1.085+h*1.06,z0-.004),(x+.012,1.085+h*.95,z0-.004)]);V,F=tube(courbe(P,14),.0028,8);ME.met(V,F,w,.2)
    # sangles du sac
    for x in(-.088,.088):
        P=courbe([(x,1.500,z0+.10),(x,1.545,z0-.01),(x,1.515,z0-.118),(x,1.42,z0-.132),(x*1.02,1.33,z0-.150),(x*1.02,1.22,z0-.176),(x,1.09,z0-.158),(x*.98,1.03,z0-.105)],46);P[:,1]+=.004;c=np.array([0,1.27,z0]);n=un((P-c)*[0,.45,1]);n[:14]=un(n[:14]*[0,3,1]);V,F=sangle(P+n*.004,n,.026,.0032);SA.met(V,F,w,.35)
        V,F=pave((x*1.02,1.375,z0-.150),(.040,.046,.010),repere((0,1,.12),(0,.1,-1)));ME.met(V,F,w,.3);V,F=pave((x*1.02,1.375,z0-.156),(.022,.030,.008),repere((0,1,.12),(0,.1,-1)));ME.met(V,F,w,.1)
    for y in(1.165,1.255):P=courbe([(-.172,y+.01,z0+.06),(-.226,y,z0),(-.172,y,z0-.085),(-.118,y,z0-.158),(0,y,z0-.170),(.118,y,z0-.158),(.172,y,z0-.085),(.226,y,z0),(.172,y+.01,z0+.06)],60);n=un((P-[0,y,z0])*[1,0,1.3]);V,F=sangle(P+n*.003,n,.016,.0026);SA.met(V,F,w,.6)
    # corde et mousqueton
    a=np.linspace(0,2*np.pi*3.0,120);P=np.stack([-.235+.010*np.cos(a*1.3)-.004*(a/6.28),1.245+.085*np.cos(a),z0-.055+.030*np.sin(a)+.004*(a/6.28)],1);V,F=tube(P,.0052,8);RO.met(V,F,w,.95)
    a=np.linspace(0,2*np.pi,30);V,F=tube(np.stack([.108+.011*np.cos(a),1.06+.024*np.sin(a),np.full(30,z0-.185)],1),.0032,8,False);ME.met(V,F,w,.9)
    # bretelles : épaules, poitrine, sous le bras
    bl=[names.index(x) for x in names if 'arm' in x or 'wrist' in x or 'finger' in x]
    def poids_surf(i):q=surf.w[i].copy();q[:,bl]*=.15;q/=q.sum(1,keepdims=True);return lissage(q,np.array([[j,j+1,j+1,j] for j in range(len(q)-1)]),12,.6)
    for x in(-1,1):
        C=[(x*.070,1.500,z0+.100),(x*.082,1.560,-.075),(x*.094,1.592,-.010),(x*.104,1.560,.065),(x*.108,1.490,.112),(x*.112,1.410,.135),(x*.126,1.330,.128),(x*.155,1.262,.080),(x*.172,1.215,.010),(x*.150,1.165,-.070),(x*.130,1.130,z0+.085)];P=courbe(C,70);P2,n,i=surf.colle(P,.006);k=np.clip(np.minimum(np.linspace(0,1,70)/.10,np.linspace(1,0,70)/.14),0,1)[:,None];P=P*(1-k)+P2*k;P=lissage(P,np.array([[j,j+1,j+1,j] for j in range(69)]),3,.5,np.r_[0,np.ones(68),0]);n=lissage(n,np.array([[j,j+1,j+1,j] for j in range(69)]),8,.5);wq=poids_surf(i);wq=wq*k+w*(1-k);u=np.linspace(0,1,70);la=np.interp(u,[0,.1,.5,.58,1],[.050,.062,.056,.026,.024]);ep=np.interp(u,[0,.08,.5,.58,1],[.006,.013,.012,.003,.003]);V=[];F=[]
        for j in range(69):pass
        t=un(np.gradient(P,axis=0));nn=un(n-t*(n*t).sum(1,keepdims=True));b=np.cross(t,nn);S_=np.array([(-.5,0),(-.5,.6),(-.44,.95),(-.2,1.05),(.2,1.05),(.44,.95),(.5,.6),(.5,0),(.2,0),(-.2,0)]);V=(P[:,None]+b[:,None]*(S_[None,:,:1]*la[:,None,None])+nn[:,None]*(S_[None,:,1:]*ep[:,None,None])).reshape(-1,3);SA.met(V,grille(70,10),np.repeat(wq,10,0),.5)
        for j,(l_,ton) in((24,(.066,.3)),(39,(.046,.15))):R_=repere(t[j],nn[j]);V,F=pave(P[j]+nn[j]*(ep[j]+.002),(l_,.026,.009),R_);ME.met(V,F,wq[j],ton)
        j=31;V,F=sangle(P[j-6:j+5]+nn[j-6:j+5]*(ep[j-6:j+5,None]+.001),nn[j-6:j+5],.022,.003);SA.met(V,F,np.repeat(wq[j-6:j+5],10,0),.15)
        if x<0:bp=(P[29]+nn[29]*.010,wq[29])
        else:P=courbe([bp[0],(-.05,1.462,.150),(0,1.458,.156),(.05,1.462,.150),P[29]+nn[29]*.010],24);P2,n,i=surf.colle(P,.010);k=np.sin(np.linspace(0,np.pi,24))[:,None]**.5;P=P*(1-k)+P2*k;V,F=sangle(P,n,.020,.003);q=poids_surf(i);SA.met(V,F,np.repeat(q,10,0),.4);V,F=pave(P[12]+n[12]*.004,(.036,.050,.011),repere((1,0,0),n[12]));ME.met(V,F,q[12],.12)
    ib=[names.index(q) for q in names if any(x in q for x in('upperarm','lowerarm','wrist','finger','metacarpal'))];hy=s.h['upperarm01.L'][1]
    for T in(SA,ME):   # les sangles tiennent au buste : un bras levé ne les étire pas
        for V_,W_ in zip(T.V,T.W):k=W_[:,ib].sum(1);g_=.85*np.clip((hy+.02-V_[:,1])/.10,.35,1);W_[:,ib]*=(1-g_)[:,None];W_[:,names.index('spine02')]+=k*g_
    for T,nom in((T_o,'sac'),(SA,'sangles'),(ME,'metal'),(RO,'rouleau')):T.pose(s,nom,po)
def cordons(s,surf,po,c=((-.030,1.515,.10),(.030,1.512,.10)),longs=(.155,.135)):
    T=Tas();M=Tas()
    for (x,y,z),l in zip(c,longs):
        sg=np.sign(x);n=26;u=np.linspace(0,1,n);P=np.c_[x+sg*.010*u+.003*np.sin(u*7+sg),y-l*u,np.full(n,z+.03)];P,nn,i=surf.colle(P,.0042);P=lissage(P,np.array([[j,j+1,j+1,j] for j in range(n-1)]),4,.5,np.r_[0,np.ones(n-1)]);q=surf.w[i];q=np.repeat(q.mean(0)[None],n,0)*.6+.4*lissage(q,np.array([[j,j+1,j+1,j] for j in range(n-1)]),10,.6);V,F=tube(P,.0027*np.r_[np.ones(n-3),.9,.9,.9],8);T.met(V,F,np.r_[np.repeat(q,8,0),q[[0,-1]]],.5);d=un(P[-1]-P[-3]);V,F=tube([P[-1]-d*.004,P[-1]+d*.0155],.0032,10);M.met(V,F,q[-1],.5);a=np.linspace(0,2*np.pi,18);R_=repere(d,nn[0]);V,F=tube(P[0]+(np.c_[np.cos(a),np.sin(a),0*a]*.0058)@R_.T,.0016,6,False);M.met(V,F,q[0],.5)
    T.pose(s,'cordons',po);M.pose(s,'ferrets',po)
# --- assemblage
def levre(V,F,Wv,ep=.0035,fond=.014):   # épaisseur du tissu aux ouvertures
    F=np.asarray(F);e=aretes(F);k=np.sort(e,1);u,inv,c=np.unique(k,axis=0,return_inverse=True,return_counts=True);b=e[c[inv.ravel()]==1];b=b[b[:,0]!=b[:,1]];bi=np.unique(b);n=normales(V,F);est=np.zeros(len(V),bool);est[bi]=True;s_=np.zeros_like(V);a=np.zeros(len(V));x=u[:,0],u[:,1]
    for p,q in(x,x[::-1]):m=est[p]&~est[q];np.add.at(s_,p[m],V[q[m]]);np.add.at(a,p[m],1)
    d=un(s_[bi]/np.maximum(a[bi],1)[:,None]-V[bi]);d[a[bi]==0]=0;n0=len(V);m=len(bi);ix=np.full(n0,-1);ix[bi]=np.arange(m);V2=np.concatenate([V,V[bi]-n[bi]*ep*.6-d*ep*.35,V[bi]-n[bi]*ep+d*ep,V[bi]-n[bi]*ep+d*fond]);W2=np.concatenate([Wv]+[Wv[bi]]*3);N=[];A,B_=ix[b[:,0]],ix[b[:,1]];N.append(np.stack([b[:,1],b[:,0],n0+A,n0+B_],1))
    for j in(0,1):N.append(np.stack([n0+j*m+B_,n0+j*m+A,n0+(j+1)*m+A,n0+(j+1)*m+B_],1))
    return V2,np.concatenate([F]+N),W2,bi
def prolonge(U,bi,n=3):return np.concatenate([U]+[U[bi]]*n)
def empiece(V,N_,Wv,R0,axe,sens,masque,poly,nu=36,nv=36,ep=.007,mou=.018,ouvert=None):   # pièce cousue (poche, renfort) : poly(u,v)->(a,b) dans le plan perpendiculaire à l'axe
    from scipy.interpolate import LinearNDInterpolator as I
    ax=[k for k in(0,1,2) if k!=axe];m=masque&(N_[:,axe]*sens>.12);Q=R0[m][:,ax];u,v=np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nv),indexing='ij');a,b=poly(u,v);P=np.stack([a,b],-1).reshape(-1,2);f=I(Q,np.c_[V[m],N_[m]]);o=f(P);kd=cKDTree(Q);d,i=kd.query(P,4);bad=np.isnan(o[:,0]);o[bad]=np.c_[V[m],N_[m]][i[bad,0]];w=Wv[m][i].mean(1);g_=P.reshape(nu,nv,2);du=np.r_[0,np.cumsum(np.linalg.norm(np.diff(g_[:,nv//2],axis=0),axis=1))];dv=np.r_[0,np.cumsum(np.linalg.norm(np.diff(g_[nu//2],axis=0),axis=1))];e=np.minimum(np.minimum(du,du[-1]-du)[:,None],np.minimum(dv,dv[-1]-dv)[None]);h=.0012+ep*(1-np.exp(-(e/mou)**2));X=(o[:,:3]+un(o[:,3:])*h.reshape(-1,1)).reshape(nu,nv,3);F=np.array(grille(nu,nv,False));X=X.reshape(-1,3);q=X[F];s_=np.einsum('ni,ni->',np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),un(o[:,3:])[F[:,0]]);F=F if s_>0 else F[:,::-1]
    n0=nu*nv;bo=np.r_[np.arange(nv),np.arange(1,nu)*nv+nv-1,(nu-1)*nv+np.arange(nv-2,-1,-1),np.arange(nu-2,0,-1)*nv];X2=np.concatenate([X,o[bo,:3]-un(o[bo,3:])*.002]);k=len(bo);R_=np.array([[bo[j],bo[(j+1)%k],n0+(j+1)%k,n0+j] for j in range(k)]);return X2,np.concatenate([F,R_]),np.concatenate([w,w[bo]]),np.stack([np.r_[e.ravel(),np.zeros(k)],np.r_[(du[:,None]+dv[None]).ravel(),np.zeros(k)]],1)
def paires(F):return [[[int(a),int(a)] for a in c] for c in F]
def brut_uv(s,item,plus=0.):
    f=__import__('glob').glob(f'{S}/mh/h/data/wardrobe/{item}/*.mhclo')[0];c,R,_=g['mhclo'](f);G,GU,GF=g['obj'](f'{S}/mh/h/data/wardrobe/{item}/'+c['obj_file'][0]);V=s.pos(g['fit'](c,R,s.V));w=np.clip(R[:,3:6],0,None);w/=np.maximum(w.sum(1,keepdims=True),1e-9);I=R[:,:3].astype(int);return V,GU,[q for _,q in GF],sum(W[I[:,k]]*w[:,k:k+1] for k in range(3))
def cache_peau(s,cou=None,poignet=-.035,larg=.115):   # ne garde que la tête, le cou et les mains
    P=s.P;cou=s.h['neck01'][1]-.085 if cou is None else cou;se=un(s.h['wrist.L']-s.h['lowerarm01.L']);al=(np.c_[np.abs(P[:,0]),P[:,1:]]-s.h['wrist.L'])@se;main=(al>poignet)&(np.abs(P[:,0])>.30);h=~((P[:,1]>cou)&(np.abs(P[:,0])<larg)|main);h[13380:]=False;return h
def par_dessus(s,V,F,item,jeu=.0045,haut=.075):   # repousse l'ourlet hors de la chaussure
    A,_,Fs,_=brut_uv(s,item);Fq=np.array([[c[j%len(c)][0] for j in range(4)] for c in Fs]);N=normales(A,Fq);ce=A[:,:]*0;cot=np.sign(A[:,0]);ax=s.h['foot.L']*1.;ax=np.c_[cot*ax[0],A[:,1],np.full(len(A),ax[2]-.01)];S_=((N*(A-ax)).sum(1)>0);ext=S_|(A[:,1]<.03);A,N=A[ext],N[ext];kd=cKDTree(A);zone=V[:,1]<A[:,1].max()+haut
    V=V.copy();D0=np.zeros(len(V))
    for _ in range(5):
        i=np.where(zone)[0];d,k=kd.query(V[i],6);w=1/np.maximum(d,1e-4)**2;w/=w.sum(1,keepdims=True);n=un((N[k]*w[...,None]).sum(1));q=(A[k]*w[...,None]).sum(1);h=((V[i]-q)*n).sum(1);pr=(d[:,0]<.05);m=np.clip(jeu-h,0,.03)*pr;V[i]+=n*m[:,None]*.8;L=lissage(V,F,1,.5);V[i]=V[i]*.6+L[i]*.4
    return V
def assemble_noe(s):
    po=pose(s);V,F,w,X,R0=cache(s,'haut');bas=R0[:,1].min();W0=w;tr_=np.abs(R0[:,0])<.26
    _,Fb,_,Xb,_=cache(s,'bas');kb=cKDTree(Xb);nb_=normales(Xb,Fb);mb=(np.clip((bas+.082-R0[:,1])/.030,0,1)*tr_)[:,None];mb=mb*mb*(3-2*mb);Xr=lbs(R0,w,po);X=X*(1-mb)+Xr*mb
    for _ in range(4):   # bord-côte de la taille : propre, posé sur le pantalon
        d_,i=kb.query(X,6);h=((X[:,None]-Xb[i])*nb_[i]).sum(2).min(1);dr=un(nb_[i].mean(1)*[1,.15,1]);X=X+dr*(np.clip(np.where(R0[:,1]<bas+.014,.0025,.006)-h,0,.03)*(d_[:,0]<.06)*np.clip(mb[:,0]*1.6,0,1))[:,None];X=X*(1-mb*.5)+lissage(X,F,2,.5)*mb*.5
    me_=(np.clip((.085-np.abs(R0[:,0]))/.05,0,1)*np.clip((R0[:,1]-1.16)/.06,0,1)*np.clip((1.47-R0[:,1])/.03,0,1)*(R0[:,2]>.02))[:,None]
    for _ in range(6):X=X*(1-me_)+lissage(X,F,10,.5)*me_   # milieu de la poitrine sans pincement
    V=lbs(X,w,po,True);sew=un(s.h['wrist.L']-s.h['lowerarm01.L']);alw=(np.c_[np.abs(R0[:,0]),R0[:,1:]]-s.h['wrist.L'])@sew;mo=np.maximum(np.clip((bas+.040-R0[:,1])/.02,0,1)*(np.abs(R0[:,0])<.26),np.clip((alw+.035)/.02,0,1)*(np.abs(R0[:,0])>.3))[:,None];V=V*(1-mo)+lissage(V,F,10,.5)*mo;n=normales(V,F)   # ourlets réguliers
    sb_=lambda x,a,b:np.clip((x-a)/(b-a),0,1);mp=sb_(.175-np.abs(R0[:,0]),0,.03)*sb_(R0[:,1],bas+.045,bas+.07)*sb_(bas+.29-R0[:,1],0,.04)*(R0[:,2]>.0);Vl=lissage(V,F,14,.6);V=V+((Vl-normales(Vl,F)*.005)-V)*mp[:,None];n=normales(Vl,F)   # sous la poche, le tissu est plus lisse
    # bords-côtes : abscisse le long de l'anneau
    b=w[:,[names.index(x) for x in names if 'arm' in x or 'wrist' in x]].sum(1)>.5;se=un(s.h['wrist.L']-s.h['lowerarm01.L']);Ra=np.c_[np.abs(R0[:,0]),R0[:,1:]]-s.h['wrist.L'];al=Ra@se;e1=un(np.cross(se,[0,1,.2]));e2=np.cross(se,e1);ser=np.where(b,np.clip((al+.055)/.008,0,1),np.clip((bas+.058-R0[:,1])/.008,0,1));arc=np.where(b,np.arctan2(Ra@e1,Ra@e2)*.033,np.arctan2(R0[:,0],R0[:,2])*.165);U=np.stack([arc,ser],1)
    V2,F2,w2,bi=levre(V,F,w);U2=prolonge(U,bi);Fc=F2;uc=U2[Fc].copy();m=np.ptp(uc[:,:,0],axis=1)>.08;uc[m,:,0]=np.where(uc[m,:,0]<0,uc[m,:,0]+np.where(np.abs(uc[m,:,0]).max(1,keepdims=True)>.2,2*np.pi*.165,2*np.pi*.033),uc[m,:,0]);idx=np.arange(Fc.size).reshape(-1,4);s.maille('haut',V2,uc.reshape(-1,2),[[[int(a),int(k)] for a,k in zip(c,d)] for c,d in zip(Fc,idx)],w2)
    hw=lambda y:np.interp(y,[0,1],[.140,.092]);P_,F_,w_,U_=empiece(V,n,w,R0,2,1,~b,lambda u,v:((u*2-1)*np.interp(v,[0,.30,1],[.145,.145,.088]),bas+.092+.165*v),44,38,.010,.022);s.maille('poche',P_,U_,paires(F_),w_)
    hb=V[~b][:,1].min()+.085   # le pantalon s'arrête juste au-dessus du bord du sweat
    V,F,w,X,_=cache(s,'capuche');V=lissage(V,F,4,.5);m=np.clip((np.arange(len(V))%44-33)/6,0,1)[:,None];V=V*(1-m)+lissage(V,F,22,.5)*m;V2,F2,w2,bi=levre(V,F,w,.007,.022);s.maille('capuche',V2,np.zeros((len(V2),2)),paires(F2),w2)
    V,F,w,Xb,R0=cache(s,'bas');F=F[~(V[F][:,:,1]>hb).all(1)];F=F[(R0[F][:,:,1]>R0[F[:,0]][:,1].min()+.062).all(1)];V=par_dessus(s,V,F,'shoes/shoes04');V2,F2,w2,bi=levre(V,F,w);s.maille('bas',V2,np.zeros((len(V2),2)),paires(F2),w2);n=normales(V,F);ge=s.h['lowerleg01.L'];T_=Tas();q=[]
    for sg in(1,-1):
        ma=R0[:,0]*sg>.02;zc=s.h['upperleg02.L'][2]-.005;y0=ge[1]+.075
        for (za,zb,ya,yb,ep) in((-.062,.062,y0,y0+.175,.014),(-.066,.066,y0+.135,y0+.200,.019)):q.append(empiece(V,n,w,R0,0,sg,ma,lambda u,v:(ya+(yb-ya)*v,zc+za+(zb-za)*u)if 1 else 0,26,26,ep,.016))   # poche cargo + rabat
        q.append(empiece(V,n,w,R0,2,1,ma,lambda u,v:(sg*(ge[0]+.004)+(u-.5)*.125,ge[1]-.11+.21*v),26,30,.005,.016))   # renfort de genou
    of=0;VV,FF,WW,UU=[],[],[],[]
    for a,f,w_,u_ in q:VV.append(a);FF.append(f+of);of+=len(a);WW.append(w_);UU.append(u_)
    s.maille('renforts',np.concatenate(VV),np.concatenate(UU),paires(np.concatenate(FF)),np.concatenate(WW))
    V,U,F,w=brut_uv(s,'shoes/shoes04');s.maille('chaussures',V,U,F,w)
    Vh,Fh,wh,Xh,_=cache(s,'haut');su=Surface(Xh,Fh,wh);sac(s,su,po);cordons(s,su,po)
    return cache_peau(s)
# --- Victor et les veilleurs
def bord(V,F):e=np.sort(aretes(F),1);u,c=np.unique(e,axis=0,return_counts=True);b=np.zeros(len(V),bool);b[u[c==1].ravel()]=True;return b
def s_sous(s):   # haut ajusté, sous le manteau ou l'armure légère
    V,F,w=brut(s,'top/toigo_fisherman_sweater');V,F,w=divise(V,F,w,1);n=normales(V,F);b=w[:,[names.index(x) for x in names if 'arm' in x or 'wrist' in x]].sum(1);bas=V[:,1].min();se=un(s.h['wrist.L']-s.h['lowerarm01.L']);al=(np.c_[np.abs(V[:,0]),V[:,1:]]-s.h['wrist.L'])@se;serre=np.maximum(np.clip((al+.05)/.012,0,1)*(b>.5),np.clip((bas+.045-V[:,1])/.012,0,1)*(b<.5));V=V+n*(.006*(1-serre))[:,None];fixe=(bord(V,F)&(V[:,1]>s.h['neck01'][1]-.13)).astype(float);return simule(s,'haut',V,F,w,serre=serre,fixe=fixe,images=34,agrandi=.045,resserre=.10)
def s_manteau(s):
    V,F,w=brut(s,'top/male_crude_labcoat');V,F,w=divise(V,F,w,1);bo=bord(V,F);n=normales(V,F);y=s.h['upperleg01.L'][1];q=np.clip((y+.02-V[:,1])/.10,0,1);w=w*(1-q)[:,None]+lissage(w,F,60,.7)*q[:,None];w/=w.sum(1,keepdims=True);V=V+n*.012;X=[cache(s,k) for k in('haut','bas')];haut=V[:,1]>s.h['neck01'][1]-.075;return simule(s,'manteau',V,F,w,obst=[(x[3],x[1]) for x in X],fixe=haut.astype(float),images=46,agrandi=.045,pli=1.5,masse=.45,epais=.004,tension=22,raffine=1)
def s_cape(s,larg=.46,longu=.98,dec=0.):   # cape : rectangle qui pend des épaules
    V,F,w,X,_=cache(s,'haut');po=pose(s);nu,nv=56,90;ep=s.h['upperarm01.L'];u=np.linspace(-1,1,nu);v=np.linspace(0,1,nv);yc=s.h['neck01'][1]-.075;P=np.array([[a*(larg/2)*(.80+.45*b)+dec,yc-.035*abs(a)**2-b*longu,-.125-.07*b-.02*np.cos(a*9)*b] for a in u for b in v]);su=Surface(X,F,w);top=np.repeat(v[None]<.07,nu,0).ravel();Q,nn,i=su.colle(P,.020);h=((P-X[i])*nn).sum(1);P=np.where((h<.02)[:,None]|top[:,None],Q,P);wv=np.repeat(os_(spine01=.8,spine02=.2)[None],len(P),0);b=np.tile(v,nu)[:,None];wl=os_(spine03=.4,pelvis_L=.3,pelvis_R=.3)[None];wv=wv*(1-b*.8)+wl*b*.8;F2=np.array(grille(nu,nv,False));R=lbs(P,wv,po,True);return simule(s,'cape',R,F2,wv,repos=R*[1.55,1,1],obst=[(X,F),(cache(s,'bas')[3],cache(s,'bas')[1])],fixe=top.astype(float),images=46,agrandi=.03,pli=1.2,masse=.4,epais=.006)
def manchon(su,A,B_,r,ep,te=(0,1),ang=(-180,180),n=(16,30),ton=.4,evase=0.):   # plaque autour d'un membre, collée à l'habit
    A,B_=np.array(A),np.array(B_);ax=un(B_-A);f=un(np.array([0,0,1.])-ax*ax[2]);c=np.cross(ax,f);a=np.radians(np.linspace(*ang,n[1]));t_=np.linspace(*te,n[0]);P=np.array([A+(B_-A)*t+r*(np.cos(q)*f+np.sin(q)*c) for t in t_ for q in a]);Q,nn,i=su.colle(P,0);d=np.array([A+(B_-A)*t for t in t_ for q in a]);R=un(P-d);ra=((Q-d)*R).sum(1).reshape(n);ra=np.maximum(ra,np.percentile(ra,35));
    for _ in range(4):ra[1:-1]=(ra[:-2]+2*ra[1:-1]+ra[2:])/4;ra[:,1:-1]=(ra[:,:-2]+2*ra[:,1:-1]+ra[:,2:])/4
    u=np.linspace(0,1,n[0])[:,None];ou=(ra+ep+evase*(2*u-1)**2);V=(d+R*ou.reshape(-1,1));V2=(d+R*(ou-ep*.8).reshape(-1,1));F=np.array(grille(n[0],n[1],False));N_=n[0]*n[1];nv=n[1];bo=np.r_[np.arange(nv),np.arange(1,n[0])*nv+nv-1,(n[0]-1)*nv+np.arange(nv-2,-1,-1),np.arange(n[0]-2,0,-1)*nv];k=len(bo);q=V[F];s_=np.einsum('ni,ni->',np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),R[F[:,0]]);F=F if s_>0 else F[:,::-1];br=np.array([[bo[j],bo[(j+1)%k],N_+bo[(j+1)%k],N_+bo[j]] for j in range(k)]);br=br if s_<0 else br[:,::-1];w=su.w[i];g_=np.linalg.norm(np.diff(V.reshape(*n,3),axis=1),axis=2).mean(1,keepdims=True)*np.minimum(np.arange(nv),nv-1-np.arange(nv))[None];g2=np.linalg.norm(B_-A)*(te[1]-te[0])/(n[0]-1)*np.minimum(np.arange(n[0]),n[0]-1-np.arange(n[0]))[:,None];e=np.minimum(g_,g2).ravel()
    return np.concatenate([V,V2]),np.concatenate([F,br]),np.concatenate([w,w]),np.stack([np.r_[e,np.zeros(N_)],np.full(2*N_,ton)],1)
def colle_tout(s,nom,q,po=None):   # assemble des (V,F,W,U)
    of=0;V,F,Wv,U=[],[],[],[]
    for a,f,w,u in q:V.append(a);F.append(np.asarray(f)+of);of+=len(a);Wv.append(w);U.append(u)
    V,Wv=np.concatenate(V),np.concatenate(Wv);s.maille(nom,lbs(V,Wv,po,True) if po else V,np.concatenate(U),paires(np.concatenate(F)),Wv)
def epauliere(s,sg,su,lames=3,g_=1.):   # coque d'épaule en lames qui se recouvrent (pose bras baissés)
    po=pose(s);i0=names.index('upperarm01.'+('L' if sg>0 else 'R'));c=po[0][i0]@s.h['upperarm01.'+('L' if sg>0 else 'R')]+po[1][i0];cw=os_(**{'shoulder01_'+('L' if sg>0 else 'R'):.45,'upperarm01_'+('L' if sg>0 else 'R'):.55});o=[]
    for k in range(lames):
        n,m=12,30;t=np.linspace(0,1,n);a=np.radians(np.linspace(-112,112,m));e0,e1=np.radians((62-k*26,14-k*26));el=e0+(e1-e0)*t;r=.088*g_*(1+.05*k);P=np.array([[sg*(np.cos(x)*np.cos(y)*.92+.10),np.sin(x)*1.05,np.cos(x)*np.sin(y)*1.02] for x in el for y in a])*r+c+[sg*.006,-.012,0];Q,nn,i=su.colle(P,.010+.004*(lames-k));h=((P-su.V[i])*nn).sum(1);P=np.where((h<.010+.004*(lames-k))[:,None],Q,P);F=np.array(grille(n,m,False));N_=n*m;R=un(P-c);P2=P-R*.005;q=P[F];s_=np.einsum('ni,ni->',np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),R[F[:,0]]);F=F if s_>0 else F[:,::-1];bo=np.r_[np.arange(m),np.arange(1,n)*m+m-1,(n-1)*m+np.arange(m-2,-1,-1),np.arange(n-2,0,-1)*m];K=len(bo);br=np.array([[bo[j],bo[(j+1)%K],N_+bo[(j+1)%K],N_+bo[j]] for j in range(K)]);e=np.minimum(np.minimum(np.arange(n),n-1-np.arange(n))[:,None]*.006,np.minimum(np.arange(m),m-1-np.arange(m))[None]*.011).ravel();o.append((np.concatenate([P,P2]),np.concatenate([F,br]),np.repeat(cw[None],2*N_,0),np.stack([np.r_[e,np.zeros(N_)],np.full(2*N_,.4)],1)))
    return o
def ceinture(su,y,la,ep,d=.004,tilt=0.,z=0.,x=0.,rx=.20,rz=.15):   # sangle fermée autour du corps
    a=np.linspace(0,2*np.pi,90);P=np.stack([x+rx*np.sin(a),y+tilt*np.sin(a),z+rz*np.cos(a)],1);P,n,i=su.colle(P,d);P[:,1]=y+tilt*np.sin(a);L=np.array([[j,j+1,j+1,j] for j in range(89)]);P=lissage(P,L,6,.5,np.r_[0,np.ones(88),0]);n[:,1]*=.3;n=un(n);V,F=sangle(P,n,la,ep);w=su.w[i].copy();b=[names.index(q) for q in names if 'arm' in q or 'wrist' in q or 'finger' in q];w[:,b]=0;w[:,names.index('spine03')]+=.02;w/=w.sum(1,keepdims=True);return V,F,np.repeat(w,10,0),P,n,w
def plastron(s,V,n,w,R0,dos=False,g_=1.):   # plaques de poitrine, ventre, dos : pièces cousues épaisses
    b=w[:,[names.index(x) for x in names if 'upperarm' in x or 'lowerarm' in x]].sum(1)<.4;y=s.h['spine01'][1];q=[];A=lambda f,ep,nu=30,nv=30:q.append(empiece(V,n,w,R0,2,-1 if dos else 1,b,f,nu,nv,ep,.008))
    for sg in(1,-1):
        A(lambda u,v:(sg*(.005+u*(.128-.030*v)*g_),y-.100+.150*v-.030*u*(1-v)+.012*np.sin(u*3.1)*v),.016)
        A(lambda u,v:(sg*(.100+u*.045)*g_,y-.245+.130*v-.02*u),.010,16,26)
    for k in range(3):A(lambda u,v:((u*2-1)*(.092-.006*k),y-.180-.078*k+.068*v-.016*(1-(u*2-1)**2)*(1-.3*k)),.012,34,18)
    return q
PLQ=None
def assemble_victor(s):
    po=pose(s);V,F,w,Xs,R0=cache(s,'haut');n=normales(V,F);V2,F2,w2,bi=levre(V,F,w);ba=w2[:,[names.index(x) for x in names if 'lowerarm' in x or 'wrist' in x or 'upperarm02' in x]].sum(1)>.5;vu=(np.abs(V2[:,0])<.155)&((V2[:,2]>s.h['neck01'][2]-.01)|(V2[:,1]>s.h['neck01'][1]-.06));s.maille('haut',V2,np.zeros((len(V2),2)),paires(F2[vu[F2].all(1)]),w2);colle_tout(s,'plaques',plastron(s,V,n,w,R0));V,F,w,Xb,Rb=cache(s,'bas');F=F[(Rb[F][:,:,1]>Rb[F[:,0]][:,1].min()+.062).all(1)];V=par_dessus(s,V,F,'shoes/shoes04');V2,F2,w2,bi=levre(V,F,w);s.maille('bas',V2,np.zeros((len(V2),2)),paires(F2),w2)
    V,F,w,Xm,Rm=cache(s,'manteau');SA=Tas();ME=Tas();Xm=lissage(Xm,F,1,.3);yh=s.h['upperleg01.L'][1];tr=w[:,[names.index(x) for x in names if 'arm' in x or 'wrist' in x]].sum(1)<.5
    bq=np.clip((yh+.03-Xm[:,1])/.10,0,1)*(Xm[:,2]>0);ys=np.linspace(Xm[:,1].min(),yh+.05,24);ga=np.array([min([.12]+list(np.abs(Xm[(np.abs(Xm[:,1]-y)<.03)&(Xm[:,2]>.03)&tr][:,0]))) for y in ys]);gv=np.interp(Xm[:,1],ys,np.convolve(np.pad(ga,2,'edge'),np.ones(5)/5,'valid'));ax_=np.abs(Xm[:,0]);Xm[:,0]-=np.sign(Xm[:,0])*np.maximum(0,gv-.004)*np.clip(1-(ax_-gv)/.13,0,1)*bq   # les pans se rejoignent devant
    ra=np.zeros(len(names));ra[names.index('spine05')]=1;q_=(.52*np.clip((yh+.06-Xm[:,1])/.22,0,1))[:,None];w=w*(1-q_)+ra*q_   # le bas du manteau pend : il suit les jambes à moitié seulement
    a,f,w_,P,nn,wb=ceinture(Surface(Xm,F,w,tr),yh+.085,.050,.005,.005);_,i=cKDTree(P).query(Xm);h=((Xm-P[i])*nn[i]).sum(1);k=np.clip(1-(np.abs(Xm[:,1]-yh-.085)-.026)/.045,0,1);k=k*k*(3-2*k)*tr*(np.linalg.norm(Xm-P[i],axis=1)<.09);Xm=Xm-nn[i]*(np.maximum(0,h+.004)*k)[:,None];zo=np.where((np.abs(Xm[:,1]-yh-.04)<.11)&tr)[0];hs,fs,_s=[cache(s,'haut')[i_] for i_ in(3,1,2)];Xo=np.concatenate([hs,Xb]);No=np.concatenate([normales(hs,fs),normales(Xb,cache(s,'bas')[1])]);d_,i=cKDTree(Xo).query(Xm[zo],5);h=((Xm[zo][:,None]-Xo[i])*No[i]).sum(2).min(1);m=un(No[i].mean(1));Xm[zo]+=m*(np.clip(.006-h,0,.03)*(d_[:,0]<.04))[:,None];V=lbs(Xm,w,po,True)   # le manteau est serré sous la ceinture
    V2,F2,w2,bi=levre(V,F,w,.004,.012);s.maille('manteau',V2,np.zeros((len(V2),2)),paires(F2),w2);n=normales(V,F);br=w[:,[names.index(x) for x in names if 'arm' in x or 'wrist' in x]].sum(1);q=[];y=s.h['spine01'][1];yh=s.h['upperleg01.L'][1];sh=s.h['upperarm01.L']
    for sg in(1,-1):
        m=(Rm[:,0]*sg>0)&(br<.3);q+=[empiece(V,n,w,Rm,2,1,m,lambda u,v:(sg*(.085+u*.10),y-.045+.090*v),30,24,.006,.012),empiece(V,n,w,Rm,2,1,m,lambda u,v:(sg*(.080+u*.110),y+.030+.030*v-.012*u),30,12,.010,.008)]
        q.append(empiece(V,n,w,Rm,1,1,(Rm[:,0]*sg>0)&(Rm[:,1]>sh[1]-.05),lambda u,v:(sg*(sh[0]*.42+u*sh[0]*.66),sh[2]-.030+.045*v),26,14,.006,.008))   # pattes d'épaule
    colle_tout(s,'pieces',q);su=Surface(Xm,F,w);SA.met(a,f,w_,.5);R_=repere((0,1,0),nn[0]);a,f=pave(P[0]+nn[0]*.007,(.064,.056,.008),R_);ME.met(a,f,wb[0],.4);a,f=pave(P[0]+nn[0]*.011,(.040,.030,.006),R_);ME.met(a,f,wb[0],.1)
    for j in(8,-9,13,-14):a,f=coussin(P[j]+nn[j]*.022+[0,-.035,0],(.070,.095,.045),(3.5,3.5),(14,24));a=(a-P[j])@repere((0,1,0),nn[j]).T@np.eye(3)+P[j] if 0 else a;SA.met(a,f,wb[j],.35)
    for sg in(1,-1):   # liseré du manteau
        pass
    an=anneau(Xm,F,Xm[:,1]<9);L=np.array([[j,j+1,j+1,j] for j in range(len(an)-1)]);P=lissage(Xm[an],L,2,.5);a,f=tube(P,.0028,6);SA.met(a,f,np.r_[np.repeat(w[an],6,0),w[an][[0,-1]]],.2)
    SA.pose(s,'cuirs',po);ME.pose(s,'metal',po);V,U,F,w=brut_uv(s,'shoes/shoes04');s.maille('chaussures',V,U,F,w);return cache_peau(s)
def queue(G,Ng,loc,az,ht,r):   # cheveux tirés vers une attache haute
    at=np.array([0,.085,-.085]);t=at-loc;t=un(t-(t*Ng).sum(1,keepdims=True)*Ng);L=np.linalg.norm(at-loc,axis=1)*1.10;return t,L,np.radians(4*np.ones(len(G))),0*L
def meche_queue(s,nom='queue',n=3600,K=12,long=.34):   # la queue de cheval elle-même
    r=np.random.default_rng(8);e=(s.yeux['l'][0]+s.yeux['r'][0])/2;A=e+np.array([0,.092,-.172]);u=np.linspace(0,1,K);ax=courbe([A+[0,-.004,.020],A+[0,.018,-.016],A+[0,-.01,-.055],A+[0,-.10,-.080],A+[.01,-.20,-.078],A+[.02,-long,-.066]],K);o=r.normal(size=(n,2));o/=np.maximum(1,np.linalg.norm(o,axis=1)/2)[:,None];la=np.interp(u,[0,.1,.35,.8,1],[.007,.010,.021,.018,.006]);P=ax[None]+np.stack([o[:,:1]*la,0*la+0*o[:,:1],o[:,1:]*la*.75],-1);gr=(r.random(n)*26).astype(int);P+=(r.normal(size=(26,1,3))*.007*u[None,:,None]**1.5)[gr];P+=np.cumsum(r.normal(size=P.shape),1)*.0004;q=r.uniform(.72,1,(n,1))*u[None]*(K-1);i=np.minimum(q.astype(int),K-2);f=(q-i)[...,None];j=np.arange(n)[:,None];P=P[j,i]*(1-f)+P[j,i+1]*f;s.plus|={nom+'/P':P.astype('f4'),nom+'/R':(.00014*np.interp(u,[0,.6,1],[1,.9,.3])).astype('f4')}
def epee(M,T_,w,c,d,n,l=.98,la=.055,poignee=.26):   # épée dans son fourreau : centre de la garde c, direction de la lame d, normale n
    R_=repere(d,n);V=[];x=np.linspace(0,1,22);lw=la*np.interp(x,[0,.85,1],[1,.78,.12])
    for a,b in zip(x,lw):V+=[[-b/2,a*l,0],[-b*.28,a*l,.010],[0,a*l,.0125],[b*.28,a*l,.010],[b/2,a*l,0],[b*.28,a*l,-.010],[0,a*l,-.0125],[-b*.28,a*l,-.010]]
    T_.met(np.array(V)@R_.T+c,grille(22,8)+[[168,169,170,171],[168,171,172,175],[172,173,174,175]],w,.25);d=un(np.asarray(d,float))
    for y in(.03,.30,.62):V,F=coussin(c+d*(y*l),(la*1.12,.035,.034),(4,4),(8,20));V=(V-c-d*(y*l))@R_.T+c+d*(y*l);M.met(V,F,w,.4)
    V,F=tube([c-R_[:,0]*.105+d*.010,c-R_[:,0]*.05-d*.004,c-d*.006,c+R_[:,0]*.05-d*.004,c+R_[:,0]*.105+d*.010],[.007,.010,.014,.010,.007],10);M.met(V,F,w,.4);y=np.linspace(0,1,40);V,F=tube(c-d*(y*poignee+.01)[:,None],.0125+.0018*np.sin(y*75),12);T_.met(V,F,w,.8);V,F=coussin(c-d*(poignee+.025),(.040,.042,.030),(2.2,2.4),(10,18));M.met(V,F,w,.4)
def assemble_veilleur(s):
    k=int(s.nom[-1]);po=pose(s);hp=lambda n:po[0][names.index(n)]@s.h[n]+po[1][names.index(n)];V,F,w,Xs,R0=cache(s,'haut');n=normales(V,F);V2,F2,w2,bi=levre(V,F,w);s.maille('haut',V2,np.zeros((len(V2),2)),paires(F2),w2);V,F3,wb,Xb,Rb=cache(s,'bas');V2,F2,w2,bi=levre(V,F3,wb);s.maille('bas',V2,np.zeros((len(V2),2)),paires(F2),w2);su=Surface(Xs,F,w);sb=Surface(Xb,F3,wb);V=cache(s,'haut')[0];PL=plastron(s,V,n,w,R0)+plastron(s,V,n,w,R0,True);colle_tout(s,'plaques',PL);Q=[]
    os_m=lambda w_,L,*q_:w_[:,[names.index(x) for x in names if x.endswith('.'+L) and any(a in x for a in q_)]].sum(1)>.5
    for sg,L in((1,'L'),(-1,'R')):
        Q+=epauliere(s,sg,Surface(Xs,F,w),(3,2,1)[k],(1.12,.92,.98)[k]);su=Surface(Xs,F,w,os_m(w,L,'arm','wrist'));sb=Surface(Xb,F3,wb,os_m(wb,L,'leg','foot'));co,po_=hp('lowerarm01.'+L),hp('wrist.'+L);Q.append(manchon(su,co,po_,.06,.008,(.30,.92),(-150,150),(18,34),.4,.004));Q.append(manchon(su,co,po_,.07,.014,(.24,.42),(-120,120),(8,30),.4,.002));ge,ch=hp('lowerleg01.'+L),hp('foot.'+L);Q.append(manchon(sb,ge,ch,.09,.008,(.10,.74),(-125,125),(20,32),.4,.004));Q.append(manchon(sb,ge+(ge-ch)*.16,ch,.09,.018,(.0,.22),(-85,85),(10,26),.4,.0))
    su=Surface(Xs,F,w);colle_tout(s,'armure',Q,po);SA=Tas();ME=Tas();yh=s.h['upperleg01.L'][1];deux=Surface(np.concatenate([Xs,Xb]),np.concatenate([F,F3+len(Xs)]),np.concatenate([w,wb]));bt=os_(spine01=.55,spine02=.45)
    a,f,w_,P,nn,wc=ceinture(deux,yh+.045,.052,.006,.006);SA.met(a,f,w_,.25);R_=repere((0,1,0),nn[0]);a,f=pave(P[0]+nn[0]*.008,(.070,.060,.010),R_);ME.met(a,f,wc[0],.4)
    for j in((20,30,-21,-31),(24,-25,40),(-22,-30,34,44))[k]:
        a,f=coussin((0,0,0),(.080,.100,.042),(3.6,3.6),(16,28));a=a@repere((0,1,0),nn[j]).T+P[j]+nn[j]*.026+[0,-.040,0];SA.met(a,f,wc[j],.45);a,f=pave(P[j]+nn[j]*.050+[0,-.022,0],(.022,.016,.005),repere((0,1,0),nn[j]));ME.met(a,f,wc[j],.4)
    def travers(x0,x1,la=.036):   # baudrier en travers du torse, devant et dos
        y1,y0=s.h['neck01'][1]-.085,yh+.10
        for z in(1,-1):C=courbe([(x0,y1+.02,0),(x0*.75,y1-.03,z*.10),(0,(y1+y0)/2,z*.17),(x1*.85,y0+.02,z*.13),(x1,y0,0)],60);C,nn_,i=su.colle(C,.016);C=lissage(C,np.array([[j,j+1,j+1,j] for j in range(59)]),6,.5,np.r_[0,np.ones(58),0]);b_=[names.index(q) for q in names if 'arm' in q];q=su.w[i].copy();q[:,b_]=0;q[:,names.index('spine02')]+=.02;q/=q.sum(1,keepdims=True);a,f=sangle(C,nn_,la,.005);SA.met(a,f,np.repeat(q,10,0),.25);a,f=pave(C[20]+nn_[20]*.006,(la*1.3,.030,.008),repere(C[21]-C[20],nn_[20]));ME.met(a,f,q[20],.4)
    dos=s.h['spine01'][1];zd=Xs[(np.abs(Xs[:,0])<.05)&(np.abs(Xs[:,1]-dos)<.06)][:,2].min()
    if k==0:travers(.115,-.165);epee(ME,SA,bt,np.array([.155,dos+.165,zd-.060]),(-.36,-1,-.02),(0,0,-1),1.02,.075,.30)
    if k==1:
        travers(-.10,.145);travers(.10,-.145)
        for sg in(1,-1):epee(ME,SA,bt,np.array([sg*.120,dos+.13,zd-.045-.012*sg]),(-sg*.55,-1,-.03),(0,0,-1),.60,.036,.17)
    if k==2:   # lance dans le dos
        travers(.11,-.15);d=un(np.array([-.30,-1,0]));c=np.array([.235,dos+.56,zd-.050]);V,F=tube(c+d*np.linspace(0,1.75,40)[:,None],.0125,12);SA.met(V,F,bt,.8);y=np.linspace(0,1,24);V=[];l=.34
        R_=repere(d,(0,0,-1))
        for a in y:b=.036*np.interp(a,[0,.12,.25,1],[.5,1,.9,.03]);V+=[[-b,a*l,0],[0,a*l,.008],[b,a*l,0],[0,a*l,-.008]]
        ME.met(np.array(V)*[1,-1,1]@R_.T+c,grille(24,4),bt,.55)
        for a in(.0,.06):V,F=tube([c+d*(a),c+d*(a+.028)],.019,14);ME.met(V,F,bt,.4)
    SA.pose(s,'cuirs',po);ME.pose(s,'metal',po)
    if k==0:V,F,w,X,_=cache(s,'cape');V2,F2,w2,bi=levre(V,F,w,.004,.01);s.maille('cape',V2,np.zeros((len(V2),2)),paires(F2),w2)
    if k==2:V,F,w,X,_=cache(s,'capuchon');V2,F2,w2,bi=levre(V,F,w,.004,.015);s.maille('capuche',V2,np.zeros((len(V2),2)),paires(F2),w2)
    V,U,F,w=brut_uv(s,'shoes/toigo_ankle_boots_male' if k!=1 else 'shoes/toigo_ankle_boots_female');s.maille('chaussures',V,U,F,w);return cache_peau(s)
def s_capuchon(s):   # capuche relevée avec petite pèlerine
    V,F,w,X,_=cache(s,'haut');po=pose(s);e=(s.yeux['l'][0]+s.yeux['r'][0])/2;c=e+np.array([0,.022,-.085]);nu,nv=70,64;V=[];cou=s.h['neck01'][1]
    for i,a in enumerate(np.linspace(-1,1,nu)):   # a : d'un bord du visage à l'autre, en passant par l'arrière ; b : du sommet à la pèlerine
        for b in np.linspace(0,1,nv):
            if b<.55:
                t=b/.55;el=np.pi/2*(1-t*1.18);az=np.pi+a*np.radians(128);r=np.array([.108,.138,.128]);p=c+np.array([np.sin(az)*np.cos(el),np.sin(el),np.cos(az)*np.cos(el)])*r;p[2]-=.030*np.cos(a*1.5)*(1-t)**2*0+.022*(1-abs(a))*np.sin(t*np.pi)
                if t<.30:p[2]+=(.30-t)/.30*.060*abs(a)**2
            else:
                t=(b-.55)/.45;az=np.pi+a*np.radians(128+26*min(1,t*3));r0=.100+.155*t**.8;p=np.array([np.sin(az)*r0*1.12,cou+.045-.165*t**1.25,np.cos(az)*r0*.86-.030])
            V.append(p)
    V=np.array(V);su=Surface(X,F,w);P,nn,i=su.colle(V,.012);h=((V-X[i])*nn).sum(1);V=np.where((h<.012)[:,None]&(V[:,1]<cou+.03)[:,None],P,V);t=np.clip((cou+.07-V[:,1])/.12,0,1)[:,None];wv=os_(head=1)[None]*(1-t)+os_(spine01=.9,neck01=.1)[None]*t;F2=np.array(grille(nu,nv,False));b=np.tile(np.linspace(0,1,nv),nu);return simule(s,'capuchon',lbs(V,wv,po,True),F2,wv,obst=[(X,F)],fixe=(b<.10).astype(float)*1.,images=30,agrandi=.04,pli=1.2,epais=.005,corps=True)
PEAUX['h-victor']=dict(peau='young_caucasian_male',mele=('middleage_caucasian_male',.35),sat=.92,teinte=(.99,.96,.94),cernes=.15,rouge=.8,levre=(1.18,.86,.80),cheveux=(.085,.055,.036),crane=.75,barbe=.55,grains=[(.040,-.072,.0009)])
COIFFES['h-victor']=dict(coiffe=arriere,plaque=.45,guides=760,n=14500,K=10,epais=.012,ondule=.022,tremble=.014,meche=.80,profil=.8,frise=.00020,rayon=.00011,court=.82,fous=.015,graine=5)
SOURCILS={'h-victor':dict(epais=1.12,haut=.0175,gros=1.05)};ASS={'h-noe':assemble_noe,'h-victor':assemble_victor}|{f'h-veilleur{k}':assemble_veilleur for k in(0,1,2)}
PEAUX['h-veilleur0']=dict(peau='young_african_male',cheveux=(.018,.015,.013),crane=.9);PEAUX['h-veilleur1']=dict(peau='young_caucasian_female2',cheveux=(.10,.045,.022),crane=.85)
COIFFES['h-veilleur1']=dict(coiffe=queue,vers=np.array([0,.085,-.087]),guides=500,n=9000,K=8,epais=.004,ondule=.01,tremble=.008,meche=.7,profil=1.1,frise=.00012,rayon=.00012,court=.9,fous=.01);COIFFES['h-veilleur0']=dict(coiffe=lambda G,Ng,loc,az,ht,r:(bataille(G,Ng,loc,az,ht,r)[0],np.full(len(G),.010),np.radians(np.full(len(G),35.)),.0*ht),guides=900,n=9000,K=4,epais=.003,meche=.1,rayon=.00014)
def fabrique(n):
    s=Perso(n);c=ASS[n](s) if n in ASS and '-t' not in ETAPES else None;tete(s,c);yeux(s)
    if n in COIFFES:cheveux(s,COIFFES[n])
    if n=='h-veilleur1':meche_queue(s)
    sourcils(s,SOURCILS.get(n,{}))
    if (PEAUX.get(n) or {}).get('barbe'):barbe_poils(s,2600,.0026)
    s.ecrit()
    if PEAUX.get(n) and '-p' not in ETAPES:peau(s,PEAUX[n])
if __name__=='__main__':
    for n in [x for x in ETAPES if x[0]!='-']:
        if ':' in n:n,q=n.split(':');s=Perso(n);[globals()['s_'+k](s) for k in q.split(',')]
        else:fabrique(n)
