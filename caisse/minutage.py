# Minutage : voix, plans et petits sous-titres -> story.json
import json,wave,os,re,numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__)))
def lire(f):
    with wave.open(f) as w:return np.frombuffer(w.readframes(1<<30),'<i2')/32768
def morceaux(s):
    o=[];c=''
    for w in s.split():
        if c and len(c)+1+len(w)>15:o.append(c);c=w
        else:c=(c+' '+w).strip()
        if c[-1] in '.,':o.append(c);c=''
    if c:o.append(c)
    k=1
    while k<len(o):   # pas de tout petit mot seul
        if len(o[k])<4 and o[k-1][-1] not in '.,' :o[k-1]+=' '+o.pop(k)
        else:k+=1
    return o
t=.12;L=[];ST=[]
for i,(s,p) in enumerate(json.load(open('texte.json'))):
    f=f'voix/{i:02d}.wav'
    if os.path.exists(f):x=lire(f);d=len(x)/44100;h=441;e=np.array([np.sqrt(np.mean(x[k:k+h]**2)) for k in range(0,len(x),h)]);v=np.cumsum(e>.06*e.max())/max(1,(e>.06*e.max()).sum());pos=lambda q:float(np.searchsorted(v,q-1e-9))*.01
    else:d=len(s)*.062+.25;pos=lambda q,d=d:q*d
    m=morceaux(s);n=sum(map(len,m));c=0
    for k,w in enumerate(m):a=pos(c/n) if c else 0;c+=len(w);ST.append([w.rstrip(',') if 0 else w,round(t+a,3)])
    L.append([s,round(t,3),round(d,3)]);t+=d+p
json.dump({'duree':round(t,2),'lignes':L,'st':ST},open('story.json','w'),ensure_ascii=False);print(round(t,2),'s',len(ST),'sous-titres')
