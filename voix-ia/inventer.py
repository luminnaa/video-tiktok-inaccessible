# Invente des voix à partir de leur description : python3 inventer.py MODELE_VOICEDESIGN float32 gerard2 ...
import sys,time,json,torch,soundfile as sf,numpy as np
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(4);t=time.time();m=Qwen3TTSModel.from_pretrained(sys.argv[1],device_map='cpu',dtype=getattr(torch,sys.argv[2]));print('chargé %.0fs'%(time.time()-t),flush=True)
for n,txt,ins in [(k,v['texte'],v['description']) for k,v in json.load(open('personnages.json')).items() if k in sys.argv[3:]]:
    t=time.time();torch.manual_seed(7);w,sr=m.generate_voice_design(text=txt,language='French',instruct=ins,max_new_tokens=400);sf.write(f'personnages/{n}.wav',w[0],sr);print(n,'%.1fs en %.0fs'%(len(w[0])/sr,time.time()-t),flush=True)
