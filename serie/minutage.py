# Minutage d'un épisode : python3 minutage.py ep1 -> ep1/story.json
import json,wave,os,sys,numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__))+'/'+sys.argv[1])
def lire(f):
    with wave.open(f) as w:return np.frombuffer(w.readframes(1<<30),'<i2')/32768
t=0;P=[]
for i,(nom,L,fin) in enumerate(json.load(open('texte.json'))):
    u=0;o=[]
    for j,(w,s,g) in enumerate(L):
        f=f'voix/{i:02d}_{j}.wav';x=lire(f);d=len(x)/44100;u+=g;e=[float(np.sqrt(np.mean(x[k:k+1470]**2))) for k in range(0,len(x),1470)];m=max(e)
        o.append({'qui':w,'texte':s.replace('mille neuf cent soixante-quatorze','1974').replace(' !','\u00a0!').replace(' ?','\u00a0?'),'a':round(u,3),'d':round(d,3),'son':f,'b':[round(min(1,v/m*1.2),2) for v in e]});u+=d
    u+=fin;P.append({'nom':nom,'a':round(t,3),'d':round(u,3),'lignes':o});t+=u
json.dump({'duree':round(t,2),'plans':P},open('story.json','w'),ensure_ascii=False);print(round(t,2),'s')
