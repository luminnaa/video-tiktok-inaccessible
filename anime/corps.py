# corps.py DOSSIER_TRAVAIL [noms] : fabrique les corps animables (perso/NOM.npz) à partir des données libres de MakeHuman (CC0), qui ne sont pas dans ce dépôt.
import sys,os,json,numpy as np
S=sys.argv[1];D=os.path.dirname(os.path.abspath(__file__))+'/';src=open(D+'../sapin/perso.py').read();src=src[:src.index("build('heros'")]
def r(a,b):
    global src
    assert src.count(a)==1,(src.count(a),a);src=src.replace(a,b)
TEX=S+'/an/habits/';os.makedirs(TEX,exist_ok=True)
r("OUT=os.path.dirname(os.path.abspath(__file__))+'/perso/'","OUT='"+TEX+"'")
r("    def mesh(nm,V0,U,F,WW,morph,extra=None,tex=None):\n","    def mesh(nm,V0,U,F,WW,morph,extra=None,tex=None):\n        DUMP[nm]=dict(V=(V0-[0,y0,0])*.1,U=np.array(U),F=[list(c) for c in F],W=WW,M={k:d*.1 for k,d in morph.items() if np.abs(d).max()>1e-3});return\n")
r("if slot=='shoes':lo=","if slot=='shoes' and any(c[0]=='bottom' for c in clothes):lo=")
r("json.dump({'os':os_,'yeux':eyes,'mailles':meshes},open(OUT+name+'.json','w'));open(OUT+name+'.bin','wb').write(b''.join(blob))","FIN(name,os_,eyes)")
DUMP={}
def fin(nom,os_,yeux):
    o={'os':json.dumps(os_),'yeux':json.dumps(yeux),'noms':json.dumps(list(DUMP))}
    for k,m in DUMP.items():
        F=[c for c in m['F'] if len(c)>2];F=np.array([c if len(c)==4 else c+[c[-1]] for c in F]);a=np.unique(F[:,:,0]);b=np.unique(F[:,:,1]);ia=np.full(len(m['V']),-1);ia[a]=np.arange(len(a));ib=np.full(len(m['U']),-1);ib[b]=np.arange(len(b))
        W=m['W'][a];t=np.argsort(-W,1)[:,:6];w=np.take_along_axis(W,t,1);w=w/np.maximum(w.sum(1,keepdims=True),1e-9)
        o|={k+'/V':m['V'][a].astype('f4'),k+'/U':m['U'][b].astype('f4'),k+'/F':np.stack([ia[F[:,:,0]],ib[F[:,:,1]]],-1).astype('i4'),k+'/t':t.astype('i2'),k+'/w':w.astype('f4')}|{f'{k}/M/{q}':d[a].astype('f4') for q,d in m['M'].items()}
    os.makedirs(D+'perso',exist_ok=True);np.savez_compressed(D+f'perso/{nom}.npz',**o);print(nom,{k:len(m['F']) for k,m in DUMP.items()},[round(float(DUMP['corps']['V'][:13380,1].max()),2),'m']);DUMP.clear()
sys.argv=['perso.py',S+'/mh/a',S+'/mh/h/data/wardrobe'];g={'__file__':D+'../sapin/perso.py','DUMP':DUMP,'FIN':fin};exec(compile(src,'perso','exec'),g)
# les morphologies : âge 0 = jeune ; muscle, poids, taille de 0 à 1 ; « fine » : réglages précis du visage
JEUNE={'age':.02,'muscle':.5,'weight':.38,'height':.58,'ideal':.5,'fine':{'chin/chin-width-decr':.1,'nose/nose-scale-horiz-decr':.15}}
CONF={'noe':JEUNE|{'marge':.3,'gonfle':.06,'habits':['bottom/toigo_wool_pants','top/toigo_fisherman_sweater','shoes/shoes01','hair/short04','eyebrows/eyebrow001']},
 'nu':JEUNE|{'muscle':.62,'weight':.42,'marge':.3,'habits':['shoes/shoes01']}}   # « nu » : le corps qui porte l'armure
# corps réalistes de humains.py (fabriqués par humains_prep.py, pas par ce fichier)
METIS=lambda k:{'macrodetails/asian-male-young':k,'macrodetails/caucasian-male-young':-k}
HUMAINS={'h-noe':JEUNE|{'muscle':.42,'weight':.28,'fine':METIS(.35)|{'chin/chin-width-decr':.2,'nose/nose-scale-horiz-decr':.2,'cheek/*-cheek-volume-decr':.35}},
 'h-victor':JEUNE|{'age':.10,'muscle':.66,'weight':.42,'height':.68,'ideal':.7,'fine':{'chin/chin-width-incr':.15,'chin/chin-prominent-incr':.25,'chin/chin-bones-incr':.35,'cheek/*-cheek-bones-incr':.35,'cheek/*-cheek-volume-decr':.25,'nose/nose-scale-horiz-decr':.25,'nose/nose-hump-incr':.15,'eyebrows/eyebrows-trans-down':.25,'head/head-fat-decr':.3,'mouth/mouth-scale-horiz-incr':.15}},
 'h-veilleur0':JEUNE|{'age':.25,'muscle':.90,'weight':.62,'height':.85,'fine':{'neck/neck-scale-horiz-incr':.4}},
 'h-veilleur1':{'sexe':'female','age':.05,'muscle':.62,'weight':.38,'height':.56,'ideal':.8,'fine':{}},
 'h-veilleur2':JEUNE|{'muscle':.52,'weight':.32,'height':.72}}
if __name__=='__main__':
    for k in CONF:g['build'](k,CONF[k])
