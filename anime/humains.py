# Les humains réalistes de la série : Noe, Victor, veilleur(i). Données fabriquées par humains_prep.py.
# a=Noe(sac=True);a.expression('peur',1);a.regard(.2,0);a.place(BVH('x.bvh'),T,(0,0,0),cap)
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from commun import *
import json
# --- outils de matières
def nd(N,t,**k):
    n=N.new('ShaderNode'+t)
    for q,v in k.items():
        if q.startswith('i'):n.inputs[int(q[1:])].default_value=v
        else:setattr(n,q,v)
    return n
def calc(N,L,op,a,b=None,c=None):
    n=nd(N,'Math',operation=op)
    for i,v in enumerate((a,b,c)):
        if v is None:continue
        if hasattr(v,'node'):L.new(v,n.inputs[i])
        else:n.inputs[i].default_value=v
    return n.outputs[0]
def plage(N,L,x,a,b,c=0.,d=1.,doux=False):
    n=nd(N,'MapRange',i1=a,i2=b,i3=c,i4=d)
    if doux:n.interpolation_type='SMOOTHSTEP'
    L.new(x,n.inputs[0]);return n.outputs[0]
def melange(N,L,k,a,b,mode='MIX'):
    n=nd(N,'Mix',data_type='RGBA',blend_type=mode,clamp_result=False)
    for i,v in((0,k),(6,a),(7,b)):
        if hasattr(v,'node'):L.new(v,n.inputs[i])
        else:n.inputs[i].default_value=(*v,1) if isinstance(v,tuple) and len(v)==3 else v
    return n.outputs[2]
def valeur(N,v=0.):n=nd(N,'Value');n.outputs[0].default_value=v;return n.outputs[0]
def nd_borne(N,L,x):q=nd(N,'Clamp');L.new(x,q.inputs[0]);return q.outputs[0]
def m_peau(nom,tex):   # peau : photo + pores + gras + suie ; renvoie (matière, réglage de la suie)
    m,N,L,b=mat(nom,Subsurface_Weight=.55,Subsurface_Scale=.0055,Specular_IOR_Level=.42,Coat_Weight=.10,Coat_Roughness=.28);b.inputs['Subsurface Radius'].default_value=(1,.32,.16)
    t=img(N,tex+'-peau.jpg');t.interpolation='Cubic';r=img(N,tex+'-peau-r.jpg',False);r.interpolation='Cubic';c=nd(N,'SeparateColor');L.new(r.outputs[0],c.inputs[0]);su=valeur(N);uv=nd(N,'TexCoord').outputs['UV']
    # suie : voile gris-brun translucide (joues, front, arête du nez) ; la peau ne perd jamais plus de 45 % de sa clarté
    k=calc(N,L,'MULTIPLY',plage(N,L,c.outputs[2],.16,.60,.15,1.,True),nd_borne(N,L,su));gr=bruit(N,L,uv,60.,5.,.7);k=calc(N,L,'MULTIPLY',k,plage(N,L,gr,.30,.70,.72,1.));L.new(melange(N,L,1.,t.outputs[0],melange(N,L,k,(1.,1.,1.),(.59,.545,.515)),'MULTIPLY'),b.inputs['Base Color'])
    L.new(calc(N,L,'ADD',calc(N,L,'MULTIPLY',c.outputs[1],.84),calc(N,L,'MULTIPLY',k,.16)),b.inputs['Roughness'])
    v=nd(N,'TexVoronoi');v.inputs['Scale'].default_value=620;L.new(uv,v.inputs['Vector']);p=relief(N,L,b,c.outputs[0],.55,.0011);relief(N,L,b,plage(N,L,v.outputs['Distance'],0,.45),.16,.0005,p);return m,su
BRAISE=(1.,.20,.025)
def m_oeil(nom,tex,clair=1.,teinte=(1,1,1)):   # blanc de l'oeil + iris qui peut s'allumer ; renvoie (matière, réglage de la braise)
    m,N,L,b=mat(nom,Roughness=.20,Specular_IOR_Level=.4,Subsurface_Weight=.10,Subsurface_Scale=.003);t=img(N,tex);t.interpolation='Cubic';uv=nd(N,'TexCoord').outputs['UV'];d=None
    for cu,cv in((.7055,.7000),(.2890,.2915)):q=nd(N,'VectorMath',operation='DISTANCE');q.inputs[1].default_value=(cu,cv,0);L.new(uv,q.inputs[0]);d=q.outputs[1] if d is None else calc(N,L,'MINIMUM',d,q.outputs[1])
    ir=plage(N,L,d,.112,.122,1,0,True);br=valeur(N);blanc=melange(N,L,plage(N,L,d,.14,.28,.0,.6,True),melange(N,L,1.,t.outputs[0],(.86,.80,.78),'MULTIPLY'),(.50,.30,.26),'MULTIPLY');iris=melange(N,L,1.,t.outputs[0],tuple(clair*x for x in teinte),'MULTIPLY');L.new(melange(N,L,ir,blanc,iris),b.inputs['Base Color'])
    g=nd(N,'RGBToBW');L.new(t.outputs[0],g.inputs[0]);f=calc(N,L,'MULTIPLY',plage(N,L,d,.030,.050,0,1,True),ir);ray=nd(N,'TexNoise');ray.inputs['Scale'].default_value=75;L.new(uv,ray.inputs['Vector']);f=calc(N,L,'MULTIPLY',f,plage(N,L,ray.outputs[0],.35,.65,.35,1.3));e=melange(N,L,plage(N,L,d,.045,.100,1,0,True),BRAISE,(1.,.62,.20));L.new(e,b.inputs['Emission Color']);L.new(calc(N,L,'MULTIPLY',f,calc(N,L,'MULTIPLY',br,1.5)),b.inputs['Emission Strength']);return m,br
def m_cornee(nom='cornee'):   # fine couche d'eau : seulement des reflets
    m,N,L,b=mat(nom);o=N['Material Output'];N.remove(b);f=nd(N,'Fresnel');f.inputs[0].default_value=1.42;tr=nd(N,'BsdfTransparent');gl=nd(N,'BsdfAnisotropic');gl.inputs['Roughness'].default_value=.035;x=nd(N,'MixShader');L.new(calc(N,L,'MULTIPLY',f.outputs[0],1.25),x.inputs[0]);L.new(tr.outputs[0],x.inputs[1]);L.new(gl.outputs[0],x.inputs[2]);L.new(x.outputs[0],o.inputs[0]);return m
def m_poil(nom,coul,rug=.34,alpha=None):   # cils, sourcils, barbe en rubans
    m,N,L,b=mat(nom,Base_Color=coul,Roughness=rug,Specular_IOR_Level=.35)
    if alpha:t=img(N,alpha);L.new(t.outputs['Alpha'],b.inputs['Alpha'])
    return m
def m_dents():m,N,L,b=mat('dents',Roughness=.18,Subsurface_Weight=.2,Subsurface_Scale=.002);L.new(img(N,'h-dents.png').outputs[0],b.inputs['Base Color']);return m
def m_cheveux(nom,coul,rug=.28,variation=.35,indice=1.50):   # vraies mèches (courbes)
    m,N,L,b=mat(nom);o=N['Material Output'];N.remove(b);h=nd(N,'BsdfHairPrincipled');h.parametrization='COLOR'if 1 else 'MELANIN';i=nd(N,'HairInfo');c=melange(N,L,i.outputs['Random'],tuple(x*(1-variation) for x in coul),tuple(x*(1+variation) for x in coul));L.new(c,h.inputs['Color']);h.inputs['Roughness'].default_value=rug;h.inputs['Radial Roughness'].default_value=rug*1.25;h.inputs['Random Roughness'].default_value=.3;h.inputs['IOR'].default_value=indice;L.new(i.outputs['Random'],h.inputs['Random']);L.new(h.outputs[0],o.inputs[0]);return m
def repos(N):return nd(N,'Attribute',attribute_name='repos').outputs['Vector']   # point du tissu avant mouvement : les motifs collent à l'habit
def bruit(N,L,v,ech,det=3.,rug=.5,tordu=0.,etire=None):
    if etire:x=nd(N,'VectorMath',operation='MULTIPLY');x.inputs[1].default_value=etire;L.new(v,x.inputs[0]);v=x.outputs[0]
    n=nd(N,'TexNoise');n.inputs['Scale'].default_value=ech;n.inputs['Detail'].default_value=det;n.inputs['Roughness'].default_value=rug;n.inputs['Distortion'].default_value=tordu;L.new(v,n.inputs['Vector']);return n.outputs[0]
def m_tissu(nom,coul,grain=900.,chine=.45,cote=False,couture=False,salete=(.05,.042,.035),sale=.35,rug=.88,velours=.35,plis=.35,trame=False,tons=None):
    m,N,L,b=mat(nom,Roughness=rug,Specular_IOR_Level=.22,Sheen_Weight=velours,Sheen_Roughness=.45);v=repos(N);uv=nd(N,'SeparateXYZ');L.new(nd(N,'TexCoord').outputs['UV'],uv.inputs[0]);f=bruit(N,L,v,grain,2.,.6);g_=bruit(N,L,v,7.,4.,.55);c=coul
    if tons:
        r=nd(N,'ValToRGB');r.color_ramp.interpolation='CONSTANT'
        while len(r.color_ramp.elements)<len(tons):r.color_ramp.elements.new(.5)
        for e,(p_,q) in zip(r.color_ramp.elements,tons):e.position=p_;e.color=(*q,1)
        L.new(uv.outputs[0],r.inputs[0]);c=r.outputs[0]
    k=plage(N,L,f,.32,.68,1-chine,1+chine);x=nd(N,'VectorMath',operation='SCALE')
    if hasattr(c,'node'):L.new(c,x.inputs[0])
    else:x.inputs[0].default_value=c
    L.new(calc(N,L,'MULTIPLY',k,plage(N,L,g_,.3,.7,.82,1.18)),x.inputs['Scale']);L.new(melange(N,L,plage(N,L,bruit(N,L,v,4.3,6.,.65,.6),.50,.78,0,sale,True),x.outputs[0],salete),b.inputs['Base Color'])
    p=relief(N,L,b,bruit(N,L,v,16.,3.,.45,1.2,(1,1,.55)),plis,.012)
    if trame:
        for d_ in('X','Z'):w=nd(N,'TexWave',bands_direction=d_);w.inputs['Scale'].default_value=210.;L.new(v,w.inputs['Vector']);p=relief(N,L,b,w.outputs[1],.16,.0004,p)
    if cote:   # bord-côte
        w=calc(N,L,'MULTIPLY',plage(N,L,calc(N,L,'SINE',calc(N,L,'MULTIPLY',uv.outputs[0],6.283/.0052)),-.6,.8,0,1,True),uv.outputs[1]);p=relief(N,L,b,w,.9,.0016,p)
    if couture:   # piqûre à 5 mm du bord
        d=calc(N,L,'ABSOLUTE',calc(N,L,'SUBTRACT',uv.outputs[0],.0055));t=calc(N,L,'GREATER_THAN',calc(N,L,'SINE',calc(N,L,'MULTIPLY',uv.outputs[1],6.283/.0042)),-.45);p=relief(N,L,b,calc(N,L,'SUBTRACT',calc(N,L,'MULTIPLY',plage(N,L,d,.0006,.0011,1,0),t),calc(N,L,'MULTIPLY',plage(N,L,d,.0006,.0035,1,0),.8)),.8,.0012,p)
    relief(N,L,b,f,.35,.0005,p);return m
def m_metal(nom,tons,rug=.38):   # métal ou plastique usé ; tons : (position, couleur, métal)
    m,N,L,b=mat(nom,Roughness=rug,Metallic=1.);v=repos(N);uv=nd(N,'SeparateXYZ');L.new(nd(N,'TexCoord').outputs['UV'],uv.inputs[0]);r=nd(N,'ValToRGB');r.color_ramp.interpolation='CONSTANT'
    while len(r.color_ramp.elements)<len(tons):r.color_ramp.elements.new(.5)
    for e,(p_,q,a) in zip(r.color_ramp.elements,tons):e.position=p_;e.color=(*q,a)
    L.new(uv.outputs[0],r.inputs[0]);n=bruit(N,L,v,38.,6.,.7,.8);us=plage(N,L,n,.54,.66,0,.55,True);L.new(melange(N,L,us,r.outputs[0],(.10,.085,.07)),b.inputs['Base Color']);L.new(calc(N,L,'MULTIPLY',r.outputs[1],calc(N,L,'SUBTRACT',1.,us)),b.inputs['Metallic']);L.new(plage(N,L,n,.3,.7,rug*.75,rug*1.45),b.inputs['Roughness']);relief(N,L,b,bruit(N,L,v,420.,3.,.6),.12,.0005);return m
def m_plaque(nom,coul,met=.85):   # plaque d'armure peinte : arêtes usées jusqu'au métal (U.x = distance au bord)
    m,N,L,b=mat(nom,Metallic=met,Roughness=.4);v=repos(N);uv=nd(N,'SeparateXYZ');L.new(nd(N,'TexCoord').outputs['UV'],uv.inputs[0]);n=bruit(N,L,v,55.,6.,.7,.5);g_=bruit(N,L,v,9.,5.,.6);us=calc(N,L,'MAXIMUM',plage(N,L,calc(N,L,'ADD',uv.outputs[0],calc(N,L,'MULTIPLY',n,.006)),.0035,.0062,1,0,True),plage(N,L,n,.66,.72,0,.8,True));c=melange(N,L,plage(N,L,g_,.35,.7,0,.6),coul,tuple(.45*x for x in coul));L.new(melange(N,L,us,c,(.42,.39,.35) if met>.5 else tuple(min(.3,2.1*x) for x in coul)),b.inputs['Base Color']);L.new(plage(N,L,n,.3,.7,*((.28,.58) if met>.5 else (.50,.74))),b.inputs['Roughness']);p=relief(N,L,b,n,.18,.0012);ra=bruit(N,L,v,70.,2.,.5,0.,(1,1,.05));relief(N,L,b,plage(N,L,ra,.60,.66),.15,.0005,p);return m
def m_cuir(nom,tex,clair=.5,norme=None):
    m,N,L,b=mat(nom,Roughness=.5,Specular_IOR_Level=.4);t=img(N,tex);h=nd(N,'HueSaturation');h.inputs['Value'].default_value=clair;h.inputs['Saturation'].default_value=.6;L.new(t.outputs[0],h.inputs['Color']);v=repos(N);L.new(melange(N,L,plage(N,L,bruit(N,L,v,24.,6.,.7),.5,.72,0,.5,True),h.outputs[0],(.075,.062,.05)),b.inputs['Base Color']);L.new(plage(N,L,bruit(N,L,v,60.,4.),.3,.7,.42,.72),b.inputs['Roughness'])
    if norme:x=nd(N,'NormalMap');L.new(img(N,norme,False).outputs[0],x.inputs['Color']);L.new(x.outputs[0],b.inputs['Normal'])
    return m
# --- expressions : mélange de déformations du visage
EXPR={'neutre':{'grand':.22},
 'peur':{'grand':1.75,'hautsourcil':.80,'triste':1.05,'fache':.30,'bouche':.30,'oh':.10,'retrait':.08,'cou':.40,'narine':.5},
 'cri':{'bouche':.88,'plisse':.35,'fache':.75,'nezplisse':.75,'retrait':.40,'cou':.8,'grimace':.55,'narine':.6,'baisse':.35},
 'rage':{'fache':1.05,'plisse':.35,'nezplisse':1.,'grimace':.55,'retrait':.4,'baisse':.45,'cou':.8,'narine':.8,'bouche':.12},
 'epuise':{'ferme':.16,'triste':.45,'bouche':.10,'moue':.15},
 'yeux_fermes':{'ferme':1.},
 'ironique':{'grand':.45,'sourireG':.75,'sourire':.12,'hautsourcilG':.40,'plisseG':.35,'plisse':.15},
 'surprise':{'grand':.85,'hautsourcil':.95,'bouche':.30,'oh':.15,'narine':.2}}
def cle(n):
    import unicodedata
    n=''.join(c for c in unicodedata.normalize('NFD',n.lower()) if unicodedata.category(c)!='Mn').replace(' ','_').replace('-','_')
    return {'petit_sourire_ironique':'ironique','sourire_ironique':'ironique','sourire':'ironique','fermes':'yeux_fermes','fatigue':'epuise','colere':'rage','effroi':'peur'}.get(n,n)
def expression(n,k=1.):return {q:w*k for q,w in EXPR[cle(n)].items()}
def somme(*D_):
    o={}
    for d in D_:
        for q,w in d.items():o[q]=o.get(q,0)+w
    return o
def vie(t,graine=0):   # clignement (0..1) et micro-saccades du regard au temps t (secondes) : ne dépend que de t
    c=0.
    for k in(int(t/3.1)-1,int(t/3.1),int(t/3.1)+1):
        d=t-(k*3.1+random.Random(graine*977+k).uniform(.3,2.6))
        if -.08<d<.17:c=max(c,1-abs(d)/.08 if d<0 else 1-d/.17)
    f=lambda k,a:random.Random(graine*31+k*7+a).uniform(-1,1);k=int(t/.62);q=lisse(0,.06,t-k*.62);return min(1,c*1.25),.045*mixe(f(k-1,1),f(k,1),q),.025*mixe(f(k-1,2),f(k,2),q)
class Humain(Corps):
    FICHIER='h-noe';SUB={'corps':1}
    def __init__(s,matieres=None):
        Acteur.__init__(s,D+f'perso/{s.FICHIER}.npz');d=np.load(D+f'perso/{s.FICHIER}.npz');s.yeux={k:np.array(v) for k,v in json.loads(str(d['yeux'])).items()};s.d=d;s.ob={};s.use={};s.rig={};s.duvet={};s.vis={};s.parle=0.;s.reg=(0.,0.);s.M=matieres or {};s.h=np.asarray(s.h)
        for k,m in s.m.items():
            if k not in s.M:continue
            F=m['F'];q=np.ones(F.shape[:2],bool);q[:,3]=F[:,3,0]!=F[:,2,0];s.use[k]=np.arange(len(m['V']));s.ob[k]=maille(s.FICHIER+'.'+k,B(m['V']),[f[x] for f,x in zip(F[:,:,0],q)],m['U'][F[:,:,1]][q],s.M[k],s.SUB.get(k,0));s.ob[k].data.attributes.new('repos','FLOAT_VECTOR','POINT').data.foreach_set('vector',B(m['V']).astype('f4').ravel())
    def rigide(s,o,os,centre=None):s.rig[o]=(os,centre);return o   # o suit l'os
    def courbes(s,nom,mt,os='head'):   # cheveux : N mèches de K points, dans la pose de repos
        P=s.d[nom+'/P'].astype(float);R=s.d[nom+'/R'];n,k=P.shape[:2];c=bpy.data.hair_curves.new(s.FICHIER+'.'+nom);c.add_curves([k]*n);c.position_data.foreach_set('vector',B(P).astype('f4').ravel());a=c.attributes.new('radius','FLOAT','POINT');a.data.foreach_set('value',np.broadcast_to(R,(n,k)).astype('f4').ravel());c.materials.append(mt);o=bpy.data.objects.new(c.name,c);bpy.context.scene.collection.objects.link(o);return s.rigide(o,os)
    def globes(s,mt,br,mc):   # yeux et cornées, tournés par regard()
        s.v_braise=[br];s.lampes=[]
        for k,K in(('l','L'),('r','R')):
            C,r=s.yeux[k];V=s.d['oeil/V'];F=s.d['oeil/F'];U=s.d['oeil/U'+k];o=maille('oeil.'+k,B(V*r[2]),F,U[s.d['oeil/FU']].reshape(-1,2),mt,1);s.rig[o]=('head',C);V=s.d['cornee/V'];o=maille('cornee.'+k,B(V*r[2]),s.d['cornee/F'],None,mc,1);o.visible_shadow=False;s.rig[o]=('head',C);l=bpy.data.lights.new('braise','POINT');l.shadow_soft_size=.006;l.color=(1,.30,.06);l.energy=0;l.specular_factor=.3;q=bpy.data.objects.new('braise',l);bpy.context.scene.collection.objects.link(q);q.hide_render=True;s.rig[q]=('head',C+[0,0,r[2]*1.55]);s.lampes.append(q)
    def poils(s,nom,mt):   # cils, sourcils, barbe : suivent la peau du visage
        d=s.d;s.m[nom]={q:d[f'{nom}/{q}'] for q in'Vtw'}|{'M':{x.split('/')[2]:d[x] for x in d.files if x.startswith(nom+'/M/')}};k=int(d[nom+'/K']);n=len(d[nom+'/V'])//k;c=bpy.data.hair_curves.new(s.FICHIER+'.'+nom);c.add_curves([k]*n);a=c.attributes.new('radius','FLOAT','POINT');a.data.foreach_set('value',np.tile(d[nom+'/R'],n).astype('f4'));c.materials.append(mt);o=bpy.data.objects.new(c.name,c);bpy.context.scene.collection.objects.link(o);s.duvet[nom]=o;return o
    def doigts(s,gauche=.38,droite=.38):s.poing=(gauche,droite);return s   # 0 = main ouverte, .4 = détendue, 1.35 = poing fermé
    def sac(s,visible=True):   # montre ou cache le sac à dos sans rien reconstruire
        for k in('sac','sangles','metal','rouleau'):
            if k in s.ob:s.ob[k].hide_render=s.ob[k].hide_viewport=not visible
        s.avec_sac=bool(visible) and 'sac' in s.ob;return s
    def _mains(s):
        o={}
        for c,am in zip('LR',getattr(s,'poing',(.38,.38))):
            h=lambda n:s.h[s.i[n+'.'+c]];d=h('finger3-2')-h('finger3-1');d/=np.linalg.norm(d);a=h('finger5-1')-h('finger2-1');a/=np.linalg.norm(a);p=np.cross(a,d);S_=1 if c=='L' else -1;p=-p if p@np.array([-S_,-1,0])<0 else p;x=np.cross(d,p);x/=np.linalg.norm(x);K=np.array([[0,-x[2],x[1]],[x[2],0,-x[0]],[-x[1],x[0],0]])
            for q in range(1,6):
                for j in(1,2,3):w=am*((1.12 if j==2 else .82)*(1+.06*(q-2)) if q>1 else .30*(j>1));o[f'finger{q}-{j}.{c}']=np.eye(3)+math.sin(w)*K+(1-math.cos(w))*K@K
        return o
    # --- réglages gardés d'une image à l'autre
    def expression(s,nom,k=1.,plus=None):s.vis=somme(expression(nom,k),plus or {});return s
    def bouche(s,x):s.parle=x;return s   # 0..1, donné par l'extérieur (son/bouche.json)
    def regard(s,x,y=0.):s.reg=(x,y);return s   # x>0 : vers la gauche du personnage ; y>0 : en haut ; 1 = 30°
    def suie(s,k):
        for v in getattr(s,'v_suie',[]):v.default_value=k
        return s
    def braise(s,k):
        for v in getattr(s,'v_braise',[]):v.default_value=k
        for l in getattr(s,'lampes',[]):l.data.energy=.0035*k;l.hide_render=k<=0
        return s
    DESSUS=();MOU={};SUIT={}   # DESSUS : pièces qui pendent devant les jambes (manteau, cape) et ne les traversent jamais ; MOU : tissus dont les plis d'épaule et de coude sont adoucis ; SUIT : pièce cousue -> tissu qui la porte
    def _repere(s,S,f,v0):   # repère local de chaque point d'une maille
        c=np.cross(S[f[:,2]]-S[f[:,0]],S[f[:,3]]-S[f[:,1]]);n=np.stack([np.bincount(f.ravel(),np.repeat(c[:,a],4),len(S)) for a in range(3)],1);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12);t=S[v0]-S;t-=(t*n).sum(1,keepdims=True)*n;t/=np.maximum(np.linalg.norm(t,axis=1,keepdims=True),1e-12);return np.stack([t,np.cross(n,t),n],2)
    def _souple(s,k,o,tours):   # lisse la déformation, pas le relief : évite les pincements des bras levés
        from scipy.sparse import coo_matrix,identity
        if k not in s._mou:
            f=np.asarray(s.m[k]['F'])[:,:,0];V=s.m[k]['V'];n=len(V);e=np.concatenate([f[:,[q,(q+1)%4]] for q in range(4)]);e=e[e[:,0]!=e[:,1]];A=coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)).tocsr();A.data[:]=1;g=np.maximum(np.asarray(A.sum(1)).ravel(),1);L=(identity(n)*.35+coo_matrix((.65/g,(range(n),range(n))),(n,n))@A).tocsr();v0=np.arange(n);v0[e[:,0]]=e[:,1];S=V
            for _ in range(tours):S=L@S
            s._mou[k]=(f,L,v0,np.einsum('nji,nj->ni',s._repere(S,f,v0),V-S));q=np.linalg.norm(s._mou[k][3],axis=1,keepdims=True);s._mou[k][3][:]*=np.minimum(1,.016/np.maximum(q,1e-6))
        f,L,v0,D_=s._mou[k];S=o
        for _ in range(tours):S=L@S
        return S+np.einsum('nij,nj->ni',s._repere(S,f,v0),D_)
    def peau(s,G,P,k,visage=None):
        o=super().peau(G,P,k,visage)
        if not hasattr(s,'_n0'):s._n0={};s._dep={};s._lie={};s._mou={}
        V=s.m[k]['V'];o0=o
        if k in s.MOU:o=s._souple(k,o,s.MOU[k]);s._dep[k]=o-o0
        if k in s.SUIT and s.SUIT[k] in s._dep:   # même déplacement que le tissu qui porte la pièce
            if k not in s._lie:
                from scipy.spatial import cKDTree
                d,i=cKDTree(s.m[s.SUIT[k]]['V']).query(V,3);w=1/np.maximum(d,1e-4);s._lie[k]=(i,(w/w.sum(1,keepdims=True))*np.clip(1-(d[:,:1]-.02)/.03,0,1))
            i,w=s._lie[k];return o+(s._dep[s.SUIT[k]][i]*w[...,None]).sum(1)
        if k not in s.DESSUS:return o
        J=[(a+c,e+c) for c in('.L','.R') for a,e in(('upperleg01','lowerleg01'),('lowerleg01','foot'))]
        if k not in s._n0:   # au repos : direction de chaque point autour de la jambe, et épaisseur du pantalon de ce côté
            from scipy.spatial import cKDTree
            s._n0[k]=[];b=s.m['bas']['V']
            for a,e in J:
                A=s.h[s.i[a]];d=s.h[s.i[e]]-A;L=np.linalg.norm(d);d=d/L;f=np.cross(d,[1.,0,0]);f/=np.linalg.norm(f);g=np.cross(d,f);S_=1 if a[-1]=='L' else -1
                def cyl(X):q=X-A;z=q@d;q=q-z[:,None]*d;h=np.linalg.norm(q,axis=1);n=q/np.maximum(h,1e-6)[:,None];return np.c_[z,.09*(n@f),.09*(n@g)],h,n
                Cb,hb,_=cyl(b[b[:,0]*S_>.004]);Cv,hv,n=cyl(V);r=hb[cKDTree(Cb).query(Cv,8)[1]].max(1);s._n0[k].append((n,np.minimum(r+.012,np.maximum(hv,.02)+.022*np.clip((s.h[s.i['upperleg01.L']][1]-.12-V[:,1])/.2,0,1))))
            e=np.concatenate([np.asarray(s.m[k]['F'])[:,[q,(q+1)%4],0] for q in range(4)]);s._n0[k+'/e']=(e[:,0],e[:,1],np.maximum(np.bincount(e.ravel(),minlength=len(V)),1))
        y0=s.h[s.i['upperleg01.L']][1];e0,e1,nb=s._n0[k+'/e'];b0=o.copy()
        def sort(o):   # un point entré dans la jambe ressort par le côté où il était
            for (a,e),(n0,r) in zip(J,s._n0[k]):
                A=P[s.i[a]];d=P[s.i[e]]-A;u=((o-A)@d)/(d@d);c=a[-2:];f1=P[s.i['lowerleg01'+c]]-P[s.i['upperleg01'+c]];f2=P[s.i['foot'+c]]-P[s.i['lowerleg01'+c]];pli=max(0,1-f1@f2/np.linalg.norm(f1)/np.linalg.norm(f2));r=r+.030*min(1,pli*1.6)*np.exp(-((u-(1 if 'upper' in a else 0))/.22)**2);q=o-A-np.clip(u,0,1)[:,None]*d;n=n0@G[s.i[a]].T;b=(q*n).sum(1);pe=(q*q).sum(1)-b*b;so=np.sqrt(np.maximum(r*r-pe,0));j=np.where((pe<r*r)&(b<so)&(b>-.15)&(u>-.2)&(u<1.2)&(V[:,1]<y0+.03))[0]
                if len(j):o[j]+=n[j]*(so-b)[j][:,None]
            return o
        o=sort(o)
        for _ in range(2):   # le tissu voisin suit : pas de trou ni de marche
            D_=o-b0
            for _ in range(14):M=np.stack([np.bincount(e0,D_[e1,c],len(V))+np.bincount(e1,D_[e0,c],len(V)) for c in range(3)],1)/nb[:,None];D_=.3*D_+.7*M
            o=sort(b0+D_)
        s._dep[k]=o-o0
        return o
    def place(s,mv,T,pos=(0,0,0),cap=0.,plus=None,visage=None,ancre=None,echelle=1.,t=None):
        """Comme Corps.place ; visage : nom, (nom, force) ou dict ; t : temps en secondes, pour les clignements et les micro-mouvements des yeux (None = aucun)."""
        v=dict(s.vis);cl,mx,my=vie(t,sum(map(ord,s.FICHIER))) if t is not None else (0,0,0);rx_,ry_=s.reg[0]+mx,s.reg[1]+my
        if visage is not None:v=expression(visage) if isinstance(visage,str) else expression(*visage) if isinstance(visage,tuple) else somme(*[expression(q,w) if cle(q) in EXPR else {q:w} for q,w in visage.items()])
        if s.parle:v=somme(v,{'bouche':.60*s.parle,'oh':.10*s.parle,'baisse':.10*s.parle})
        v['ferme']=min(1.,max(-.2,max(v.get('ferme',0)-.28*ry_,cl)))
        p=s._mains()
        if getattr(s,'avec_sac',False):   # le sac écarte un peu les bras
            for c,S_ in(('L',1),('R',-1)):p['upperarm01.'+c]=p['upperarm02.'+c]=rx(np.array(S_*.11),2)
        o=super().place(mv,T,pos,cap,p|(plus or {}),v,ancre,echelle)
        for k,b in s.duvet.items():b.data.position_data.foreach_set('vector',B(s.peau(s.G,s.P,k,v)).astype('f4').ravel());b.data.update_tag();b.matrix_world=o
        for b,(n,c) in s.rig.items():
            M=s.attache(n)
            if c is not None:M=M@Matrix.Translation(Vector(B(c)))@Matrix.Rotation(rx_*.52,4,'Z')@Matrix.Rotation(-ry_*.42,4,'X')
            b.matrix_world=M
        return o
    def face(s):   # (centre du visage, direction du regard de la tête, haut) : pour placer la caméra
        M=s.attache('head');e=(s.yeux['l'][0]+s.yeux['r'][0])/2;R=M.to_3x3();return M@Vector(B(e+[0,-.03,0])),(R@Vector((0,-1,0))).normalized(),(R@Vector((0,0,1))).normalized()
class Noe(Humain):
    """Noé, 20 ans. sac=True : avec son gros sac à dos de porteur."""
    MOU={'haut':14};SUIT={'poche':'haut','sangles':'haut','cordons':'haut'}
    FICHIER='h-noe'
    def __init__(s,sac=True):
        pe,su=m_peau('noe-peau','h-noe');GR=(.040,.043,.050);co=dict(grain=1100.,chine=.55,velours=.30);M={'corps':pe,'dents':m_dents(),'langue':mat('langue',Base_Color=(.42,.13,.12),Roughness=.25,Subsurface_Weight=.3,Subsurface_Scale=.004)[0],'cils':m_poil('noe-cils',(.008,.007,.007),alpha='h-cils.png')}
        M|={'haut':m_tissu('sweat',GR,cote=True,**co),'capuche':m_tissu('capuche',GR,**co),'poche':m_tissu('poche',GR,couture=True,**co),'bas':m_tissu('pantalon',(.022,.023,.021),grain=1500.,chine=.25,trame=True,velours=.12,rug=.8,sale=.6,plis=.5),'renforts':m_tissu('renforts',(.020,.021,.019),grain=1500.,chine=.25,trame=True,couture=True,velours=.12,rug=.8,sale=.6),'chaussures':m_cuir('chaussures','h-chaussures.jpg',.42,'h-chaussures-n.jpg'),'cordons':m_tissu('cordons',(.16,.16,.155),grain=2200.,chine=.3),'ferrets':m_metal('ferrets',[(0.,(.5,.48,.44),1.)],.3)}
        if sac:M|={'sac':m_tissu('toile-sac',(.060,.056,.042),grain=1300.,chine=.3,trame=True,velours=.1,rug=.82,sale=.75,salete=(.13,.11,.085),plis=.6),'sangles':m_tissu('sangles',(.020,.019,.018),grain=1700.,chine=.4,velours=.08,rug=.62,sale=.5),'metal':m_metal('metal',[(0.,(.012,.012,.013),.0),(.25,(.20,.20,.20),1.),(.55,(.055,.060,.042),.25),(.75,(.34,.34,.33),1.),(.87,(.45,.43,.40),1.)]),'rouleau':m_tissu('rouleau',(.1,.1,.1),grain=600.,chine=.25,velours=.25,sale=.6,salete=(.10,.085,.065),plis=.4,tons=[(0.,(.050,.055,.062)),(.6,(.095,.070,.052)),(.9,(.24,.19,.13))])}
        super().__init__(M);s.v_suie=[su];s.avec_sac=sac;s.globes(*m_oeil('noe-oeil','h-iris.png',1.35),m_cornee());s.courbes('cheveux',m_cheveux('noe-cheveux',(.0045,.0036,.0034),.17,.4,1.28));s.poils('sourcils',m_poil('noe-sourcils',(.014,.011,.010)))
ARMURE=[(0.,(.16,.15,.145),1.)]
class Victor(Humain):
    """Victor, 28 ans, chef d'équipe : manteau tactique clair, plastron léger."""
    FICHIER='h-victor';DESSUS=('manteau',);MOU={'manteau':14};SUIT={'pieces':'manteau','cuirs':'manteau'}
    def __init__(s):
        pe,su=m_peau('victor-peau','h-victor');BE=(.150,.132,.108);co=dict(grain=1500.,chine=.16,trame=True,velours=.05,rug=.88,salete=(.16,.13,.10),sale=.35);M={'corps':pe,'dents':m_dents(),'langue':mat('langue',Base_Color=(.42,.13,.12),Roughness=.25)[0],'cils':m_poil('victor-cils',(.018,.012,.009),alpha='h-cils.png'),'haut':m_tissu('sous-pull',(.030,.032,.036),grain=1300.,chine=.35,velours=.2),'plaques':m_plaque('plaques',(.070,.067,.062),0.),'bas':m_tissu('pantalon-v',(.045,.042,.038),grain=1500.,chine=.2,trame=True,velours=.1,rug=.8,plis=.5),'manteau':m_tissu('manteau',BE,**co),'pieces':m_tissu('pieces',tuple(.92*x for x in BE),couture=True,**co),'cuirs':m_tissu('cuirs',(.060,.036,.022),grain=900.,chine=.2,velours=0.,rug=.46,sale=.4),'metal':m_metal('boucles',[(0.,(.10,.10,.10),1.),(.3,(.42,.38,.31),1.)],.3),'chaussures':m_cuir('bottes-v','h-chaussures.jpg',1.1,'h-chaussures-n.jpg')}
        super().__init__(M);s.v_suie=[su];s.globes(*m_oeil('victor-oeil','h-iris-clair.png',.75),m_cornee());s.courbes('cheveux',m_cheveux('victor-cheveux',(.015,.0068,.0034),.19,.35,1.27));s.poils('sourcils',m_poil('victor-sourcils',(.045,.026,.016)));s.poils('barbe',m_poil('victor-barbe',(.070,.040,.024)))
class Veilleur(Humain):
    DESSUS=('cape',)
    def __init__(s,i):
        s.FICHIER=f'h-veilleur{i}';pe,su=m_peau(f'veilleur{i}-peau',['h-veilleur0','h-veilleur1','h-noe'][i]);T_=[((.030,.030,.034),(.045,.012,.010)),((.026,.032,.036),(.03,.03,.03)),((.040,.036,.030),(.022,.030,.030))][i];co=dict(grain=1300.,chine=.25,velours=.15,sale=.5)
        M={'corps':pe,'haut':m_tissu('v-haut',T_[0],**co),'bas':m_tissu('v-bas',(.020,.020,.022),trame=True,**co),'plaques':m_plaque('v-plaques',[(.085,.083,.085),(.15,.155,.16),(.10,.085,.065)][i]),'armure':m_plaque('v-armure',[(.085,.083,.085),(.15,.155,.16),(.10,.085,.065)][i]),'cuirs':m_tissu('v-cuirs',(.040,.027,.019),grain=900.,chine=.2,velours=0.,rug=.5,sale=.5),'metal':m_metal('v-metal',[(0.,(.10,.10,.10),1.),(.3,(.36,.34,.31),1.)],.3),'cape':m_tissu('v-cape',T_[1],**co),'capuche':m_tissu('v-capuche',T_[1],**co),'chaussures':m_cuir('v-bottes','h-bottes.jpg',.5,'h-bottes-n.jpg')}
        super().__init__(M);s.v_suie=[su]
        if i<2:s.courbes('cheveux',m_cheveux('v-cheveux',[(.020,.016,.014),(.16,.055,.022)][i]))
        if i==1:s.courbes('queue',m_cheveux('v-queue',(.16,.055,.022)))
def veilleur(i):return Veilleur(i%3)   # 0 : le colosse à la cape et à la grande épée ; 1 : la femme aux deux lames ; 2 : le lancier encapuchonné
# --- essais : python humains.py [dossier] [pourcentage] [échantillons] [images]
def studio(f,d,chaud=(1,.80,.62),froid=(.42,.64,1),cle=1.,contour=1.,fond_=.5):   # lumière de cinéma autour d'un visage : clé douce de côté, contour froid derrière
    f=Vector(f);d=Vector((d[0],d[1],0)).normalized();x=Vector((-d.y,d.x,0));z=Vector((0,0,1));aire(f+d*.75-x*1.05+z*.5,f,.5,.6,chaud,13*cle);aire(f-d*.9+x*.9+z*.45,f,.3,1.2,froid,26*contour);aire(f-d*1.1-x*.7+z*.7,f,.3,.8,froid,9*contour);aire(f+d*1.2+x*1.2-z*.2,f,1.3,1.3,(.50,.64,1),2.2*cle);aire(f+d*1.0-x*.28+z*.42,f,.22,.22,(1,.90,.80),1.5*cle);fond((.02,.028,.045),fond_)
if __name__=='__main__':
    OUT=(sys.argv[1] if len(sys.argv)>1 else '.')+'/';PCT=int(sys.argv[2]) if len(sys.argv)>2 else 60;ECH=int(sys.argv[3]) if len(sys.argv)>3 else 8;Q=sys.argv[4].split(',') if len(sys.argv)>4 else ['peur','ironique','marche','victor','veilleurs'];MV=BVH(D+'../cinema/marche.bvh')
    for q in Q:
        t=time.time();nouvelle();Z=Vector((0,0,1))
        if q in('peur','ironique'):
            a=Noe(sac=True);f0=q=='peur'
            if f0:a.expression('peur',.9).regard(-.10,.05)
            else:a.expression('ironique',.8,{'ferme':1.}).regard(0,0)
            a.place(MV,1467);f,d,h=a.face();d=Vector((d.x,d.y,0)).normalized();x=Vector((-d.y,d.x,0))
            if f0:camera(f+d*.52+x*.05+Z*.03,f+Z*.030,85,f+d*.085,4.);studio(f,d)
            else:
                camera(f+d*.80+x*.30-Z*.05,f+Z*.005,80,f+d*.07,3.2);fond((.02,.028,.045),.12);p=f+d*.20-x*.10-Z*.115;l=bpy.data.lights.new('b','POINT');l.color=(1,.33,.07);l.energy=1.1;l.shadow_soft_size=.012;o=bpy.data.objects.new('b',l);o.location=p;bpy.context.scene.collection.objects.link(o);bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.0045,location=p);bpy.context.object.data.materials.append(lueur((1,.30,.05),60));bpy.context.object.visible_shadow=False;aire(f-d*.9+x*.8+Z*.5,f,.3,1.2,(.42,.64,1),9)
        elif q=='victor':
            a=Victor();a.expression('ironique',.55).regard(.1,0);a.place(MV,1467);f,d,h=a.face();d=Vector((d.x,d.y,0)).normalized();x=Vector((-d.y,d.x,0));camera(f+d*1.25-x*.25-Z*.04,f-Z*.055,70,f+d*.07,2.8);studio(f,d)
        elif q=='marche':
            a=Noe(sac=True);a.expression('epuise',.6);a.place(MV,1410);f,d,h=a.face();sol=mat('sol',Base_Color=(.05,.052,.058),Roughness=.5)[0];boite('sol',(0,0,-.05),(30,30,.1),sol);c=Vector((f.x,f.y,.98));camera(c+Vector((-1.5,-3.7,-.25)),c+Vector((0,0,-.03)),50,Vector(f),4);aire(c+Vector((-2.2,-1.9,2.0)),c,1.1,1.1,(1,.80,.62),170);aire(c+Vector((1.5,2.1,1.7)),c,.5,2.,(.42,.64,1),330);aire(c+Vector((-1.7,2.3,1.5)),c,.5,1.8,(.42,.64,1),120);fond((.02,.028,.045),1.)
        else:
            sol=mat('sol',Base_Color=(.05,.052,.058),Roughness=.45)[0];boite('sol',(0,0,-.05),(40,40,.1),sol)
            for i,(x,y,T) in enumerate(((-.55,.1,1467),(.62,.5,1410),(.10,-.75,1530))):veilleur(i).place(MV,T,(x,y,0),math.pi+(-.12,.10,.0)[i])
            camera((.25,-4.6,1.25),(.05,0,1.0),42,(0,-.3,1.2),4);aire((-3,1.5,3),(0,0,1.2),1.5,1.5,(.42,.64,1),420);aire((2.6,-2.6,2.6),(0,0,1.1),1.2,1.2,(.55,.70,1),90);aire((0,7,2.4),(0,0,1.2),.7,4.,(1,.36,.08),1300);fond((.02,.028,.045),1.)
        print(q,'préparation',round(time.time()-t,1),'s');rendu(OUT+q+'.png',PCT,ECH)
