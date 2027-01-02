# Montage d'un épisode : images brutes + effets + sous-titres + son -> MP4 prêt pour TikTok.
#   python montage.py BRUT SORTIE.mp4 [--travail DOSSIER] [--duree 55] [--plans 14,20] [--images 616,620] [--controle] [--strict] [--effets fichier.py] [--son son/ep1.wav] [--minutage son/minutage.json] [--garde]
# BRUT/0000.png… : images 3D (numéro = image à 24 i/s). Facultatif à côté : BRUT/../m/0000.png (masque blanc du Chevalier, pour l'aura), BRUT/../y/0000.json ([[x,y],[x,y]] : les deux yeux en pixels 1080x1920, pour la traînée) ou un seul BRUT/../yeux.json ({"616":[[x,y],[x,y]],…}).
# Reprise : relancer la même commande ; seules les images absentes ou changées sont refaites. --duree s'arrête proprement au bout de N secondes (code 3 = il en reste). --garde : ne pas tout refaire si effets.py a changé.
# Calcul lourd : lancer avec  flock /tmp/claude-0/s/589975577628/scratchpad/lourd.lock python montage.py …
import sys,os,json,time,hashlib,subprocess,argparse,math,functools
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import effets as FX
from effets import np,Image,W,H,F4,D
IPS=24
# ------------------------------------------------------------------ effets demandés, plan par plan
# Chaque ligne : (nom, réglages). Temps en secondes depuis le début du plan (de, a), ou depuis un choc du minutage (choc='porte', rang=0). k=(début,fin) : force qui évolue de « de » à « a » (ou en « monte » secondes puis reste ; chute>1 : vite au début).
# Avant l'étalonnage : aura, yeux, statues, cendres, lignes, zoom, file. Après : impact, lame, lueur, aberration, titre, grave, compteur, fondu, noir. Les secousses suivent toutes seules les chocs du minutage (voir CHOCS).
LIGNES17=['SEPT BRAISES.','SEPT VIES.',('',.5),('ACCEPTER ?',.72),('OUI      OUI',.9)]
EFFETS={
 1:[('cendres',dict(n=26,force=.9,braises=.25)),('fondu',dict(de=0,a=.35))],
 2:[('cendres',dict(n=34,braises=.45)),('aura',dict(force=.8,chaleur=.75)),('zoom',dict(choc='cuivres',de=0,a=.30,k=(.55,0)))],
 3:[('titre',dict()),('cendres',dict(n=14,force=.7,braises=.3,apres=True))],
 4:[('cendres',dict(n=18,force=.7,braises=.3))],
 5:[('cendres',dict(n=16,force=.6,braises=.15))],
 6:[('zoom',dict(choc='oeil',de=0,a=.25,k=(.5,0)))],
 7:[('cendres',dict(n=24,braises=.4)),('zoom',dict(choc='rugissement',de=0,a=.9,k=(.55,.1))),('aberration',dict(choc='rugissement',de=0,a=.9,k=(.8,0)))],
 8:[('lignes',dict(sens=None,centre=(540,760),k=(.45,.6)))],
 9:[('noir',dict(choc='porte',de=.10))],
 11:[('cendres',dict(n=14,force=.6,braises=.1))],
 13:[('zoom',dict(centre=(540,800),de=.6,k=(.1,.45))),('lignes',dict(centre=(540,800),k=(.45,1.)))],
 14:[('impact',dict(choc='impact',n=5,centre=(600,800),gros=2.5,suite='noir'))],
 17:[('grave',dict(lignes=LIGNES17,de=.05,a=1.15,fin=.40))],
 18:[('lignes',dict(centre=(540,900),k=(.35,.5)))],
 19:[('aura',dict(force=.8,choc='blocage',de=0)),('impact',dict(choc='blocage',n=3,centre=(540,760),gros=2.5)),('aberration',dict(choc='blocage',de=.25,a=.75,k=(.9,0)))],
 20:[('lame',dict(choc='lame',p0=(40,1480),p1=(1040,360),duree=1.15)),('cendres',dict(choc='effondrement',n=46,braises=.5))],
 21:[('cendres',dict(n=44,braises=.35)),('aura',dict(force=.5,chaleur=.65)),('compteur',dict(n=6,de=.10))],
 # plans ajoutés : 23 après le 4, 24 après le 12, 25 après le 13, 26 après le 17, 27 après le 19, 28 après le 20
 23:[('cendres',dict(n=20,force=.8,braises=.6)),('zoom',dict(choc='passage',de=0,monte=.35,k=(.10,1.),centre=(540,820),net=.05)),('lueur',dict(choc='passage',de=0,monte=.35,k=(.05,1.),centre=(540,820)))],
 24:[('cendres',dict(n=22,force=.8,braises=.25)),('zoom',dict(choc='pas',de=0,a=.25,k=(.45,0),centre=(540,1150)))],
 25:[('zoom',dict(centre=(540,780),k=(.05,.55))),('lignes',dict(sens=None,centre=(540,780),k=(.25,1.)))],
 26:[('cendres',dict(n=14,force=.7,braises=.8)),('lueur',dict(choc='braise',de=0,a=.6,k=(.62,0),chute=2.2)),('aberration',dict(choc='braise',de=0,a=.3,k=(.9,0)))],
 27:[('aura',dict(force=.85,chaleur=.68)),('yeux',dict(k=1.,flux=(-14,-7))),('cendres',dict(n=40,braises=.45))],
 28:[('aura',dict(force=.75,chaleur=.68)),('cendres',dict(n=54,braises=.4))],
 # combat ajouté, entre le 27 et le 20
 29:[('aura',dict(force=.7,chaleur=.7)),('yeux',dict(k=.8,flux=(10,-4))),('cendres',dict(n=40,braises=.45)),('zoom',dict(choc='ecrase',de=0,a=.32,k=(.6,0))),('aberration',dict(choc='ecrase',de=0,a=.35,k=(.9,0)))],
 30:[('aura',dict(force=.85,chaleur=.72)),('yeux',dict(k=1.,flux=(-12,-6))),('zoom',dict(centre=(540,800),de=.45,k=(.08,.4))),('lignes',dict(centre=(540,800),k=(.35,.95)))],
 31:[('aura',dict(force=.7,chaleur=.75)),('impact',dict(choc='parade',n=3,centre=(680,900),gros=2.5)),('lueur',dict(choc='parade',de=0,a=.42,k=(.30,.08),centre=(680,900))),('aberration',dict(choc='parade',de=.12,a=.5,k=(.9,0))),('cendres',dict(n=46,braises=.7))],
 32:[('aura',dict(force=.6,chaleur=.68)),('zoom',dict(choc='recule',de=0,a=.22,k=(.4,0))),('cendres',dict(n=40,braises=.4))],
 33:[('zoom',dict(choc='yeux',de=0,a=.25,k=(.5,0),centre=(540,1000))),('lueur',dict(choc='yeux',de=0,a=.4,k=(.35,0),centre=(540,1000))),('cendres',dict(n=30,braises=.6))],
 22:[('statues',dict(choc='yeux',de=0,k=(.4,1.))),('cendres',dict(n=36,braises=.4)),('aura',dict(force=.8,chaleur=.7))],
}
CHOCS={'cuivres':.30,'titre':.55,'oeil':.22,'rugissement':.75,'porte':1.1,'poing':.40,'impact':1.3,'armure':.38,'blocage':1.35,'effondrement':.7,'pas':{24:.9,27:.25,0:.5},'passage':.25,'braise':.2,'ecrase':1.25,'parade':1.1,'recule':.55}   # force de la secousse à chaque choc ; {plan:force, 0:pour les autres plans} si elle change selon le plan
# Lumière de chaque plan : nuit_ (0 à 1) creuse les noirs et refroidit la pierre sans toucher la braise, brume enlève le voile gris, expo règle la lumière générale.
TON={29:dict(nuit_=.33,expo=1.15),30:dict(nuit_=.25,expo=1.2),31:dict(nuit_=.28,expo=1.3),32:dict(nuit_=.33,expo=1.25),33:dict(nuit_=.20,expo=1.2),1:dict(nuit_=0,expo=1.35),2:dict(nuit_=0.4,expo=1.15),4:dict(nuit_=0.25,expo=1.05,brume=.3),5:dict(nuit_=0.2,expo=1.35),6:dict(nuit_=0.1,expo=1.1),7:dict(nuit_=0.4,expo=1.25),8:dict(nuit_=0.4,expo=1.05),9:dict(nuit_=0,expo=0.95),10:dict(nuit_=0.25,expo=1.2),11:dict(nuit_=0.15,expo=1.25),12:dict(nuit_=0.15,expo=1.3),13:dict(nuit_=0.35,expo=1.15),14:dict(nuit_=0.4,expo=1.2),15:dict(nuit_=0,expo=1.15),16:dict(nuit_=0,expo=1.15),17:dict(nuit_=0.1,expo=1.15),18:dict(nuit_=0,expo=1.15),19:dict(nuit_=0.3,expo=1.3),20:dict(nuit_=0.3,expo=1.4),21:dict(nuit_=0.35,expo=1.15),22:dict(nuit_=0.05,expo=1.35),23:dict(nuit_=0.1,expo=1.0,brume=.3),24:dict(nuit_=0.3,expo=1.45),25:dict(nuit_=0.35,expo=1.3),27:dict(nuit_=0.35,expo=1.1),28:dict(nuit_=0.35,expo=1.15)}
SANS_IMAGE={3}        # plans entièrement dessinés ici : pas d'image 3D nécessaire
SOMBRE={1,3,9,14,15,16,17,18,22,26}   # plans où une image presque noire est normale
# ------------------------------------------------------------------ minutage
class Minutage:
    def __init__(s,f):
        j=json.load(open(f));s.n=int(j['images']);s.duree=s.n/IPS;s.plans=sorted(j['plans'],key=lambda p:p['image_debut']);s.chocs=sorted(j.get('chocs',[]),key=lambda h:h['t']);s.st=[]
        for r in j.get('repliques',[]):
            G=r.get('groupes') or FX.decoupe(r['texte'],r['debut'],r['fin']);s.st+=[(g,a,b,r['perso']) for g,a,b in G]
        s.st.sort(key=lambda g:g[1]);s.st=[(g,a,max(b,min(b+.14,(s.st[i+1][1] if i+1<len(s.st) else s.duree))),p) for i,(g,a,b,p) in enumerate(s.st)]   # reste un instant après la voix
    def plan(s,i):return next((p for p in s.plans if p['image_debut']<=i<p['image_fin']),s.plans[-1])
    def choc(s,nom,plan,rang=0):
        L=[c['t'] for c in s.chocs if c['nom']==nom and c.get('plan',plan)==plan];return L[rang] if len(L)>rang else None
# ------------------------------------------------------------------ une image finale
class Ctx:pass
def _temps(c,p):
    """Instant local d'un effet, ou None s'il ne joue pas encore / plus."""
    t0=c.plan['debut']
    if 'choc' in p:
        t0=c.M.choc(p['choc'],c.plan['plan'],p.get('rang',0))
        if t0 is None:return None
    de=p.get('de',0.);a=p.get('a');t=c.t-t0   # tolérance d'une demi-image
    if t<de-.02 or (a is not None and t>=a-.02):return None
    fin=a if a is not None else c.plan['fin']-t0;c.p=min(1.,max(0.,(t-de+.5/IPS if 'monte' in p else t-de)/max(1e-3,p.get('monte',fin-de))));return max(0.,t-de)
def _force(c,p,d=1.):k=p.get('k',d);q=1-(1-c.p)**p.get('chute',1);return k[0]+(k[1]-k[0])*q if isinstance(k,(tuple,list)) else k
def choc_force(c,nom,n):f=c.chocs.get(nom,0.);return f.get(n,f.get(0,0.)) if isinstance(f,dict) else f
_autres=lambda p,*n:{k:v for k,v in p.items() if k not in ('de','a','choc','rang','k','fin','suite','tenue','duree','apres','monte','chute','flux','queue')+n}
def brut(c,i):
    """Image 3D n° i agrandie en 1080x1920 (la plus proche du même plan si elle manque)."""
    for j in [*range(i,max(-1,i-IPS*4),-1),*range(i+1,min(c.plan['image_fin'],i+IPS*4))]:
        f=f'{c.A.brut}/{j:04d}.png'
        if j>=c.plan['image_debut'] and os.path.exists(f):
            try:x=FX.lis(f)
            except Exception:c.soucis.append(f'image brute {j} illisible');continue
            if j!=i:c.soucis.append(f'image brute {i} absente, {j} utilisée')
            if x[::8,::8].max()<.03 and c.plan['plan'] not in c.sombre:c.soucis.append(f'image brute {j} noire')
            return FX.agrandit(x)
    c.soucis.append(f'image brute {i} absente, rien à mettre');return np.zeros((H,W,3),F4)
def masque(c,i):
    f=f'{c.A.brut}/../m/{i:04d}.png';return np.asarray(Image.open(f).convert('L'),F4)/255 if os.path.exists(f) else None
def prepare_yeux(c):
    """Positions des yeux écrites par le rendu : BRUT/../y/0000.json ([[x,y],[x,y]] par image) ou BRUT/../yeux.json ; lissées sur 3 images. Sans elles : pas de traînée."""
    d=f'{c.A.brut}/../';Y=json.load(open(d+'yeux.json')) if os.path.exists(d+'yeux.json') else {}
    if os.path.isdir(d+'y'):Y.update({q[:-5]:json.load(open(d+'y/'+q)) for q in os.listdir(d+'y') if q.endswith('.json')})
    Y={int(k):np.array(v,float) for k,v in Y.items() if v};c.yeux={i:np.mean([Y[j] for j in (i-1,i,i+1) if j in Y and np.abs(Y[j]-Y[i]).max()<80],0).round(1).tolist() for i in Y}
def traine(c,p,i):
    """Points de la traînée à l'image i. flux : ce que le vent emporte, en pixels par image."""
    fx,fy=p.get('flux',(0,0));L=[(j,c.yeux[j]) for j in range(max(c.plan['image_debut'],i-p.get('queue',11)),i+1) if j in c.yeux];return [[[a+fx*(i-j),b+fy*(i-j)] for a,b in q] for j,q in L] if L and L[-1][0]==i else []
def compose(c,i):
    """Calcule l'image finale n° i."""
    c.i=i;c.t=i/IPS;c.plan=c.M.plan(i);n=c.plan['plan'];E=c.E.get(n,[]);imp=None;src=i
    for nom,p in E:   # images d'impact : tenues 2 images, calculées sur une image fixe
        if nom=='impact':
            t=_temps(c,p)
            if t is not None:
                te=p.get('tenue',2);j=round(t*IPS);nb=min(6,max(3,p.get('n',5)));i0=i-j
                if j<nb*te:imp=(p,j//te,0.);src=min(i0+(j//te)*te,c.plan['image_fin']-1)
                elif p.get('suite')=='noir':imp=(p,nb-1,(j-nb*te+1)/IPS);src=min(i0+(nb-1)*te,c.plan['image_fin']-1)
    x=np.full((H,W,3),.004,F4) if n in c.sans else brut(c,src)
    if imp is None:
        for nom,p in E:
            t=_temps(c,p)
            if t is None or p.get('apres'):continue
            if nom=='aura':
                m=masque(c,i);x=FX.aura(x,m,c.t,_force(c,p)*p.get('force',1.),**_autres(p,'force')) if m is not None else x
            elif nom=='yeux':
                P=traine(c,p,i);x=FX.yeux_trainee(x,P,c.t,_force(c,p)) if len(P)>1 else x
            elif nom=='statues':x=FX.yeux_statues(x,_force(c,p),masque(c,i),c.t)
            elif nom=='cendres':x=FX.cendres2d(x,c.t,**_autres(p))
            elif nom=='lignes':x=FX.lignes_vitesse(x,k=_force(c,p),graine=i//2,**_autres(p))
            elif nom=='zoom':x=FX.flou_zoom(x,p.get('centre',(W/2,H/2)),_force(c,p),p.get('net',.16))
            elif nom=='file':x=FX.flou_direction(x,p.get('angle',0.),_force(c,p,.5),masque(c,i) if p.get('suivi') else None)
    if n not in c.sans:x=FX.etalonne(x,i,**({} if imp else c.ton.get(n,{})))   # les dessins d'impact partent de l'image claire : le sujet y est une silhouette
    if imp:
        p,j,e=imp;x=FX.impact(x,p.get('n',5),p.get('centre',(W/2,H*.47)),p.get('graine',n),seul=j,decor=p.get('decor',.3),gros=p.get('gros',0.))
        if e>0:x=x*math.exp(-e*5.5)+.0035
    for nom,p in E:
        t=_temps(c,p)
        if t is None:continue
        if nom=='titre':x=FX.carton_titre(t,**_autres(p))
        elif nom=='cendres' and p.get('apres'):x=FX.cendres2d(x,c.t,**_autres(p))
        elif imp:continue
        elif nom=='lame':x=FX.trait_de_lame(x,p['p0'],p['p1'],min(1.,(t+1/IPS)/p.get('duree',1.15)))
        elif nom=='aberration':x=FX.aberration(x,_force(c,p),p.get('centre'))
        elif nom=='lueur':x=FX.lueur(x,_force(c,p),p.get('centre',(W/2,H*.45)),t)
    sec=[(c.t-h['t'],choc_force(c,h['nom'],n)) for h in c.M.chocs if choc_force(c,h['nom'],n)>0 and h.get('plan',n)==n and -.02<=c.t-h['t']<.6]
    if sec and not (imp and imp[2]>0):x=FX.secousse(x,max(0.,sec[-1][0]),sec[-1][1],graine=h_(c,sec[-1][0]),file=not imp)
    for nom,p in E:   # ce qui ne doit pas trembler
        t=_temps(c,p)
        if t is None:continue
        if nom=='grave':
            du=p.get('_du',1.1);r=c.plan['fin']-c.t;x=FX.grave(x,p['lignes'],min(1.,(t+1/IPS)/du) if r>p.get('fin',0) else 2-r/p['fin'],c.t,y=p.get('y'))
        elif nom=='compteur':x=FX.compteur(x,p.get('n',6),t,**_autres(p,'n'))
        elif nom=='fondu':x=x*FX.lisse(0,1,c.p)
        elif nom=='noir':x=x*max(0.,1-(t+1/IPS)*12)
    g=next(((g,a,b,q) for g,a,b,q in c.M.st if a-.02<=c.t<b-.02),None)
    if g:x=FX.sous_titres(x,g[0],(c.t-g[1]+1/IPS)/.125,g[3])
    fin=next((h['t'] for h in c.M.chocs if h['nom']=='coupe_noir'),None)
    return np.clip(x if fin is None or c.t<fin-.02 else x*0,0,1)
def h_(c,dt):return round((c.t-dt)*IPS)%997   # même tremblement pendant tout un choc
def _prepare(E):   # « a » de 'grave' = fin de l'écriture ; le texte reste ensuite jusqu'à la fin du plan
    o={}
    for n,L in E.items():
        o[n]=[]
        for nom,p in L:
            p=dict(p)
            if nom=='grave' and 'a' in p:p['_du']=p.pop('a')-p.get('de',0.)
            o[n].append((nom,p))
    return o
# ------------------------------------------------------------------ travail en parallèle, reprise
def empreinte(c,i):
    """Résumé de tout ce qui fabrique l'image i : s'il change, l'image est refaite."""
    p=c.M.plan(i);n=p['plan'];t=i/IPS;st=lambda f:(os.stat(f).st_size,int(os.stat(f).st_mtime)) if os.path.exists(f) else None;noms={k for k,_ in c.E.get(n,[])}
    d=[i-p['image_debut'],p['image_fin']-p['image_debut'],repr(c.E.get(n)),repr(c.ton.get(n)),[(round(h['t']-t,3),h['nom'],choc_force(c,h['nom'],n)) for h in c.M.chocs if h.get('plan',n)==n or h['nom']=='coupe_noir'],[(g,round(a-t,3),q) for g,a,b,q in c.M.st if a-.02<=t<b-.02],st(f'{c.A.brut}/{i:04d}.png'),st(f'{c.A.brut}/../m/{i:04d}.png') if noms&{'aura','file','statues'} else 0,[c.yeux.get(j) for j in range(i-11,i+1)] if 'yeux' in noms else 0];return c.code+':'+hashlib.md5(repr(d).encode()).hexdigest()
def deja(f,e):
    try:
        with Image.open(f) as m:k=m.info.get('comment',b'').decode();return m.size==(W,H) and (k==e or C.A.garde and k.split(':')[-1]==e.split(':')[-1])
    except Exception:return False
def une(i):
    try:return _une(i)
    except Exception as e:import traceback;return i,0.,[f'ERREUR image {i} : {e!r} '+traceback.format_exc().strip().splitlines()[-3].strip()]
def _une(i):
    c=C;c.soucis=[];t=time.process_time();e=empreinte(c,i);f=f'{c.T}/{i:04d}.jpg';x=compose(c,i);g=f'{f}.{os.getpid()}';Image.fromarray((x*255+.5).astype('u1')).save(g,'JPEG',quality=96,subsampling=0,comment=e.encode());os.replace(g,f);return i,time.process_time()-t,c.soucis
# ------------------------------------------------------------------ contrôles
def controle_brut(c):
    """Images 3D manquantes, abîmées (fichier coupé) ou de mauvaise taille. Lecture du début et de la fin du fichier seulement : rapide. Les images noires sont vues pendant le calcul."""
    M,A_,Z=[],[],{}
    for i in range(c.M.n):
        f=f'{c.A.brut}/{i:04d}.png'
        if c.M.plan(i)['plan'] in c.sans:continue
        if not os.path.exists(f):M.append(i);continue
        with open(f,'rb') as h:
            d=h.read(24);h.seek(0,2);n=h.tell();h.seek(max(0,n-12));q=h.read()
        if d[:8]!=b'\x89PNG\r\n\x1a\n' or b'IEND' not in q:A_.append(i)
        else:Z.setdefault((int.from_bytes(d[16:20]),int.from_bytes(d[20:24])),[]).append(i)
    return M,A_,Z
def suite(L):
    """[1,2,3,7] -> '1-3, 7'"""
    o=[]
    for i in L:
        if o and i==o[-1][1]+1:o[-1][1]=i
        else:o.append([i,i])
    return ', '.join(f'{a}-{b}' if b>a else str(a) for a,b in o)
def controle_final(c,ids):
    """Images finales abîmées, noires, plus mesure des flashs (pas plus de 3 par seconde)."""
    M,N=[],[];nb=c.M.n;p=(54,96);ex=None;tr=np.zeros((nb,p[1],p[0]),bool);prec=-2;V=[]
    for i in ids:
        n=c.M.plan(i)['plan']
        try:
            with Image.open(f'{c.T}/{i:04d}.jpg') as m:m.draft('RGB',(W//8,H//8));a=np.asarray(m.convert('RGB').resize(p,Image.BOX),F4)/255
        except Exception:M.append(i);continue
        L=(a**2.2)@np.array([.2126,.7152,.0722],F4)
        if a.max()<.03 and n not in c.sombre:N.append(i)
        if prec!=i-1:ex=L.copy();di=np.zeros(L.shape,'i1')
        else:   # on compte, en chaque point, les allers-retours de lumière d'au moins 10 %
            d=L-ex;h=(di>=0)&(d>=0);b=(di<=0)&(d<=0);mo=(di<=0)&(d>=.1)&(ex<.8);ba=(di>=0)&(d<=-.1)&(L<.8);tr[i]=mo|ba;ex=np.where((h|b)&(di!=0)|mo|ba,L,ex);di=np.where(mo,1,np.where(ba,-1,di)).astype('i1')
        prec=i
    cu=np.cumsum(np.concatenate([np.zeros((1,)+tr.shape[1:],'i4'),tr.astype('i4')]),0);pire=(0,0)
    for i in range(nb):
        q=cu[min(nb,i+IPS)]-cu[i];z=int(np.sort(q.ravel())[int(q.size*.75)])//2   # nombre de flashs vus par au moins un quart de l'écran
        if z>pire[0]:pire=(z,i)
    return M,N,pire
def encode(c,son,sortie):
    """H.264 1080x1920, couleurs bt709, moins de 60 Mo."""
    d=c.M.duree
    for crf,deb in((17,9.0),(19,8.2),(21,7.2)):
        deb=min(deb,(56e6*8/d-256e3)/1e6);a=['-i',son,'-af',f'aresample=192000,alimiter=limit=0.80:level=false:attack=1.5:release=70,aresample=48000,apad,atrim=0:{d:.4f}'] if son else ['-f','lavfi','-t',f'{d:.4f}','-i','anullsrc=r=48000:cl=stereo']
        subprocess.run(['ffmpeg','-v','error','-y','-framerate',str(IPS),'-i',f'{c.T}/%04d.jpg',*a,'-frames:v',str(c.M.n),'-vf','format=gbrp,scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv','-c:v','libx264','-preset','medium','-profile:v','high','-x264-params','aq-mode=3:aq-strength=0.9','-crf',str(crf),'-maxrate',f'{deb:.2f}M','-bufsize',f'{deb*2:.2f}M','-g','48','-c:a','aac','-b:a','256k','-ar','48000','-movflags','+faststart',sortie+'.tmp.mp4'],check=True)
        if os.path.getsize(sortie+'.tmp.mp4')<58e6:break
    os.replace(sortie+'.tmp.mp4',sortie);r=json.loads(subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_name,width,height,pix_fmt,r_frame_rate,nb_frames,color_space:format=duration,size','-of','json',sortie],capture_output=True,check=True).stdout);return r
def lance(a=None):
    global C
    P=argparse.ArgumentParser();P.add_argument('brut');P.add_argument('sortie');P.add_argument('--travail');P.add_argument('--duree',type=float,default=1e9);P.add_argument('--plans');P.add_argument('--images');P.add_argument('--controle',action='store_true');P.add_argument('--strict',action='store_true');P.add_argument('--effets');P.add_argument('--son',default=D+'son/ep1.wav');P.add_argument('--minutage',default=D+'son/minutage.json');P.add_argument('--garde',action='store_true');P.add_argument('--coeurs',type=int,default=4)
    A=P.parse_args(a);c=Ctx();c.A=A;c.M=Minutage(A.minutage);g=dict(EFFETS=EFFETS,CHOCS=CHOCS,TON=TON,SANS_IMAGE=SANS_IMAGE,SOMBRE=SOMBRE)
    if A.effets:z={};exec(compile(open(A.effets).read(),A.effets,'exec'),z);g.update({k:z[k] for k in g if k in z})
    c.ton=g['TON'];c.E,c.chocs,c.sans,c.sombre=_prepare(g['EFFETS']),g['CHOCS'],g['SANS_IMAGE'],g['SOMBRE'];c.T=A.travail or os.path.splitext(os.path.abspath(A.sortie))[0]+'-images';os.makedirs(c.T,exist_ok=True)
    c.code=hashlib.md5(open(D+'effets.py','rb').read()+str(compose.__code__.co_code).encode()).hexdigest()[:12];C=c;tout=range(c.M.n)
    prepare_yeux(c);M,X,Z=controle_brut(c);print(f'{c.M.n} images ({c.M.duree:.2f} s). Brutes : {len(M)} manquantes, {len(X)} abîmées, tailles {[k for k in Z]}')
    for t,L in(('manquantes',M),('ABÎMÉES',X)):
        if L:print('  ',t,':',suite(L),'-> remplacées par la plus proche du plan')
    v=sorted({n for n,L in c.E.items() if any(q=='yeux' for q,_ in L) and not any(c.M.plan(i)['plan']==n for i in c.yeux)}&{c.M.plan(i)['plan'] for i in range(c.M.n)})
    if v:print('  pas de position des yeux (dossier y) pour les plans',v,'-> pas de traînée')
    if A.strict and (M or X):sys.exit('Arrêt : images brutes à refaire.')
    if A.images:ids=[int(i) for i in A.images.split(',')]
    elif A.plans:q={int(i) for i in A.plans.split(',')};ids=[i for i in tout if c.M.plan(i)['plan'] in q]
    else:ids=list(tout)
    faire=[i for i in ids if not deja(f'{c.T}/{i:04d}.jpg',empreinte(c,i))];print(f'{len(ids)-len(faire)} images déjà prêtes, {len(faire)} à faire',flush=True);t0=time.time();T=[]
    if faire and not A.controle:
        if len(faire)>8:FX.prechauffe()
        from multiprocessing import get_context
        from concurrent.futures import ProcessPoolExecutor,wait,FIRST_COMPLETED
        with ProcessPoolExecutor(A.coeurs,mp_context=get_context('fork')) as R:   # on ne donne du travail que tant qu'il reste du temps
            it=iter(faire);en=set();fini=False
            while True:
                while not fini and len(en)<A.coeurs+1:
                    i=next(it,None)
                    if i is None or time.time()-t0>A.duree:fini=True;break
                    en.add(R.submit(une,i))
                if not en:break
                f,en=wait(en,return_when=FIRST_COMPLETED);T+=[q.result() for q in f]
        if T:print(f'{len(T)} images en {time.time()-t0:.0f} s, {np.mean([q[1] for q in T]):.2f} s de calcul par image (max {max(q[1] for q in T):.2f} s, image {max(T,key=lambda q:q[1])[0]})')
        for z in sorted({z for q in T for z in q[2]}):print('  ATTENTION :',z)
    R=[i for i in ids if not os.path.exists(f'{c.T}/{i:04d}.jpg')]
    if R:print(f'Il reste {len(R)} images ({suite(R)}) : relancer la même commande.');sys.exit(3)
    M,N,pire=controle_final(c,ids)
    if M:print('Finales abîmées :',suite(M))
    if N:print('Finales NOIRES (anormal) :',suite(N))
    print(f'Flashs : {pire[0]} au pire en 1 s (à partir de l’image {pire[1]}) -> {"correct" if pire[0]<=3 else "TROP, à réduire"}')
    if M:
        for i in M:os.remove(f'{c.T}/{i:04d}.jpg')
        print('Images abîmées effacées : relancer la même commande.');sys.exit(3)
    if A.plans or A.images or A.controle:return
    son=A.son if os.path.exists(A.son) else None
    if not son:print('Pas de son trouvé : vidéo muette.')
    r=encode(c,son,A.sortie);print('VIDÉO',A.sortie,json.dumps(r['streams'][0]),f"{float(r['format']['duration']):.2f} s, {int(r['format']['size'])/1e6:.1f} Mo")
if __name__=='__main__':lance()
