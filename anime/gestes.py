# Les gestes de l'épisode 1 : vrais mouvements filmés (CMU), retouchés et ramenés au squelette de nos personnages (dossier mvt/, fabriqué par mvt/fabrique.py).
# Usage dans un plan :   mv=geste('charge');a.place(mv,T('charge',t),pos,cap,plus=plus('charge',t),ancre=0)
# Chaque geste commence face à -y (cap 0). ancre=0 : la hanche du début tombe sur pos et l'acteur avance vraiment ; sans ancre il reste sur place.
# python gestes.py [noms] [--sortie DOSSIER, sinon un dossier temporaire] : planche de contrôle de chaque geste (dessin rapide, sans Blender, 2 à 4 s par geste).
import os,sys,math,numpy as np
D=os.path.dirname(os.path.abspath(__file__))+'/'
if D not in sys.path:sys.path.insert(0,D)
from mouv import BVH,Acteur,vers
IPS=240       # les fichiers sont à 60 images/s ; ils sont adoucis et montés à 240 pour que les ralentis restent fluides (10 images du mouvement = 1 image du film)
SOL=.0766     # hauteur de la cheville quand le pied est à plat (notre squelette)
ENV={}        # mémoire : gestes déjà lus
# --- rotations
def rot(axe,a):   # rotation(s) d'angle a (radians, nombre ou tableau) autour d'un axe
    x=np.asarray(axe,float);x=x/np.linalg.norm(x,axis=-1,keepdims=True);a=np.asarray(a,float);x=np.broadcast_to(x,a.shape+(3,));z=np.zeros(a.shape);K=np.stack([np.stack([z,-x[...,2],x[...,1]],-1),np.stack([x[...,2],z,-x[...,0]],-1),np.stack([-x[...,1],x[...,0],z],-1)],-2)
    return np.eye(3)+np.sin(a)[...,None,None]*K+(1-np.cos(a))[...,None,None]*(K@K)
def quat(R):   # matrices -> quaternions (w,x,y,z)
    R=np.asarray(R,float);m=R.reshape(-1,3,3);t=np.trace(m,axis1=1,axis2=2);d=np.stack([t,m[:,0,0],m[:,1,1],m[:,2,2]],1);c=d.argmax(1);q=np.zeros((len(m),4))
    for k in range(4):
        e=c==k;n=m[e]
        if not len(n):continue
        if k==0:q[e]=np.stack([1+t[e],n[:,2,1]-n[:,1,2],n[:,0,2]-n[:,2,0],n[:,1,0]-n[:,0,1]],1)
        else:
            i=k-1;j=(i+1)%3;l=(i+2)%3;v=np.zeros((len(n),4));v[:,0]=n[:,l,j]-n[:,j,l];v[:,1+i]=1+n[:,i,i]-n[:,j,j]-n[:,l,l];v[:,1+j]=n[:,j,i]+n[:,i,j];v[:,1+l]=n[:,l,i]+n[:,i,l];q[e]=v
    return (q/np.linalg.norm(q,axis=1,keepdims=True)).reshape(R.shape[:-2]+(4,))
def mat3(q):
    q=q/np.linalg.norm(q,axis=-1,keepdims=True);w,x,y,z=np.moveaxis(q,-1,0);return np.stack([np.stack([1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],-1),np.stack([2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],-1),np.stack([2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)],-1)],-2)
def suite(q):   # même signe d'une image à l'autre
    s=np.sign((q[1:]*q[:-1]).sum(-1));s[s==0]=1;q=q.copy();q[1:]*=np.cumprod(s,0)[...,None];return q
def melange(A,B,k):   # rotation entre A et B (k=0 : A, 1 : B)
    a,b=quat(A),quat(B);s=np.sign((a*b).sum(-1,keepdims=True));s[s==0]=1;b=b*s;c=np.clip((a*b).sum(-1,keepdims=True),-1,1);o=np.arccos(c);k=np.asarray(k,float);k=k.reshape(k.shape+(1,)*(a.ndim-k.ndim));S=np.sin(o);f=S<1e-5;S=np.where(f,1,S);return mat3(np.where(f,a*(1-k)+b*k,(np.sin((1-k)*o)*a+np.sin(k*o)*b)/S))
def doux(x):x=np.clip(x,0,1);return x*x*(3-2*x)
def courbe(t,cles):   # courbe douce passant par des clés (seconde, valeur) ; la valeur peut être un vecteur. Pente nulle aux extrêmes : chaque clé est une vraie pose.
    K=np.array([c[0] for c in cles],float);V=np.array([c[1] for c in cles],float);V=V.reshape(len(K),-1);d=np.diff(V,axis=0)/np.diff(K)[:,None];m=np.zeros_like(V)
    if len(K)>2:h=np.diff(K)[:,None];a,b=d[:-1],d[1:];w1=2*h[1:]+h[:-1];w2=h[1:]+2*h[:-1];ok=a*b>0;m[1:-1]=np.where(ok,(w1+w2)/(w1/np.where(ok,a,1)+w2/np.where(ok,b,1)),0)
    t=np.clip(np.asarray(t,float),K[0],K[-1]);i=np.clip(np.searchsorted(K,t,'right')-1,0,len(K)-2);H=(K[i+1]-K[i])[...,None];x=((t-K[i])[...,None])/H;o=V[i]*(1+2*x)*(1-x)**2+m[i]*H*x*(1-x)**2+V[i+1]*x*x*(3-2*x)+m[i+1]*H*x*x*(x-1)
    return o[...,0] if np.ndim(cles[0][1])==0 else o
# --- un geste : se lit comme un BVH ordinaire (mêmes champs n,p,off,M,R,P), donc directement utilisable par Corps.place
class Geste:
    def __init__(s,n,p,off,R,P,appuis=True):
        """R : rotations monde (images, os, 3, 3) ; P : hanche (images, 3). appuis : ajoute, après la fin, des images debout pour que Acteur.regle trouve le vrai sol (même couché ou en plein saut)."""
        s.n,s.p,s.off=list(n),list(p),[np.array(o,float) for o in off];s.fin=len(R)-1;X=np.zeros((len(R),len(n),3));X[:,0]=P
        for j in range(1,len(n)):X[:,j]=X[:,p[j]]+np.einsum('tij,j->ti',R[:,p[j]],s.off[j])
        s.utile=len(R)
        if appuis:
            i=[s.n.index(k+'Foot') for k in('Left','Right')];bas=(X[:,i,1].min(1)<SOL+1e-4).sum();N=len(R);z=int(max(.25*N,bas/.10-N,8));d=-X0(s)[i,1].min()+SOL
            R=np.concatenate([R,np.broadcast_to(np.eye(3),(z,)+R.shape[1:])]);X=np.concatenate([X,np.broadcast_to(X0(s)+[0,d,0],(z,len(n),3))])
        s.R,s.P=R,X;s.M=np.zeros((len(R),1))
    def coupe(s):return s.R[:s.utile],s.P[:s.utile,0]
def X0(s):   # articulations dans la pose de repos
    X=np.zeros((len(s.n),3))
    for j in range(1,len(s.n)):X[j]=X[s.p[j]]+s.off[j]
    return X
def monte(R,P,f0,f1):   # change la cadence f0 -> f1 (courbes cubiques, pas d'escalier)
    N=len(P);t=np.arange(int((N-1)*f1/f0)+1)*f0/f1;i=np.minimum(t.astype(int),N-2);x=(t-i)
    def c(V):
        V=np.concatenate([2*V[:1]-V[1:2],V,2*V[-1:]-V[-2:-1]]);X=x.reshape((-1,)+(1,)*(V.ndim-1));a,b,c_,d=V[i],V[i+1],V[i+2],V[i+3];return b+.5*X*(c_-a+X*(2*a-5*b+4*c_-d+X*(3*(b-c_)+d-a)))
    return mat3(c(suite(quat(R)))),c(P)
def lis(f):   # lit un fichier de mvt/ et le monte à 240 images/s
    b=BVH(f if os.path.isabs(f) else D+'mvt/'+f);R,P=monte(b.R,b.P[:,0],60,IPS);return Geste(b.n,b.p,b.off,R,P)
# --- mains (les mouvements filmés n'animent pas les doigts)
INCL=math.radians(20)   # la lame penche de 20° vers l'avant de la main
def _main(a,K):
    c='.'+K;h=lambda n:a.h[a.i[n+c]];u=lambda v:v/np.linalg.norm(v);x=u(h('finger2-1')-h('finger5-1'));d=h('finger3-1')-h('wrist');d=u(d-x*(x@d));n=np.cross(x,d);return x,d,n*np.sign(n@(h('finger1-3')-h('wrist')))   # axe petit doigt -> index, direction de la main, paume
def paume(a,K):x,d,n=_main(a,K);c='.'+K;return (a.h[a.i['finger2-1'+c]]+a.h[a.i['finger5-1'+c]])/2-a.h[a.i['wrist'+c]]+n*.021-d*.011   # centre de la main fermée, par rapport au poignet
def prise(a,K='R'):
    """Matrice 4x4 (pose de repos, repère Blender) qui met dans la main K un objet modélisé ainsi : poignée centrée sur l'origine, lame vers +Z, tranchant vers +X. Ensuite objet.matrix_world=a.attache('wrist.'+K)@Matrix(prise(a))."""
    x,d,n=_main(a,K);z=math.cos(INCL)*x+math.sin(INCL)*d;e=math.cos(INCL)*d-math.sin(INCL)*x;C=np.array([[1,0,0],[0,0,-1],[0,1,0]],float);M=np.eye(4);M[:3,:3]=C@np.stack([e,np.cross(z,e),z],1);M[:3,3]=C@(a.h[a.i['wrist.'+K]]+paume(a,K));return M
# degrés de flexion des 3 phalanges : (index, majeur, annulaire, auriculaire), écart des doigts, pouce (rotations des 3 os, en degrés, dans le repère de la main)
DOIGTS={'poing':([(72,98,62),(78,100,62),(80,100,62),(80,98,62)],0,(-18,-5,-1,27,21,-44,21,32,-55)),'epee':([(52,70,38),(60,74,42),(66,78,44),(72,80,44)],0,(-13,21,-6,18,12,-23,20,14,-31)),
 'ouverte':([(-4,6,4),(-2,6,4),(-2,8,5),(-4,8,5)],7,(6,6,3,0,3,-2,0,3,-2)),'detendue':([(16,24,12),(20,28,15),(25,32,17),(30,34,18)],1,(-6,4,-2,5,5,-6,6,5,-9)),
 'plaquee':([(-14,3,2),(-14,3,2),(-14,3,2),(-14,3,2)],10,(10,4,8,0,0,0,0,0,0)),'crispee':([(-12,34,30),(-12,36,32),(-12,36,32),(-12,36,32)],10,(6,10,4,8,6,-16,10,8,-22))}
def mains(nom,cotes='LR',force=1.):
    """Rotations des doigts à passer dans `plus` : poing, epee, ouverte, detendue, plaquee (contre un mur), crispee (arrête un poing géant). mains('poing','L')|mains('epee','R') pour deux mains différentes."""
    a=_corps();F,ec,po=DOIGTS[nom];o={}
    for K in cotes:
        c='.'+K;x,d,n=_main(a,K);h=lambda q:a.h[a.i[q+c]]
        for i,f in enumerate(F):
            k=i+2;v=h(f'finger{k}-2')-h(f'finger{k}-1');ax=np.cross(v,n);E=rot(n,math.radians(ec*(1.5-i))*(1 if np.cross(n,d)@x>0 else -1)*force)
            for q in range(3):o[f'finger{k}-{q+1}{c}']=(E if q==0 else np.eye(3))@rot(ax,math.radians(f[q])*force)
        B=np.stack([x,d,n],1)*(1 if K=='L' else -1)
        for q in range(3):r=B@np.radians(po[3*q:3*q+3])*force;o[f'finger1-{q+1}{c}']=rot(r+1e-9,np.linalg.norm(r))
    return o
_A=None
def _corps():
    global _A
    if _A is None:_A=Acteur(D+'perso/noe.npz')
    return _A
# --- le répertoire : nom -> (fichier, image de début, image de fin, vitesse, notes). Images comptées à 240 par seconde, comme celles de place().
GESTES={
 'marche_lourde':('marche_lourde.bvh',0,1608,1.,'Noé chargé, buste penché, poings sur les bretelles du sac. Avance de 3,9 m. CMU 142_05'),
 'marche_equipe_0':('marche_equipe_0.bvh',0,1436,1.,'pas décidé, 5,5 m. CMU 82_09'),
 'marche_equipe_1':('marche_equipe_1.bvh',0,1436,1.,'pas rapide et souple, 7,1 m. CMU 139_28'),
 'marche_equipe_2':('marche_equipe_2.bvh',0,1436,1.,'pas tranquille, 5,7 m. CMU 91_23'),
 'marche_equipe_3':('marche_equipe_3.bvh',0,1436,1.,'pas prudent, 4,3 m. CMU 137_42'),
 'debout_heros':('debout_heros.bvh',0,1584,1.,'jambes écartées, épée basse main droite, respire. CMU 137_41'),
 'debout_appuye':('debout_appuye.bvh',0,1584,1.,"les deux mains posées sur le pommeau d'une épée plantée : poser l'épée dans le décor, pommeau en POMMEAU, ne pas l'attacher à la main. CMU 137_41"),
 'recul':('recul.bvh',0,828,1.,'recule de 2,5 m sans quitter le Colosse des yeux. CMU 76_11'),
 'recul_1':('recul_1.bvh',0,968,1.,'autre personne, plus lourd, 2,5 m. CMU 76_11 en miroir'),
 'recul_2':('recul_2.bvh',0,920,1.,"recule de 2,5 m en se protégeant le visage d'un avant-bras, l'autre main tendue. CMU 76_11, bras construits"),
 'fuite_0':('fuite_0.bvh',0,956,1.,"part de l'arrêt, 14,8 m. CMU 104_53"),
 'fuite_1':('fuite_1.bvh',0,956,1.,"part de l'arrêt, 15,7 m. CMU 127_03"),
 'fuite_2':('fuite_2.bvh',0,956,1.,"part de l'arrêt, 15,6 m. CMU 16_55"),
 'fuite_3':('fuite_3.bvh',0,956,1.,"part de l'arrêt, 12,7 m. CMU 143_03"),
 'frappe_porte':('frappe_porte.bvh',0,680,1.,'quatre coups des deux poings. La porte est à PORTE (0,66 m) devant la hanche de départ. Corps CMU 82_17, bras construits'),
 'se_retourne':('se_retourne.bvh',0,912,1.,'face à la même porte (PORTE), se retourne en 1,6 s, dos et paumes plaqués, lève les yeux ; à placer au même pos que frappe_porte, dans un nouveau plan. Sans sac à dos : avec le sac, éloigner la porte de 0,19 m. CMU 69_39'),
 'ramasse':('ramasse.bvh',0,720,1.,"se baisse, ferme la main à 0,90 s, relève l'épée devant lui ; avant 0,90 s l'épée est au sol (la poser là où attache('wrist.R')@prise la met à 0,90 s), ensuite l'attacher. CMU 137_40"),
 'charge':('charge.bvh',0,564,1.,'court 8 m, saute et abat la lame à deux mains ; couper sur la fin, il est encore en pleine course. CMU 104_54 et bras construits'),
 'couche':('couche.bvh',0,1440,1.,'sans sac à dos (il passerait 19 cm sous le sol) ; sur le dos, tête vers +y Blender et pieds vers -y (cap 0), souffle court ; se répète sans couture. Pose CMU 140_08, respiration construite'),
 'se_releve':('se_releve.bvh',0,1032,1.,'sans sac à dos ; part de la pose de couche, finit debout 0,8 m plus loin. CMU 140_08'),
 'bloque':('bloque.bvh',0,648,1.,"arrête le poing de la main GAUCHE (paume en PAUME au contact, 0,33 m plus bas juste après), épée basse à droite. Les pieds s'enfoncent exprès de 5 cm : mettre des débris autour. CMU 140_06 et gestes construits"),
 'coup_epee':('coup_epee.bvh',0,624,1.,'un grand coup à deux mains, du bas à droite vers le haut à gauche, fin tenue. CMU 124_07 (batteur de base-ball), bras construits'),
 'apres_combat':('apres_combat.bvh',0,1584,1.,'épée basse, tête penchée, souffle fort, relève un peu la tête vers 4 s. CMU 139_02')}
MAINS={       # mains conseillées : nom -> (gauche, droite) ou [(seconde, gauche, droite), …]. Sans entrée : détendues
 'marche_lourde':('poing','poing'),'debout_heros':('detendue','epee'),'debout_appuye':('epee','epee'),'apres_combat':('detendue','epee'),'recul':('ouverte','ouverte'),'recul_1':('ouverte','ouverte'),'recul_2':('crispee','ouverte'),
 'fuite_0':('poing','poing'),'fuite_1':('detendue','detendue'),'fuite_2':('ouverte','ouverte'),'fuite_3':('poing','poing'),'frappe_porte':('poing','poing'),'se_retourne':[(0,'poing','poing'),(.9,'plaquee','plaquee')],
 'ramasse':[(0,'detendue','detendue'),(.55,'plaquee','ouverte'),(.70,'plaquee','epee'),(1.6,'detendue','epee')],'se_releve':[(0,'detendue','detendue'),(1.15,'plaquee','plaquee'),(2.35,'detendue','detendue')],'charge':[(0,'poing','epee'),(1.25,'epee','epee')],'bloque':('crispee','epee'),'coup_epee':('epee','epee')}
ACCENTS={'frappe_porte':[.30,.62,.94,1.52],'ramasse':[.90],'charge':[1.80],'bloque':[.50],'coup_epee':[.78]}   # secondes exactes des contacts, à vitesse 1
ARMES={'ramasse':1.,'charge':1.,'debout_heros':1.35,'apres_combat':1.35,'bloque':1.35,'coup_epee':1.35}   # longueur de l'épée dessinée sur la planche (sans entrée : pas d'épée)
# repères en mètres, comptés depuis la hanche de départ : (x = gauche du personnage, hauteur, devant lui). Dans Blender avec cap 0 et pos (X,Y) : (X+x, Y-devant, hauteur)
PORTE=.66                       # distance de la porte pour frappe_porte et se_retourne
POMMEAU=(0.,1.17,.44)           # haut du pommeau de l'épée plantée pour debout_appuye
PAUME=(.13,2.03,.25)            # centre de la paume gauche au contact pour bloque
def geste(nom):   # le mouvement, prêt pour place() ; gardé en mémoire
    if not isinstance(nom,str):return nom
    f=GESTES[nom][0]
    if f not in ENV:ENV[f]=lis(f)
    return ENV[f]
def T(nom,s):   # seconde du plan -> image du mouvement (bloquée au début et à la fin du geste)
    if not isinstance(nom,str):return float(min(max(s*IPS,0),nom.fin))
    _,a,b,v,_=GESTES[nom];return float(min(max(a+s*v*IPS,a),b))
def duree(nom):
    if not isinstance(nom,str):return nom.fin/IPS
    _,a,b,v,_=GESTES[nom];return (b-a)/IPS/v
def accents(nom):return [x/GESTES[nom][3] for x in ACCENTS.get(nom,[])]   # secondes des contacts (pour le son et les effets), sans ralenti
def plus(nom,s=0.,autre=None):   # doigts conseillés pour ce geste à cette seconde ; autre : rotations en plus {os: matrice}
    m=MAINS.get(nom,('detendue','detendue'));s=s*GESTES[nom][3]
    if isinstance(m,list):
        i=max([k for k,x in enumerate(m) if x[0]<=s] or [0]);o=mains(m[i][1],'L')|mains(m[i][2],'R')
        if i and s-m[i][0]<.12:k=doux((s-m[i][0])/.12);p=mains(m[i-1][1],'L')|mains(m[i-1][2],'R');o={q:melange(p[q],o[q],k) for q in o}
    else:o=mains(m[0],'L')|mains(m[1],'R')
    for q,r in (autre or {}).items():o[q]=o.get(q,np.eye(3))@r
    return o
# --- enchaîner deux gestes
def _rejoint(A,i,B,j,tourne=True):   # rotation et décalage qui posent la hanche de B (image j) sur celle de A (image i)
    c=lambda R:math.atan2(R[0,2],R[2,2]);a=c(A.R[i,0])-c(B.R[j,0]) if tourne else 0;Y=rot([0,1,0],a);d=A.P[i,0]-Y@B.P[j,0];d[1]=0;return Y,d
def fondu(mvA,TA,mvB,TB,k,tourne=True):
    """Une seule pose, entre A (k=0) et B (k=1) ; B est amené sur la hanche de A. À utiliser avec place(mv,0,…)."""
    A,B=geste(mvA),geste(mvB);i,j=int(TA),int(TB);Y,d=_rejoint(A,i,B,j,tourne);k=float(doux(k));return Geste(A.n,A.p,A.off,melange(A.R[i],Y@B.R[j],np.full(len(A.n),k))[None],(A.P[i,0]*(1-k)+(Y@B.P[j,0]+d)*k)[None])
def enchaine(nomA,tA,nomB,tB=0.,lien=.3,tourne=True):
    """Nouveau mouvement : A jusqu'à tA secondes, puis B à partir de tB, mélangés pendant `lien` secondes. Renvoie un geste : geste(x), T(x,secondes) et duree(x) marchent dessus."""
    def image(n,t):return T(n,t)
    A,B=geste(nomA),geste(nomB);va=GESTES[nomA][3] if isinstance(nomA,str) else 1;vb=GESTES[nomB][3] if isinstance(nomB,str) else 1;n=int(lien*IPS);a0=T(nomA,0);a1=T(nomA,tA);b0=T(nomB,tB);b1=T(nomB,1e9);N1=int((a1-a0)/va);N2=int((b1-b0)/vb);Y,d=_rejoint(A,int(a1),B,int(b0),tourne)
    ia=np.minimum(a0+np.arange(N1+n)*va,T(nomA,1e9)).astype(int);ib=np.minimum(b0+np.arange(N2)*vb,b1).astype(int);Ra,Pa=A.R[ia],A.P[ia,0];Rb,Pb=Y@B.R[ib],B.P[ib,0]@Y.T+d;k=doux(np.arange(n)/n);R=np.concatenate([Ra[:N1],melange(Ra[N1:],Rb[:n],k),Rb[n:]]);P=np.concatenate([Pa[:N1],Pa[N1:]*(1-k[:,None])+Pb[:n]*k[:,None],Pb[n:]]);return Geste(A.n,A.p,A.off,R,P)
# --- le temps « anime »
STYLE={'frappe_porte':dict(gel=1,lent=.6,tenue=.12,elan=.2),'ramasse':dict(gel=0,lent=.5,tenue=.3,elan=.3),'bloque':dict(gel=4,lent=.20,tenue=.7,elan=.4),'coup_epee':dict(gel=3,lent=.15,tenue=.6,elan=.5)}      # réglages propres à un geste
def _table(C,gel,lent,tenue,elan):   # courbe (secondes du plan, secondes du geste)
    X,U=[0.],[0.];x=u=0.;v=np.linspace(0,1,25)[1:];r=lent+(1-lent)/4
    for i,c in enumerate(C):
        w=max(1e-4,min(elan,c-u));x+=c-w-u;u=c-w;X.append(x);U.append(u);X+=list(x+w*v);U+=list(u+w*(.55*v+.45*v**3));x+=w;u=c   # on retient, puis on accélère
        x+=gel/24;X.append(x);U.append(u)   # arrêt sur image
        h=min(tenue,(C[i+1]-c)*.4/r if i+1<len(C) else tenue)
        if h>0:X+=list(x+h*v);U+=list(u+h*(lent*v+(1-lent)*v**4/4));x+=h;u+=h*r   # ralenti, puis retour à la vitesse normale
    return np.array(X+[x+99]),np.array(U+[u+99])
def ralenti(t,cle,gel=3,lent=.22,tenue=.55,elan=.5):
    """Seconde du plan -> seconde du geste. cle : nom du geste, ou seconde(s) du choc. Avant le choc on retient puis on accélère (le premier contact tombe à la seconde prévue) ; au contact, arrêt de `gel` images du film (24/s) ; puis ralenti à `lent` fois la vitesse, qui revient à la normale en `tenue` secondes."""
    if isinstance(cle,str):q=STYLE.get(cle,{});gel,lent,tenue,elan=q.get('gel',gel),q.get('lent',lent),q.get('tenue',tenue),q.get('elan',elan);cle=accents(cle)
    k=(tuple(np.atleast_1d(cle).tolist()),gel,lent,tenue,elan)
    if k not in ENV:ENV[k]=_table(*k)
    return float(np.interp(t,*ENV[k]))
def choc(cle,i=0,**k):   # seconde du plan où tombe le choc numéro i quand on passe par ralenti()
    c=accents(cle)[i] if isinstance(cle,str) else float(np.atleast_1d(cle)[i]);a,b=0.,90.
    for _ in range(40):
        m=(a+b)/2
        if ralenti(m,cle,**k)<c-1e-6:a=m
        else:b=m
    return b
# --- planche de contrôle : dessin rapide des polygones, sans Blender
TON={'corps':(205,170,150),'top':(112,114,122),'bottom':(70,72,82),'shoes':(45,42,40),'hair':(25,22,22)}
def dessine(a,G,P,az=35,ht=10,taille=(200,280),haut=2.3,centre=None,barres=(),sol=True,murs=()):
    """Image PIL du corps. az, ht : côté et hauteur de la caméra (degrés) ; en rouge : ce qui passe sous le sol. barres : [(a,b,couleur,largeur)]."""
    from PIL import Image,ImageDraw
    w,hh=taille[0]*2,taille[1]*2;im=Image.new('RGB',(w,hh),(150,156,166));d=ImageDraw.Draw(im);A,E=math.radians(az),math.radians(ht);C=np.array([[1,0,0],[0,math.cos(E),-math.sin(E)],[0,math.sin(E),math.cos(E)]])@np.array([[math.cos(A),0,-math.sin(A)],[0,1,0],[math.sin(A),0,math.cos(A)]]);c=np.array(centre if centre is not None else [P[0,0],0,P[0,2]],float);k=hh/haut;oy=hh*.9
    def pr(V):q=(V-c)@C.T;return np.stack([w/2+q[...,0]*k,oy-q[...,1]*k],-1),q[...,2]
    if sol:
        b=np.array([round(c[0]*2)/2,0,round(c[2]*2)/2])
        for x in np.arange(-3,3.01,.5):
            for s in(([x,0,-3],[x,0,3]),([-3,0,x],[3,0,x])):p,_=pr(np.array(s,float)+b);d.line([tuple(p[0]),tuple(p[1])],fill=(126,132,142),width=2)
    for m in murs:p,_=pr(np.array(m,float));d.polygon([tuple(x) for x in p],fill=(122,118,112))
    Q,Z,K=[],[],[];L=np.array([.45,.65,.6]);L/=np.linalg.norm(L)
    for nom,t in TON.items():
        if nom not in a.m:continue
        m=a.m[nom];V=a.peau(G,P,nom);p,z=pr(V);F=m['F'][:,:,0];f=((V-c)@C.T)[F];n=np.cross(f[:,2]-f[:,0],f[:,3]-f[:,1]);n/=np.linalg.norm(n,axis=1)[:,None]+1e-12;vu=(n[:,2]>-.05)|(nom=='hair');g=.35+.65*np.clip(np.abs(n@L) if nom=='hair' else n@L,0,1);co=np.clip(np.array(t)*g[vu,None]*1.1,0,255).astype(int);co[V[F][vu][:,:,1].min(1)<-.02]=(230,40,40);Q.append(p[F][vu]);Z.append(z[F][vu].mean(1));K.append(co)
    for u,v,col,ep in barres:
        n=max(2,int(np.linalg.norm(v-u)/.03));y=np.linspace(0,1,n+1)[:,None];p,z=pr(u*(1-y)+v*y);e=p[-1]-p[0];e=np.array([-e[1],e[0]])/(np.linalg.norm(e)+1e-9)*ep*k/2;Q.append(np.stack([p[:-1]-e,p[:-1]+e,p[1:]+e,p[1:]-e],1));Z.append((z[:-1]+z[1:])/2);K.append(np.tile(col,(n,1)))
    o=np.argsort(np.concatenate(Z));Q=np.concatenate(Q).round(1).tolist();K=np.concatenate(K).tolist()
    for i in o:d.polygon([tuple(x) for x in Q[i]],fill=tuple(K[i]))
    return im.resize(taille,Image.LANCZOS)
def vignette(nom,s,az=35,taille=(230,300),suit=True,**k):   # une image du geste à la seconde s, avec ses mains et son épée
    from PIL import ImageDraw
    a=_corps();mv=geste(nom)
    if getattr(a,'b',None) is not mv:a.regle(mv)
    G,P=a.pose(T(nom,s),plus(nom,s));l=ARMES.get(nom,0);b=()
    if l:
        i=a.i['wrist.R'];x,d,_=_main(a,'R');z=G[i]@(math.cos(INCL)*x+math.sin(INCL)*d);o=P[i]+G[i]@paume(a,'R');q=G[i]@(math.cos(INCL)*d-math.sin(INCL)*x);b=[(o-z*(.10 if l<1.2 else .26),o+z*.11,(70,50,40),.035),(o+z*.11-q*.11,o+z*.11+q*.11,(90,90,100),.03),(o+z*.12,o+z*(.12+l),(225,228,238),.05)]
    k.setdefault('centre',None if suit else [0,0,0]);im=dessine(a,G,P,az,taille=taille,barres=b,**k);ImageDraw.Draw(im).text((4,2),f'{nom} {s:.2f}s',fill=(0,0,0));return im
def planche(nom,n=6,vues=(35,),secondes=None,**k):
    from PIL import Image
    S=secondes if secondes is not None else np.linspace(0,duree(nom),n);V=[[vignette(nom,s,az,**k) for s in S] for az in vues];w,h=V[0][0].size;I=Image.new('RGB',(w*len(S),h*len(V)))
    for j,l in enumerate(V):
        for i,x in enumerate(l):I.paste(x,(i*w,j*h))
    return I
if __name__=='__main__':
    import time
    a=sys.argv[1:];so=None
    if '--sortie' in a:i=a.index('--sortie');so=a[i+1].rstrip('/')+'/';del a[i:i+2]
    if so is None:import tempfile;so=tempfile.mkdtemp(prefix='gestes_')+'/'   # jamais d'image dans le dépôt
    os.makedirs(so,exist_ok=True);print('planches dans',so)
    for nom in a or GESTES:
        t=time.time();s=sorted(set(np.linspace(0,duree(nom),6).tolist())) ;c=accents(nom)
        if c:i=int(np.argmin([abs(x-c[0]) for x in s[1:-1]]))+1;s[i]=c[0]   # le choc est toujours montré
        planche(nom,secondes=s).save(so+nom+'.jpg',quality=88);print(f'{nom:16s} {duree(nom):5.2f} s  choc {[round(x,2) for x in c]}  planche en {time.time()-t:.1f} s',flush=True)
