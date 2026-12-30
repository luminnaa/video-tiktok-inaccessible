# Génère les voix françaises (sherpa-onnx + voix Piper) et story.json (minutage + mouvement des lèvres).
# Usage : python3 voix.py DOSSIER_DES_MODELES   (siwis-medium, upmc-medium ; w = whisper small, facultatif)
import sys,json,os,re,wave,numpy as np,sherpa_onnx as so
M=os.path.abspath(sys.argv[1]);os.chdir(os.path.dirname(os.path.abspath(__file__)));SR=44100
def load(n):
    d=f'{M}/{n}';return so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(vits=so.OfflineTtsVitsModelConfig(model=f'{d}/fr_FR-{n}.onnx',tokens=f'{d}/tokens.txt',data_dir=f'{d}/espeak-ng-data',noise_scale=.75,noise_scale_w=.9),num_threads=4)))
# voix, locuteur, hauteur, débit
CAST={'A':('upmc-medium',1,1.15,1.0),'B':('siwis-medium',0,1.04,1.05),'C':('upmc-medium',1,.83,1.0),'D':('upmc-medium',0,1.28,.92)}
T={n:load(n) for n in {c[0] for c in CAST.values()}}
import difflib,unicodedata
W=f'{M}/w';R=so.OfflineRecognizer.from_whisper(encoder=W+'/small-encoder.int8.onnx',decoder=W+'/small-decoder.int8.onnx',tokens=W+'/small-tokens.txt',language='fr',num_threads=4) if os.path.isdir(W) else None
norm=lambda s:re.sub('[^a-z ]','',unicodedata.normalize('NFD',s.lower().replace("'",' '))).strip()
def best(w,s):
    # plusieurs prises : on garde celle que la reconnaissance vocale comprend le mieux
    b=(-1,None,'')
    for _ in range(6 if R else 1):
        x=say(w,s)
        if not R:return x
        q=R.create_stream();q.accept_waveform(SR,np.pad(x,(12000,22000)).astype('f4'));R.decode_stream(q);k=difflib.SequenceMatcher(None,norm(s),norm(q.result.text)).ratio()
        if k>b[0]:b=(k,x,q.result.text)
        if k>.93:break
    print(w,round(b[0],2),s,'=>',b[2],flush=True);return b[1]
def say(w,s):
    n,sid,p,v=CAST[w];a=T[n].generate(s.replace('...',',').strip(' ,'),sid=sid,speed=v/p);x=np.array(a.samples);m=int(len(x)*SR/a.sample_rate/p)
    x=np.interp(np.linspace(0,len(x)-1,m),np.arange(len(x)),x)
    k=np.where(np.abs(x)>.008*np.abs(x).max())[0];x=x[max(0,k[0]-1500):k[-1]+2500];x[-1500:]*=np.linspace(1,0,1500);x[:300]*=np.linspace(0,1,300)
    x/=np.sqrt(np.mean(x[np.abs(x)>.05*np.abs(x).max()]**2));return np.tanh(x*.24)
D=json.load(open('dialogues.json'));P=[]
for i,sc in enumerate(D['scenes']):
    t=.25;L=[]
    for j,(w,s) in enumerate(sc['r']):
        if s.endswith('Coin.'):d,env=1.0,[1,.6,0]
        else:
            x=best(w,s);f=f'voix/{i}_{j}.wav'
            with wave.open(f,'wb') as o:o.setnchannels(1);o.setsampwidth(2);o.setframerate(SR);o.writeframes((x*32767).astype('<i2').tobytes())
            d=len(x)/SR;h=SR//30;e=np.array([np.sqrt(np.mean(x[a:a+h]**2)) for a in range(0,len(x),h)]);env=[round(float(q),2) for q in np.clip(e/np.percentile(e,92),0,1)]
        L.append([w,s,round(t,3),round(d,3),env]);t+=d+(.32 if s.endswith('?') else .2)
    P.append([sc['t'],round(t+(.9 if i==len(D['scenes'])-1 else .1),3),L,sc['cam']])
json.dump({'duree':D['duree'],'pauses':P},open('story.json','w'),ensure_ascii=False)
print('durée totale',D['duree']+sum(p[1] for p in P))
for p in P:print(p[0],p[1],[(l[1],l[3]) for l in p[2]])
