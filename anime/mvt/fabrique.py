# Fabrique les extraits de mvt/ à partir des fichiers bruts CMU (120 images/s), qui ne sont pas dans ce dépôt.
# python fabrique.py DOSSIER_DES_BRUTS [noms]   -> mvt/NOM.bvh : squelette réduit à 21 os, mis aux mesures exactes de perso/noe.npz (en mètres), 60 images/s.
import sys,os,math,numpy as np
ICI=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,ICI+'..')
from gestes import *
from mouv import CARTE
ACT=Acteur(D+'perso/noe.npz');h=lambda n:ACT.h[ACT.i[n]]
# --- squelette réduit : (nom BVH, parent, os de MakeHuman qui sert de pivot)
OS=[('Hips',None,'root'),('LowerBack','Hips','spine05'),('Spine','LowerBack','spine03'),('Spine1','Spine','spine02'),('Neck','Spine1','neck01'),('Neck1','Neck','neck02'),('Head','Neck1','neck03')]
for K,k in(('Left','.L'),('Right','.R')):OS+=[(K+'Shoulder','Spine1','clavicle'+k),(K+'Arm',K+'Shoulder','upperarm01'+k),(K+'ForeArm',K+'Arm','lowerarm01'+k),(K+'Hand',K+'ForeArm','wrist'+k),(K+'UpLeg','Hips','upperleg01'+k),(K+'Leg',K+'UpLeg','lowerleg01'+k),(K+'Foot',K+'Leg','foot'+k)]
NO=[o[0] for o in OS];I={n:i for i,n in enumerate(NO)};PA=[-1 if o[1] is None else I[o[1]] for o in OS];H=np.array([h(o[2]) for o in OS]);OFF=[H[j]-H[PA[j]] if PA[j]>=0 else np.zeros(3) for j in range(len(OS))]
def descend(j):
    o=[]
    for i in range(len(OS)):
        k=i
        while k>=0 and k!=j:k=PA[k]
        if k==j:o.append(i)
    return o
DESC={n:descend(i) for i,n in enumerate(NO)}
uni=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
mv_=lambda R,v:np.einsum('...ij,...j->...i',R,v)
def vb(a,b):   # rotations les plus courtes (tableaux)
    a,b=uni(a),uni(b);x=np.cross(a,b);s=np.linalg.norm(x,axis=-1);c=(a*b).sum(-1);return rot(np.where(s[...,None]>1e-7,x,[1,0,0]),np.arctan2(s,c))
def passe_bas(V,f,ips):   # lissage gaussien (fréquence de coupure f)
    s=ips/(2*math.pi*f);n=int(4*s)+1;k=np.exp(-.5*(np.arange(-n,n+1)/s)**2);k/=k.sum();W=np.concatenate([2*V[:1]-V[n:0:-1] if len(V)>n else np.repeat(V[:1],n,0),V,2*V[-1:]-V[-2:-n-2:-1] if len(V)>n else np.repeat(V[-1:],n,0)]);F=W.reshape(len(W),-1);return np.stack([np.convolve(F[:,i],k,'valid') for i in range(F.shape[1])],1).reshape(V.shape)
def mel(A,B,k):   # mélange au cours du temps, sans jamais changer de côté en route (même quand A et B sont presque opposées)
    k=np.broadcast_to(np.asarray(k,float),(len(A),));q=suite(quat(np.swapaxes(A,-1,-2)@B));q=q*(1 if q[k.argmax(),0]>=0 else -1);a=2*np.arctan2(np.linalg.norm(q[:,1:],axis=1),q[:,0]);return A@rot(uni(q[:,1:]+1e-12),a*k)
PIEDS={K:np.array([[h('foot'+k)[0],0,-.050],[h('foot'+k)[0],0,.165],[h('foot'+k)[0]*.95,.006,.222]])-h('foot'+k) for K,k in(('Left','.L'),('Right','.R'))}   # talon, avant-pied, pointe
MAIN={}
for K,k in(('Left','.L'),('Right','.R')):
    a=uni(h('finger2-1'+k)-h('finger5-1'+k));d=uni(h('finger3-1'+k)-h('wrist'+k));d=uni(d-a*(a@d));n=np.cross(a,d);n=n*np.sign(n@(h('finger1-3'+k)-h('wrist'+k)));MAIN[K]=(a,d,n)   # axe des articulations (petit doigt -> index), direction de la main, paume
# la lame sort du côté de l'index, penchée de 20° vers l'avant de la main ; centre de la poignée dans la paume (voir gestes.prise)
from gestes import INCL,paume
LAME={K:math.cos(INCL)*MAIN[K][0]+math.sin(INCL)*MAIN[K][1] for K in MAIN};CENTRE={K:paume(ACT,K[0]) for K in MAIN}
def _semelle(K):   # vraie forme de la chaussure autour de la cheville (points de l'enveloppe), pour que rien ne passe dans le sol
    from scipy.spatial import ConvexHull
    V=ACT.m['shoes']['V'];h=ACT.h[ACT.i['foot.'+K[0]]];v=V[(V[:,0]>0)==(h[0]>0)]-h;v=v[v[:,1]<-.02];return v[ConvexHull(v).vertices]
SEMELLE={K:_semelle(K) for K in PIEDS}
class Clip:
    def __init__(s,R,P,ips=120):s.R,s.P,s.ips=np.array(R),np.array(P),ips
    def copie(s):return Clip(s.R.copy(),s.P.copy(),s.ips)
    @property
    def t(s):return np.arange(len(s.P))/s.ips
    def x(s):
        X=np.zeros((len(s.P),len(OS),3));X[:,0]=s.P
        for j in range(1,len(OS)):X[:,j]=X[:,PA[j]]+mv_(s.R[:,PA[j]],OFF[j])
        return X
    def cad(s,f1,vitesse=1.):   # nouvelle cadence, et vitesse de lecture
        s.R,s.P=monte(s.R,s.P,s.ips*vitesse,f1);s.ips=f1;return s
    def temps(s,cles,ips=60):   # remontage du temps : clés (seconde voulue, seconde du clip) -> clip à `ips`
        g=Clip(*monte(s.R,s.P,s.ips,480),480);T=np.arange(0,cles[-1][0]+1e-6,1/ips);u=courbe(T,cles)*480;u=np.clip(u,0,len(g.P)-1.001);i=u.astype(int);f=u-i;s.R=melange(g.R[i],g.R[i+1],f);s.P=g.P[i]*(1-f[:,None])+g.P[i+1]*f[:,None];s.ips=ips;return s
    def tourne(s,a,pivot=None):   # tourne tout le clip autour de la verticale
        M=rot([0,1,0],float(a));p=np.array(pivot if pivot is not None else s.P[0]);s.R=M@s.R;s.P=(s.P-p)@M.T+p;return s
    def lacet(s,i=0):f=s.R[i,0]@[0,0,1];return math.atan2(f[0],f[2])
    def face(s,i=0,a=None):   # hanche de l'image i tournée vers +z, posée en 0,0
        s.tourne(-(s.lacet(i) if a is None else a));s.P[:,[0,2]]-=s.P[i,[0,2]];return s
    def os(s,n,axe,a,repere='corps',poids=None):   # ajoute une rotation (radians, courbe) à un os et à tout ce qui en dépend ; repère : monde, corps (celui des hanches) ou os
        a=np.broadcast_to(np.asarray(a,float),(len(s.P),));ax=np.asarray(axe,float);ax=np.broadcast_to(ax,(len(s.P),3))
        if repere=='corps':y=np.arctan2(-s.R[:,0,2,0],s.R[:,0,0,0]);ax=mv_(rot([0,1,0],y),ax)
        elif repere=='os':ax=mv_(s.R[:,I[n]],ax)
        M=rot(ax,a);d=DESC[n];X=s.x()[:,I[n]] if n=='Hips' else None;s.R[:,d]=M[:,None]@s.R[:,d];return s
    def lisse(s,f,os_=None):
        q=suite(quat(s.R));j=[I.get(n,n) for n in os_] if os_ else list(range(len(OS)));q[:,j]=passe_bas(q[:,j],f,s.ips);s.R=mat3(q)
        if os_ is None:s.P=passe_bas(s.P,f,s.ips)
        return s
    def local(s):L=s.R.copy();L[:,1:]=np.swapaxes(s.R[:,PA[1:]],-1,-2)@s.R[:,1:];return L
    def monde(s,L):
        for j in range(len(OS)):s.R[:,j]=L[:,j] if j==0 else s.R[:,PA[j]]@L[:,j]
        return s
    def force(s,k,os_):   # exagère (k>1) ou calme (k<1) les angles locaux de certains os
        L=s.local()
        for n in os_:
            j=I[n];q=quat(L[:,j]);q=q*np.sign(q[:,:1]+1e-9);a=2*np.arccos(np.clip(q[:,0],-1,1));L[:,j]=rot(uni(q[:,1:]+1e-12),a*k)
        return s.monde(L)
    def miroir(s):
        M=np.diag([-1.,1,1]);R=M@s.R@M;o=[I[n.replace('Left','#').replace('Right','Left').replace('#','Right')] for n in NO];s.R=R[:,o];s.P=s.P*[-1,1,1];return s
    # --- membres
    def jambe(s,K,cible,pied=None,genou=None,w=1.):   # cheville amenée sur `cible` (images,3)
        X=s.x();u,l,f=I[K+'UpLeg'],I[K+'Leg'],I[K+'Foot'];A,B,C=X[:,u],X[:,l],X[:,f];w=np.broadcast_to(np.asarray(w,float),(len(A),));c=C+(cible-C)*w[:,None];la,lb=np.linalg.norm(OFF[l]),np.linalg.norm(OFF[f]);v=c-A;d=np.clip(np.linalg.norm(v,axis=1),.25,(la+lb)*.9985)[:,None];e=uni(v);x=(la*la-lb*lb+d*d)/(2*d);r=np.sqrt(np.maximum(la*la-x*x,0))
        p=B-A if genou is None else np.broadcast_to(np.asarray(genou,float),B.shape)
        if genou is None:p=uni(p-e*(p*e).sum(1,keepdims=True))*np.clip(np.linalg.norm(p-e*(p*e).sum(1,keepdims=True),axis=1,keepdims=True)/.06,0,1)+.25*mv_(s.R[:,0],np.array([0,0,1.]))
        p=uni(p-e*(p*e).sum(1,keepdims=True));G=A+e*x+p*r;F=A+e*d;s.R[:,u]=vb(B-A,G-A)@s.R[:,u];s.R[:,l]=vb(C-B,F-G)@s.R[:,l]
        if pied is not None:s.R[:,f]=mel(s.R[:,f],pied,w)
        return s
    def bras(s,K,cible,coude,w=1.,monte_=True):   # poignet amené sur `cible`, coude poussé vers la direction `coude` ; bras reconstruit proprement (pas de torsion) puis mélangé au vrai mouvement
        w=np.broadcast_to(np.asarray(w,float),(len(s.P),));a,f,m=I[K+'Arm'],I[K+'ForeArm'],I[K+'Hand'];la,lb=np.linalg.norm(OFF[f]),np.linalg.norm(OFF[m]);cible=np.broadcast_to(cible,(len(s.P),3))
        if monte_:   # l'épaule suit un bras levé
            X=s.x();v=uni(cible-X[:,a]);e=np.clip((v[:,1]+.1)/1.1,0,1)*.42*w;fx=mv_(s.R[:,I['Spine1']],np.array([0,0,1.]));s.R[:,DESC[K+'Shoulder']]=(rot(fx,e*(1 if K=='Left' else -1)))[:,None]@s.R[:,DESC[K+'Shoulder']]
        X=s.x();A=X[:,a];v=cible-A;d=np.clip(np.linalg.norm(v,axis=1),.16,(la+lb)*.998)[:,None];e=uni(v);x=(la*la-lb*lb+d*d)/(2*d);r=np.sqrt(np.maximum(la*la-x*x,1e-6));p=np.broadcast_to(np.asarray(coude,float),A.shape);p=uni(p-e*(p*e).sum(1,keepdims=True));E=A+e*x+p*r;F=A+e*d
        u0,f0=uni(OFF[f]),uni(OFF[m]);base=lambda u,g:np.stack([uni(u),uni(np.cross(u,g)),uni(np.cross(u,np.cross(u,g)))],-1);B0=base(u0,f0);C0=np.stack([f0,uni(np.cross(u0,f0)),np.cross(f0,uni(np.cross(u0,f0)))],-1);n=uni(np.cross(E-A,F-E));Ra=base(E-A,F-E)@B0.T;g=uni(F-E);Rf=np.stack([g,n,np.cross(g,n)],-1)@C0.T
        loc=np.swapaxes(s.R[:,f],1,2)@s.R[:,m];s.R[:,a]=mel(s.R[:,a],Ra,w);s.R[:,f]=mel(s.R[:,f],Rf,w);s.R[:,m]=mel(s.R[:,f]@loc,Rf,w);return s
    def main(s,K,dirige,bmax=35,w=1.,axe=None,rmax=100,lis=9):   # tourne l'avant-bras et la main pour que l'axe tenu (la lame) pointe vers `dirige` ; poignet plié de bmax degrés au plus
        w=np.broadcast_to(np.asarray(w,float),(len(s.P),));f,m=I[K+'ForeArm'],I[K+'Hand'];g=uni(mv_(s.R[:,f],OFF[m]));ax=LAME[K] if axe is None else axe;G0=s.R[:,f].copy();b=uni(np.broadcast_to(np.asarray(dirige,float),g.shape));c=mv_(G0,ax);pr=lambda v:v-g*(v*g).sum(1,keepdims=True);a1,b1=pr(c),pr(b);phi=np.arctan2((np.cross(a1,b1)*g).sum(1),(a1*b1).sum(1));ok=np.flatnonzero(np.linalg.norm(b1,axis=1)>.25);phi=np.interp(np.arange(len(phi)),ok,np.unwrap(phi[ok])) if len(ok) else phi*0;phi-=2*np.pi*np.round(np.median(phi)/(2*np.pi));phi=np.clip(phi,-math.radians(rmax),math.radians(rmax));phi=passe_bas(phi[:,None],lis,s.ips)[:,0] if len(phi)>3 else phi
        G1=rot(g,phi)@G0;c=mv_(G1,ax);x=np.cross(c,b);sn=np.linalg.norm(x,axis=1);an=np.minimum(np.arctan2(sn,(c*b).sum(1)),math.radians(bmax));G2=rot(np.where(sn[:,None]>1e-6,x,[1,0,0]),an)@G1;s.R[:,f]=rot(g,phi*.5*w)@s.R[:,f];s.R[:,m]=mel(s.R[:,m],G2,w);return s
    def lame(s,K='Right'):return mv_(s.R[:,I[K+'Hand']],LAME[K])
    def poing(s,K='Right'):return s.x()[:,I[K+'Hand']]+mv_(s.R[:,I[K+'Hand']],CENTRE[K])   # centre de la main fermée
    def epee(s,point,axe,coude,longueur,bmax=40,w=1.,marge=.03,rmax=100):   # tient l'épée à droite et relève la lame là où la pointe toucherait le sol
        axe=uni(np.broadcast_to(np.asarray(axe,float),s.P.shape)).copy();R0=s.R.copy();l=longueur+.12
        for _ in range(5):
            s.R=R0.copy();s.tenir('Right',point,axe,coude,bmax,w,rmax=rmax);y=(s.poing()+s.lame()*l)[:,1];m=np.maximum(0,marge-y)*(w>.5)
            if m.max()<.004:break
            axe[:,1]+=passe_bas((m/l)[:,None],12,s.ips)[:,0]*1.25;axe=uni(axe)
        return s
    def deux_mains(s,ecart=.13,coude=(1,-.6,.2),w=1.,bmax=45,tours=3):   # la main gauche se ferme sur la poignée, sous la droite
        w=np.broadcast_to(np.asarray(w,float),(len(s.P),));L=s.lame();cb=s.poing()-L*ecart;t=s.copie();y=np.arctan2(-s.R[:,0,2,0],s.R[:,0,0,0]);co=mv_(rot([0,1,0],y),np.broadcast_to(np.asarray(coude,float),L.shape));but=cb.copy()
        for _ in range(tours):
            t.R=s.R.copy();t.bras('Left',but,co);t.main('Left',L,bmax);but=but+(cb-t.poing('Left'))
        for n in DESC['LeftShoulder']:s.R[:,n]=mel(s.R[:,n],t.R[:,n],w)
        return s
    # --- pieds
    def plat(s,seuil=.35):   # redresse la semelle : dans les bruts, un pied posé est souvent incliné de quelques degrés
        for K in PIEDS:
            f=I[K+'Foot'];X=s.x()[:,f];v=np.linalg.norm(np.gradient(X,1/s.ips,axis=0),axis=1);e=(v<seuil)&(X[:,1]<np.percentile(X[:,1],30)+.03)
            if e.sum()<5:continue
            n=np.median(mv_(np.swapaxes(s.R[e,f],1,2),np.array([0,1.,0])),0);an=math.degrees(math.acos(np.clip(uni(n)[1],-1,1)))
            if an<25:s.R[:,f]=s.R[:,f]@vers(np.array([0,1.,0]),uni(n))
        return s
    def appuis(s,vmax=.45,hmax=.05,mini=.06):   # quand chaque pied est posé (et sur quel point)
        o={};base=[]
        for K in PIEDS:
            p=s.x()[:,I[K+'Foot'],None]+mv_(s.R[:,None,I[K+'Foot']],PIEDS[K][None]);base.append(p[:,:2,1].min(1))
        sol=np.percentile(np.min(base,0),25)
        for K in PIEDS:
            p=s.x()[:,I[K+'Foot'],None]+mv_(s.R[:,None,I[K+'Foot']],PIEDS[K][None]);b=p[:,:2,1].argmin(1);r=np.arange(len(p));v=np.gradient(p,1/s.ips,axis=0);vb_=np.linalg.norm(passe_bas(v[:,:,[0,2]],12,s.ips),axis=-1)[r,b];m=(vb_<vmax)&(p[r,b,1]<sol+hmax);n=max(2,int(mini*s.ips))
            for val in(True,False):   # bouche les trous puis enlève les miettes
                i=0
                while i<len(m):
                    j=i
                    while j<len(m) and m[j]==m[i]:j+=1
                    if m[i]!=val and j-i<n and i>0 and j<len(m):m[i:j]=val
                    i=j
            o[K]=m
        return o,sol
    def pieds(s,ap=None,sol=None,deplace=None,colle=False,**k):   # colle les pieds au sol : aucun glissement, aucune semelle dans le sol. ap : appuis calculés avant d'autres retouches
        if ap is None:ap,sol=s.appuis(**k)
        C={};bes=np.zeros(len(s.P))
        for K in PIEDS:
            m=ap[K];A=s.x()[:,I[K+'Foot']];p=A[:,None]+mv_(s.R[:,None,I[K+'Foot']],PIEDS[K][None]);r=np.arange(len(p));b=p[:,:2,1].argmin(1);d=np.zeros((len(p),3));L=[];i=0;dp=np.diff(p[:,:,[0,2]],axis=0)
            while i<len(m):
                j=i
                while j<len(m) and m[j]==m[i]:j+=1
                if m[i]:
                    g=np.zeros((j-i,2))
                    if j-i>1:g[1:]=-np.cumsum(dp[np.arange(i,j-1),b[i:j-1]],0)
                    g-=g.mean(0);d[i:j,0],d[i:j,2]=g[:,0],g[:,1];d[i:j,1]=-p[i:j,:,1].min(1);L.append((i,j))
                i=j
            if not L:d[:,1]=-(sol or 0)
            else:
                d[:L[0][0]]=d[L[0][0]];d[L[-1][1]:]=d[L[-1][1]-1]
                for (a,e),(f,g) in zip(L,L[1:]):q=doux((np.arange(e,f)-e+1)/(f-e+1))[:,None];d[e:f]=d[e-1]*(1-q)+d[f]*q
            y=passe_bas(d[:,1:2],14,s.ips)[:,0];lo=(A[:,None]+mv_(s.R[:,None,I[K+'Foot']],SEMELLE[K][None]))[:,:,1].min(1)+y;d[:,1]=y+np.maximum(0,-lo);C[K]=A+d
        if colle:   # ni course ni saut : le pied le plus bas touche toujours le sol
            lo={K:(C[K][:,None]+mv_(s.R[:,None,I[K+'Foot']],SEMELLE[K][None]))[:,:,1].min(1) for K in PIEDS};e=passe_bas(np.minimum(lo['Left'],lo['Right'])[:,None],10,s.ips)[:,0]
            for K in PIEDS:C[K][:,1]-=np.minimum(e,lo[K])
        # la hanche descend un peu si une jambe serait trop tendue
        X=s.x()
        for K in PIEDS:
            lg=(np.linalg.norm(OFF[I[K+'Leg']])+np.linalg.norm(OFF[I[K+'Foot']]))*.997;v=C[K]-X[:,I[K+'UpLeg']];hz=np.linalg.norm(v[:,[0,2]],axis=1);bes=np.maximum(bes,np.where(ap[K],np.maximum(0,-v[:,1]-np.sqrt(np.maximum(lg*lg-hz*hz,0))),0))
        q=bes.copy();n=int(.06*s.ips)
        for e in range(-n,n+1):q=np.maximum(q,np.interp(np.arange(len(bes))+e,np.arange(len(bes)),bes))
        s.P[:,1]-=passe_bas(q[:,None],8,s.ips)[:,0]
        for K in PIEDS:s.jambe(K,C[K],s.R[:,I[K+'Foot']].copy())
        return s
    def semelles(s):   # contrôle : (glissement max en m/s pendant les appuis, enfoncement max en mm)
        ap,_=s.appuis();g=0;e=0
        for K in PIEDS:
            p=s.x()[:,I[K+'Foot'],None]+mv_(s.R[:,None,I[K+'Foot']],PIEDS[K][None]);b=p[:,:2,1].argmin(1);v=np.linalg.norm(np.diff(p[:,:,[0,2]],axis=0),axis=-1)*s.ips;r=np.arange(len(v));m=ap[K][1:]&ap[K][:-1];g=max(g,np.percentile(v[r,b[:-1]][m],95) if m.any() else 0);e=max(e,-(s.x()[:,I[K+'Foot'],None]+mv_(s.R[:,None,I[K+'Foot']],SEMELLE[K][None]))[:,:,1].min()*1000)
        return round(float(g),3),round(float(e),1)
    def respire(s,f=.28,amp=1.,ph=0.):   # respiration : la poitrine s'ouvre vite, retombe lentement ; les épaules montent, la tête compense
        x=(s.t*f+ph)%1;b=np.where(x<.4,doux(x/.4),1-doux((x-.4)/.6));b=passe_bas(b[:,None],4*max(f,.4),s.ips)[:,0]-.4;a=math.radians(2.2)*amp*b
        s.os('Spine',[1,0,0],-a*.6);s.os('Spine1',[1,0,0],-a);s.os('Neck',[1,0,0],a*1.3)
        for K,g in(('Left',1),('Right',-1)):s.os(K+'Shoulder',[0,0,1],a*1.1*g)
        s.P[:,1]+=.004*amp*b;return s
    def tenir(s,K,point,axe,coude,bmax=35,w=1.,tours=3,rmax=100):   # la main se ferme sur un point (images,3), l'objet tenu étant orienté selon `axe`
        w=np.broadcast_to(np.asarray(w,float),(len(s.P),));but=np.broadcast_to(point,(len(w),3)).copy();t=s.copie()
        for _ in range(tours):t.R=s.R.copy();t.bras(K,but,coude);t.main(K,axe,bmax,rmax=rmax);but=but+(point-t.poing(K))
        for n in DESC[K+'Shoulder']:s.R[:,n]=melange(s.R[:,n],t.R[:,n],w)
        return s
    def cycle(s):   # dernier cycle complet de pas (secondes) : deux passages du même pied devant l'autre
        X=s.x();d=(X[:,I['LeftFoot']]-X[:,I['RightFoot']])@uni(s.P[-1]-s.P[0]);o=[]
        for g in(1,-1):
            k=[i for i in range(1,len(d)) if g*d[i-1]<0<=g*d[i]]
            if len(k)>1:o.append((k[-2]/s.ips,k[-1]/s.ips))
        return max(o,key=lambda q:q[1])
    def prolonge(s,duree,i=None,j=None):   # répète le cycle [i,j] (secondes) de pas ou de course jusqu'à `duree` secondes, en suivant la route
        if i is None:i,j=s.cycle()
        i,j=int(i*s.ips),int(j*s.ips);n=j-i;y=s.lacet(j)-s.lacet(i);y=(y+math.pi)%(2*math.pi)-math.pi;R=[s.R[:j]];P=[s.P[:j]];r0,p0=s.R[i:j],s.P[i:j];k=np.arange(n)/n
        # écart de pose entre la fin et le début du cycle, réparti sur tout le cycle
        Y=rot([0,1,0],-y);pos=s.P[j].copy();N=len(s.P[:j])
        E=np.swapaxes(s.R[i],-1,-2)@(Y@s.R[j]);dy=s.P[j,1]-s.P[i,1];tot=y
        while N<duree*s.ips:
            M=rot([0,1,0],tot);C=melange(np.broadcast_to(E,r0.shape).copy(),np.broadcast_to(np.eye(3),r0.shape).copy(),doux(k*2.5));R.append(M@(r0@C));q=(p0-p0[0])@M.T;q[:,1]+=dy*(1-doux(k*2.5));P.append(q+pos-[0,dy,0]);pos=pos+(s.P[j]-s.P[i])@M.T-[0,dy,0];tot+=y;N+=n
        m=int(duree*s.ips);s.R=np.concatenate(R)[:m];s.P=np.concatenate(P)[:m];return s
    def ecrit(s,nom):
        if s.ips!=60:s.cad(60)
        L=s.local();cy=np.hypot(L[...,0,0],L[...,1,0]);z=np.degrees(np.arctan2(L[...,1,0],L[...,0,0]));y=np.degrees(np.arctan2(-L[...,2,0],cy));x=np.degrees(np.arctan2(L[...,2,1],L[...,2,2]));A=np.stack([z,y,x],-1);E=[]
        def noeud(j,r):
            t='  '*r;E.append(f"{t}{'ROOT' if j==0 else 'JOINT'} {NO[j]}\n{t}{{\n{t}  OFFSET {' '.join(f'{v:.5f}' for v in OFF[j])}\n{t}  CHANNELS {'6 Xposition Yposition Zposition ' if j==0 else '3 '}Zrotation Yrotation Xrotation");f=[i for i in range(len(OS)) if PA[i]==j]
            for i in f:noeud(i,r+1)
            if not f:E.append(f'{t}  End Site\n{t}  {{\n{t}    OFFSET 0 {.1 if NO[j]=="Head" else 0} {.1 if NO[j]!="Head" else 0}\n{t}  }}')
            E.append(t+'}');
        ordre=[]
        def o(j):
            ordre.append(j)
            for i in range(len(OS)):
                if PA[i]==j:o(i)
        o(0);noeud(0,0);n_=lambda v,d:'0' if abs(v)<.5*10**-d else f'{v:.{d}f}'.rstrip('0').rstrip('.');li=[' '.join([n_(v,4) for v in s.P[i]]+[n_(v,2) for j in ordre for v in A[i,j]]) for i in range(len(s.P))]
        open(ICI+nom+'.bvh','w').write('HIERARCHY\n'+'\n'.join(E)+f'\nMOTION\nFrames: {len(li)}\nFrame Time: 0.0166667\n'+'\n'.join(li)+'\n');b=BVH(ICI+nom+'.bvh');e=max(np.abs(b.P[:,0]-s.P).max(),np.abs(b.R[:,[b.n.index(x) for x in NO]]-s.R).max());assert e<1e-3,(nom,'relecture fausse',e)
        print(f'{nom:16s} {len(li)/60:5.2f} s  {os.path.getsize(ICI+nom+".bvh")//1024} Ko  pieds : glisse, enfonce =',s.semelles(),flush=True);return s
BRUTS=''
def repare(c,maxi=75):   # quelques bruts ont des chevilles qui sautent de 170° pendant 1 à 3 images : on les remplace par l'interpolation des voisines
    L=c.local()
    for K in PIEDS:
        j=I[K+'Foot'];a=np.degrees(np.arccos(np.clip((np.trace(L[:,j],axis1=1,axis2=2)-1)/2,-1,1)));b=a>maxi
        if b.any() and not b.all():
            for _ in range(3):b=b|np.roll(b,1)|np.roll(b,-1)
            k=np.flatnonzero(~b);q=suite(quat(L[k,j]));t=np.arange(len(a));L[:,j]=mat3(np.stack([np.interp(t,k,q[:,i]) for i in range(4)],1))
    return c.monde(L)
def brut(f,a=None,b=None,ips=120):   # extrait [a,b] secondes d'un fichier CMU, ramené à notre squelette
    m=BVH(BRUTS+f+'.bvh');ACT.regle(m);a=1 if a is None else max(1,int(a*120));b=len(m.M) if b is None else min(len(m.M),int(b*120)+1);R=np.stack([m.R[a:b,ACT.J[n]]@ACT.A.get(next(k for k in CARTE if CARTE[k]==n),np.eye(3)) for n in NO],1);return repare(Clip(R,m.P[a:b,0]*ACT.ech+[0,ACT.sol,0],ips))
G={}
def geste_(f):G[f.__name__]=f;return f
# --- outils des recettes
rad=math.radians
def sur(c,os_,p):   # point accroché à un os, donné dans la pose de repos
    return c.x()[:,I[os_]]+mv_(c.R[:,I[os_]],np.asarray(p,float)-H[I[os_]])
def dans(c,v):y=np.arctan2(-c.R[:,0,2,0],c.R[:,0,0,0]);return mv_(rot([0,1,0],y),np.broadcast_to(np.asarray(v,float),(len(y),3)))   # direction donnée dans le repère de la hanche (x gauche, y haut, z devant)
def droit(c,f=.35):   # redresse une route qui tourne
    y=np.unwrap(np.arctan2(c.R[:,0,0,2],c.R[:,0,2,2]));y=passe_bas(y[:,None],f,c.ips)[:,0];M=rot([0,1,0],-y);v=np.diff(c.P,axis=0);v=mv_(M[:-1],v);P=np.concatenate([c.P[:1],c.P[:1]+np.cumsum(v,0)]);P[:,1]=c.P[:,1];c.R=M[:,None]@c.R;c.P=P;return c
def route(c):   # met la direction d'avance vers +z
    d=c.P[-1]-c.P[0];c.tourne(-math.atan2(d[0],d[2]));c.P[:,[0,2]]-=c.P[0,[0,2]];return c
def regard(c,pitch=0.,lacet=0.,w=1.):   # lève (pitch>0) ou tourne (lacet>0 : vers sa gauche) la tête, réparti sur la nuque
    for n,k in(('Neck',.3),('Neck1',.3),('Head',.4)):c.os(n,[1,0,0],-np.asarray(pitch)*rad(1)*k*w);c.os(n,[0,1,0],np.asarray(lacet)*rad(1)*k*w)
    return c
def tangage(c,a):   # penche le buste (a>0 : en avant), en degrés
    for n,k in(('LowerBack',.35),('Spine',.35),('Spine1',.3)):c.os(n,[1,0,0],np.asarray(a)*rad(1)*k)
    return c
def vrille(c,a):   # tourne le buste (a>0 : vers sa gauche)
    for n,k in(('LowerBack',.25),('Spine',.35),('Spine1',.4)):c.os(n,[0,1,0],np.asarray(a)*rad(1)*k)
    return c
def marche(f,a,b,pas=None,redresse=False):
    c=brut(f,a,b);c.lisse(9)
    if redresse:droit(c)
    route(c).plat();return c
@geste_
def marche_lourde():
    c=marche('142_05',29.3,36.0);ap,sol=c.appuis();c.os('Hips',[1,0,0],rad(3));tangage(c,-4+1.5*np.sin(c.t*2.1));regard(c,16+4*np.sin(c.t*.9+1),3*np.sin(c.t*.7))
    v=lambda q:mv_(c.R[:,I['Spine1']],np.broadcast_to(np.asarray(q,float),c.P.shape))
    for K,g in(('Left',1),('Right',-1)):c.tenir(K,sur(c,'Spine1',[.135*g,1.35,.165]),v([-.15*g,1,-.25]),v([.25*g,-1,-.7]))   # les deux mains tirent sur les bretelles du sac
    c.pieds(ap,sol);return c
@geste_
def marche_equipe_0():c=marche('82_09',5.9,10.45);c.P=c.P[:int(3.9*120)];c.R=c.R[:len(c.P)];c.prolonge(6);tangage(c,-3);regard(c,4);return c.pieds()
@geste_
def marche_equipe_1():c=marche('139_28',19.9,24.3);c.P=c.P[:int(3.85*120)];c.R=c.R[:len(c.P)];regard(c,12);c.prolonge(6);return c.pieds()
@geste_
def marche_equipe_2():return marche('91_23',3.4,8.6).prolonge(6).pieds()
@geste_
def marche_equipe_3():c=marche('137_42',2.4,7.4,redresse=True);c.prolonge(6);return c.pieds()
# --- courses : vrai départ, puis le dernier cycle est répété
def course(f,a,b,d,f_=11,ips=120):c=brut(f,a,b,ips);c.lisse(f_);route(c).plat(1.);c.prolonge(d);return c
APC=dict(vmax=1.3,hmax=.06,mini=.04)
@geste_
def fuite_0():c=course('104_53',.8,None,4);return c.pieds(**APC)   # sprint
@geste_
def fuite_1():c=course('127_03',1.35,None,4);return c.pieds(**APC)
@geste_
def fuite_2():c=course('16_55',0,None,4);return c.pieds(**APC)
@geste_
def fuite_3():c=course('143_03',1.0,None,4,ips=72);return c.pieds(**APC)   # le sujet 143 a été filmé à une autre cadence
# --- face au Colosse
def fixe(c,k=.85,reste=0.):   # garde la tête tournée vers l'avant (le Colosse), comme un vrai regard qui ne lâche pas ; k : part corrigée
    for _ in range(3):H=c.R[:,I['Head']][:,:,2];y=np.degrees(np.unwrap(np.arctan2(H[:,0],H[:,2])))-reste;regard(c,0,-passe_bas(y[:,None],5,c.ips)[:,0]*k)
    return c
def recule(f,a,b,d,haut=16):c=brut(f,a,b);c.lisse(9);droit(c,.3);c.face(0).plat();fixe(c);ap,sol=c.appuis();regard(c,courbe(c.t,[(0,0),(.45,haut),(d,haut+5)]));return c,ap,sol
@geste_
def recul():   # grands pas en arrière, bras écartés
    c,ap,sol=recule('76_11',.15,3.6,3.4);tangage(c,courbe(c.t,[(0,0),(.55,-7),(1.2,2),(2.,-5),(3.4,3)]));return c.pieds(ap,sol)
@geste_
def recul_1():   # le même, en miroir et plus lourd : il trébuche presque
    c,ap,sol=recule('76_11',.35,3.9,3.5,20);c.miroir();ap={'Left':ap['Right'],'Right':ap['Left']};tangage(c,courbe(c.t,[(0,3),(.5,-10),(1.1,6),(1.8,-7),(2.6,8),(3.5,10)]));c.pieds(ap,sol);return c.cad(60,.88)
@geste_
def recul_2():   # recule en se protégeant le visage de l'avant-bras, l'autre main tendue devant lui
    c,ap,sol=recule('76_11',.15,3.3,3.1,12);t=c.t;tangage(c,courbe(t,[(0,0),(.5,-9),(1.3,4),(2.1,-3),(3.1,6)]));x=c.copie();w=doux((t-.12)/.38);b=np.sin(2*np.pi*t/1.1)*.015
    x.bras('Right',c.P+dans(c,np.stack([-.03+0*b,courbe(t,[(0,.50),(.5,.72),(3.1,.66)])+b,.36+0*b],1)),dans(c,[-1,-.35,.25]));x.main('Right',dans(c,[.1,.25,1]),55,axe=MAIN['Right'][2]);mele(c,x,DESC['RightShoulder'],w)
    x=c.copie();x.bras('Left',c.P+dans(c,np.stack([.24+0*b,courbe(t,[(0,.10),(.6,.30),(3.1,.24)])-b,.44+0*b],1)),dans(c,[.8,-.6,-.3]));x.main('Left',dans(c,[0,.15,1]),65,axe=MAIN['Left'][2]);mele(c,x,DESC['LeftShoulder'],w);c.pieds(ap,sol);return c.cad(60,.82)
PORTE=.66      # distance de la porte devant la hanche de départ (frappe_porte et se_retourne)
@geste_
def frappe_porte():   # jambes calées (vrai appui contre un mur), trois coups des deux poings, un grand coup, puis il s'affaisse contre la porte
    c=brut('82_17',5.35,8.2);c.lisse(6).cad(120);c.face(0).plat();ap,sol=c.appuis(vmax=.3);t=c.t;H_=[.30,.62,.94,1.52];cl=[(0,0)]
    for k,x in enumerate(H_):a=(.16,.15,.15,.30)[k];cl+=[(x-a,1. if k<3 else 1.45),(x,0),(x+.05,.07)]
    cl+=[(2.85,0)];r=courbe(t,cl);q=np.interp(t,[x for x,_ in cl],[y for _,y in cl])   # r : recul des poings
    fin=doux((t-1.62)/.7);tangage(c,-9*r+11*np.exp(-((t[:,None]-np.array(H_))/.07)**2).max(1)*(t>.1)+12*fin);regard(c,8+6*r-30*fin,0);c.P[:,2]+=-.06*r+.05*fin;c.P[:,1]-=.05*fin
    for K,g,dt,dy in(('Left',1,.018,.05),('Right',-1,0.,0.)):
        ra=np.interp(t-dt,t,r);S=c.x()[:,I[K+'Arm']];pt=np.stack([np.full(len(t),.15*g)+.05*g*ra,1.58+dy+.21*ra-.22*fin-.05*doux((t-1.0)/.3)*(1-fin),PORTE-.045-.37*ra],1);c.tenir(K,pt,np.stack([-.25*g+0*t,.45+.3*ra+.25*fin,-.9+0*t],1),np.stack([.75*g+0*t,-1+0*t,0*t-.1],1),45)
    return c.pieds(ap,sol)
@geste_
def se_retourne():   # il pivote (vrais pas), se plaque dos à la porte, puis lève lentement les yeux vers le Colosse
    c=brut('69_39',4.25,6.15);c.lisse(8);c.face(0).plat();c.temps([(0,0),(.35,.45),(1.1,1.12),(1.8,1.56),(3.8,1.66)],120);ap,sol=c.appuis(vmax=.25);t=c.t;k=doux((t-.3)/1.3);av=doux((t-.5)/1.15)
    A={K:c.x()[:,I[K+'Foot']].copy() for K in PIEDS};fa={K:c.R[:,I[K+'Foot']].copy() for K in PIEDS};z0=c.P[:,2].copy();c.P[:,2]=z0*(1-k)+(PORTE-.135)*k;dx=-.7*k*c.P[:,0];c.P[:,0]+=dx;c.P[:,1]-=.085*k
    for K,g in(('Left',-1),('Right',1)):   # les pieds restent devant la porte, un peu écartés
        q=A[K].copy();m=q[:,2]-z0;q[:,2]=q[:,2]*(1-av)+(PORTE-.40+(.05 if g>0 else -.05)+.5*m)*av;q[:,0]+=.085*g*av+dx;c.jambe(K,q,fa[K])
    regard(c,courbe(t,[(0,6),(.5,22),(1.3,16),(1.9,4),(3.0,30),(3.8,33)]),courbe(t,[(0,0),(.35,22),(.95,32),(1.5,0),(3.8,0)]));a=np.zeros(len(t))
    for _ in range(6):e=(sur(c,'Spine1',[0,1.42,-.125])[-240:,2]-PORTE).mean();d=math.degrees(e/.42)*doux((t-.85)/.75);tangage(c,d);regard(c,d*.9)   # le haut du dos touche la porte
    c.respire(1.05,2.)
    for K,g in(('Left',1),('Right',-1)):   # paumes à plat contre la porte (il regarde vers -z : sa gauche est en -x)
        pt=np.stack([c.P[:,0]-.36*g,np.full(len(t),.90)+.012*np.sin(t*3+g),np.full(len(t),PORTE-.03)],1);x=c.copie();x.bras(K,pt,np.array([-.9*g,0,-.5]));x.main(K,[0,0,1.],70,axe=MAIN[K][2]);w=doux((t-(.95 if g>0 else 1.15))/.55)
        for n in DESC[K+'Shoulder']:c.R[:,n]=mel(c.R[:,n],x.R[:,n],w)
    return c.pieds(ap,sol)
@geste_
def ramasse():   # se baisse, la main se ferme sur la poignée (contact à 0,90 s), se relève et pointe l'épée
    c=brut('137_40',8.45,12.5);c.lisse(8);c.face(0).plat();c.temps([(0,0),(.9,1.38),(1.15,1.5),(2.0,2.85),(2.6,3.75),(3.0,4.0)],120);ap,sol=c.appuis(vmax=.3);t=c.t
    w=doux((t-.25)/.6);m=c.copie();p0=c.poing('Right').copy();i=int(.9*120);y=p0[:,1]+(.05-p0[i,1])*doux((t-.3)/.6);p1=np.stack([p0[:,0],y,p0[:,2]],1);p1[i:i+20]=p1[i];k=doux((t-1.08)/1.35)[:,None]
    f=c.P+dans(c,[-.20,.06,.40]);f[:,1]=c.P[:,1]+.10;pt=p1*(1-k)+f*k;ax=courbe(t,[(0,[.5,-.4,.7]),(.9,[.75,0,.66]),(1.1,[.75,0,.66]),(1.55,[.7,-.45,.6]),(2.3,[.25,.62,.72]),(3.,[.22,.72,.66])])
    regard(c,courbe(t,[(0,-8),(1.2,-4),(1.9,8),(2.5,24),(3.,26)]));tangage(c,courbe(t,[(0,0),(1.6,0),(2.6,-6),(3,-5)]));c.epee(pt,ax,dans(c,[-.6,-.6,-.5]),1.0,40,w)
    g=sur(c,'LeftLeg',[.15,.60,.115]);v=np.exp(-((t-1.05)/.55)**4);x=c.copie();x.bras('Left',g,dans(c,[1,.1,-.2]));x.main('Left',dans(c,[0,-1,-.2]),60,axe=MAIN['Left'][2])
    for n in DESC['LeftShoulder']:c.R[:,n]=mel(c.R[:,n],x.R[:,n],v)
    return c.pieds(ap,sol)
def dans_plan(a,x=0.):a=np.radians(a);return np.stack([np.broadcast_to(x,a.shape),np.sin(a),np.cos(a)],-1)   # direction de lame : angle dans le plan avant/haut (0 devant, 90 en haut, 180 derrière), x de côté
@geste_
def charge():   # il part, l'épée traîne derrière lui, puis elle monte à deux mains, il saute et l'abat : contact à 1,80 s
    c=brut('104_54',.66,None);c.lisse(11);route(c).plat(1.);c.prolonge(2.9);z=c.P[:,2].copy();c.P[:,2]=0;t0=c.copie();c.P[:,2]=z;s0=[(0,0),(1.53,1.53),(1.93,1.655),(2.45,2.17)];u=np.interp(np.arange(0,2.45,1/120),*np.array(s0).T);u=passe_bas(u[:,None],7,120)[:,0]
    i=np.clip(u*120,0,len(z)-2);a=i.astype(int);f=i-a;c.R=melange(c.R[a],c.R[a+1],f);P=c.P[a]*(1-f[:,None])+c.P[a+1]*f[:,None];t=np.arange(len(u))/120;v=np.gradient(P[:,2],1/120);v=np.maximum(v,np.interp(t,[1.45,1.55,1.95,2.2],[0,4.7,4.3,0]));P[:,2]=np.cumsum(v)/120;P[:,2]-=P[0,2];c.P=P
    ap,sol=c.appuis(**APC);x=np.clip((t-1.53)/.40,0,1);saut=4*.36*x*(1-x);vol=(x>0)&(x<1)
    for K in ap:ap[K]=ap[K]&~vol
    c.P[:,1]+=saut;tangage(c,courbe(t,[(0,-4),(.35,3),(1.1,4),(1.64,-17),(1.80,18),(1.95,26),(2.44,20)]));vrille(c,courbe(t,[(0,0),(.35,-14),(1.1,-14),(1.6,-4),(1.8,4),(2.4,6)]));regard(c,courbe(t,[(0,22),(1.2,26),(1.66,30),(1.8,8),(2.4,10)]),courbe(t,[(0,0),(.35,10),(1.1,10),(1.6,0),(2.4,0)]))
    b=.045*np.sin(2*np.pi*t/.58);pt=courbe(t,[(0,[-.26,.06,.24]),(.38,[-.44,.02,-.16]),(1.08,[-.44,.06,-.18]),(1.45,[-.13,.84,.06]),(1.65,[-.03,.98,-.06]),(1.80,[-.02,.40,.95]),(1.93,[.0,.0,.80]),(2.44,[.06,-.06,.62])]);w=1-doux((t-1.05)/.3);pt[:,2]+=b*w;pt[:,1]+=.5*abs(b)*w
    al=courbe(t,[(0,395),(.38,212),(1.08,208),(1.45,160),(1.64,196),(1.79,-8),(1.93,-45),(2.44,-45)]);ax=dans_plan(al,courbe(t,[(0,0),(.38,-.35),(1.08,-.35),(1.45,0),(2.44,0)]))
    c.epee(c.P+dans(c,pt),dans(c,ax),dans(c,courbe(t,[(0,[-1,-.5,-.4]),(1.1,[-1,.1,-.6]),(1.5,[-1,.2,.5]),(2.4,[-1,-.5,0])])),1.0,70,rmax=150);c.deux_mains(.14,(1,-.1,.35),doux((t-1.18)/.25),55);return c.pieds(ap,sol)
def corps_bas(c,i,quoi=('corps','top','bottom','shoes')):   # point le plus bas de chaque partie du corps (image i), pour poser un corps couché
    g=Geste(NO,PA,OFF,c.R[i:i+1],c.P[i:i+1]);ACT.regle(g);G_,P_=ACT.pose(0);o={}
    for k in quoi:
        m=ACT.m[k];V=ACT.peau(G_,P_,k);b=np.array([ACT.n[q] for q in m['t'][:,0]])
        for z,cl in(('tete',('head','neck')),('dos',('spine','clavicle','shoulder','breast')),('bassin',('root','pelvis','spine05','upperleg01')),('jambes',('lowerleg','upperleg02')),('pieds',('foot','toe')),('brasG',('upperarm01.L','upperarm02.L','lowerarm01.L','lowerarm02.L')),('brasD',('upperarm01.R','upperarm02.R','lowerarm01.R','lowerarm02.R')),('mainG',('wrist.L',)),('mainD',('wrist.R',))):
            e=np.array([any(n.startswith(q) for q in cl) for n in b])
            if e.any():o[z]=round(float(min(o.get(z,9),V[e][:,1].min())),3)
    return o
def pied_couche(leve,roule,K):   # pied d'un corps couché sur le dos, jambes vers +z : pointe vers le ciel, qui tombe vers l'extérieur
    g=1 if K=='Left' else -1;a,b=rad(leve),rad(roule);z=np.array([g*math.cos(a)*math.sin(b),math.cos(a)*math.cos(b),math.sin(a)]);y=np.array([0,0,-1.]);y=uni(y-z*(y@z));return np.stack([np.cross(y,z),y,z],1)
def pose_couche(n=2):   # Noé sur le dos : vraie pose de départ (140_08), corps reposé au sol, jambes relâchées, une main sur le ventre, tête roulée sur le côté
    c=brut('140_08',.25,.35);c.lisse(6);c.R=np.repeat(c.R[5:6],n,0);c.P=np.repeat(c.P[5:6],n,0);d=c.x()[0,I['Head']]-c.P[0];c.tourne(math.pi-math.atan2(d[0],d[2]));c.P[:]=[0,c.P[0,1]-.076,0]
    tangage(c,-8);u=np.ones((n,1));c.jambe('Left',u*[.20,.100,.80],u[:,:,None]*pied_couche(30,38,'Left'),[.5,.8,0]);c.jambe('Right',u*[-.33,.115,.60],u[:,:,None]*pied_couche(24,62,'Right'),[-1,.55,0]);return c
NUQUE=.02
def finit_couche(c,w=1.):   # bras et tête de la pose couchée (w : poids, pour quitter la pose en douceur)
    w=np.broadcast_to(np.asarray(w,float),(len(c.P),));x=c.copie();n=len(c.P);regard(x,15,0);x.os('Neck',[0,1,0],rad(14),'os');x.os('Head',[0,1,0],rad(20),'os');v=lambda q:np.broadcast_to(np.asarray(q,float),c.P.shape)
    x.bras('Left',[0,.045,0]+c.P*[1,0,1]+[.70,0,-.60],v([.1,-.25,1]),monte_=False);x.main('Left',v([0,1,0]),25,axe=MAIN['Left'][2],rmax=130)
    b=sur(x,'Spine',[.01,1.20,.172]);x.tenir('Right',b,v([.5,.1,-.85]),v([-1,-.55,.1]),40);x.main('Right',-mv_(x.R[:,I['Spine']],np.array([0,0,1.])),50,axe=MAIN['Right'][2])
    for _ in range(5):q=x.x()[:,I['Head']]+mv_(x.R[:,I['Head']],np.array([0,.10,-.09]));regard(x,-np.clip((NUQUE-q[:,1])/.20,-.2,.2)/rad(1)*.8)   # l'arrière de la tête reste posé au sol quand la poitrine respire
    for j in [k for k in range(len(OS)) if NO[k] not in('Hips','LowerBack','Spine','Spine1') and 'Leg' not in NO[k] and 'Foot' not in NO[k]]:c.R[:,j]=melange(c.R[:,j],x.R[:,j],w)
    return c
@geste_
def couche():   # à peine vivant : souffle court et irrégulier, la tête bouge à peine (boucle de 6 s)
    c=pose_couche(721);t=c.t;q=lambda f,a=0:np.sin(2*np.pi*(f*t/6+a));c.respire(2/6,1.15);c.os('Spine1',[1,0,0],rad(.35)*q(5,.2)*(.5+.5*q(1)));finit_couche(c)
    c.os('Neck',[0,1,0],rad(1.2)*q(1)+rad(.5)*q(3,.3),'os');c.os('Head',[1,0,0],rad(.8)*q(2,.1),'os');return c
def mele(c,x,os_,w):   # mélange les os `os_` de x dans c
    for n in os_:c.R[:,n]=mel(c.R[:,n],x.R[:,n],np.broadcast_to(w,(len(c.P),)))
    return c
HAUT=[k for k in range(len(OS)) if 'Leg' not in NO[k] and 'Foot' not in NO[k] and NO[k]!='Hips']
@geste_
def se_releve():   # part de la pose couchée, s'assoit, prend appui sur une main, se hisse, finit droit
    c=brut('140_08',.3,6.2);c.lisse(8);d=c.x()[0,I['Head']]-c.P[0];c.tourne(math.pi-math.atan2(d[0],d[2]));p=c.P[0].copy();c.P[:,[0,2]]-=p[[0,2]];c.P[:,1]+=courbe(c.t,[(0,-.076),(1.2,-.085),(2.4,-.120),(2.9,-.148),(3.5,-.155),(6,-.150)])
    c.temps([(0,0),(.35,.85),(1.15,2.0),(1.85,2.9),(2.55,3.95),(3.25,5.05),(4.3,5.45)],120);t=c.t;q=pose_couche(len(t));finit_couche(q);k=doux(t/.75);P=c.P.copy();mele(q,c,range(len(OS)),k);c.R=q.R;c.P=q.P*(1-k[:,None])+P*k[:,None]
    f=doux((t-2.7)/1.2);tangage(c,-33*f);c.P[:,1]+=.045*f+.040*courbe(t,[(0,0),(2.2,0),(2.58,1),(3.1,0),(4.3,0)]);regard(c,courbe(t,[(0,0),(.8,10),(1.9,6),(2.6,18),(3.4,16),(4.3,4)]))
    for K,a,b in(('Right',1.35,2.62),('Left',1.45,2.05)):   # mains posées au sol pendant l'appui
        x=c.copie();h_=x.x()[:,I[K+'Hand']];g=1 if K=='Left' else -1;w=doux((t-a)/.25)*(1-doux((t-b)/.3));e=(t>a+.1)&(t<b+.1);h0=h_[e].mean(0);hy=courbe(t,[(0,.13),(1.52,.13),(1.72,.08),(2.3,.085)] if g>0 else [(0,.082),(1.80,.082),(1.92,.105),(2.02,.135),(4.3,.135)]);x.bras(K,np.array([h0[0]*.6,0,h0[2]*.6])+h_*[.4,0,.4]+hy[:,None]*[0,1,0],dans(x,[.6*g,.3,-1]),monte_=False);x.main(K,[0,-1.,0],70,axe=MAIN[K][2]);mele(c,x,DESC[K+'Shoulder'],w)
    for K,g in(('Left',1),('Right',-1)):x=c.copie();x.bras(K,c.P+dans(c,[.27*g,-.15,.06]),dans(c,[.8*g,0,-.7]));x.main(K,dans(c,[-.35*g,.1,1]),20);mele(c,x,DESC[K+'Shoulder'],doux((t-2.95)/.95))
    ap,sol=c.appuis(vmax=.35,hmax=.045)
    for K in ap:ap[K]&=t>1.3
    return c.pieds(ap,0,colle=True)
# --- le Chevalier
def campe(c,g,d,ouvre=18,w=1.):   # jambes campées : chevilles amenées en (x,z) autour de la hanche de départ, pieds ouverts
    for K,(x,z),s_ in(('Left',g,1),('Right',d,-1)):
        n=len(c.P);q=np.broadcast_to([x,SOL,z],(n,3))+[c.P[:,0].mean(),0,c.P[:,2].mean()];c.jambe(K,q,np.broadcast_to(rot([0,1,0],rad(ouvre)*s_),(n,3,3)),dans(c,[.35*s_,0,1]),w)
    m=c.copie();b=min((m.x()[:,I[K+'Foot'],None]+mv_(m.R[:,None,I[K+'Foot']],SEMELLE[K][None]))[:,:,1].min() for K in PIEDS)
    if w==1. and b<0:c.P[:,1]-=b   # semelles exactement au sol
    return c
def par_cles(c,os_,T_):   # ne garde la pose locale de ces os qu'aux secondes T_, et refait des arcs lisses entre elles
    L=c.local();i=[min(int(x*c.ips),len(c.P)-1) for x in T_]
    for n in os_:n=I.get(n,n);q=suite(quat(L[i,n]));L[:,n]=mat3(courbe(c.t,[(a,b) for a,b in zip(T_,q)]))
    return c.monde(L)
def calme(c,k):   # garde k fois les petits mouvements naturels autour de la pose moyenne
    q=suite(quat(c.R));m=mat3(q.mean(0));c.R=melange(np.broadcast_to(m,c.R.shape).copy(),c.R,k);c.P=c.P.mean(0)+(c.P-c.P.mean(0))*k;return c
def base(f,a,b,n,lis=3,**k):c=brut(f,a,b);c.lisse(lis).cad(120);c.face(0,**k);c.P[:,[0,2]]-=c.P[:,[0,2]].mean(0);return c
@geste_
def debout_heros():   # épée basse, jambes campées, souffle lent et lourd (vraie attente, 137_41)
    c=calme(base('137_41',1.,7.6,0),.3);c.face(0,c.lacet(0)-rad(8));c.P[:,1]-=.075;tangage(c,-1);c.respire(.24,1.9);campe(c,(.27,.16),(-.28,-.14),26);regard(c,-7+1.5*np.sin(c.t*.8),7);v=np.sin(2*np.pi*.24*c.t-.6)
    c.epee(c.P+dans(c,np.stack([-.42+.004*v,-.055+.012*v,.10+0*v],1)),dans(c,[-.45,-.55,.70]),dans(c,[-1,0,-.55]),1.35,40)
    x=c.copie();x.bras('Left',c.P+dans(c,np.stack([.40+.005*v,-.10+.012*v,.06+0*v],1)),dans(c,[1,0,-.6]));x.main('Left',dans(c,[-.2,.2,1]),25);mele(c,x,DESC['LeftShoulder'],.85);return c
POMMEAU=np.array([0,1.17,.44])   # debout_appuye : haut du pommeau, par rapport au sol sous la hanche de départ (épée plantée, pointe en bas)
@geste_
def debout_appuye():   # les deux mains posées sur le pommeau de l'épée plantée devant lui
    c=calme(base('137_41',1.,7.6,0),.3);c.P[:,1]-=.045;tangage(c,6);c.respire(.24,1.7);campe(c,(.24,.02),(-.24,-.02),28);regard(c,-9);v=np.sin(2*np.pi*.24*c.t-.6)
    for K,g,dy in(('Right',-1,.022),('Left',1,.052)):
        pt=np.stack([0*v+.012*g,POMMEAU[1]+dy+.001*v,POMMEAU[2]-.01+0*v],1);x=c.copie();but=pt.copy()
        for _ in range(4):x.R=c.R.copy();x.bras(K,but,dans(c,[1*g,-.25,-.1]));x.main(K,[0,-1.,.12],75,axe=MAIN[K][2]);but=but+(pt-x.poing(K))
        mele(c,x,DESC[K+'Shoulder'],1.)
    return c
@geste_
def apres_combat():   # épée basse, tête penchée, il reprend son souffle ; vers 3,6 s il relève un peu la tête
    c=base('139_02',.3,6.9,0);c.P[:,1]-=.03;t=c.t;r=1-.45*doux(t/5);tangage(c,15-5*doux((t-3.5)/1.4));c.respire(.5,3.6);campe(c,(.17,.10),(-.17,-.08),16);regard(c,courbe(t,[(0,-20),(3.4,-17),(4.7,8),(6.6,10)]),courbe(t,[(0,4),(3.4,5),(4.8,-6),(6.6,-4)]))
    b=np.sin(2*np.pi*.5*t-.9);c.epee(c.P+dans(c,np.stack([-.33+0*b,-.14+.014*b,.17+0*b],1)),dans(c,[-.25,-.58,.77]),dans(c,[-1,0,-.5]),1.35,40);x=c.copie();x.bras('Left',c.P+dans(c,np.stack([.30+0*b,-.16+.014*b,.13+0*b],1)),dans(c,[1,0,-.5]));x.main('Left',dans(c,[-.3,0,1]),20);mele(c,x,DESC['LeftShoulder'],.9);return c
@geste_
def bloque():   # le poing du Colosse tombe : arrêté de la main gauche, l'épée reste basse. Contact à 0,50 s, tout le corps encaisse, puis il repousse
    c=base('140_06',20.,22.7,0,5);t=c.t;X=.50;u=np.maximum(t-X,0);choc_=np.where(t<X,0,1-np.exp(-u/.050));res=choc_*np.exp(-u/.16)*np.cos(u*21);tr=choc_*np.exp(-u/.9)*np.sin(u*2*np.pi*13+np.sin(u*40)*.6);pousse=doux((t-1.15)/.9)
    av=courbe(t,[(0,0),(.22,-.3),(.48,1.)]) ;c.P[:,1]=.965+.035*av-.035*(t<0)-choc_*(.235-.085*pousse)-.07*res+.003*tr;c.P[:,2]+=.05*av-.06*choc_-.02*res;tangage(c,-20+courbe(t,[(0,2),(.22,5),(.48,-8)])+choc_*(13-5*pousse)+7*res+.5*tr);c.os('Spine',[0,0,1],rad(1)*(-9*av+6*choc_+5*res))
    recule_=.09*(1-np.exp(-u/.10))*(t>=X);enf=-.045*choc_
    for K,(x,z),s_ in(('Left',(.31,.32),1),('Right',(-.33,-.33),-1)):q=np.stack([np.full(len(t),x),SOL+enf*(1. if K=='Left' else 1.25),z-recule_*(.7 if K=='Left' else 1)],1);c.jambe(K,q,np.broadcast_to(rot([0,1,0],rad(20 if K=='Left' else 42)*s_),(len(t),3,3)),[.55*s_,0,1])
    regard(c,courbe(t,[(0,18),(.3,34),(.49,30),(.58,6),(.95,10),(1.7,30),(2.7,30)]),courbe(t,[(0,0),(.45,8),(.58,-4),(1.5,0),(2.7,0)]))
    h_=np.array([.13,2.03,.25]);m=courbe(t,[(0,[.38,.93,.14]),(.16,[.42,.90,.02]),(.34,[.34,1.62,.36]),(.49,h_),(2.7,h_)]);m[:,1]-=choc_*(.33-.13*pousse)+.05*res-.004*tr;m[:,2]-=.05*choc_;w=doux((t-.06)/.14)
    x=c.copie();but=m.copy();pa=MAIN['Left'][2]
    for _ in range(3):x.R=c.R.copy();x.bras('Left',but,dans(c,[1,-.25,.15]));x.main('Left',courbe(t,[(0,[-.6,0,.3]),(.2,[-.3,.1,1]),(.42,[0,1,.35]),(2.7,[0,1,.22])]),78,axe=pa);but=but+(m-(x.x()[:,I['LeftHand']]+mv_(x.R[:,I['LeftHand']],CENTRE['Left'])))
    mele(c,x,DESC['LeftShoulder'],w);y=c.copie();y.lisse(7,DESC['LeftShoulder']);mele(c,y,DESC['LeftShoulder'],1-doux((t-.40)/.08))
    c.tenir('Right',np.stack([-.45-.05*res,.92-choc_*(.10-.03*pousse)-.03*res,.06+.05*av-.08*choc_],1),dans(c,courbe(t,[(0,[-.4,-.52,.75]),(.48,[-.72,-.42,.52]),(.6,[-.80,-.28,.50]),(2.7,[-.75,-.36,.55])])),dans(c,[-1,.1,-.5]),45);return c
@geste_
def coup_epee():   # un seul grand coup, du bas à droite vers le haut à gauche : vraies jambes et vrai buste d'un frappeur de base-ball (124_07). Contact à 0,78 s, pose tenue ensuite
    c=brut('124_07',1.5,3.7);c.lisse(12);c.plat();c.temps([(0,.1),(.55,.95),(.70,1.20),(.78,1.40),(.98,1.75),(2.6,1.92)],120);t=c.t;c.tourne(-c.lacet(int(.78*120))-rad(18));c.P[:,[0,2]]-=c.P[0,[0,2]];ap,sol=c.appuis(vmax=.5)
    c.force(1.15,['Spine','Spine1']);c.P[:,1]-=courbe(t,[(0,.02),(.55,.09),(.78,.06),(1.0,.02),(2.6,.035)]);pt=courbe(t,[(0,[-.28,.06,-.38]),(.55,[-.27,.02,-.49]),(.63,[-.36,-.05,-.22]),(.69,[-.36,-.08,.06]),(.78,[-.08,.20,.62]),(.86,[.20,.48,.52]),(1.0,[.47,.66,.36]),(2.6,[.49,.60,.28])]);ax=courbe(t,[(0,[-.50,-.32,-.80]),(.55,[-.42,-.28,-.86]),(.63,[-.90,-.33,-.28]),(.69,[-.90,-.30,.28]),(.78,[-.22,.04,.97]),(.86,[.58,.50,.62]),(1.0,[.74,.66,.06]),(2.6,[.70,.70,-.08])])
    c.epee(c.P+pt,ax,courbe(t,[(0,[-.35,0,1]),(.55,[-.35,0,1]),(.70,[-1,-.5,-.1]),(.8,[-.8,-.8,0]),(1.,[-.3,-1,.6]),(2.6,[-.3,-1,.5])]),1.35,70,rmax=175);c.deux_mains(.16,(.5,-.8,.2),1,65);regard(c,10);return c.pieds(ap,sol,colle=True)
if __name__=='__main__':
    BRUTS=sys.argv[1].rstrip('/')+'/'
    for n in sys.argv[2:] or G:G[n]().ecrit(n)
