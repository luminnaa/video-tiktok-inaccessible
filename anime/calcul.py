# calcul.py SORTIE [--pct 60] [--ech 8] [--files 2] [--plans 1,2] : calcule tout l'épisode, plusieurs plans à la fois, reprend là où il s'est arrêté.
import sys,os,json,subprocess,time,argparse
D=os.path.dirname(os.path.abspath(__file__))+'/'
a=argparse.ArgumentParser();a.add_argument('sortie');a.add_argument('--pct',default='60');a.add_argument('--ech',default='8');a.add_argument('--files',type=int,default=2);a.add_argument('--plans',default='');a.add_argument('--pas',type=int,default=1);A=a.parse_args()
M=json.load(open(D+'son/minutage.json'));P=[p for p in M['plans'] if p['plan']!=3 and (not A.plans or str(p['plan']) in A.plans.split(','))];os.makedirs(A.sortie+'/f',exist_ok=True)
def reste(p):return sum(not os.path.exists(f'{A.sortie}/f/{i:04d}.png') for i in range(p['image_debut'],p['image_fin'],A.pas))
t0=time.time();essais={};enc={}
while True:
    for n,(q,l) in list(enc.items()):
        if q.poll() is not None:l.close();del enc[n]
    F=[p for p in P if reste(p) and p['plan'] not in enc and essais.get(p['plan'],0)<4]
    F.sort(key=lambda p:(essais.get(p['plan'],0),-reste(p)))
    while F and len(enc)<A.files:
        p=F.pop(0);n=p['plan'];essais[n]=essais.get(n,0)+1;l=open(f'{A.sortie}/plan{n}.log','a');enc[n]=(subprocess.Popen([sys.executable,D+'plans.py',A.sortie,str(n),'--pct',A.pct,'--ech',A.ech,'--pas',str(A.pas)],stdout=l,stderr=subprocess.STDOUT),l)
    r=sum(map(reste,P));open(A.sortie+'/etat.txt','w').write(f"{time.strftime('%H:%M:%S')} reste {r} images ; en cours {sorted(enc)} ; {int(time.time()-t0)} s\n")
    if not enc and not F:break
    time.sleep(3)
print('RESTE',{p['plan']:reste(p) for p in P if reste(p)} or 'rien : tout est calculé')
