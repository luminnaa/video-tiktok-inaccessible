# Calcule le minutage des plans d'après la durée des voix -> story.json
import json,wave,os
os.chdir(os.environ.get('EPISODE') or os.path.dirname(os.path.abspath(__file__)))
t=.25;o=[]
for i,(s,p) in enumerate(json.load(open('texte.json'))):
    w=wave.open(f'voix/{i:02d}.wav');d=w.getnframes()/w.getframerate();o.append([s,round(t,3),round(d,3)]);t+=d+p+.12
json.dump({'duree':round(t,2),'lignes':o},open('story.json','w'),ensure_ascii=False,indent=0);print(round(t,2),'s')
