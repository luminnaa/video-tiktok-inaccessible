# Voix off expressive (Supertonic 3, sherpa-onnx 1.13). Usage : python3 voix.py MODELE_SUPERTONIC MODELE_WHISPER [numéros de lignes]
import sys,json,os,re,wave,difflib,unicodedata,numpy as np,sherpa_onnx as so
D,W=map(os.path.abspath,sys.argv[1:3]);only=set(map(int,sys.argv[3:]));os.chdir(os.path.dirname(os.path.abspath(__file__)));SR=44100;VOIX=5
p=lambda n:f'{D}/{n}'
T=so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(num_threads=2,supertonic=so.OfflineTtsSupertonicModelConfig(duration_predictor=p('duration_predictor.int8.onnx'),text_encoder=p('text_encoder.int8.onnx'),vector_estimator=p('vector_estimator.int8.onnx'),vocoder=p('vocoder.int8.onnx'),tts_json=p('tts.json'),unicode_indexer=p('unicode_indexer.bin'),voice_style=p('voice.bin')))))
R=so.OfflineRecognizer.from_whisper(encoder=W+'/small-encoder.int8.onnx',decoder=W+'/small-decoder.int8.onnx',tokens=W+'/small-tokens.txt',language='fr',num_threads=2)
# jeu : (texte dit, vitesse)
JEU={0:("Premier janvier ! Tu te mets au sport !",1.05),1:("Ton entraîneur ? C'est Gérard !",1.0),2:("Gérard n'a jamais fait de sport...",1.0),3:("Allez ! Commence par une pompe !",1.05),
4:("Bon... Gérard va te montrer !",1.0),5:("Gérard s'est endormi...",.92),6:("Allez ! Prends l'haltère !",1.05),7:("Oh là ! C'est trop lourd ! Prends Gérard !",1.05),8:("Voilà ! Fais dix répétitions !",1.05),
9:("Un ! Deux ! Dix ! C'est parfait !",1.05),10:("Maintenant, repose Gérard doucement...",.95),11:("J'ai dit : doucement !",1.0),12:("Ensuite, monte sur le vélo !",1.05),13:("Mais ! Ça, c'est pas un vélo !",1.05),
14:("C'est le Père Noël !",1.0),15:("Il est encore un peu vert...",.95),16:("Allez ! Pédale plus vite ! Plus vite !",1.15),17:("Super ! Tu as brûlé trois calories !",1.05),18:("Mange une galette, pour fêter ça !",1.05),
19:("Cherche bien la fève...",.95),20:("La fève, c'est Gérard !",1.0),21:("Maintenant, monte sur la balance !",1.05),22:("Oh là là ! Tu as pris quatre-vingts kilos !",1.05),23:("Enlève Gérard de ton dos !",1.05),
24:("Regarde un peu l'heure !",1.0),25:("Tu as fait quatre minutes de sport !",1.0),26:("C'est très bien ! À l'année prochaine !",1.05)}
norm=lambda s:re.sub('[^a-z0-9]','',unicodedata.normalize('NFD',s.lower()).encode('ascii','ignore').decode().replace('quatre-vingts','80').replace('dix','10').replace('premier','1er'))
def dire(s,v):
    g=so.GenerationConfig();g.sid=VOIX;g.speed=v;g.num_steps=16;g.extra={'lang':'fr'};a=T.generate(s,g);assert a.sample_rate==SR;x=np.array(a.samples)
    k=np.where(np.abs(x)>.012*np.abs(x).max())[0];x=x[max(0,k[0]-1500):k[-1]+2500];x[-1500:]*=np.linspace(1,0,1500);x[:300]*=np.linspace(0,1,300)
    x=x/np.sqrt(np.mean(x[np.abs(x)>.05*np.abs(x).max()]**2));return np.tanh(x*.24)
def entendu(x):
    q=R.create_stream();q.accept_waveform(SR,np.pad(x,(12000,22000)).astype('f4'));R.decode_stream(q);return q.result.text
def vie(x):   # étendue de l'intonation, en demi-tons
    o=[];n=2000;E=np.abs(x).max()
    for i in range(0,len(x)-n,700):
        y=x[i:i+n]*np.hanning(n)
        if np.sqrt(np.mean(y**2))<.06*E:continue
        a=np.fft.irfft(np.abs(np.fft.rfft(y,2*n))**2);k=110+np.argmax(a[110:600])
        if a[k]>.5*a[0]:o.append(12*np.log2(SR/k/100))
    return np.percentile(o,90)-np.percentile(o,10) if len(o)>5 else 0
for i,(s,_) in enumerate(json.load(open('texte.json'))):
    if only and i not in only:continue
    dit,v=JEU[i];assert norm(dit)==norm(s),(dit,s);b=(-1,)
    for _k in range(4):
        x=dire(dit,v);t=entendu(x);q=difflib.SequenceMatcher(None,norm(s),norm(t)).ratio();n=vie(x);k=q+min(n,14)*.012
        if k>b[0]:b=(k,x,t,q,n)
    print(i,'%.2f'%b[3],'vie %.0f'%b[4],s,'=>',b[2],flush=True)
    with wave.open(f'voix/{i:02d}.wav','wb') as o:o.setnchannels(1);o.setsampwidth(2);o.setframerate(SR);o.writeframes((b[1]*32767).astype('<i2').tobytes())
