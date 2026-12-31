# Minutage : voix off, réponses et ouverture des bouches -> story.json
import json,wave,os,numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__)))
def lire(f):
    with wave.open(f) as w:return np.frombuffer(w.readframes(1<<30),'<i2')/32768
t=.25;o=[];R=[]
for i,(s,p,rep) in enumerate(json.load(open('texte.json'))):
    d=len(lire(f'voix/{i:02d}.wav'))/44100;o.append([s.replace(' !','\u00a0!').replace(' ?','\u00a0?'),round(t,3),round(d,3)]);t+=d
    for j,(w,r,g) in enumerate(rep,1):
        f=f'voix/{i:02d}_{j}.wav';x=lire(f);d=len(x)/44100;t+=g*.85;e=[float(np.sqrt(np.mean(x[k:k+1470]**2))) for k in range(0,len(x),1470)];m=max(e)
        R.append({'plan':i,'qui':w,'texte':r.replace(' !','\u00a0!').replace(' ?','\u00a0?'),'a':round(t,3),'d':round(d,3),'son':f,'b':[round(min(1,v/m*1.15),2) for v in e]});t+=d
    t+=p*.85+.08
json.dump({'duree':round(t,2),'lignes':o,'rep':R},open('story.json','w'),ensure_ascii=False);print(round(t,2),'s')
