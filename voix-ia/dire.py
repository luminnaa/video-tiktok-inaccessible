# Fait dire un texte aux personnages et garde la prise la mieux comprise :
# python3 dire.py MODELE_WHISPER ../sport/texte.json MODELE_BASE brut V=off2 G=gerard2 H=heros3 N=noel3
import sys,time,json,torch,soundfile as sf,numpy as np,re,difflib,unicodedata,sherpa_onnx as so,os
from qwen_tts import Qwen3TTSModel
S=sys.argv[1]
H=json.load(open('personnages.json'));ROLES=dict(r.split('=') for r in sys.argv[5:]);L=[]
for i,(t,_,r) in enumerate(json.load(open(sys.argv[2]))):
    L.append((f'{i:02d}','V',t));L+=[(f'{i:02d}_{k}',q,x) for k,(q,x,_) in enumerate(r,1)]
J={'dossier':sys.argv[4],'essais':4,'lignes':L,'voix':{k:(f'personnages/{v}.wav',H[v]['texte']) for k,v in ROLES.items()}};torch.set_num_threads(4);m=Qwen3TTSModel.from_pretrained(sys.argv[3],device_map='cpu',dtype=torch.float32)
W=S;K=so.OfflineRecognizer.from_whisper(encoder=W+'/small-encoder.int8.onnx',decoder=W+'/small-decoder.int8.onnx',tokens=W+'/small-tokens.txt',language='fr',num_threads=4)
N=dict(zip('un deux trois dix'.split(),'1 2 3 10'.split()))
def n(s):
    s=s.lower().replace('haltère','altère').replace('quatre-vingts','80').replace('premier','1er');s=' '.join(N.get(w,w) for w in re.findall(r"[\w']+",s));return re.sub('[^a-z0-9]','',unicodedata.normalize('NFD',s).encode('ascii','ignore').decode())
P={k:m.create_voice_clone_prompt(ref_audio=v[0],ref_text=v[1]) for k,v in J['voix'].items()};os.makedirs(J['dossier'],exist_ok=True)
for nom,v,txt in J['lignes']:
    t=time.time();best=(-9,)
    for k in range(J.get('essais',2)):
        torch.manual_seed(11+k);w,sr=m.generate_voice_clone(text=txt,language='French',voice_clone_prompt=P[v],max_new_tokens=90);x=w[0];q=K.create_stream();q.accept_waveform(sr,np.pad(x,(int(.2*sr),int(.5*sr))));K.decode_stream(q);r=q.result.text
        c=difflib.SequenceMatcher(None,n(txt),n(r)).ratio()-max(0,len(x)/sr-len(txt)*.13-.8)*.1
        if c>best[0]:best=(c,x,r)
        if c>.96:break
    sf.write(f"{J['dossier']}/{nom}.wav",best[1],sr);print('%.2f'%best[0],nom,txt,'=>',best[2],'| %.1fs en %.0fs'%(len(best[1])/sr,time.time()-t),flush=True)
