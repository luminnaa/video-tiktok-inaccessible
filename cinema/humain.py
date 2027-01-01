# Version cinéma des personnages : garde les quadrilatères, pour des surfaces lisses dans Blender.
# Outil de préparation : il a servi à produire gerard.npz (allégé ensuite) à partir des données MakeHuman, qui ne sont pas dans ce dépôt.
import sys,os,pickle,numpy as np
S=sys.argv[1]   # dossier de travail contenant mh/a et mh/h
src=open(os.path.dirname(os.path.abspath(__file__))+'/../sapin/perso.py').read()
src=src[:src.index("build('heros'")]
def r(a,b):
    global src
    assert src.count(a)==1,(src.count(a),a);src=src.replace(a,b)
r("OUT=os.path.dirname(os.path.abspath(__file__))+'/perso/'","OUT='"+S+"/cine/tex/'")
r("    def mesh(nm,V0,U,F,WW,morph,extra=None,tex=None):\n","    def mesh(nm,V0,U,F,WW,morph,extra=None,tex=None):\n        DUMP[nm]=dict(V=(V0-[0,y0,0])*.1,U=np.array(U),F=[list(c) for c in F],W=WW,M={k:d*.1 for k,d in morph.items() if np.abs(d).max()>1e-3},X=extra,tex=tex)\n")
r("if slot=='shoes':lo=","if slot=='shoes' and any(c[0]=='bottom' for c in clothes):lo=")
r("json.dump({'os':os_,'yeux':eyes,'mailles':meshes},open(OUT+name+'.json','w'));open(OUT+name+'.bin','wb').write(b''.join(blob))","pickle.dump({'os':os_,'yeux':eyes,'m':DUMP},open('"+S+"/cine/'+name+'.pkl','wb'))")
DUMP={};os.makedirs(S+'/cine/tex',exist_ok=True);sys.argv=['perso.py',S+'/mh/a',S+'/mh/h/data/wardrobe'];g={'__file__':'perso.py','DUMP':DUMP,'pickle':pickle};exec(compile(src,'perso','exec'),g)
g['build']('gerard-cine',{'marge':.5,'gonfle':.08,'age':.5,'muscle':.42,'weight':.74,'height':.45,'fine':{'nose/nose-scale-vert-incr':.4,'nose/nose-volume-incr':.6,'ears/*-ear-scale-incr':.7,'head/head-fat-incr':.4,'stomach/stomach-tone-decr':1,'stomach/stomach-pregnant-incr':.35},
 'habits':['outfit/toigo_suit_with_dinner_jacket','shoes/shoes05','eyebrows/eyebrow001','facial_hair/moustache_viking','glasses/toigo_round_glasses_leopard']})
