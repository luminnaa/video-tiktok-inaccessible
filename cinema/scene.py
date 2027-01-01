# Essai « cinéma » : Gérard, la nuit, sous la pluie. python scene.py SORTIE ECHELLE ECHANTILLONS images...
import bpy,warnings;warnings.simplefilter('ignore')
import sys,math,random,numpy as np,os,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from mouv import *
D=os.path.dirname(os.path.abspath(__file__))+'/';OUT,ECH,SPP=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);IMG=[int(x) for x in sys.argv[4].split(',')]
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;R=random.Random(3);co=sc.collection
def B(v):v=np.asarray(v,float);return np.stack([v[...,0],-v[...,2],v[...,1]],-1)
# --- matières
bpy.ops.preferences.addon_enable(module='cycles')
def mat(n,**k):
    m=bpy.data.materials.new(n);m.use_nodes=True;m.cycles.emission_sampling='NONE';b=m.node_tree.nodes['Principled BSDF']
    for q,v in k.items():b.inputs[q.replace('_',' ')].default_value=v if not isinstance(v,tuple) or len(v)!=3 or 'Radius' in q else (*v,1)
    return m,m.node_tree.nodes,m.node_tree.links,b
def img(N,f,srgb=1):t=N.new('ShaderNodeTexImage');t.image=bpy.data.images.load(D+'tex/'+f,check_existing=True);t.image.colorspace_settings.name='sRGB' if srgb else 'Non-Color';return t
def teinte(N,L,t,c,g):   # recolore un cheveu sans perdre les mèches
    h=N.new('ShaderNodeRGBToBW');L.new(t.outputs['Color'],h.inputs[0]);m=N.new('ShaderNodeVectorMath');m.operation='SCALE';m.inputs[0].default_value=[x*g for x in c];L.new(h.outputs[0],m.inputs['Scale']);return m.outputs[0]
def relief(N,L,b,src,force,dist=.001,prev=None):
    u=N.new('ShaderNodeBump');u.inputs['Strength'].default_value=force;u.inputs['Distance'].default_value=dist;L.new(src,u.inputs['Height'])
    if prev is not None:L.new(prev,u.inputs['Normal'])
    L.new(u.outputs[0],b.inputs['Normal']);return u.outputs[0]
def gouttes(N,L,uv,ech,seuil=.28):   # petites gouttes de pluie posées sur une surface
    v=N.new('ShaderNodeTexVoronoi');v.inputs['Scale'].default_value=ech;L.new(uv,v.inputs['Vector']);r=N.new('ShaderNodeMapRange');r.interpolation_type='SMOOTHSTEP';r.inputs[1].default_value=seuil;r.inputs[2].default_value=.02;L.new(v.outputs['Distance'],r.inputs[0]);w=N.new('ShaderNodeSeparateColor');L.new(v.outputs['Color'],w.inputs[0]);g=N.new('ShaderNodeMath');g.operation='GREATER_THAN';g.inputs[1].default_value=.55;L.new(w.outputs[0],g.inputs[0]);p=N.new('ShaderNodeMath');p.operation='MULTIPLY';L.new(r.outputs[0],p.inputs[0]);L.new(g.outputs[0],p.inputs[1]);return p.outputs[0]
MT={}
m,N,L,b=mat('corps',Roughness=.42,Subsurface_Weight=.22,Subsurface_Scale=.012,Specular_IOR_Level=.55,Coat_Weight=.25,Coat_Roughness=.18);b.inputs['Subsurface Radius'].default_value=(1,.36,.18)
t=img(N,'peau.png');t.interpolation='Cubic';hs=N.new('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=1.12;hs.inputs['Value'].default_value=1.05;L.new(t.outputs[0],hs.inputs['Color']);L.new(hs.outputs[0],b.inputs['Base Color']);uv=N.new('ShaderNodeTexCoord').outputs['UV']
v=N.new('ShaderNodeTexVoronoi');v.inputs['Scale'].default_value=420;L.new(uv,v.inputs['Vector']);p=relief(N,L,b,v.outputs['Distance'],.22,.0006);n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=90;n.inputs['Detail'].default_value=5;L.new(uv,n.inputs['Vector']);p=relief(N,L,b,n.outputs[0],.25,.0014,p);p=relief(N,L,b,gouttes(N,L,uv,150),.5,.0016,p);MT['corps']=m
m,N,L,b=mat('tenue',Roughness=.62,Sheen_Weight=.3,Sheen_Roughness=.4,Specular_IOR_Level=.35);t=img(N,'SuitDinnerJacket.webp');hs=N.new('ShaderNodeHueSaturation');hs.inputs['Value'].default_value=.82;L.new(t.outputs[0],hs.inputs['Color']);L.new(hs.outputs[0],b.inputs['Base Color']);q=img(N,'SuitDinnerJacket-norm.webp',0);nm=N.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=1.1;L.new(q.outputs[0],nm.inputs['Color']);uv=N.new('ShaderNodeTexCoord').outputs['UV'];w=N.new('ShaderNodeTexNoise');w.inputs['Scale'].default_value=6.5;w.inputs['Detail'].default_value=3;w.inputs['Distortion'].default_value=1.6;w.inputs['Roughness'].default_value=.42;L.new(uv,w.inputs['Vector']);p=relief(N,L,b,w.outputs[0],.85,.030,nm.outputs[0]);w2=N.new('ShaderNodeTexNoise');w2.inputs['Scale'].default_value=700;L.new(uv,w2.inputs['Vector']);relief(N,L,b,w2.outputs[0],.18,.0006,p);MT['outfit']=m
m,N,L,b=mat('chaussures',Roughness=.16,Coat_Weight=1.,Coat_Roughness=.05,Base_Color=(.012,.010,.009));MT['shoes']=m
m,N,L,b=mat('lunettes',Roughness=.06,Base_Color=(.006,.006,.008),Coat_Weight=1.,Coat_Roughness=.02,Specular_IOR_Level=.7);MT['glasses']=m
m,N,L,b=mat('dents',Roughness=.25,Base_Color=(.7,.62,.5));MT['dents']=m
for n_,f,c,g in(('facial_hair','MoustacheViking.webp',(.10,.062,.04),2.6),('eyebrows','eyebrow001.webp',(.07,.045,.03),2)):
    m,N,L,b=mat(n_,Roughness=.45,Specular_IOR_Level=.4);t=img(N,f);L.new(teinte(N,L,t,c,g),b.inputs['Base Color']);L.new(t.outputs['Alpha'],b.inputs['Alpha']);MT[n_]=m
# --- Gérard
A=Acteur(D+'gerard.npz');MV=BVH(D+'marche.bvh');A.regle(MV);OB={}
def maille(nom,V,F,U=None,LU=None,mt=None,sub=1):
    me=bpy.data.meshes.new(nom);me.from_pydata(V.tolist(),[],F);
    if U is not None:l=me.uv_layers.new();l.data.foreach_set('uv',np.asarray(U,'f4').ravel())
    me.polygons.foreach_set('use_smooth',[True]*len(F));o=bpy.data.objects.new(nom,me);co.objects.link(o)
    if mt:me.materials.append(mt)
    if sub:z=o.modifiers.new('s','SUBSURF');z.levels=z.render_levels=sub
    return o
q=A.m['facial_hair']['V'];cm=q.mean(0);q[:]=cm+(q-cm)*[1.55,1.5,1.12]+[0,.0035,.002]
A.m['glasses']['V']+=[0,.0015,.0065]
Vg=A.m['glasses']['V'];zf=Vg[:,2].max()
for sg in(-1,1):   # verres bombés : ils reflètent toute la rue
    q=(Vg[:,0]*sg>.010)&(Vg[:,2]>zf-.032)&(Vg[:,0]*sg<.060);c0=(Vg[q].max(0)+Vg[q].min(0))/2;rl=(Vg[q].max(0)-Vg[q].min(0))[:2].max()/2;d2=(((Vg[:,:2]-c0[:2])/rl)**2).sum(1);Vg[q&(d2<1),2]+=.0085*(1-d2[q&(d2<1)])
for k,mm in A.m.items():
    F=[[a for a,_ in c] for c in mm['F']];U=np.concatenate([[mm['U'][u] for _,u in c] for c in mm['F']]);use=np.unique(np.concatenate(F));inv=np.full(len(mm['V']),-1);inv[use]=np.arange(len(use));mm['use']=use;OB[k]=maille(k,B(mm['V'][use]),[[int(inv[a]) for a in c] for c in F],U,None,MT[k],1)
# lunettes bien devant les yeux
# --- baguette
me=[];F=[];U=[];ns,nl=28,90;Lg=.62
for i in range(nl+1):
    x=i/nl;rr=.034*(1-abs(2*x-1)**7)**.5*(1+.05*math.sin(x*57))+.0008
    for j in range(ns):a=j/ns*2*math.pi;me.append(((x-.5)*Lg,rr*math.cos(a),rr*.82*math.sin(a)))
for i in range(nl):
    for j in range(ns):F.append([i*ns+j,(i+1)*ns+j,(i+1)*ns+(j+1)%ns,i*ns+(j+1)%ns]);U+=[(i/nl,j/ns),((i+1)/nl,j/ns),((i+1)/nl,(j+1)/ns),(i/nl,(j+1)/ns)]
m,N,L,b=mat('pain',Roughness=.5,Subsurface_Weight=.08,Subsurface_Scale=.01);t=img(N,'pain.png');L.new(t.outputs[0],b.inputs['Base Color']);relief(N,L,b,img(N,'pain-relief.png',0).outputs[0],1,.010);PAIN=maille('pain',np.array(me),F,U,None,m,0)
# --- la rue
def boite(n,c,d,mt,bev=.0,rot=0):
    x,y,z=[q/2 for q in d];V=np.array([[a*x,e*y,f*z] for a in(-1,1) for e in(-1,1) for f in(-1,1)]);o=maille(n,V,[[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]],None,None,mt,0);o.location=c;o.rotation_euler[2]=rot;o.data.polygons.foreach_set('use_smooth',[False]*6)
    if bev:z=o.modifiers.new('b','BEVEL');z.width=bev;z.segments=3
    return o
m,N,L,b=mat('bitume',Base_Color=(.012,.013,.016),Specular_IOR_Level=.6);g=N.new('ShaderNodeTexCoord').outputs['Object'];n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=.75;n.inputs['Detail'].default_value=4;L.new(g,n.inputs['Vector']);r=N.new('ShaderNodeMapRange');r.interpolation_type='SMOOTHSTEP';r.inputs[1].default_value=.44;r.inputs[2].default_value=.58;r.inputs[3].default_value=.02;r.inputs[4].default_value=.30;L.new(n.outputs[0],r.inputs[0]);L.new(r.outputs[0],b.inputs['Roughness']);gr=N.new('ShaderNodeTexVoronoi');gr.inputs['Scale'].default_value=160;L.new(g,gr.inputs['Vector']);mu=N.new('ShaderNodeMath');mu.operation='MULTIPLY';L.new(gr.outputs['Distance'],mu.inputs[0]);L.new(r.outputs[0],mu.inputs[1]);p=relief(N,L,b,mu.outputs[0],.6,.005)
on=N.new('ShaderNodeTexVoronoi');on.inputs['Scale'].default_value=9;on.voronoi_dimensions='4D';L.new(g,on.inputs['Vector']);ONDE=on;wv=N.new('ShaderNodeMath');wv.operation='SINE';ms=N.new('ShaderNodeMath');ms.operation='MULTIPLY';ms.inputs[1].default_value=75;L.new(on.outputs['Distance'],ms.inputs[0]);L.new(ms.outputs[0],wv.inputs[0]);fd=N.new('ShaderNodeMapRange');fd.inputs[1].default_value=0;fd.inputs[2].default_value=.35;fd.inputs[3].default_value=1;fd.inputs[4].default_value=0;L.new(on.outputs['Distance'],fd.inputs[0]);mm_=N.new('ShaderNodeMath');mm_.operation='MULTIPLY';L.new(wv.outputs[0],mm_.inputs[0]);L.new(fd.outputs[0],mm_.inputs[1]);relief(N,L,b,mm_.outputs[0],.22,.004,p)
boite('sol',(0,14,-.05),(60,80,.1),m);trot,*_=mat('trottoir',Base_Color=(.05,.05,.052),Roughness=.25);[boite('t',(s*4.6,14,.05),(2.6,80,.16),trot,.03) for s in(-1,1)]
for k in range(4):
    m,N,L,b=mat(f'mur{k}',Roughness=.7);t=img(N,f'mur{k}.png');L.new(t.outputs[0],b.inputs['Base Color']);e=img(N,f'lum{k}.png');L.new(e.outputs[0],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=1.5;MT[f'mur{k}']=m
for s in(-1,1):
    for i in range(8):
        k=(i*3+(s>0))%4;y=-3+i*6.2;x=s*5.0;V=np.array([[x,y,3.1],[x,y+6.1,3.1],[x,y+6.1,12.4],[x,y,12.4]]);maille('f',V,[[0,1,2,3]],[(0,0),(1,0),(1,1),(0,1)],None,MT[f'mur{k}'],0)
        sh,_,_,sb=mat('vitrine',Base_Color=(.02,.02,.02),Roughness=.1);c=R.choice([(1,.62,.28),(1,.75,.45),(.5,.75,1),(1,.35,.5)]);sb.inputs['Emission Color'].default_value=(*c,1);sb.inputs['Emission Strength'].default_value=R.choice([.0,1.6,3.2,2.2]);boite('v',(x+s*.1,y+3.05,1.55),(.1,5.2,2.1),sh);boite('m',(x,y+3.05,2.95),(.35,6.0,.45),trot);boite('p',(x,y,1.5),(.3,.6,3.1),trot)
fin,_,_,fb=mat('fond',Base_Color=(0,0,0));boite('fond',(0,50,6),(20,.2,14),MT['mur1'])
# --- néons
def neon(txt,c,pos,rot,taille,force,ep=.022):
    u=bpy.data.curves.new(txt,'FONT');u.body=txt;u.size=taille;u.align_x='CENTER';u.fill_mode='NONE';u.bevel_depth=ep*taille/.6;u.bevel_resolution=3;m,N,L,b=mat('neon',Base_Color=c);b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=force;u.materials.append(m);o=bpy.data.objects.new(txt,u);o.location=pos;o.rotation_euler=rot;co.objects.link(o);return o
def enseigne(txt,c,x,y,z,h,f):   # enseigne verticale accrochée à la façade
    n=len(txt);cx=1 if x>0 else -1;boite('e',(x,y+.12,z-(n-1)*h*.64),(h*1.25,.16,n*h*1.28+.35),NOIR,.03);boite('e',((x+cx*5)/2+cx*.2,y+.12,z),(abs(5-abs(x)),.06,.06),NOIR);[neon(k,c,(x,y,z-i*h*1.28-h*.36),(math.pi/2,0,0),h,f,.030) for i,k in enumerate(txt)]
NOIR=mat('noir',Base_Color=(.01,.01,.012),Roughness=.3)[0]
enseigne('PAIN',(1,.20,.05),-2.15,9.5,5.2,.78,16);enseigne('BAR',(1,.05,.42),2.55,14,5.2,.85,14);enseigne('CAFÉ',(.08,.65,1),-2.9,20,6.4,.9,13);enseigne('24H',(.25,1,.45),3.0,24,7.2,1.0,12)
# --- lumières
LUM=[]
def aire(pos,vers_,w,h,c,P):
    l=bpy.data.lights.new('a','AREA');l.shape='RECTANGLE';l.size=w;l.size_y=h;l.color=c;l.energy=P;o=bpy.data.objects.new('a',l);o.location=pos;co.objects.link(o);from mathutils import Vector;o.rotation_euler=(Vector(vers_)-Vector(pos)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;LUM.append((o,pos));return o
aire((-2.6,-3.6,3.2),(0,-.4,1.3),1.6,1.2,(1,.86,.70),62);aire((3.0,2.2,2.8),(0,0,1.4),.6,2.2,(1,.16,.34),330);aire((-3.0,2.4,3.0),(0,0,1.4),.6,2.2,(.12,.58,1),420);aire((-.9,-3.0,1.9),(0,-.1,1.62),.35,.35,(1,.86,.72),26);aire((.6,5.5,5.2),(0,0,1.2),1.2,1.2,(1,.74,.48),300)
em=lambda c,f:(lambda q:(q[3].inputs['Emission Color'].__setattr__('default_value',(*c,1)),q[3].inputs['Emission Strength'].__setattr__('default_value',f),q[0])[2])(mat('em',Base_Color=(0,0,0)))
bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=1);SP=bpy.context.object.data;bpy.data.objects.remove(bpy.context.object)
def boule(p,r,c,f):o=bpy.data.objects.new('l',SP.copy());o.data.materials.clear();o.data.materials.append(em(c,f));o.location=p;o.scale=(r,r,r);co.objects.link(o)
for i in range(7):
    for s in(-1,1):y=4+i*6;boule((s*3.55,y,4.9),.11,(1,.66,.32),70);boite('mat',(s*3.66,y,2.4),(.08,.08,4.9),trot)
for x,y in((-1.9,27),(1.7,34),(-1.6,41)):
    for d in(-.62,.62):boule((x+d,y,.72),.10,(1,.93,.80),150)
for x,y in((2.1,22),(2.3,29)):
    for d in(-.6,.6):boule((x+d,y,.8),.07,(1,.04,.02),70)
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;bg=w.node_tree.nodes['Background'];bg.inputs[0].default_value=(.006,.013,.034,1);bg.inputs[1].default_value=.8
for k,(y,a,c_) in enumerate(((5.5,.05,(.16,.20,.34)),(11,.10,(.20,.20,.32)),(17,.14,(.24,.20,.28)),(25,.2,(.30,.22,.24)),(36,.3,(.32,.24,.22)))):
    m,N,L,b=mat(f'brume{k}');N.clear();o=N.new('ShaderNodeOutputMaterial');e=N.new('ShaderNodeEmission');e.inputs[0].default_value=(*c_,1);e.inputs[1].default_value=.55;t=N.new('ShaderNodeBsdfTransparent');x=N.new('ShaderNodeMixShader');g=N.new('ShaderNodeTexCoord');q=N.new('ShaderNodeSeparateXYZ');h=N.new('ShaderNodeMapRange');h.inputs[1].default_value=0;h.inputs[2].default_value=7;h.inputs[3].default_value=a;h.inputs[4].default_value=a*.25;h.interpolation_type='SMOOTHSTEP';L.new(g.outputs['Object'],q.inputs[0]);L.new(q.outputs[2],h.inputs[0]);L.new(h.outputs[0],x.inputs[0]);L.new(t.outputs[0],x.inputs[1]);L.new(e.outputs[0],x.inputs[2]);L.new(x.outputs[0],o.inputs[0]);maille('br',np.array([[-5,y,0],[5,y,0],[5,y,12],[-5,y,12]]),[[0,1,2,3]],None,None,m,0)
# ce que reflètent les lunettes, derrière la caméra
for x,z,l,h,c_,f_ in((-2.6,1.2,.45,2.6,(.05,.6,1),8),(-1.5,.9,.3,1.3,(1,.45,.12),9),(1.5,1.1,.45,2.4,(1,.06,.35),9),(2.7,.8,.8,1.1,(1,.7,.4),4),(.4,2.3,1.0,.22,(.2,1,.5),6)):
    o=boite('reflet',(x,-9.5,z),(l,.1,h),em(c_,f_));o.visible_camera=False
# --- pluie
pl,N,L,b=mat('pluie',Base_Color=(.9,.95,1),Roughness=.05,Alpha=.34,Transmission_Weight=.0);b.inputs['Emission Color'].default_value=(.7,.85,1,1);b.inputs['Emission Strength'].default_value=.05
NG=2600;rg=np.random.default_rng(2);G0=np.stack([rg.uniform(-3.4,3.4,NG),rg.uniform(-2.7,9,NG),rg.uniform(0,6,NG)],1);LG=rg.uniform(.05,.16,NG);RG=rg.uniform(.0010,.0021,NG)
ca=np.array([[math.cos(a),math.sin(a)] for a in(0,2.094,4.189)]);Vp=[];Fp=[]
for i in range(NG):
    k=len(Vp)
    for z in(-.5,.5):
        for c,s in ca:Vp.append((c*RG[i],s*RG[i],z*LG[i]))
    Fp+=[[k,k+1,k+4,k+3],[k+1,k+2,k+5,k+4],[k+2,k,k+3,k+5]]
Vp=np.array(Vp);PL=maille('pluie',Vp,Fp,None,None,pl,0)
# --- caméra
cd=bpy.data.cameras.new('c');cam=bpy.data.objects.new('c',cd);co.objects.link(cam);sc.camera=cam;cd.sensor_fit='VERTICAL';cd.sensor_height=36;cd.dof.use_dof=True;cd.dof.aperture_fstop=1.3;cd.dof.aperture_ratio=1.7;cd.dof.aperture_blades=0
c=sc.cycles if (bpy.context.preferences.addons.get('cycles') or bpy.ops.preferences.addon_enable(module='cycles')) else sc.cycles
sc.render.engine='CYCLES';c=sc.cycles;c.device='CPU';c.samples=SPP;c.use_adaptive_sampling=True;c.adaptive_threshold=.02;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.max_bounces=7;c.diffuse_bounces=2;c.glossy_bounces=4;c.transmission_bounces=2;c.volume_bounces=0;c.transparent_max_bounces=14;c.caustics_reflective=c.caustics_refractive=False;c.sample_clamp_indirect=4;c.blur_glossy=.6;c.use_light_tree=True
sc.render.use_persistent_data=True;sc.render.resolution_x,sc.render.resolution_y=1080,1920;sc.render.resolution_percentage=ECH;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_depth='16';sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - High Contrast';sc.view_settings.exposure=float(os.environ.get('EXPO','.1'))
from mathutils import Vector,Matrix
# plans : début, fin, nom, mouvement de … à …, décalage de la pluie
PLANS=[(0,42,'pieds',1372,1508,0),(42,102,'marche',1504,1696,-1.0),(102,186,'visage',1745,1822,-3.2)]
plan=lambda f:next(p for p in PLANS if p[0]<=f<p[1])
import json
VOIX=json.load(open(D+'levres.json')) if os.path.exists(D+'levres.json') else {}
def visage(f):
    o=(VOIX.get(str(f),0.)*2+VOIX.get(str(f-1),0.)+VOIX.get(str(f+1),0.))/4;h=min(1,max(0,(f-150)/8));return {'sourcilG':.45,'fache':.35*(1-h),'triste':.35*h,'hautsourcil':.5*h,'moue':.25*(1-o),'oh':.45*o,'grand':.9*o}
# éclaboussures quand le pied se pose
ge=np.random.default_rng(5);NE=170;ea=ge.uniform(0,2*math.pi,NE);ev=ge.uniform(.25,1.5,NE);eh=ge.uniform(.5,2.0,NE);er=ge.uniform(.0010,.0034,NE);OC=np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]],float);OF=[[0,2,4],[2,1,4],[1,3,4],[3,0,4],[2,0,5],[1,2,5],[3,1,5],[0,3,5]];IMP=[(1424,'R'),(1494,'L')]
go,*_=mat('goutte',Base_Color=(.75,.85,1),Roughness=.02,Specular_IOR_Level=1.,Alpha=.55);EC=maille('eclats',np.zeros((NE*6*len(IMP),3)),[[q*6+a for a in t] for q in range(NE*len(IMP)) for t in OF],None,None,go,0)
def eclat(T,Gt,P,dec):
    V=np.zeros((NE*len(IMP),6,3))-5
    for q,(t0,s_) in enumerate(IMP):
        d=(T-t0)/120
        if 0<d<.55:
            G1,P1=A.pose(t0);c=B(P1[A.i['foot.'+s_]]+dec+np.array([0,0,.10]));z=.02+eh*d-4.9*d*d;ok=z>0;p=np.stack([c[0]+np.cos(ea)*(.05+ev*d),c[1]+np.sin(ea)*(.12+ev*d),z],1);p[~ok]=-5;V[q*NE:(q+1)*NE]=p[:,None]+OC[None]*er[:,None,None]*np.array([1,1,1.5])
    EC.data.vertices.foreach_set('co',V.astype('f4').ravel());EC.data.update()
def prepare(f):
    u=f/24;pl=plan(f);k=(f-pl[0])/(pl[1]-pl[0]);T=pl[3]+(pl[4]-pl[3])*k
    plus={}
    cr=rx(np.array(-.10),0);plus['head']=rx(np.array(.15 if pl[2]!='visage' else -.17),0)@rx(np.array(0. if pl[2]!='visage' else .10),1)
    for s_,sg in(('L',1),('R',-1)):plus['upperarm01.'+s_]=rx(np.array(sg*.16),2)
    for k in range(2,6):
        for j in(1,2,3):plus[f'finger{k}-{j}.R']=rx(np.array(0.),0)
    Gt,P=A.pose(T,plus)
    # doigts refermés sur le pain
    for s_,am in(('R',1.0),('L',.45)):
        h=lambda n:A.h[A.i[n+'.'+s_]];d=h('finger3-2')-h('finger3-1');d/=np.linalg.norm(d);ac=h('finger5-1')-h('finger2-1');ac/=np.linalg.norm(ac);pn=np.cross(ac,d);S1=1 if s_=='L' else -1
        if pn@np.array([-S1,-1,0])<0:pn=-pn
        ax=np.cross(d,pn);ax/=np.linalg.norm(ax);K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]])
        for q in range(2,6):
            for j in(1,2,3):a=am*(1.15 if j==2 else .85);plus[f'finger{q}-{j}.{s_}']=np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K@K
        if s_=='R':prise=(d,pn,ac)
    Gt,P=A.pose(T,plus)
    vis=visage(f);cligne=0
    for k,o in OB.items():
        V=A.peau(Gt,P,k,vis)[A.m[k]['use']];V[:,0]-=MV.P[1335,0,0]*A.ech;V=B(V);V[:,1]+=MV.P[1335,0,2]*A.ech+1.0;o.data.vertices.foreach_set('co',V.astype('f4').ravel());o.data.update()
    dec=np.array([-MV.P[1335,0,0]*A.ech,0,-MV.P[1335,0,2]*A.ech-1.0]);i=A.i['wrist.R'];g=Gt[i];d,pn,ac=prise;paume=P[A.i['finger3-1.R']]+g@(d*.005+pn*.040)+dec
    X=B(g@ac);X/=np.linalg.norm(X);Z=B(g@pn);Z-=X*(Z@X);Z/=np.linalg.norm(Z);Y=np.cross(Z,X);M4=Matrix(((X[0],Y[0],Z[0],0),(X[1],Y[1],Z[1],0),(X[2],Y[2],Z[2],0),(0,0,0,1)));PAIN.matrix_world=Matrix.Translation(Vector(B(paume)))@M4@Matrix.Translation(Vector((-.10,0,0)))
    hy=B(P[0]+dec)[1]+.14
    for o,p0 in LUM:o.location=(p0[0],p0[1]+hy,p0[2])
    G=G0.copy();G[:,1]+=pl[5];G[:,2]=(G[:,2]-u*2.6)%6;G[(abs(G[:,0])<.45)&(G[:,1]<hy)&(G[:,1]>hy-2.2)&(pl[2]=='visage'),2]=-9;W=Vp+np.repeat(G,6,0);W[:,0]+=(W[:,2])*.06;PL.data.vertices.foreach_set('co',W.astype('f4').ravel());PL.data.update();ONDE.inputs['W'].default_value=u*1.1
    eclat(T,Gt,P,dec);q=A.i['head'];return B(P[q]+Gt[q]@(np.array([0,1.582,.13])-A.h[q])+dec),hy
def cadre(f,r_):
    tete,hy=r_;pl=plan(f);k=(f-pl[0])/(pl[1]-pl[0]);u=f/24;tr=Vector((math.sin(u*2.1)*.006+math.sin(u*5.3)*.002,0,math.sin(u*2.7+1)*.005));cd.dof.aperture_fstop=1.3
    if pl[2]=='pieds':cam.location=(.32,-1.95-.10*k,.11+.03*k);cible=Vector((-.03,.0,.13+.20*k));cd.lens=34;foc=Vector((-.02,-.18,.1));cd.dof.aperture_fstop=1.6
    elif pl[2]=='marche':cam.location=(tete[0]+mixe(.42,.30,k),hy-.14-mixe(3.0,2.5,k),.78+.14*k);cible=Vector((tete[0]-.05,hy-.14,mixe(1.13,1.22,k)));cd.lens=52;foc=Vector(tete)
    else:cam.location=(tete[0]-.10+.05*k,tete[1]-mixe(1.22,.98,k),tete[2]-.05);cible=Vector((tete[0],tete[1],tete[2]-.035));cd.lens=62;foc=Vector(tete);cd.dof.aperture_fstop=1.8
    cam.location=cam.location+tr;cam.rotation_euler=(cible+tr*.4-cam.location).to_track_quat('-Z','Y').to_euler();cd.dof.focus_distance=(foc-cam.location).length
mixe=lambda a,b,k:a+(b-a)*k
if os.environ.get('VITE','1')!='0':   # la pluie, la brume et les gouttes ne font pas d'ombre
    for o in sc.objects:
        if o.name.split('.')[0] in('pluie','br','eclats'):o.visible_shadow=False;o.visible_diffuse=False;o.visible_volume_scatter=False;o.visible_glossy=o.name[:5]!='pluie'
    for k in os.environ.get('REG','').split(';'):
        if k:exec(k)
if os.environ.get('SUITE'):IMG=[f for f in range(IMG[0],IMG[1]) if not os.path.exists(f'{OUT}/{f:04d}.png')]
for f in IMG:
    t=time.time();cadre(f,prepare(f));bpy.context.view_layer.update();tp=time.time()-t;sc.render.filepath=f'{OUT}/{f:04d}.png';bpy.ops.render.render(write_still=True);print('IMAGE',f,round(time.time()-t,1),'s','dont preparation',round(tp,1),flush=True)
