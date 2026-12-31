# Voix des personnages de la mini-série (Supertonic 3, intonation accentuée avec pyworld).
# Usage : python3 voix.py EPISODE MODELE_SUPERTONIC MODELE_WHISPER [plans]
import sys,json,os,re,wave,difflib,unicodedata,numpy as np,sherpa_onnx as so,pyworld as pw
from scipy.ndimage import gaussian_filter1d as gf
D,W=map(os.path.abspath,sys.argv[2:4]);only=set(map(int,sys.argv[4:]));os.chdir(os.path.dirname(os.path.abspath(__file__))+'/'+sys.argv[1]);SR=44100;p=lambda n:f'{D}/{n}'
T=so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(num_threads=1,supertonic=so.OfflineTtsSupertonicModelConfig(duration_predictor=p('duration_predictor.int8.onnx'),text_encoder=p('text_encoder.int8.onnx'),vector_estimator=p('vector_estimator.int8.onnx'),vocoder=p('vocoder.int8.onnx'),tts_json=p('tts.json'),unicode_indexer=p('unicode_indexer.bin'),voice_style=p('voice.bin')))))
R=so.OfflineRecognizer.from_whisper(encoder=W+'/small-encoder.int8.onnx',decoder=W+'/small-decoder.int8.onnx',tokens=W+'/small-tokens.txt',language='fr',num_threads=1)
# ton : hauteur fixe en Hz, la même pour toutes les répliques d'un personnage ; exp : intonation ; form>1 : petite tête ; fin : montée finale en demi-tons
QUI={'ines':dict(sid=2,sp=1.06,ton=205,exp=1.35,form=1.0,fin=0),'theo':dict(sid=8,sp=1.06,ton=135,exp=1.4,form=1.02,fin=0),
     'malik':dict(sid=6,sp=1.0,ton=104,exp=1.3,form=.99,fin=0),'michel':dict(sid=9,sp=.88,ton=92,exp=1.1,form=.97,fin=0),'sam':dict(sid=7,sp=1.08,ton=158,exp=1.5,form=1.05,fin=0)}
norm=lambda s:re.sub('[^a-z0-9]','',unicodedata.normalize('NFD',s.lower()).encode('ascii','ignore').decode().replace('quatre-vingts','80').replace('dix','10').replace('premier','1er').replace('trois','3').replace('millle','mille').replace('mille neuf cent soixante-quatorze','1974'))
def dire(s,sid,sp,ton,exp,form,fin):
    g=so.GenerationConfig();g.sid=sid;g.speed=sp;g.num_steps=14;g.extra={'lang':'fr'};x=np.array(T.generate(s,g).samples)
    k=np.where(np.abs(x)>.012*np.abs(x).max())[0];x=x[max(0,k[0]-1200):k[-1]+2500].astype(float)
    f,t=pw.harvest(x,SR,f0_floor=60,f0_ceil=500);f=pw.stonemask(x,f,t,SR);e=pw.cheaptrick(x,f,t,SR);a=pw.d4c(x,f,t,SR);v=f>0
    l=np.log2(np.where(v,f,1));m=np.median(l[v]);l=gf(np.interp(np.arange(len(l)),np.where(v)[0],l[v]),1.2);u=np.linspace(0,1,len(l))
    y=np.log2(ton)+np.clip((l-m)*exp,-.9,.95)+fin/12*np.clip((u-.6)/.4,0,1)**1.5
    n=e.shape[1];q=np.clip(np.arange(n)/form,0,n-1);i=q.astype(int);j=np.minimum(i+1,n-1);w=q-i;e=np.ascontiguousarray(np.exp(np.log(e[:,i])*(1-w)+np.log(e[:,j])*w));a=np.ascontiguousarray(a[:,i]*(1-w)+a[:,j]*w)
    z=pw.synthesize(np.where(v,np.clip(2**y,55,700),0),e,a,SR);z/=np.sqrt(np.mean(z[np.abs(z)>.05*np.abs(z).max()]**2));z=np.tanh(z*.24);z[:300]*=np.linspace(0,1,300);z[-1500:]*=np.linspace(1,0,1500);return z
def entendu(x):
    q=R.create_stream();q.accept_waveform(SR,np.pad(x,(12000,22000)).astype('f4'));R.decode_stream(q);return q.result.text.strip()
for i,(nom,L,_) in enumerate(json.load(open('texte.json'))):
    if only and i not in only:continue
    for j,(w,s,_) in enumerate(L):
        b=(-1,)
        for _k in range(6):
            x=dire(s.replace('…','...'),**QUI[w]);t=entendu(x);k=difflib.SequenceMatcher(None,norm(s),norm(t)).ratio()
            if k>b[0]:b=(k,x,t)
            if k>.98:break
        f=f'voix/{i:02d}_{j}';print('%.2f'%b[0],f,w,s,'=>',b[2],flush=True)
        with wave.open(f+'.wav','wb') as o:o.setnchannels(1);o.setsampwidth(2);o.setframerate(SR);o.writeframes((b[1]*32767).astype('<i2').tobytes())
