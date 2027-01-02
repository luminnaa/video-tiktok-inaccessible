# Mise en scène de l'épisode 1, plan par plan (le tableau de la BIBLE, filmé).
#   python plans.py SORTIE 4,5 [--pct 60] [--ech 8] [--pas 1] [--images 130,140] [--n 3]
# Écrit SORTIE/f/0000.png (numéro = image à 24 i/s) et SORTIE/m/0000.png (silhouette du Chevalier, pour l'aura). --n 3 : trois images réparties dans chaque plan (essais).
from commun import *
import json,argparse,shutil,decors as DE,gestes as GE
IPS=24;pi=math.pi;V3=Vector
# ------------------------------------------------------------------ minutage
M=json.load(open(os.environ.get('MINUTAGE',D+'son/minutage.json')));BO=json.load(open(D+'son/bouche.json')) if os.path.exists(D+'son/bouche.json') else None
class Plan:
    def __init__(s,n):
        p=next(p for p in M['plans'] if p['plan']==n);s.n=n;s.deb=p['debut'];s.fin=p['fin'];s.i0=p['image_debut'];s.i1=p['image_fin'];s.duree=s.fin-s.deb;s.limite=None;s.expo=0.
        s.rep=[r|{'a':r['debut']-s.deb,'b':r['fin']-s.deb} for r in M['repliques'] if r.get('plan')==n]
    def choc(s,nom,k=0,defaut=.5):
        l=[c['t']-s.deb for c in M['chocs'] if c['nom']==nom and c.get('plan')==s.n];return l[k] if k<len(l) else defaut
    def voix(s,perso,t):   # ouverture de la bouche (0..1) du personnage à la seconde t du plan
        if BO is not None:
            i=round((s.deb+t)*IPS)
            for b in BO['repliques'] if isinstance(BO,dict) else BO:
                if b['perso']==perso and 0<=i-b['image']<len(b['bouche']):return b['bouche'][i-b['image']]
            return 0.
        for r in s.rep:
            if r['perso']==perso and r['a']<=t<r['b']:return max(0,.35+.45*math.sin(t*21)+.2*math.sin(t*37))
        return 0.
# ------------------------------------------------------------------ outils de mise en scène
va=lambda a,b,k:Vector(a).lerp(Vector(b),k)
def E_(a,b,t):return lisse(a,b,t)           # départ et arrivée doux
def sort(a,b,t):k=min(1,max(0,(t-a)/(b-a)));return 1-(1-k)**3   # part vite, se pose
def entre(a,b,t):k=min(1,max(0,(t-a)/(b-a)));return k**3        # démarre lentement, finit vite
def main_(t,f=1.,g=0):   # caméra portée : petit flottement
    return Vector((math.sin(t*1.7+g)+.5*math.sin(t*3.9+g*2),math.sin(t*1.3+g*3)*.6,math.sin(t*2.1+g*5)+.4*math.sin(t*4.7)))*.006*f
def cam(pos,cible,focale=50,net=None,ouv=2.,roulis=0.,t=0.,porte=1.):
    p=Vector(pos)+main_(t,porte);return camera(p,Vector(cible)+main_(t+9,porte*.5),focale,net,ouv,roulis)
def camh(pos,cible,haut,focale=50,net=None,ouv=2.,t=0.,porte=.7):   # caméra dont le haut de l'image suit la direction « haut »
    o=cam(pos,cible,focale,net,ouv,0,t,porte);z=(o.location-(Vector(cible)+main_(t+9,porte*.5))).normalized();x=Vector(haut).cross(z).normalized();y=z.cross(x);o.rotation_euler=Matrix((x,y,z)).transposed().to_euler();return o
def spot(pos,cible,c,P,angle=40,doux=.3,taille=.15):
    l=bpy.data.lights.new('spot','SPOT');l.color=c;l.energy=P;l.spot_size=math.radians(angle);l.spot_blend=doux;l.shadow_soft_size=taille;o=bpy.data.objects.new('spot',l);bpy.context.scene.collection.objects.link(o);o.location=pos;vise(o,cible);return o
def joue(a,nom,t,pos,cap,temps=None,autre=None,**k):   # pose un acteur : t = seconde du geste, temps = seconde réelle
    return a.place(GE.geste(nom),GE.T(nom,t),pos,cap,plus=GE.plus(nom,t,autre),ancre=0,t=temps if temps is not None else t,**k)
def chev(c,nom,t,pos,cap,temps=0.,vent=1.,**k):   # le Chevalier ferme ses gantelets lui-même
    return c.place(GE.geste(nom),GE.T(nom,t),pos,cap,None,0,temps,vent,**k)
FROID=(.62,.78,1.);BR=(1.,.36,.08);OR=(1.,.62,.26)
def epee_rouillee():   # vieille lame ramassée par Noé : poignée à l'origine, lame vers +z, tranchant vers +x
    m,N,L,b=mat('rouille',Base_Color=(.12,.075,.05),Metallic=.75,Roughness=.62);g=N.new('ShaderNodeTexCoord');n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=9.;n.inputs['Detail'].default_value=6.;L.new(g.outputs['Object'],n.inputs['Vector']);r=N.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.40;r.color_ramp.elements[0].color=(.20,.075,.028,1);r.color_ramp.elements[1].position=.60;r.color_ramp.elements[1].color=(.23,.22,.21,1);L.new(n.outputs[0],r.inputs[0]);L.new(r.outputs[0],b.inputs['Base Color']);relief(N,L,b,n.outputs[0],.5,.004)
    cu=mat('cuir use',Base_Color=(.05,.032,.022),Roughness=.8)[0];V=[];F=[]
    def ajoute(v,f):k=len(V);V.extend(v);F.extend([[q+k for q in x] for x in f])
    R=random.Random(4);zs=[.11+.84*i/22 for i in range(23)];l=[.027*(1-.35*i/22) for i in range(23)];v=[]
    for z,w in zip(zs,l):e=w-(R.random()**4)*.010;v+=[(e,0,z),(0,.0042,z),(-w+(R.random()**5)*.008,0,z),(0,-.0042,z)]
    v.append((0,0,zs[-1]+.06));f=[[4*i+j,4*i+(j+1)%4,4*i+4+(j+1)%4,4*i+4+j] for i in range(22) for j in range(4)]+[[88+j,88+(j+1)%4,92] for j in range(4)]+[[3,2,1,0]];ajoute(v,f)
    def tube(z0,z1,r0,r1,n=10,ax='z'):
        v=[]
        for z,r in((z0,r0),(z1,r1)):
            for i in range(n):a=2*pi*i/n;p=(r*math.cos(a),r*.8*math.sin(a),z);v.append(p if ax=='z' else (z,p[0],p[1]+.105))
        return v,[[i,(i+1)%n,n+(i+1)%n,n+i] for i in range(n)]+[list(range(n))[::-1],list(range(n,2*n))]
    ajoute(*tube(-.13,.13,.013,.013,8,'x'));ajoute(*tube(-.165,-.115,.022,.016));o=maille('epee',V,F,None,m,0,False);v,f=tube(-.12,.10,.0145,.016);p=maille('poignee',v,f,None,cu,0);p.parent=o;return o
def enmain(o,a):o.matrix_world=a.attache('wrist.R')@Matrix(np.asarray(GE.prise(a)).tolist())
def silhouette(c,f,w=270,h=480):   # contour plein du Chevalier, dessiné sans calcul de lumière
    from PIL import Image,ImageDraw
    from bpy_extras.object_utils import world_to_camera_view
    sc=bpy.context.scene;cam_=sc.camera;im=Image.new('L',(w,h),0);d=ImageDraw.Draw(im);bpy.context.view_layer.update();cd=cam_.data;Mi=np.array(cam_.matrix_world.inverted());k=cd.lens/36*h
    for n,o in c.objets().items():
        if o.hide_render or o.type!='MESH':continue
        me=o.data;v=np.empty(len(me.vertices)*3,'f4');me.vertices.foreach_get('co',v);v=v.reshape(-1,3);X=Mi@np.array(o.matrix_world);v=v@X[:3,:3].T+X[:3,3];z=-v[:,2];ok=z>.05;q=np.stack([w/2+v[:,0]/np.maximum(z,.05)*k,h/2-v[:,1]/np.maximum(z,.05)*k],1);ne=len(me.polygons);st=np.empty(ne,'i4');nb=np.empty(ne,'i4');me.polygons.foreach_get('loop_start',st);me.polygons.foreach_get('loop_total',nb);lo=np.empty(len(me.loops),'i4');me.loops.foreach_get('vertex_index',lo)
        for a,b in zip(st[::1 if ne<4000 else 2],nb[::1 if ne<4000 else 2]):
            i=lo[a:a+b]
            if ok[i].all():d.polygon([tuple(p) for p in q[i]],fill=255)
    im.save(f)
def salle(y0=None,y1=None,statues=True,porte=0.,feux=1.,**k):   # la salle et ses cent chevaliers de pierre
    import chevalier as CH
    d=DE.salle(porte=porte,feux=feux,sieges=False,**k);d.sta=[CH.statue(p,c) for p,c in d.statues] if statues else []
    if y0 is not None:
        d.tranche(y0,y1)
        for o in d.sta:o.hide_render=not(y0<=o.location.y<=y1)
    return d
def equipe():
    import humains as HU
    return [HU.veilleur(i) for i in range(3)]
# ------------------------------------------------------------------ les plans : chaque fonction construit la scène et renvoie f(t), t en secondes depuis le début du plan
def plan1(P):   # très gros plan : le heaume noir, les yeux s'allument
    import chevalier as CH
    DE.vide().froid.hide_render=True;c=CH.Chevalier(epee=False,cape=True);ty=P.choc('yeux',0,1.8);aire((-.9,1.2,2.5),(0,0,1.72),.5,1.1,FROID,16);aire((1.1,.5,1.5),(0,0,1.7),.25,1.,FROID,7);aire((-.5,-1.6,2.8),(0,0,1.75),1.,.3,FROID,1.3)
    def f(t):
        k=sort(ty,ty+.35,t);vac=(1+.25*math.sin(t*31)*(1-E_(ty+.1,ty+.5,t)))*k;c.fissures(.02+.75*k);c.braises(7,.02+.6*k);chev(c,'debout_heros',1+t*.5,(0,0,0),.22,t,.6);c.yeux(1.6*vac);g=c.point('head',(0,.075,.10));DE.cendres(P.deb+t,260,(0,-.5,1.75),(1.6,1.6,1.6),(.05,-.02,-.16),.05+0*k,.45);z=E_(0,P.duree,t)
        cam(g+V3((.10-.06*z,-.86+.20*z,-.05)),g+V3((0,0,-.012)),62,g+V3((0,-.10,0)),2.8,0,t,.5)
    return f,c
def plan2(P):   # le Chevalier, en pied, contre-plongée
    import chevalier as CH
    d=salle(-2,40);c=CH.Chevalier();y=13.;aire((-3.4,y+2.6,3.6),(0,y,1.2),.8,2.4,FROID,420);aire((3.0,y+1.8,2.4),(0,y,1.1),.6,2.4,(.75,.86,1.),240);aire((-2.,y-4,3.4),(0,y,1.2),1.6,1.,FROID,55);d.embrume()
    def f(t):
        k=sort(0,P.duree,t);c.yeux(1.7);c.fissures(1.15);c.braises(7,.8);chev(c,'debout_heros',2+t*.6,(0,y,0),.10,t,2.1);DE.cendres(P.deb+t,700,(0,y-1,2.2),(5,6,4.6),(.5,-.15,-.22),.16);d.derive(P.deb+t)
        g=V3((0,y,1.02+.20*k));cam((.88-.35*k,y-3.05+.25*k,.36+.20*k),g,34,(0,y-.2,1.3),2.8,-.05+.04*k,t,1.2)
    return f,c
def plan4(P):   # la Faille dans la ville ; Noé derrière, chargé
    import humains as HU
    d=DE.rue();DE.faille(0.);n=HU.Noe(True);v=HU.Victor();E=equipe();Y=-6.5;aire((-2.6,Y-2.4,3.2),(0,Y,1.3),1.2,1.2,(.55,.70,1.),60);aire((2.4,Y+2.6,2.6),(0,Y,1.3),.6,2.,(1,.45,.14),110);d.embrume()
    def f(t):
        T=P.deb+t;DE.faille(T,1.);joue(n,'marche_lourde',.6+t,(-.30,Y-.6,0),pi+.02,T)
        for a,(nom,x,y,dt) in zip([v]+E,(('marche_equipe_0',.15,2.6,.4),('marche_equipe_1',-1.55,3.1,1.1),('marche_equipe_2',1.65,3.5,.2),('marche_equipe_3',.95,4.6,.7))):joue(a,nom,dt+t,(x,Y+y,0),pi-.02*x,T)
        DE.cendres(T,500,(0,Y+2,2.2),(7,10,5),(.35,-.35,-.14),.35);k=E_(0,P.duree,t);h=n.point('spine01');cam((.62-.25*k,h.y-2.7-.3*k,.72+.35*k),(.10,h.y+6,2.15+.55*k),25,h,4.,0,t,2.)
    return f,None
def plan5(P):   # la salle immense, l'équipe minuscule
    import humains as HU,colosse as CO
    d=salle(-30,45,porte=.0);v=HU.Victor();E=equipe();n=HU.Noe(True);o=CO.Colosse();o.t=0;o.pose('dort');o.place(d.devant_trone+V3((0,3.5,0)),0);o.oeil(0,0);o.fissures(.05);Y=-15.;d.embrume()
    def f(t):
        T=P.deb+t;d.derive(T);joue(n,'marche_lourde',1+t,(-.7,Y-1.9,0),pi,T)
        for a,(nom,x,y,dt) in zip([v]+E,(('marche_equipe_0',.35,.4,.4),('marche_equipe_1',-1.3,1.4,1.1),('marche_equipe_2',1.5,1.8,.2),('marche_equipe_3',.5,3.0,.7))):joue(a,nom,dt+t,(x,Y+y,0),pi,T)
        DE.cendres(T,500,(0,Y,3),(9,12,7),(.05,-.05,-.20),.04);k=E_(0,P.duree,t);cam((1.5-.5*k,-23.6+.9*k,.9+1.5*k),(0,6,7.4-1.1*k),21,None,4,0,t,1.)
    return f,None
def plan6(P):   # la pierre tremble, l'oeil s'ouvre
    import colosse as CO
    d=salle(8,45);o=CO.Colosse();to=P.choc('oeil',0,.75);b=d.devant_trone+V3((0,3.5,0));o.t=0;o.pose('dort');o.place(b,0);g0,dr,ha=o.vue_oeil();cote=ha.cross(dr).normalized();aire(g0+dr*.9+ha*1.3-cote*1.3,g0,.6,1.,FROID,44);aire(g0+dr*.1+ha*1.0+cote*1.5,g0,.4,1.,FROID,30);d.embrume()
    def f(t):
        o.t=t;k=sort(to,to+.22,t);o.vie=.3+2.*k;o.pose('dort');o.place(b,0);o.oeil(.15+2.6*k,k,(mixe(-14,0,E_(to+.1,to+.35,t)),-4));o.fissures(.05+.9*E_(to,P.duree,t));g,dr,ha=o.vue_oeil();DE.cendres(P.deb+t,400,g+dr,(2.4,2.4,2.4),(.02,-.02,-.5-.4*k),.12*1,.7);r=.012*math.sin(t*61)*(.4+k);z=E_(0,P.duree,t)
        camh(g+dr*(2.05-.55*z)+cote*(.42-.16*z+r)-ha*.10,g+ha*(.02+r)+cote*.10,(ha*.55+V3((0,0,.8))).normalized(),54,g,2.8,t,1.)
    return f,None
def plan7(P):   # il se lève
    import colosse as CO,humains as HU
    d=salle(-2,45);o=CO.Colosse();b=d.devant_trone+V3((0,1.5,0));tr=P.choc('rugissement',0,.3);v=HU.Victor();e=HU.veilleur(1);aire((-5,b.y+2,7.5),(0,b.y,3),2,4,FROID,1500);aire((4.5,b.y+1.,5),(0,b.y,3),1,4,FROID,700);aire((0,b.y-5,8.5),(0,b.y,2.5),3,2,FROID,240);spot((0,b.y-2.2,.2),(0,b.y,3.5),BR,260,90);d.embrume()
    def f(t):
        o.t=t;T=P.deb+t;u=min(1,(t+.45)/1.15)
        if u<1:o.pose('leve',E_(0,1,u))
        else:o.pose('rugit',E_(0,.45,t-.70),'debout')
        o.vie=1.5;o.place(b,0);o.oeil(2.6,1);o.fissures(1.5);joue(v,'recul',t+.5,(1.25,b.y-4.1,0),pi+.1,T);joue(e,'recul_1',t+.7,(-1.55,b.y-3.7,0),pi-.15,T);DE.cendres(T,600,(0,b.y-4,3),(8,8,7),(.1,-.3,-.5),.14);k=E_(0,P.duree,t)
        cam((.25+.1*k,b.y-10.2+.5*k,.55),(0,b.y,2.5+.55*k),27,(0,b.y-1,3),4,.05*math.sin(t*3),t,2.5+3*E_(tr,tr+.2,t))
    return f,None
def plan8(P):   # la fuite ; Noé dernier
    import colosse as CO,humains as HU
    d=salle(-30,20,porte=.22);o=CO.Colosse();v=HU.Victor();E=equipe();n=HU.Noe(True);aire((-5,-12,6),(0,-17,1.3),2,2,FROID,700);aire((3.5,-20,3),(0,-18,1.3),1.2,2,OR,200);d.regle_porte(.22,.38);d.embrume();A=[(v,'fuite_0',.45,-11.5,1.25),(E[0],'fuite_1',-1.05,-9.0,1.0),(E[1],'fuite_2',1.70,-8.2,1.0),(E[2],'fuite_3',-.55,-6.9,1.05),(n,'fuite_1',.75,-4.6,.95)]
    def f(t):
        T=P.deb+t
        for a,nom,x,y,dt in A:joue(a,nom,dt+t*1.22,(x,y,0),0,T)
        n.expression('peur');v.expression('peur',.8);v.bouche(P.voix('VICTOR',t));o.t=t;o.pose('marche',.2+t*.62);o.place((-.2,1.6-4.6*t,0),0);o.oeil(2.5,1);o.fissures(1.4);DE.cendres(T,500,(0,-16,2),(7,12,5),(.1,-1.2,-.3),.1);vh=v.point('head');yv=vh.y;cam((vh.x*.75-.25,yv-2.35-.5*min(1,t),.62),(vh.x*.55-.10,yv+6,2.15),23,v.point('head'),3.2,.06+.05*math.sin(t*5),t,8)
    return f,None
def plan9(P):   # Victor referme la porte
    import humains as HU
    d=salle(-34,-16,porte=.2);v=HU.Victor();tp=P.choc('porte',0,1.);y=d.porte['fente'].y-.95;d.embrume();cle=aire((-.5,-27.6,2.5),(0,y,1.68),.5,.9,(.75,.85,1.),26)
    def f(t):
        k=.155*(1-entre(tp-.34,tp,t))+.012*(1-E_(0,.5,t));d.regle_porte(k,.8);T=P.deb+t;v.expression('triste' if 0 else 'neutre',1,{'triste':.55*E_(0,.4,t),'hautsourcil':.2});v.bouche(P.voix('VICTOR',t));v.regard(0,-.25-.5*E_(.75,1.,t));joue(v,'debout_heros',1+t*.7,(0,y,0),pi,T);h=v.face()[0];DE.cendres(T,300,(0,-28.5,1.7),(2,3,2.4),(.0,.25,-.2),.3);z=E_(0,P.duree,t)
        cam((.03,-28.55-.30*z,1.67),(0,y,h.z-.01),140,h,3.2,0,t,.8)
    return f,None
def plan10(P):   # il frappe la porte
    import humains as HU
    d=salle(-34,-16);n=HU.Noe(True);y=d.porte['y']+GE.PORTE;c0=P.choc('poing',0,.35);aire((-1.9,y+1.2,3.1),(0,y,1.5),.7,1.4,FROID,95);aire((2.2,y+.2,1.8),(0,y,1.4),.3,1.4,OR,38);d.embrume();dt=GE.accents('frappe_porte')[0]-c0
    def f(t):
        T=P.deb+t;n.sac(True);n.expression('peur',.7,{'bouche':.1});n.bouche(P.voix('NOE',t));joue(n,'frappe_porte',max(0,t+dt),(0,y,0),0,T);h=n.point('head');DE.cendres(T,260,(0,y,1.8),(3,3,3),(.05,.05,-.25),.05);k=E_(0,P.duree,t);cam((1.50-.10*k,y+.16-.06*k,1.58),(-.05,y-.30,1.60),38,h,2.8,-.03,t,3.5)
    return f,None
def plan11(P):   # il se retourne, l'ombre le recouvre
    import humains as HU
    d=salle(-34,-10);n=HU.Noe(False);y=d.porte['y']+GE.PORTE;d.embrume();cle=aire((1.3,y+2.6,3.2),(0,y-.3,1.6),.8,.8,(.78,.87,1.),105);aire((-1.7,y+.3,1.9),(0,y-.3,1.6),.3,1.2,FROID,26);br=spot((.2,y+5.,4.6),(0,y-.3,1.6),BR,0,30)
    def f(t):
        T=P.deb+t;o=E_(.55,1.25,t);cle.data.energy=105*(1-.90*o);br.data.energy=420*o;n.expression('peur',.25+.85*o);n.regard(.05,.05+.75*o);n.bouche(.10+.10*math.sin(t*9)*o);joue(n,'se_retourne',min(3.7,1.55+t*1.25),(0,y+.02,0),0,T);c,av,_=n.face();k=E_(0,P.duree,t);DE.cendres(T,260,c+V3((0,.5,0)),(1.6,1.8,2.),(.02,.02,-.3),.12,.6);av=V3((av.x*.5,av.y if av.y>.3 else .3,0)).normalized()
        cam(c+V3((.16,1.42-.42*k,-.07-.05*k)),c+V3((0,0,.01)),74,c,2.2,.04*k,t,2.)
    return f,None
def plan12(P):   # il ramasse une vieille épée au pied d'une statue
    import humains as HU
    d=salle(-31,-14);n=HU.Noe(False);e=epee_rouillee();p0=V3((-2.05,-25.2,0));cap=pi-.5;c0=GE.accents('ramasse')[0];tc=.62;d.embrume()
    joue(n,'ramasse',c0,p0,cap);enmain(e,n);M0=e.matrix_world.copy();g=M0.translation.copy();R=M0.to_3x3();z=R.col[2].copy();z.z=0;z.normalize();x=z.cross(V3((0,0,1)));S=Matrix(((x.x,0,z.x,g.x),(x.y,0,z.y,g.y),(0,1,0,.018),(0,0,0,1)))   # posée à plat sous la main
    S=Matrix(((x.x,x.y*0,z.x,g.x),(x.y,0,z.y,g.y),(x.z,1,z.z,.02),(0,0,0,1)));aire((g.x+1.4,g.y+1.2,1.7),(g.x,g.y,.3),.5,.5,FROID,42);aire((g.x-.9,g.y-.9,2.2),(g.x,g.y,1.),.4,1.2,FROID,38);aire((g.x+.5,g.y+2.2,2.1),(g.x,g.y,1.5),.9,.9,(1,.62,.36),20)
    def f(t):
        T=P.deb+t;u=c0*min(1,.35+.65*t/tc) if t<tc else c0+(t-tc)*1.75;n.expression('epuise',.2,{'fache':.45*E_(.7,1.2,t),'moue':.1});n.bouche(P.voix('NOE',t));n.regard(0,.25*E_(.9,1.3,t));joue(n,'ramasse',u,p0,cap,T)
        if t<tc:e.matrix_world=S
        else:enmain(e,n);k=E_(tc,tc+.22,t);q=e.matrix_world.copy();e.matrix_world=Matrix.LocRotScale(S.translation.lerp(q.translation,max(k,.0)),S.to_quaternion().slerp(q.to_quaternion(),k),V3((1,1,1)))
        h=n.face()[0];k=E_(.72,1.30,t);DE.cendres(T,260,(g.x,g.y,.8),(3,3,2.4),(.05,.05,-.2),.06,.7);dv=V3((math.sin(cap),-math.cos(cap),0));q=va(g+V3((0,0,.10)),h,k);cam(va(g+dv*.95+V3((.28,0,.20)),h+dv*1.25+V3((-.42,0,-.12)),k),q,mixe(42,52,k),q,2.4,-.04*(1-k),t,1.6)
    return f,None
def plan13(P):   # il court vers le Colosse
    import humains as HU
    d=salle(-31,20,porte=0.);n=HU.Noe(False);e=epee_rouillee();y=-9.;L=[aire((-1.6,0,2.6),(0,0,1.3),.8,1.,FROID,80),aire((1.8,0,1.6),(0,0,1.3),.5,1.4,BR,150),aire((0,0,3.6),(0,0,1.4),1.,.6,FROID,32)];d.embrume()
    def f(t):
        T=P.deb+t;u=.25+t*.92;n.expression('cri',E_(0,.2,t)*.9+.1,{'bouche':.05*math.sin(t*40)});n.regard(0,.35);joue(n,'charge',min(u,1.72),(0,y,0),pi,T);enmain(e,n);h=n.face()[0];yy=n.point('spine01').y;q=E_(0,P.duree,t)
        for l,(a,b,c) in zip(L,((-1.6,1.3,2.6),(1.7,1.9,1.1),(.2,-1.5,3.0))):l.location=(a,yy+b,c);vise(l,(0,yy,1.4))
        DE.cendres(T,420,(0,yy+1.2,1.6),(4,5,3.4),(.1,-2.2,-.1),.18);cam((.42-.25*q,yy+3.0-1.15*q,.98+.12*q),(h.x*.7,yy,mixe(1.25,h.z-.05,q)),30,h,2.8,.06*math.sin(t*7),t,7)
    return f,None
B14={}
def plan14(P):   # l'instant du choc (seules les premières images servent, puis noir)
    import humains as HU,colosse as CO
    d=salle(-20,30);n=HU.Noe(False);e=epee_rouillee();o=CO.Colosse();y=4.;aire((-4,y+5,7),(0,y+2,2.5),2,3,FROID,1500);aire((3,y-3,4),(0,y,1.6),1,1.6,FROID,160);aire((2.,y+3.5,.6),(0,y+1,2.),1.,1.,BR,240);d.embrume();P.limite=.45;o.t=0;K0=min([float(k) for k in np.linspace(.08,.42,18)],key=lambda k:abs(zp(k)-2.35)) if (zp:=lambda k:(o.pose('frappe',k),o.place((0,0,0),0),o.poing().z)[2]) else 0
    def f(t):
        T=P.deb+t;n.expression('cri');joue(n,'charge',1.74+t*.10,(0,y-7.4,0),pi,T);enmain(e,n);h=n.point('spine01');o.t=t;o.pose('frappe',K0);o.place((0,0,0),0);q=o.poing();B14.setdefault('b',(h.x-q.x+.15,h.y-q.y+1.05,0));o.pose('frappe',K0+t*.06);o.place(B14['b'],0);o.oeil(3,1);o.fissures(2.2);DE.cendres(T,500,(0,h.y,2),(6,6,5),(0,-.3,-.2),.3);cam((1.9,h.y-2.7,.50),(.1,h.y+.95,2.05),24,h,4,-.10,t,1)
    return f,None
def _couche(P,n,t,pos=(0,0,0)):joue(n,'couche',.5+(P.deb+t)%5,pos,0,None)
def _aldric(P,t):return P.voix('ALDRIC',t)   # la braise bat au rythme de la voix de l'armure
def contour(c,up,lat,e):aire(c+up*.95-lat*.60+V3((0,0,.42)),c,.35,.8,FROID,e);aire(c+lat*1.1+up*.1+V3((0,0,.55)),c,.5,.5,FROID,e*.28)   # dessine le visage dans le noir
def plan15(P):   # le noir ; une braise
    import humains as HU
    d=DE.vide();n=HU.Noe(False).suie(.85);_couche(P,n,0);c,av,up=n.face();lat=up.cross(av).normalized();d.froid.data.energy=14;contour(c,up,lat,15)
    def f(t):
        T=P.deb+t;n.expression('yeux_fermes',1,{'ferme':0,'bouche':.05});v=P.voix('NOE',t);n.bouche(v);_couche(P,n,t);b=c+av*(.42-.12*E_(0,2.4,t))+lat*(-.10+.03*math.sin(t*.9))+up*(.20-.03*E_(0,2.4,t)+.015*math.sin(t*1.3));DE.braise(b,(.30+.55*E_(0,.7,t)+1.0*_aldric(P,t))*.62,T,taille=.62);DE.cendres(T,200,c+av*.4,(1.8,1.8,1.4),(.02,.02,-.05),.05,.5);k=E_(0,P.duree,t)
        camh(c+av*(.92-.14*k)+lat*(.50-.08*k)-up*.10,c+av*.04+up*.03,up*.80-lat*.42+av*.3,50,c+av*.07,2.2,t,.8)
    return f,None
def plan16(P):   # le heaume vide lui parle
    import humains as HU,chevalier as CH
    d=DE.vide();n=HU.Noe(False).suie(.85);_couche(P,n,0);c,av,up=n.face();lat=up.cross(av).normalized();d.froid.data.energy=20;contour(c,up,lat,13);hp=c+up*.62+lat*.20;hp.z=.0;regard=(c-hp);H=CH.Heaume(hp,math.atan2(regard.x,-regard.y)+.15,.10,.10);R=[r for r in P.rep if r['perso']=='NOE'];a=R[0]['a']-.12 if R else 2.4;b=R[0]['b']+.10 if R else 4.
    def f(t):
        T=P.deb+t;s=_aldric(P,t);H.braise(.45+2.4*s);H.yeux(.9+1.2*s);w=E_(.3,1.1,t);n.expression('epuise',.9,{'ferme':.66*(1-w)+.12,'sourcilG':.0});n.bouche(P.voix('NOE',t));n.regard(.1,.55*w);_couche(P,n,t);g=hp+V3((0,0,.17));DE.braise(hp+V3((0,0,.48))+lat*.16+up*.02+V3((0,0,.02*math.sin(t*1.4))),.30+.9*s,T,taille=.7);DE.cendres(T,220,(c+hp)/2+V3((0,0,.4)),(2,2,1.4),(.02,.02,-.05),.06,.5)
        if a<=t<b:k=E_(a,b,t);camh(c+av*(.74-.06*k)+lat*.34-up*.02,c+av*.04+up*.02,up*.85+av*.3-lat*.25,60,c+av*.07,2.2,t,.7)   # Noé
        else:k=E_(0,a,t) if t<a else E_(b,P.duree,t);z=0 if t<a else 1;cam(mixe(1,0,z)*(c-up*.42+lat*-.28+V3((0,0,.30+.03*k)))+z*(hp+regard.normalized()*(.95-.18*k)+V3((.05,0,.20))),g+V3((0,0,.0)),mixe(38,60,z),g,2.2,0,t,.7)
    return f,None
def plan17(P):   # « accepter ? » : ses yeux s'ouvrent, le texte se grave au-dessus
    import humains as HU
    d=DE.vide();n=HU.Noe(False).suie(.8);_couche(P,n,0);c,av,up=n.face();lat=up.cross(av).normalized();d.froid.data.energy=16;contour(c,up,lat,15);r=[q for q in P.rep if q['perso']=='NOE'];tr=r[0]['a'] if r else 1.
    def f(t):
        T=P.deb+t;w=E_(tr+.2,tr+.8,t);n.expression('ironique',w,{'ferme':.10,'triste':.2*(1-w)});n.bouche(P.voix('NOE',t));n.regard(.15-.25*w,.45);_couche(P,n,t);DE.braise(c+av*.62+up*.42-lat*.05,.55+.8*E_(0,.6,t)+.8*_aldric(P,t),T,taille=.7);DE.cendres(T,220,c+av*.5,(1.8,1.8,1.4),(.02,.02,.10),.3,.5);k=E_(0,P.duree,t);camh(c+av*(1.15-.10*k)+lat*.04+up*.14,c+up*.22,up,50,c+av*.07,2.6,t,.6)
    return f,None
def plan18(P):   # l'armure se ferme, pièce par pièce
    import chevalier as CH
    DE.vide().froid.hide_render=True;c=CH.Chevalier(epee=False);ch=[P.choc('armure',k,.1+.4*k) for k in range(4)]+[P.choc('yeux',0,1.7)];S=[('main',None,'wrist.L',(.05,-.03,0),(.9,-.5,-.1),62),('epaule',None,'upperarm01.L',(.0,.06,0),(.9,-.95,.35),46),('torse',None,'spine02',(0,.12,.1),(-.25,-1.5,-.15),40),('heaume',None,'head',(0,.07,.10),(.42,-.92,-.06),58),('yeux',None,'head',(0,.075,.10),(.02,-.60,-.02),66)]
    L=[aire((-1.5,1.3,2.3),(0,0,1.4),.5,1.6,FROID,95),aire((1.6,.9,1.6),(0,0,1.3),.4,1.6,FROID,60),aire((.8,-1.9,2.6),(0,0,1.4),.9,.9,OR,16)]
    def f(t):
        k=max([0]+[i for i,x in enumerate(ch) if t>=x-.20]);u=t-ch[k];nom,_,os_,d0,v,fo=S[k];cl=sort(-.20,0,u);ec=math.exp(-max(0,u)*7)*(u>=0);c.visiere(1 if k!=3 else cl);c.fissures((.5+3.*ec) if k<4 else 1.6);c.braises(7,.3+(k>=3)*.7*cl);c.yeux(0 if k<4 else 2.4*sort(0,.12,u))
        c.montre(None if k>2 else [('corps','gantelet.L','avantbras.L','toile','ceinture'),('corps','gantelet.L','avantbras.L','bras.L','epaule.L','rondelle.L','plastron','dossiere','gorgerin','ceinture'),('corps','gantelet','avantbras','bras','epaule','rondelle','plastron','dossiere','gorgerin','ceinture','tassettes','toile','cape')][k])
        chev(c,'debout_heros',1+t*.5,(0,0,0),.12,t,1.6)
        if k<3:   # les plaques arrivent l'une après l'autre et se verrouillent au moment du choc
            L_=[n for n in sorted(c.pieces) if n.startswith((('gantelet.L','avantbras.L'),('epaule.L','bras.L','rondelle.L'),('plastron','gorgerin'))[k]) and 'cuir' not in n]
            for i,n in enumerate(L_):
                o=c.pieces[n];q=1-sort(-.22+.13*i/max(1,len(L_)-1),-.06+.07*i/max(1,len(L_)-1),u);h=hash_(n)
                if q>0:m=o.matrix_world.translation.copy();ce=o.matrix_world@(sum((V3(x) for x in o.bound_box),V3())/8);di=[V3((.30,-.16,.02)),V3((.26,-.06,.24)),V3((0,-.42,.06))][k]+V3((h[0],h[1],h[2]))*.10;o.matrix_world=Matrix.Translation(ce+di*q)@Matrix.Rotation(q*1.4*h[0]+q*.5,4,V3((h[1],h[2],.6)).normalized())@Matrix.Translation(-ce)@o.matrix_world
        g=c.point(os_,d0);DE.cendres(P.deb+t,260,g+V3((0,-.4,0)),(1.6,1.6,1.8),(.1,.0,.5),.55,.6);cam(g+V3(v)*(1-.05*u),g,fo,g+V3((0,-.08,0)),2.8,(.08,-.07,.05,-.05,0)[k],t,2.+5*ec)
    return f,c
def plan19(P):   # une seule main
    import chevalier as CH,colosse as CO
    d=salle(-6,45);c=CH.Chevalier();o=CO.Colosse();tb=P.choc('blocage',0,.55);y=9.;G0=GE.accents('bloque')[0];chev(c,'bloque',G0,(0,y,0),pi);p=c.monde@V3(B(np.array(GE.PAUME))) if 0 else c.point('wrist.L',(0,.10,.03));o.t=0;o.pose('bloque');o.place((0,0,0),0);q=o.dessous();b=V3((p.x-q.x,p.y-q.y,p.z-q.z+.02));b.z=max(-.40,min(.25,b.z-.15));aire((-4.5,y+4,6),(0,y+1,2),2,3,FROID,1500);aire((-2.6,y-2.6,2.2),(0,y,1.3),.7,2.,FROID,160);d.sans_vasque((-2.65,7.6,0),2.);aire((2.7,y+.2,2.9),(0,y+.1,1.5),.9,1.8,FROID,420);aire((.5,y+3.4,1.1),(0,y+.4,1.9),.8,1.4,BR,260);d.embrume()
    def f(t):
        T=P.deb+t;u=t-tb;o.t=t;o.vie=1.2
        if u<0:k=entre(-.42,0,u);o.pose('bloque',k,'arme')
        else:o.pose('bloque',1)
        o.place(b+V3((0,0,.02*math.sin(u*50)*math.exp(-u*6) if u>0 else 0)),0);o.oeil(3.,1);o.fissures(1.5);c.yeux(1.6+2.*sort(0,.15,u)*(u>0));c.fissures(1.+2.2*math.exp(-max(0,u)*3)*(u>=0));c.braises(7,.9);chev(c,'bloque',G0+(u*1.25 if u<0 else u*.9),(0,y,0),pi,T,1.4+6*math.exp(-max(0,u)*3)*(u>=0));DE.cratere((0,y,0),sort(0,.12,u) if u>0 else 0,.62,.9);DE.poussiere(tb,t,(0,y+.1,.05),.55);DE.cendres(T,600,(0,y,2.2),(7,7,5),(.3,-.4,-.2),.2);z=E_(0,P.duree,t)
        cam((-3.05+.30*z,y-1.75+.20*z,.58),(.0,y+.50,1.66),25,(0,y+.3,1.7),4,.05-.03*z,t,2.)
    return f,c
def plan20(P):   # un seul coup
    import chevalier as CH,colosse as CO
    d=salle(-6,45);c=CH.Chevalier();o=CO.Colosse();tl=P.choc('lame',0,.3);y=9.;a0=GE.accents('coup_epee')[0];b=V3((.15,y+3.6,0));aire((-5,y+5,7),(0,y+3,2.5),2,3,FROID,1700);aire((3.2,y-1,3.2),(0,y,1.3),.7,2.,FROID,240);d.embrume();c.deux_mains=1.;du=getattr(CO.Colosse,'duree_tranche',2.6)
    def f(t):
        T=P.deb+t;u=t-tl;o.t=t;c.yeux(2.4);c.fissures(1.4+2*math.exp(-abs(u)*6));c.braises(7,1.);chev(c,'coup_epee',max(0,a0+u) if u<.06 else a0+.06+(u-.06)*(.35 if u<.35 else .8)+(.0 if u<.35 else -.13),(0,y,0),pi,T,2.5)
        o.pose('arme',1);o.place(b,0);o.oeil(3.,1);o.fissures(1.6)
        if u>=0:o.tranche(min(1,(u*(.55 if u<.5 else 1.)+(.0 if u<.5 else -.225))/du),.62)
        DE.cendres(T,800,(0,y+2,2.6),(8,8,6),(.2,-.5,-.3),.25);z=E_(0,P.duree,t);cam((-1.75+.5*z,y-3.9-.3*z,.55),(.10,y+2.2,2.35),25,(0,y,1.4),4,.08-.05*z,t,2.5)
    return f,c
def regards(o,y):   # tourne la statue vers le héros et ajoute deux braises rondes dans la fente du heaume
    me=o.data;a=-pi/2 if o.location.x<0 else pi/2;s=1 if o.location.x<0 else -1
    if not hasattr(regards,'m') or regards.m[0]!=me.name:
        f=[p for p in me.polygons if p.material_index==1];C=np.array([list(p.center) for p in f]);n=12;t=np.linspace(0,2*pi,n,endpoint=False);V=[];F=[];regards.m=(me.name,[C[C[:,0]*q>0].mean(0) for q in(1,-1)],bpy.data.meshes.new('regard'));R=[[0,0,1]]+[[math.cos(u)*math.sin(v),math.sin(u)*math.sin(v),math.cos(v)] for v in(.8,1.57,2.34) for u in t[::2]]+[[0,0,-1]];k=6;F=[[0,1+i,1+(i+1)%k] for i in range(k)]+[[1+j*k+i,1+(j+1)*k+i,1+(j+1)*k+(i+1)%k,1+j*k+(i+1)%k] for j in range(2) for i in range(k)]+[[1+2*k+(i+1)%k,1+2*k+i,2+3*k-1] for i in range(k)];regards.m[2].from_pydata(R,[],F);m_,N_,K_,b_=mat('regard',Base_Color=(0,0,0),Roughness=1.);oi=N_.new('ShaderNodeObjectInfo');sp=N_.new('ShaderNodeSeparateColor');mu=N_.new('ShaderNodeMath');mu.operation='MULTIPLY';mu.inputs[1].default_value=9.;K_.new(oi.outputs['Color'],sp.inputs[0]);K_.new(sp.outputs[0],mu.inputs[0]);K_.new(mu.outputs[0],b_.inputs['Emission Strength']);b_.inputs['Emission Color'].default_value=(1.,.23,.028,1);regards.m[2].materials.append(m_)
    o['r0']=o.rotation_euler[2];o.rotation_euler[2]+=s*min(.95,math.atan2(abs(o.location.y-y),abs(o.location.x))*.75)*(1 if o.location.y<y else -1);o['r1']=o.rotation_euler[2];bpy.context.view_layer.update();L=[]
    for c in regards.m[1]:q=bpy.data.objects.new('regard',regards.m[2]);bpy.context.scene.collection.objects.link(q);q.location=o.matrix_world@V3(c);e_=1+abs(o.location.y-y)/13;q.scale=(.034*e_,.034*e_,.022*e_);q.visible_shadow=False;L.append(q)
    return L
def geants(y):   # les gardiens géants se tournent vers le héros dans le noir ; deux braises au fond de chaque capuche
    R=[];L=[o for o in bpy.data.objects if o.name.startswith('gardien') and o.type=='MESH' and not o.hide_render and o.location.y<y-2 and max(v[2] for v in o.bound_box)>4.5];L.sort(key=lambda o:-o.location.y)
    for o in L:
        s_=1 if o.location.x<0 else -1;o['r0']=o.rotation_euler[2];o['r1']=o['r0']+s_*min(1.15,math.atan2(y-o.location.y,abs(o.location.x)));o.rotation_euler[2]=o['r1'];bpy.context.view_layer.update();e_=.042*(1+(y+5-o.location.y)/11)
        for k in(-1,1):q=bpy.data.objects.new('regard',regards.m[2]);bpy.context.scene.collection.objects.link(q);q.location=o.matrix_world@V3((k*.12,-.27,4.32));q.scale=(e_,e_,e_*.62);q.visible_shadow=False;R.append(q)
        o.rotation_euler[2]=o['r0']
    return L,R
def hash_(n):r=random.Random(n);return r.uniform(-1,1),r.uniform(-1,1),r.uniform(-1,1)
def _fin(P):
    import chevalier as CH
    d=salle(-31,30);c=CH.Chevalier();y=9.;aire((-3.2,y-2.4,3.4),(0,y,1.3),.8,2.4,FROID,420);aire((3.0,y-1.6,2.6),(0,y,1.2),.6,2.4,FROID,230);aire((1.8,y+3.6,2.8),(0,y,1.3),1.,1.,FROID,34);d.embrume();return d,c,y
def plan21(P):   # seul sous les cendres
    d,c,y=_fin(P)
    def f(t):
        T=P.deb+t;c.yeux(1.3);c.fissures(.9);c.braises(6,1.2);chev(c,'apres_combat',1+t,(0,y,0),pi+.18,T,.9);DE.cendres(T,1100,(0,y+.6,2.2),(5,6,4.6),(.05,.05,-.34),.14,1.2);d.derive(T);k=E_(0,P.duree,t);cam((.55-.12*k,y+2.75-.25*k,1.02+.05*k),(0,y,1.38),40,c.point('head'),2.8,0,t,1.)
    return f,c
def nuit(d):   # renvoie une fonction qui éteint la salle : 1 = normal, 0 = noir (sauf le héros)
    W=bpy.context.scene.world;F=[n for n in (W.node_tree.nodes if W and W.use_nodes else []) if n.type=='BACKGROUND'];f0=[n.inputs[1].default_value for n in F];B_=[(x:=m.node_tree.nodes.get('force'),x.outputs[0].default_value) for m in [d._rai,*d._nappes] if m.node_tree.nodes.get('force')]
    V_=[(n.inputs[1],n.inputs[1].default_value) for n in d.brume.nodes if n.name=='couleur']+[(n.outputs[0],n.outputs[0].default_value) for n in d.brume.nodes if n.type=='VALUE' and n.name!='densite']+[(n.inputs['Emission Strength'],n.inputs['Emission Strength'].default_value) for m in bpy.data.materials if m.users and m.name.startswith('ciel') and m.use_nodes for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED']
    def g(k):
        for o in bpy.context.scene.objects:
            if o.type=='LIGHT' and not o.get('heros'):
                if 'e0' not in o:o['e0']=o.data.energy
                o.data.energy=o['e0']*k
        for n,v in zip(F,f0):n.inputs[1].default_value=v*max(k,.02)
        for x,v in B_:x.outputs[0].default_value=v*k
        for x,v in V_:x.default_value=v*k
        d.regle_feux(k)
    return g
def plan22(P):   # la lumière s'éteint ; cent regards s'allument autour de lui
    import chevalier as CH
    d,c,y=_fin(P);t0=P.choc('yeux',0,.2);g=random.Random(3);S=sorted(d.sta,key=lambda o:abs(o.location.y-y));Q=[(o,t0+.18+1.05*(i/len(S))**1.3+g.uniform(0,.10),regards(o,y)) for i,o in enumerate(S)];N=nuit(d)
    for L_ in(aire((-2.6,y-2.0,3.0),(0,y,1.3),.7,2.2,FROID,420),aire((1.9,y+3.0,2.2),(0,y,1.3),.8,1.2,BR,55)):L_['heros']=1;H_=globals().setdefault('_H22',[]);H_.append((L_,L_.data.energy))
    GO_,GE_=geants(y);tg=P.duree-.80
    def f(t):
        T=P.deb+t;n=1-.965*E_(t0-.16,t0+.16,t);c.yeux(1.4+1.2*E_(1.1,1.5,t));c.fissures(.9+.5*(1-n));c.braises(6,1.1);tourne=E_(1.0,1.6,t);chev(c,'apres_combat',3+t,(0,y,0),pi+.18-.30*tourne,T,1.1);N(n)
        for L_,e in H_22():L_.data.energy=e*(1-n)
        for o,a,h in Q:
            k=sort(a,a+.16,t);v=3.4*k*(1+1.2*math.exp(-max(0,t-a)*6))
            for q in(o,*h):CH.yeux_statue(q,v)
            for q in h:q.hide_render=k<=.01 or o.hide_render
        for o in GO_:o.rotation_euler[2]=o['r1' if t>t0+.15 else 'r0']
        for o,_,_ in Q:o.rotation_euler[2]=o['r1' if t>t0+.15 else 'r0']
        for i,q in enumerate(GE_):k=sort(tg+.05*(i//4),tg+.05*(i//4)+.12,t);q.hide_render=k<=.01;CH.yeux_statue(q,4.2*k)
        DE.cendres(T,1100,(0,y-.5,2.4),(7,9,5),(.05,.05,-.24),.12,1.1);d.derive(T) if n>.9 else None;k=E_(0,P.duree,t);cam((.40-.40*k,y+2.55+2.3*k,1.05+.60*k),(0,y-3*k,1.45+.25*k),mixe(40,32,k),c.point('head'),mixe(2.8,6.,k),0,t,1.)
    return f,c
def H_22():return globals().get('_H22',[])
# --- plans ajoutés (numéros 23 à 28 : leur place dans le film est donnée par le minutage)
def plan23(P):   # après le 4 : Noé au seuil de la Faille
    import humains as HU
    d=DE.rue();DE.faille(0.);n=HU.Noe(True);y=d.faille.y-3.2;tp=P.choc('passage',0,1.15);L=aire((1.35,y+.95,1.95),(0,y,1.62),.5,1.3,(1.,.60,.33),11);aire((-1.1,y-.8,2.3),(0,y,1.6),.4,.9,(.50,.66,1.),30);d.embrume()
    def f(t):
        T=P.deb+t;DE.faille(T,.12);e=entre(tp-.45,P.duree,t);L.data.energy=11*(1+.18*math.sin(t*13)+.1*math.sin(t*29)+1.5*e);n.expression('peur',.30*(1-E_(.7,1.,t)),{'fache':.45*E_(.7,1.,t),'moue':.25*math.exp(-((t-.55)/.14)**2)});n.regard(.05,.42);joue(n,'marche_lourde',1.2+t*.55,(0,y-.5+.0*t,0),pi,T);c,av,_=n.face();DE.cendres(T,420,c+V3((0,.4,0)),(2,2.4,2.2),(.1,.9+3*e,.1),.55,.7);k=E_(0,P.duree,t)
        cam(c+V3((.30-.12*k,1.10-.16*k,-.06)),c+V3((0,0,.01)),88,c,2.2,-.03+.05*k,t,2.)
    return f,None
def plan24(P):   # après le 12 : un pas du Colosse
    import colosse as CO
    d=salle(-31,20);o=CO.Colosse();tb=P.choc('pas',0,.35);o.t=0;y=-8.;aire((-4,y+3,5),(0,y,.8),1.5,2.5,FROID,900);aire((2.6,y+1.5,1.),(0,y,.6),.6,1.,BR,130);d.embrume()
    K=min([float(k) for k in np.linspace(0,1,41)],key=lambda k:(o.pose('marche',k),o.place((0,0,0),0),pied(o).z)[2]);H=max([float(k) for k in np.linspace(K-.45,K,24)],key=lambda k:(o.pose('marche',k%1),o.place((0,0,0),0),pied(o).z)[2]);o.pose('marche',K);o.place((0,0,0),0);q=pied(o)
    def f(t):
        u=t-tb;o.t=t;o.vie=1.;o.pose('marche',(mixe(H,K,entre(-.35,0,u)) if u<0 else K+.10*E_(.15,.6,u))%1);o.place((-q.x,y-q.y,0),0);o.fissures(1.6);DE.cratere((0,y,0),sort(0,.1,u)*.75 if u>0 else 0,.55,.5);DE.poussiere(tb,t,(0,y,.05),.5);DE.cendres(P.deb+t,360,(0,y-1,1.4),(4,4,3),(.1,-.5,-.2),.2);cam((.95,y-2.9,.26),(.0,y,.62),30,(0,y,.4),3.2,.05,t,2.+9*math.exp(-max(0,u)*6)*(u>=0))
    return f,None
def plan25(P):   # après le 13 : le poing, vu par Noé
    import colosse as CO
    d=salle(-12,45);o=CO.Colosse();o.t=0;y=4.;K=[float(k) for k in np.linspace(.0,.42,22)];Z=[(o.pose('frappe',k),o.place((0,0,0),0),o.poing().copy())[2] for k in K];a=max(range(22),key=lambda i:Z[i].z);b=min(range(a,22),key=lambda i:abs(Z[i].z-2.5));aire((-4,y+2,8),(0,y+2,3.5),2,3,FROID,1900);aire((1.5,y-2.5,.3),(0,y+1,3.),1.,1.,BR,240);d.embrume();q=Z[b]
    def f(t):
        u=entre(0,P.duree,t)**.8;o.t=t;o.vie=1.;o.pose('frappe',float(mixe(K[a],K[b],u)));o.place((-q.x,y+1.0-q.y,0),0);o.oeil(3.2,1);o.fissures(2.);DE.cendres(P.deb+t,500,(0,y,2.5),(6,6,5),(.0,-.6,-.9),.25);g=o.poing();cam((.10,y-.55,1.50),(g.x*.6,g.y+.5,g.z*.9+.35),20,g,5,.06*math.sin(t*9),t,5)
    return f,None
def plan26(P):   # après le 17 : la main se referme sur la braise
    import humains as HU
    d=DE.vide();n=HU.Noe(False);tb=P.choc('braise',0,.7);d.froid.data.energy=26;LU=[(aire((-.9,1.4,1.9),(0,-.45,1.3),.25,.5,FROID,5.),5.),(aire((.9,-1.4,1.9),(0,-.45,1.3),.3,.3,FROID,1.6),1.6)]
    lev={'upperarm01.R':GE.rot((1,0,0),-.62),'lowerarm01.R':GE.rot((1,0,0),-1.05)}
    def f(t):
        T=P.deb+t;u=t-tb;k=entre(-.42,0,u);m=GE.mains('ouverte','R',1.);g=GE.mains('poing','R',1.);mix={q:GE.melange(np.asarray(m.get(q,np.eye(3))),np.asarray(g[q]),k) for q in g};n.sac(False);n.place(GE.geste('debout_heros'),GE.T('debout_heros',2+t*.3),(0,0,0),0,plus=lev|mix,ancre=0,t=None);w=n.point('wrist.R');h=n.point('finger3-1.R');up=(h-w).normalized();pa=(n.point('finger2-1.R')-w).cross(n.point('finger5-1.R')-w).normalized();co=up.cross(pa).normalized();p=h+up*mixe(.055,-.016,k)+pa*mixe(.060,.038,k);g=h+up*.012
        for q,(l,e) in zip((pa*-.35+co*.75+up*.45,pa*.45-co*.9+up*.1),LU):l.location=g+q;l.rotation_euler=(l.location-g).to_track_quat('Z','Y').to_euler();l.data.energy=e
        DE.braise(p,(.15+.03*math.sin(t*15))*(1-.35*k)+(1.2*math.exp(-max(0,u)*4)+.20)*(u>=0),T,taille=.42);DE.cendres(T,300,h,(1.2,1.2,1.2),(.02,.0,.25+1.2*(u>=0)),.6,.4);z=E_(0,P.duree,t);camh(g+pa*(.66-.10*z)+co*(.30-.10*z)+up*.03,g+up*.03,up,60,h,2.6,t,.8+5*math.exp(-max(0,u)*6)*(u>=0))
    return f,None
def plan27(P):   # après le 19 : il sort de la poussière
    import chevalier as CH
    d=salle(-31,24);c=CH.Chevalier();y=6.;aire((-2.8,y+2.8,3.6),(0,y-.6,1.2),.9,2.6,FROID,620);aire((2.8,y+2.2,2.4),(0,y-.6,1.2),.7,2.6,BR,420);aire((.6,y-5.5,3.),(0,y-1,1.3),1.6,1.,FROID,60);d.embrume();from mouv import BVH;mv=BVH(D+'../cinema/marche.bvh');c.garde(.95)
    def f(t):
        T=P.deb+t;c.yeux(2.6);c.fissures(1.5+.3*math.sin(t*9));c.braises(7,1.);c.place(mv,1395+t*86,(0,y,0),.0,None,1395,T,1.9);a=c.point('spine01');DE.poussiere(-.55,t*.6,(.5,y+1.1,.05),.9,1);DE.poussiere(-.9,t*.6,(-.9,y+.4,.05),.7,2);DE.cendres(T,900,(0,a.y-1,2.),(5,6,4.4),(.25,-.5,.05),.35);k=E_(0,P.duree,t);cam((.34-.20*k,a.y-2.9+.65*k,.52+.24*k),(a.x*.6,a.y,1.14+.20*k),36,c.point('head'),2.8,-.03+.03*k,t,1.6)
    return f,c
def plan28(P):   # après le 20 : il ne se retourne pas
    import chevalier as CH,colosse as CO
    d=salle(-6,45);c=CH.Chevalier();o=CO.Colosse();y=8.;te=P.choc('effondrement',0,.45);du=getattr(CO.Colosse,'duree_tranche',2.6);aire((-3.,y+2.4,3.4),(0,y,1.3),.8,2.4,FROID,520);aire((2.6,y+2.6,1.6),(0,y,1.2),.6,2.,BR,330);aire((.8,y-4.,2.6),(0,y,1.3),1.2,1.,FROID,48);d.embrume()
    def f(t):
        T=P.deb+t;c.yeux(1.8);c.fissures(1.2);c.braises(7,.9);c.deux_mains=0.;chev(c,'debout_heros',2+t,(0,y,0),-.12,T,1.2+3*E_(te,te+.3,t));o.t=t;o.pose('arme',1);o.place((-.5,y+5.2,0),0);o.fissures(1.5);o.tranche(min(1,(.55+t*.95)/du),.62);DE.poussiere(te,t,(-.3,y+4.2,.1),1.2);DE.cendres(T,900,(0,y-.4,2.2),(6,7,5),(.0,-.9-1.5*E_(te,te+.3,t),.05),.4);k=E_(0,P.duree,t);cam((.55-.20*k,y-3.0+.2*k,.95),(.10,y+.8,1.62),34,c.point('head'),3.4,.02,t,1.5+5*math.exp(-max(0,t-te)*4)*(t>=te))
    return f,c
# --- combat (29 à 33, entre le 27 et le 20). 30 et 31 reprennent les cadres du 13 et du 14 : la même charge, mais cette fois la lame tient.
def _tient(t,tp,avant=1.,gel=.10,lent=.25,duree=.45):   # secondes de geste autour d'un choc : arrêt bref, ralenti, reprise
    u=t-tp
    return u*avant if u<0 else 0. if u<gel else (u-gel)*lent if u<gel+duree else duree*lent+(u-gel-duree)
def plan29(P):   # le poing s'écrase derrière lui
    import chevalier as CH,colosse as CO
    d=salle(-20,45);c=CH.Chevalier();o=CO.Colosse();te=P.choc('ecrase',0,.5);yf=5.;cap=pi+.42;s0=1.55;c.garde(.95)
    o.t=0;o.pose('frappe',.30);o.place((0,0,0),0);q=o.poing();b=V3((.10-q.x,yf-q.y,0));chev(c,'fuite_1',s0+te,(0,0,0),cap,0.);h=c.point('spine01');p0=(-.45-h.x,yf+1.15-h.y,0)
    aire((-5,yf+4,6.5),(0,yf,1.8),2,3,FROID,1700);aire((-3.6,yf+.2,2.4),(-.6,yf+1.4,1.2),.8,2.,FROID,260);aire((1.4,yf-1.6,.5),(0,yf+.4,1.2),1.,.8,BR,300);d.sans_vasque((-2.65,7.6,0),2.);d.embrume()
    def f(t):
        T=P.deb+t;u=t-te;g=te+_tient(t,te,1.,.04,.38,.5);o.t=t;o.vie=1.3;o.pose('frappe',max(0.,.30+u*.62) if u<0 else min(1,.30+u*.45));o.place(b,0);o.oeil(3.,1);o.fissures(1.5+1.5*math.exp(-abs(u)*5));c.yeux(2.6);c.fissures(1.7);c.braises(7,1.);chev(c,'fuite_1',s0+g,p0,cap,T,2.6);a=c.point('spine01')
        DE.cratere((.10,yf,0),sort(0,.10,u) if u>0 else 0,.95,1.3);DE.poussiere(te,te+max(-1,u)*.75 if u>0 else t,(.10,yf,.05),1.25);DE.cendres(T,800,(-.5,yf+1,1.8),(7,7,5),(-.5,.9,.1),.30);z=E_(0,P.duree,t)
        cam((-2.75-.35*z,yf+3.9+.5*z,.50),(mixe(.0,a.x,.72),mixe(yf+.3,a.y,.55),1.38),25,c.point('head'),3.4,-.07+.10*z,t,1.5+9*math.exp(-max(0,u)*4)*(u>=0))
    return f,c
def plan30(P):   # il charge : même cadre que Noé au 13
    import chevalier as CH
    d=salle(-31,20,porte=0.);c=CH.Chevalier();y=-9.;L=[aire((-1.6,0,2.6),(0,0,1.3),.8,1.,FROID,330),aire((1.8,0,1.6),(0,0,1.3),.5,1.4,BR,300),aire((0,0,3.6),(0,0,1.4),1.,.6,FROID,120)];c.deux_mains=0.;d.embrume()
    def f(t):
        T=P.deb+t;u=.30+t*1.0;c.yeux(3.);c.fissures(1.9+.3*math.sin(t*23));c.braises(7,1.);chev(c,'charge',min(u,1.60),(0,y,0),pi,T,2.8);h=c.point('head');yy=c.point('spine01').y;q=E_(0,P.duree,t)
        for l,(a,b,e) in zip(L,((-1.9,1.5,2.9),(2.0,1.6,1.0),(.2,-1.7,3.3))):l.location=(a,yy+b,e);vise(l,(0,yy,1.4))
        DE.cendres(T,700,(0,yy+1.2,1.6),(4,5,3.4),(.1,-2.6,-.1),.45);cam((.46-.25*q,yy+3.5-1.25*q,.72+.12*q),(h.x*.7,yy,mixe(1.20,h.z-.05,q)),28,h,2.8,.07*math.sin(t*7),t,8)
    return f,c
def plan31(P):   # il saute : la lame arrête le poing, et le renvoie (même cadre que le 14)
    import chevalier as CH,colosse as CO
    d=salle(-20,30);c=CH.Chevalier();o=CO.Colosse();tp=P.choc('parade',0,.375);y=4.;c.deux_mains=1.;aire((-4,y+5,7),(0,y+2,2.5),2,3,FROID,1700);aire((3,y-3,4),(0,y,1.6),1,1.6,FROID,420);ec=aire((1.2,y+.6,2.4),(0,y,2.2),.5,.5,OR,1.);d.embrume()
    gc=1.765;chev(c,'charge',gc,(0,y-7.4,0),pi,P.deb+tp);h=c.point('spine01');l=c.pointe(.98);o.t=tp
    def zp(k):o.pose('frappe',k);o.place((0,0,0),0);return o.poing()
    K0=min([float(k) for k in np.linspace(.10,.29,39)],key=lambda k:abs(zp(k).z-.22-l.z));q=zp(K0);b=V3((l.x-q.x+.02,l.y-q.y+.42,0));ec.location=l+V3((.35,-.35,.1))
    def f(t):
        T=P.deb+t;u=t-tp;g=gc+_tient(t,tp,.95,.04,.045,.36);c.yeux(3.);c.fissures(1.6+2.4*math.exp(-abs(u)*6));c.braises(7,1.);chev(c,'charge',min(g,2.3),(0,y-7.4,0),pi,T,2.4);r=sort(.38,.86,u) if u>0 else 0;o.t=t;o.vie=1.4
        o.pose('frappe',max(0,K0+u*.55) if u<0 else K0*(1-r));o.place(b+V3((.025*math.sin(u*70)*(0<u<.40),.9*r,.02*math.sin(u*90)*(0<u<.40))),0);o.oeil(3.,1);o.fissures(1.6+2.6*math.exp(-abs(u)*5));ec.data.energy=(90*(1+.6*math.sin(u*83))*(0<=u<.40)+160*math.exp(-max(0,u)*9)*(u>=0))+.01;DE.cendres(T,900,(0,l.y,2.2),(5,5,4.5),(.2,-1.6*math.exp(-max(0,u)*3),.3),.55);z=E_(0,P.duree,t)
        cam((2.55-.2*z,h.y-1.7+.3*z,.70),(.0,h.y+mixe(-.35,.62,E_(0,.36,t)),mixe(1.70,1.85,z)),24,h,4,-.10+.06*z,t,1.5+8*math.exp(-max(0,u)*4)*(u>=0))
    return f,c
def plan32(P):   # le Colosse recule
    import chevalier as CH,colosse as CO
    d=salle(-6,45);c=CH.Chevalier();o=CO.Colosse();y=6.;t1,t2=P.choc('recule',0,.2),P.choc('recule',1,.7);aire((-5,y+6,7),(0,y+4.5,2.8),2,3,FROID,1900);aire((3.4,y+.6,3.),(0,y,1.3),.7,2.2,FROID,420);aire((-2.4,y-1.6,1.2),(0,y,1.1),.6,1.6,BR,150);spot((.4,y+2.,.2),(0,y+5.,3.),BR,420,80);d.embrume();c.garde(.8)
    def f(t):
        T=P.deb+t;r=.55*sort(t1-.18,t1+.10,t)+.60*sort(t2-.22,t2+.08,t);c.yeux(2.4);c.fissures(1.7);c.braises(7,1.);c.deux_mains=0.;chev(c,'debout_heros',1.2+t,(0,y,0),pi-.12,T,2.2*math.exp(-t*1.2)+.9);o.t=t;o.vie=1.6;o.pose('rugit',.36+.34*E_(0,.55,t),'arme');o.place((.75,y+3.9+r,0),.06*math.sin(t*5));o.oeil(3.,1);o.fissures(2.2)
        DE.poussiere(t1,t,(.8,y+4.3,.05),.6);DE.poussiere(t2,t,(-.6,y+4.9,.05),.7,1);DE.cendres(T,800,(0,y+2,2.4),(7,8,5),(.2,-1.2,.1),.35);z=E_(0,P.duree,t);cam((1.75-.25*z,y-2.5+.3*z,.42+.06*z),(.45,y+2.6,2.0+.15*z),25,(0,y,1.4),3.6,.07-.03*z,t,2.+5*math.exp(-max(0,t-t1)*6)*(t>=t1)+5*math.exp(-max(0,t-t2)*6)*(t>=t2))
    return f,c
def plan33(P):   # ses yeux : le coup final arrive
    import chevalier as CH
    d=salle(-20,24);c=CH.Chevalier();y=6.;ty=P.choc('yeux',0,.33);aire((-1.3,y+.9,2.5),(0,y,1.72),.4,1.1,FROID,34);aire((1.2,y+.5,1.5),(0,y,1.68),.3,1.,BR,26);aire((.5,y-1.7,2.9),(0,y,1.7),1.,.4,FROID,22);d.embrume()
    def f(t):
        T=P.deb+t;k=sort(ty,ty+.14,t);c.yeux(1.1+3.2*k);c.fissures(1.1+1.6*k);c.braises(7,1.);c.deux_mains=0.;chev(c,'debout_heros',2.+t*.6,(0,y,0),pi+.20,T,1.6);g=c.point('head',(0,.075,.10));DE.cendres(T,420,(0,y+.3,1.75),(2.2,2.2,2.),(.5,-.4,.1),.45,.55);z=E_(0,P.duree,t)
        cam(g+V3((-.16+.05*z,1.16-.30*z,-.10)),g+V3((0,0,-.015)),58,g+V3((0,.10,0)),2.8,-.05+.03*z,t,.8+4*k*math.exp(-max(0,t-ty)*6))
    return f,c
def pied(o):   # point le plus bas du pied qui avance (le plus proche de la caméra)
    L=[o.point(o.os[n],v) for n in o.geo if o.os[n].startswith(('pied','tibia','jambe')) for v in o.geo[n][0][::40]];y0=min(v.y for v in L);L=[v for v in L if v.y<y0+.9];return min(L,key=lambda v:v.z)
# ------------------------------------------------------------------ calcul
def regard_image(c):   # place des deux yeux du Chevalier dans l'image (pixels 1080x1920), pour la traînée
    from bpy_extras.object_utils import world_to_camera_view as vue
    o=c.pieces.get('heaume.yeux')
    if o is None or o.hide_render:return None
    V=np.array([v.co[:] for v in o.data.vertices]);sc=bpy.context.scene;q=[vue(sc,sc.camera,o.matrix_world@V3(V[V[:,0]*k>0].mean(0))) for k in(-1,1)];q.sort(key=lambda v:v.x)
    return [[round(v.x*1080,1),round((1-v.y)*1920,1)] for v in q] if all(v.z>0 and -.1<v.x<1.1 and -.1<v.y<1.1 for v in q) else None
def joue_plan(n,A):
    nouvelle();P=Plan(n);t0=time.time();f,c=globals()[f'plan{n}'](P);print(f'plan {n} construit en {time.time()-t0:.1f} s',flush=True);I=range(P.i0,P.i1)
    if P.limite:I=range(P.i0,min(P.i1,P.i0+math.ceil(P.limite*IPS)))
    I=[i for i in A.images if i in I] if A.images else [I[round((len(I)-1)*q)] for q in (np.linspace(.06,.94,A.n) if A.n>1 else [.5])] if A.n else sorted({*list(I)[::A.pas],*([I[-1]] if A.pas==2 else [])})
    for i in I:
        s=f'{A.sortie}/f/{i:04d}.png'
        if os.path.exists(s) and not A.refait:continue
        f((i-P.i0)/IPS);bpy.context.view_layer.update();rendu(s+'.tmp.png',A.pct,A.ech,P.expo)
        if c is not None and not A.sans_masque:
            silhouette(c,f'{A.sortie}/m/{i:04d}.png');y=regard_image(c)
            if y:json.dump(y,open(f'{A.sortie}/y/{i:04d}.json','w'))
        os.replace(s+'.tmp.png',s)
    if P.limite and I and not(A.images or A.n):   # la suite du plan est dessinée au montage : on prolonge la dernière image
        for i in range(I[-1]+1,P.i1):
            for d in 'fm':
                a,b=f'{A.sortie}/{d}/{I[-1]:04d}.png',f'{A.sortie}/{d}/{i:04d}.png'
                if os.path.exists(a) and not os.path.exists(b):shutil.copy(a,b)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sortie');p.add_argument('plans');p.add_argument('--pct',type=int,default=60);p.add_argument('--ech',type=int,default=8);p.add_argument('--pas',type=int,default=1);p.add_argument('--n',type=int,default=0);p.add_argument('--images',type=lambda s:[int(x) for x in s.split(',')]);p.add_argument('--refait',action='store_true');p.add_argument('--sans-masque',action='store_true');A=p.parse_args()
    os.makedirs(A.sortie+'/f',exist_ok=True);os.makedirs(A.sortie+'/m',exist_ok=True);os.makedirs(A.sortie+'/y',exist_ok=True)
    for n in map(int,A.plans.split(',')):joue_plan(n,A)
