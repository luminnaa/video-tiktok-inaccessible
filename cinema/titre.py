# Carton de fin : GÉRARD en lettres de métal. Le D s'endort. titre.py SORTIE ECHELLE ECHANTILLONS images...
import bpy,warnings;warnings.simplefilter('ignore')
import sys,os,math,time
from mathutils import Vector
D=os.path.dirname(os.path.abspath(__file__))+'/';OUT,ECH,SPP=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);a=sys.argv[4].split('-');IMG=range(int(a[0]),int(a[1])) if len(a)>1 else [int(x) for x in a[0].split(',')]
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.preferences.addon_enable(module='cycles');sc=bpy.context.scene;co=sc.collection;fo=bpy.data.fonts.load(D+'tex/anton.ttf')
def mat(n,**k):
    m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    for q,v in k.items():b.inputs[q.replace('_',' ')].default_value=(*v,1) if isinstance(v,tuple) else v
    return m,b
or_,b=mat('metal',Base_Color=(.95,.62,.28),Metallic=1.,Roughness=.24);N,L=or_.node_tree.nodes,or_.node_tree.links;g=N.new('ShaderNodeTexCoord').outputs['Object'];n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=5;n.inputs['Detail'].default_value=8;L.new(g,n.inputs['Vector']);r=N.new('ShaderNodeMapRange');r.inputs[1].default_value=.35;r.inputs[2].default_value=.7;r.inputs[3].default_value=.17;r.inputs[4].default_value=.30;L.new(n.outputs[0],r.inputs[0]);L.new(r.outputs[0],b.inputs['Roughness']);u=N.new('ShaderNodeBump');u.inputs['Strength'].default_value=.10;u.inputs['Distance'].default_value=.008;L.new(n.outputs[0],u.inputs['Height']);L.new(u.outputs[0],b.inputs['Normal'])
sol,b=mat('sol',Base_Color=(.008,.009,.012),Roughness=.10)
bpy.ops.mesh.primitive_plane_add(size=40,location=(0,0,0));bpy.context.object.data.materials.append(sol)
LT=[];x=0
for c in 'GÉRARD':
    q=bpy.data.curves.new(c,'FONT');q.font=fo;q.body=c;q.size=1.;q.extrude=.10;q.bevel_depth=.012;q.bevel_resolution=3;q.materials.append(or_);o=bpy.data.objects.new(c,q);co.objects.link(o);bpy.context.view_layer.update();l=o.dimensions.x;e=bpy.data.objects.new('pivot',None);co.objects.link(e);o.parent=e;x0=min(v[0] for v in o.bound_box);o.scale=(1,1.62,1);o.location=(-x0,0,0);e.rotation_euler=(math.pi/2,0,0);e.location=(x,0,.005);LT.append(e);x+=l+.075
for e in LT:e.location.x-=(x-.075)/2
def aire(p,v,w,h,c,P):
    l=bpy.data.lights.new('a','AREA');l.shape='RECTANGLE';l.size=w;l.size_y=h;l.color=c;l.energy=P;o=bpy.data.objects.new('a',l);co.objects.link(o);o.location=p;o.rotation_euler=(Vector(v)-Vector(p)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;return o
balai=aire((-4,-3,1.6),(0,0,.5),.5,2.6,(1,.86,.66),240);aire((0,1.3,4.6),(0,0,.6),5,.6,(.25,.55,1),420);aire((0,-4.6,2.6),(0,0,.6),5,1.1,(1,.72,.45),150);aire((0,-3.2,-.0),(0,0,.9),4,.25,(1,.45,.2),30);aire((3,-2.2,.5),(0,0,.4),.5,1.4,(1,.25,.2),50);aire((-.5,-3.5,3.4),(0,0,.5),2.4,.5,(1,.9,.8),60)
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.002,.003,.006,1)
cd=bpy.data.cameras.new('c');cam=bpy.data.objects.new('c',cd);co.objects.link(cam);sc.camera=cam;cd.sensor_fit='HORIZONTAL';cd.sensor_width=36;cd.lens=50;cd.dof.use_dof=True;cd.dof.aperture_fstop=1.2
sc.render.engine='CYCLES';c=sc.cycles;c.device='CPU';c.samples=SPP;c.use_denoising=True;c.max_bounces=5;c.sample_clamp_indirect=5;sc.render.use_persistent_data=True;sc.render.resolution_x,sc.render.resolution_y=1080,1920;sc.render.resolution_percentage=ECH;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_depth='16';sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - High Contrast'
pas=lambda a,b,t:(lambda k:k*k*(3-2*k))(min(1,max(0,(t-a)/(b-a))))
CHUTE=(2.60,2.95,3.12,3.29,3.46,4.35)
for f in IMG:
    if os.path.exists(f'{OUT}/{f:04d}.png'):continue
    t0=time.time();t=f/24;k=t/5.4;cam.location=(-.10+.2*k,-3.75+.25*k,.95+.10*k);cam.rotation_euler=(Vector((0,0,.60))-cam.location).to_track_quat('-Z','Y').to_euler();cd.dof.focus_distance=(Vector((0,-.1,.5))-cam.location).length
    balai.location=(-4+7*pas(0,3.2,t)+1.2*pas(3.2,5.4,t),-3,1.6);balai.rotation_euler=(Vector((0,0,.5))-balai.location).to_track_quat('-Z','Y').to_euler()
    for e,tc in zip(LT,CHUTE):   # les lettres s'allongent pour dormir
        q=max(0,t-tc);a=min(1,(q/.34)**2);a-=.10*math.exp(-(q-.34)*9)*abs(math.sin((q-.34)*15)) if q>.34 else 0;e.rotation_euler=(math.pi/2*(1-a),0,0);e.location.z=.005+.112*a;e.location.y=.10*(1-a)
    sc.render.filepath=f'{OUT}/{f:04d}.png';bpy.ops.render.render(write_still=True);print('TITRE',f,round(time.time()-t0,1),flush=True)
