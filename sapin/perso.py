# Fabrique les personnages 3D à partir des données CC0 de MakeHuman.
# Usage : python3 -I perso.py DOSSIER_MAKEHUMAN DOSSIER_GARDE_ROBE [personnages]
import sys,json,os,glob,re,shutil,numpy as np
MH,WR=map(os.path.abspath,sys.argv[1:3]);OUT=os.path.dirname(os.path.abspath(__file__))+'/perso/'
D=MH+'/makehuman/data/';T=D+'targets/'
def obj(f):
    V=[];U=[];F=[];g=''
    for l in open(f,errors='replace'):
        a=l.split()
        if not a:continue
        if a[0]=='v':V.append([float(x) for x in a[1:4]])
        elif a[0]=='vt':U.append([float(x) for x in a[1:3]])
        elif a[0]=='g':g=a[1] if len(a)>1 else ''
        elif a[0]=='f':
            c=[[int(y)-1 if y else 0 for y in (x.split('/')+[''])[:2]] for x in a[1:]]
            F.append((g,c))
    return np.array(V),np.array(U or [[0,0]]),F
BV,BU,BF=obj(D+'3dobjs/base.obj');N=len(BV)
def target(f):
    o=np.zeros((N,3))
    for l in open(f):
        a=l.split()
        if len(a)==4 and a[0][0]!='#':o[int(a[0])]=[float(x) for x in a[1:]]
    return o
def interp(x,names):   # 0..1 -> poids sur min/average/max
    if x<.5:return [(names[0],1-2*x),(names[1],2*x)]
    return [(names[1],2-2*x),(names[2],2*x-1)]
def shape(p):
    X=p.get('sexe','male');V=BV.copy();o=p['age'];ages=[('young',1-o),('old',o)]
    for a,wa in ages:
        if wa:V+=wa*target(T+f'macrodetails/caucasian-{X}-{a}.target')
        for m,wm in interp(p['muscle'],['minmuscle','averagemuscle','maxmuscle']):
            for w,ww in interp(p['weight'],['minweight','averageweight','maxweight']):
                k=wa*wm*ww
                if k<1e-6:continue
                V+=k*target(T+f'macrodetails/universal-{X}-{a}-{m}-{w}.target')
                h=p['height']-.5
                if h:V+=k*abs(h)*2*target(T+f"macrodetails/height/{X}-{a}-{m}-{w}-{'max' if h>0 else 'min'}height.target")
                V+=k*p.get('ideal',0)*target(T+f'macrodetails/proportions/{X}-{a}-{m}-{w}-idealproportions.target')
    for f,k in p.get('fine',{}).items():
        for g in ([f.replace('*',s) for s in 'lr'] if '*' in f else [f]):V+=k*target(T+g+'.target')
    return V
SK=json.load(open(D+'rigs/default.mhskel'));names=[];B=SK['bones']
def add(b):
    if b in names:return
    if B[b]['parent']:add(B[b]['parent'])
    names.append(b)
for b in B:add(b)
W=np.zeros((N,len(names)),'f4')
for b,l in json.load(open(D+'rigs/default_weights.mhw'))['weights'].items():
    a=np.array(l);W[a[:,0].astype(int),names.index(b)]=a[:,1]
W/=np.maximum(W.sum(1,keepdims=True),1e-9)
def mhclo(f):
    s={};R=[];dele=[];m=None
    for l in open(f,errors='replace'):
        a=l.split()
        if not a or a[0][0]=='#':continue
        if a[0]=='verts':m='v';continue
        if a[0]=='delete_verts':m='d';continue
        if re.match('[a-z_]',a[0]):s[a[0]]=a[1:];m=m if m=='v' else None;continue
        if m=='v':R.append([float(x) for x in a] if len(a)>=9 else [int(a[0])]*3+[1,0,0,0,0,0])
        if m=='d':
            i=0
            while i<len(a):
                if i+2<len(a) and a[i+1]=='-':dele+=range(int(a[i]),int(a[i+2])+1);i+=3
                else:dele.append(int(a[i]));i+=1
    return s,np.array(R),dele
def fit(s,R,V):
    I=R[:,:3].astype(int);o=sum(V[I[:,k]]*R[:,3+k:4+k] for k in range(3));sc=[]
    for ax,k in enumerate(['x_scale','y_scale','z_scale']):
        a=s.get(k);sc.append(abs(V[int(a[0]),ax]-V[int(a[1]),ax])/float(a[2]) if a else 1)
    return o+R[:,6:9]*sc
def normals(V,F):
    n=np.zeros_like(V)
    for c in F:
        i=[x[0] for x in c];q=np.cross(V[i[1]]-V[i[0]],V[i[2]]-V[i[0]])
        if len(i)>3:q=q+np.cross(V[i[2]]-V[i[0]],V[i[3]]-V[i[0]])
        for k in i:n[k]+=q
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
LIP=lambda:sum(np.linalg.norm(target(T+'mouth/'+f+'.target'),axis=1) for f in['mouth-lowerlip-volume-incr','mouth-upperlip-volume-incr'])
lip=LIP();lip=np.clip(lip/np.percentile(lip[lip>0],75),0,1)
bs,bR,_=mhclo(WR+'/facial_hair/beard_viking/beard_viking.mhclo') if os.path.exists(WR+'/facial_hair/beard_viking/beard_viking.mhclo') else mhclo(glob.glob(WR+'/facial_hair/beard_viking/*.mhclo')[0])
E0=T+'expression/units/caucasian/'
EX={'ferme':{'eye-left-closure':1,'eye-right-closure':1},'grand':{'eye-left-opened-up':1,'eye-right-opened-up':1},'hautsourcil':{'eyebrows-left-up':1,'eyebrows-right-up':1},
 'triste':{'eyebrows-left-inner-up':1,'eyebrows-right-inner-up':1},'fache':{'eyebrows-left-down':1,'eyebrows-right-down':1},'sourcilG':{'eyebrows-left-extern-up':1},
 'sourire':{'mouth-corner-puller':1},'moue':{'mouth-depression':1},'bouche':{'mouth-open':1},'oh':{'mouth-protusion':1},'dents':{'mouth-part-later':1},'pince':{'mouth-compression':1}}
EXV={k:sum(w*target(E0+f+'.target') for f,w in v.items()) for k,v in EX.items()}
_t=BV[sorted({a for g,c in BF if g.endswith('-teeth') for a,_ in c})];_lo,_hi=_t.min(0)+[.03,.02,-.1],_t.max(0)+[-.03,.02,-.12]
inner=np.all((BV>_lo)&(BV<_hi),1)&(lip<.05);inner[13380:]=0
_b=BV[:13380]
for i in np.where(inner)[0]:   # vraiment à l'intérieur : une autre surface passe devant
    inner[i]=((np.abs(_b[:,0]-BV[i,0])<.07)&(np.abs(_b[:,1]-BV[i,1])<.07)&(_b[:,2]>BV[i,2]+.12)).any()
lip[inner]=-1   # intérieur de la bouche
def build(name,p):
    if sys.argv[3:] and name not in sys.argv[3:]:return
    V=shape(p);bodyI=sorted({x[0] for g,c in BF if g=='body' for x in c});y0=V[bodyI][:,1].min();blob=[];off=0;meshes=[]
    def put(a,t):
        nonlocal off
        b=a.astype(t).tobytes();b+=b'\0'*(-len(b)%4);o=off;blob.append(b);off+=len(b);return o
    def mesh(nm,V0,U,F,WW,morph,extra=None,tex=None):
        key={};vi=[];ui=[];idx=[]
        for c in F:
            q=[]
            for a,b in c:
                k=(a,b)
                if k not in key:key[k]=len(vi);vi.append(a);ui.append(b)
                q.append(key[k])
            for k in range(1,len(q)-1):idx+= [q[0],q[k],q[k+1]]
        n=normals(V0,F)[vi];top=np.argsort(-WW,axis=1)[:,:4];tw=np.take_along_axis(WW,top,1);tw/=np.maximum(tw.sum(1,keepdims=True),1e-9)
        m={'nom':nm,'n':len(vi),'i':len(idx),'tex':tex,'pos':put((V0[vi]-[0,y0,0])*.1,'<f4'),'nor':put(n,'<f4'),'uv':put(U[ui],'<f4'),'si':put(top[vi],'<u2'),'sw':put(tw[vi],'<f4'),'idx':put(np.array(idx),'<u4'),'morph':{}}
        for k,d in morph.items():
            if np.abs(d).max()>1e-3:m['morph'][k]=[put(d[vi]*.1,'<f4'),put(normals(V0+d,F)[vi]-n,'<f4')]
        if extra is not None:m['mask']=put(extra[vi],'<f4')
        meshes.append(m)
    hide=np.zeros(N,bool);clothes=[]
    for item in p['habits']:
        f=glob.glob(f'{WR}/{item}/*.mhclo')[0];s,R,dele=mhclo(f);hide[dele]=1
        G,GU,GF=obj(f'{WR}/{item}/'+s['obj_file'][0]);G=fit(s,R,V);I=R[:,:3].astype(int)
        w3=np.clip(R[:,3:6],0,None);w3/=np.maximum(w3.sum(1,keepdims=True),1e-9);GW=sum(W[I[:,k]]*w3[:,k:k+1] for k in range(3));z=GW.sum(1)<.01;GW[z]=W[8000]
        slot=item.split('/')[0]
        if slot=='top':G=G+normals(G,[c for _,c in GF])*p.get('gonfle',.03)
        if slot in('hair','hat'):GW=np.zeros_like(GW);GW[:,names.index('head')]=1
        tex=[os.path.basename(x) for x in glob.glob(f'{WR}/{item}/*.webp')]
        for t in tex:shutil.copy(f'{WR}/{item}/{t}',OUT)
        mo={k:fit(s,R,V+d)-G for k,d in EXV.items()} if slot in('eyebrows','facial_hair') else {}
        clothes.append((slot,G,GU,[c for _,c in GF],GW,mo,tex,s))
        if slot in('top','bottom'): # cache la peau sous le tissu
            from collections import Counter
            ed=Counter(tuple(sorted((c[i][0],c[(i+1)%len(c)][0]))) for _,c in GF for i in range(len(c)))
            weld={};rep=[weld.setdefault(tuple(np.round(v,3)),i) for i,v in enumerate(G)]
            ed=Counter(tuple(sorted((rep[c[i][0]],rep[c[(i+1)%len(c)][0]]))) for _,c in GF for i in range(len(c)))
            bd=G[sorted({a for e,k in ed.items() if k==1 for a in e})]
            if slot=='bottom':bd=bd[(bd[:,1]<G[:,1].min()+.8)|(bd[:,1]>G[:,1].max()-.8)]
            for a in set(I.ravel().tolist()):   # peau cachée sous le tissu, sauf près des ouvertures
                if a<13380 and np.linalg.norm(bd-V[a],axis=1).min()>p.get('marge',.75):hide[a]=1
    for slot,G,*_ in clothes:   # jambes entièrement cachées par le pantalon
        if slot=='bottom':hide[:13380]|=(V[:13380,1]>G[:,1].min()+.7)&(V[:13380,1]<G[:,1].max()-.9)&(np.abs(V[:13380,0])<2.4)&(W[:13380,[names.index(b) for b in names if 'finger' in b or 'arm' in b or 'wrist' in b or 'carpal' in b]].sum(1)<.05)
    F=[c for g,c in BF if g=='body' and not all(hide[a] for a,_ in c)]
    beard=np.zeros(N);beard[bR[:,:3].astype(int).ravel()]=1
    for _ in range(3):
        acc=np.zeros(N);cnt=np.zeros(N)
        for g,c in BF:
            if g=='body':
                i=[a for a,_ in c];acc[i]+=beard[i].mean();cnt[i]+=1
        beard=acc/np.maximum(cnt,1)
    ref=(BV+target(T+'macrodetails/caucasian-male-young.target'))
    mesh('corps',V,BU,F,W,EXV,np.concatenate([ref,lip[:,None],beard[:,None]],1))
    mesh('dents',V,BU,[c for g,c in BF if g.endswith('-teeth')],W,EXV)
    tops=[c for c in clothes if c[0]=='top']
    for slot,G,GU,GF,GW,mo,tex,s in clothes:
        if slot=='bottom' and tops:hem=np.percentile(tops[0][1][np.abs(tops[0][1][:,0])<1.2][:,1],1);GF=[c for c in GF if not all(G[a,1]>hem+.5 for a,_ in c)]
        if slot=='shoes':lo=[c for c in clothes if c[0]=='bottom'][0][1][:,1].min();GF=[c for c in GF if not all(G[a,1]>lo+.3 for a,_ in c)]
        if slot=='facial_hair' and 'oustache' in s['obj_file'][0]:G=G+[0,0,.05]
        mesh(slot,G,GU,GF,GW,mo,None,tex)
    J=SK['joints'];os_=[]
    for b in names:
        h=(V[J[B[b]['head']]].mean(0)-[0,y0,0])*.1;t=(V[J[B[b]['tail']]].mean(0)-[0,y0,0])*.1
        os_.append([b,names.index(B[b]['parent']) if B[b]['parent'] else -1,[round(float(x),5) for x in h],[round(float(x),5) for x in t]])
    eyes={}
    for s in 'lr':
        i=sorted({x[0] for g,c in BF if g==f'helper-{s}-eye' for x in c});e=V[i];eyes[s]=[((e.max(0)+e.min(0))/2*.1-[0,y0*.1,0]).round(5).tolist(),(np.ptp(e,axis=0)*.05).round(5).tolist()]
    json.dump({'os':os_,'yeux':eyes,'mailles':meshes},open(OUT+name+'.json','w'));open(OUT+name+'.bin','wb').write(b''.join(blob))
    print(name,round((V[bodyI][:,1].max()-y0)*.1,2),'m',off//1024,'Ko',[(m['nom'],m['n'],len(m['morph'])) for m in meshes],eyes)
build('heros',{'marge':.3,'gonfle':.06,'age':.03,'muscle':.45,'weight':.45,'height':.55,'ideal':.4,'fine':{'chin/chin-width-incr':.25,'nose/nose-scale-horiz-incr':.35,'eyes/*-eye-scale-incr':.45,'ears/*-ear-wing-incr':.6,'mouth/mouth-scale-horiz-incr':.25},
 'habits':['bottom/toigo_wool_pants','top/toigo_fisherman_sweater','shoes/shoes01','hair/short02','eyebrows/eyebrow001']})
build('gerard',{'marge':.5,'gonfle':.08,'age':.5,'muscle':.4,'weight':.78,'height':.45,'fine':{'nose/nose-scale-vert-incr':.4,'nose/nose-volume-incr':.6,'ears/*-ear-scale-incr':.7,'head/head-fat-incr':.4,'stomach/stomach-tone-decr':1,'stomach/stomach-pregnant-incr':.45},
 'habits':['bottom/toigo_wool_pants','top/namuhekam_male_polo_shirt','shoes/shoes01','eyebrows/eyebrow001','facial_hair/moustache_viking','glasses/toigo_round_glasses_leopard']})
build('noel',{'marge':.25,'gonfle':.2,'age':.72,'muscle':.45,'weight':.95,'height':.62,'fine':{'nose/nose-volume-incr':.8,'head/head-fat-incr':.7,'stomach/stomach-pregnant-incr':1.5,'stomach/stomach-tone-decr':1},
 'habits':['bottom/toigo_wool_pants','top/toigo_fisherman_sweater','shoes/toigo_ankle_boots_male','eyebrows/eyebrow001','facial_hair/beard_viking','facial_hair/moustache_viking','hat/joepal_xmas_cap']})
build('caissiere',{'sexe':'female','marge':.3,'gonfle':.05,'age':.25,'muscle':.45,'weight':.55,'height':.5,'ideal':.3,'fine':{'eyes/*-eye-scale-incr':.35,'nose/nose-scale-horiz-incr':.2},
 'habits':['bottom/toigo_wool_pants','top/toigo_basic_tucked_t-shirt','shoes/shoes01','hair/ponytail01','eyebrows/eyebrow001']})
