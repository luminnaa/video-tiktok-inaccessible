# Voix off française. Usage : python3 voix.py DOSSIER_DES_MODELES [numéros de lignes à refaire]
import sys,json,os,re,wave,difflib,unicodedata,numpy as np,sherpa_onnx as so
M=os.path.abspath(sys.argv[1]);only=set(map(int,sys.argv[2:]));os.chdir(os.environ.get('EPISODE') or os.path.dirname(os.path.abspath(__file__)));SR=44100
d=M+'/upmc-medium';T=so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(vits=so.OfflineTtsVitsModelConfig(model=d+'/fr_FR-upmc-medium.onnx',tokens=d+'/tokens.txt',data_dir=d+'/espeak-ng-data',noise_scale=.7,noise_scale_w=.85),num_threads=4)))
W=M+'/w';R=so.OfflineRecognizer.from_whisper(encoder=W+'/small-encoder.int8.onnx',decoder=W+'/small-decoder.int8.onnx',tokens=W+'/small-tokens.txt',language='fr',num_threads=4) if os.path.isdir(W) else None
norm=lambda s:re.sub('[^a-z0-9]','',unicodedata.normalize('NFD',s.lower().replace('24','vingtquatre')).encode('ascii','ignore').decode())
def say(s,v=1.0,p=.97):
    a=T.generate(s.replace('...',','),sid=1,speed=v/p);x=np.array(a.samples);m=int(len(x)*SR/a.sample_rate/p);x=np.interp(np.linspace(0,len(x)-1,m),np.arange(len(x)),x)
    k=np.where(np.abs(x)>.008*np.abs(x).max())[0];x=x[max(0,k[0]-1500):k[-1]+2500];x[-1500:]*=np.linspace(1,0,1500);x[:300]*=np.linspace(0,1,300)
    x/=np.sqrt(np.mean(x[np.abs(x)>.05*np.abs(x).max()]**2));return np.tanh(x*.24)
def heard(x):
    q=R.create_stream();q.accept_waveform(SR,np.pad(x,(12000,22000)).astype('f4'));R.decode_stream(q);return q.result.text
L=json.load(open('texte.json'))
for i,(s,_) in enumerate(L):
    f=f'voix/{i:02d}.wav'
    if only and i not in only:continue
    b=(-1,None,'')
    for _k in range(10 if only else 6):
        x=say(s,.98)
        if not R:b=(0,x,'');break
        t=heard(x);q=lambda t:difflib.SequenceMatcher(None,norm(s),norm(t)).ratio();k=q(t)
        if k>.85:k=(k+q(heard(x+np.random.randn(len(x))*np.sqrt(np.mean(x**2))*.18)))/2   # test avec du bruit de fond
        if k>b[0]:b=(k,x,t)
        if k>.97:break
    print(i,round(b[0],2),s,'=>',b[2],flush=True)
    with wave.open(f,'wb') as o:o.setnchannels(1);o.setsampwidth(2);o.setframerate(SR);o.writeframes((b[1]*32767).astype('<i2').tobytes())
