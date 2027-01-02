# Outils communs de la série : matières, lumières, caméra, rendu et acteurs.
import bpy,warnings;warnings.simplefilter('ignore')
import os,sys,math,random,time,numpy as np
from mathutils import Vector,Matrix
D=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,D)
from mouv import *
def nouvelle():   # scène vide
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.preferences.addon_enable(module='cycles');return bpy.context.scene
def B(v):   # repère des personnages (y en haut, z devant) -> repère Blender
    v=np.asarray(v,float);return np.stack([v[...,0],-v[...,2],v[...,1]],-1)
mixe=lambda a,b,k:a+(b-a)*k
def lisse(a,b,x):k=min(1,max(0,(x-a)/(b-a)));return k*k*(3-2*k)
# --- matières : renvoie (matière, noeuds, liens, shader principal)
def mat(n,lumiere=False,**k):
    m=bpy.data.materials.new(n);m.use_nodes=True
    if not lumiere:m.cycles.emission_sampling='NONE'
    b=m.node_tree.nodes['Principled BSDF']
    for q,v in k.items():b.inputs[q.replace('_',' ')].default_value=(*v,1) if isinstance(v,tuple) and len(v)==3 and 'Radius' not in q else v
    return m,m.node_tree.nodes,m.node_tree.links,b
def lueur(c,f,lumiere=False):
    m,N,L,b=mat('lueur',lumiere,Base_Color=(0,0,0));b.inputs['Emission Color'].default_value=(*c,1);b.inputs['Emission Strength'].default_value=f;return m
def img(N,chemin,srgb=True):
    t=N.new('ShaderNodeTexImage');t.image=bpy.data.images.load(chemin if os.path.isabs(chemin) else D+'tex/'+chemin,check_existing=True);t.image.colorspace_settings.name='sRGB' if srgb else 'Non-Color';return t
def relief(N,L,b,src,force,dist=.001,prev=None):
    u=N.new('ShaderNodeBump');u.inputs['Strength'].default_value=force;u.inputs['Distance'].default_value=dist;L.new(src,u.inputs['Height'])
    if prev is not None:L.new(prev,u.inputs['Normal'])
    L.new(u.outputs[0],b.inputs['Normal']);return u.outputs[0]
# --- objets
def maille(nom,V,F,uv=None,mt=None,sub=0,lisse_=True,col=None):
    me=bpy.data.meshes.new(nom);me.from_pydata(np.asarray(V).tolist(),[],[list(map(int,f)) for f in F])
    if uv is not None:l=me.uv_layers.new();l.data.foreach_set('uv',np.asarray(uv,'f4').ravel())
    me.polygons.foreach_set('use_smooth',[lisse_]*len(F));o=bpy.data.objects.new(nom,me);(col or bpy.context.scene.collection).objects.link(o)
    if mt:me.materials.append(mt)
    if sub:z=o.modifiers.new('s','SUBSURF');z.levels=z.render_levels=sub
    return o
def boite(n,c,d,mt,bev=0,rot=0):
    x,y,z=[q/2 for q in d];V=np.array([[a*x,e*y,f*z] for a in(-1,1) for e in(-1,1) for f in(-1,1)]);o=maille(n,V,[[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]],None,mt,0,False);o.location=c;o.rotation_euler[2]=rot
    if bev:z=o.modifiers.new('b','BEVEL');z.width=bev;z.segments=2
    return o
def vise(o,cible):o.rotation_euler=(Vector(cible)-o.location).to_track_quat('-Z','Y').to_euler()
def aire(pos,cible,w,h,c,P,visible=False):   # lumière rectangulaire
    l=bpy.data.lights.new('aire','AREA');l.shape='RECTANGLE';l.size=w;l.size_y=h;l.color=c;l.energy=P;o=bpy.data.objects.new('aire',l);bpy.context.scene.collection.objects.link(o);o.location=pos;vise(o,cible);o.visible_camera=visible;return o
def camera(pos,cible,focale=50,nettete=None,ouverture=1.8,roulis=0):   # crée ou replace la caméra (capteur vertical 36 mm)
    sc=bpy.context.scene;o=sc.camera
    if o is None:cd=bpy.data.cameras.new('cam');o=bpy.data.objects.new('cam',cd);sc.collection.objects.link(o);sc.camera=o;cd.sensor_fit='VERTICAL';cd.sensor_height=36
    o.location=pos;vise(o,cible)
    if roulis:o.rotation_euler.rotate_axis('Z',roulis)
    cd=o.data;cd.lens=focale;cd.dof.use_dof=nettete is not None
    if nettete is not None:cd.dof.focus_distance=(Vector(nettete)-Vector(pos)).length;cd.dof.aperture_fstop=ouverture
    return o
def fond(c,f):sc=bpy.context.scene;w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;g=w.node_tree.nodes['Background'];g.inputs[0].default_value=(*c,1);g.inputs[1].default_value=f
def rendu(sortie,pct=60,ech=8,expo=0.,contraste='AgX - High Contrast'):   # calcule une image PNG
    sc=bpy.context.scene;sc.render.engine='CYCLES';c=sc.cycles;c.device='CPU';c.samples=ech;c.use_adaptive_sampling=True;c.adaptive_threshold=.02;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.max_bounces=6;c.diffuse_bounces=2;c.glossy_bounces=3;c.transmission_bounces=2;c.transparent_max_bounces=12;c.caustics_reflective=c.caustics_refractive=False;c.sample_clamp_indirect=4;c.blur_glossy=.6;c.use_light_tree=False
    r=sc.render;r.use_persistent_data=True;r.resolution_x,r.resolution_y=1080,1920;r.resolution_percentage=pct;r.image_settings.file_format='PNG';r.image_settings.color_depth='16';sc.view_settings.view_transform='AgX';sc.view_settings.look=contraste;sc.view_settings.exposure=expo
    t=time.time();r.filepath=sortie;bpy.ops.render.render(write_still=True);print('IMAGE',sortie,round(time.time()-t,1),'s',flush=True)
# --- acteurs : toutes les classes de personnages suivent ce modèle
class Corps(Acteur):
    """Un corps MakeHuman animé par un vrai mouvement. matieres : {nom de maille: matière}."""
    def __init__(s,fichier,matieres,sub=1):
        super().__init__(fichier);s.ob={};s.use={}
        for k,m in s.m.items():
            if k not in matieres:continue
            F=m['F'];V=m['V'];use=np.unique(F[:,:,0]);inv=np.full(len(V),-1);inv[use]=np.arange(len(use));s.use[k]=use;q=np.ones(F.shape[:2],bool);q[:,3]=F[:,3,0]!=F[:,2,0];s.ob[k]=maille(k,B(V[use]),[f[x] for f,x in zip(inv[F[:,:,0]],q)],m['U'][F[:,:,1]][q],matieres[k],sub)
    def place(s,mv,T,pos=(0,0,0),cap=0.,plus=None,visage=None,ancre=None,echelle=1.):
        """mv : BVH ; T : image du mouvement ; pos : où poser l'acteur (Blender) ; cap : rotation (radians, 0 = face à -y) ; ancre : image du mouvement dont la hanche tombe sur pos."""
        if getattr(s,'b',None) is not mv:s.regle(mv)
        G,P=s.pose(T,plus);a=int(ancre if ancre is not None else T);h0=mv.P[a,0]*s.ech;s.G,s.P=G,P;ca,sa=math.cos(cap),math.sin(cap)
        s.monde=Matrix.Translation(Vector(pos))@Matrix.Rotation(cap,4,'Z')@Matrix.Scale(echelle,4)@Matrix.Translation(Vector(B(np.array([-h0[0],0,-h0[2]]))))
        for k,o in s.ob.items():o.data.vertices.foreach_set('co',B(s.peau(G,P,k,visage)[s.use[k]]).astype('f4').ravel());o.data.update();o.matrix_world=s.monde
        return s.monde
    def attache(s,n):   # matrice monde de l'os n : pour y accrocher une pièce rigide modélisée dans la pose de repos (repère Blender)
        i=s.i[n];C=np.array([[1,0,0],[0,0,-1],[0,1,0]],float);R=C@s.G[i]@C.T;t=B(s.P[i])-R@B(s.h[i]);m=Matrix([[*R[0],t[0]],[*R[1],t[1]],[*R[2],t[2]],[0,0,0,1]]);return s.monde@m
    def point(s,n,d=(0,0,0)):   # position monde d'un point du personnage, donné par rapport à l'os (repère perso : x, y haut, z devant)
        i=s.i[n];return s.monde@Vector(B(s.P[i]+s.G[i]@np.array(d,float)))
