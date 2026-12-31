# python3 pose.py brut ../sport/voix 1.08 : coupe les silences, égalise le volume, met au format 44,1 kHz
import subprocess,sys,glob,os,wave,numpy as np,soundfile as sf
from scipy.signal import resample_poly,butter,sosfiltfilt
src,dst=sys.argv[1:3];VIT=float(sys.argv[3]);n=0
for f in sorted(glob.glob(src+'/*.wav')):
    x,r=sf.read(f);x=sosfiltfilt(butter(2,85,'high',fs=r,output='sos'),x);m=np.abs(x).max();h=int(.01*r);e=np.array([np.sqrt(np.mean(x[i:i+2*h]**2)) for i in range(0,len(x)-2*h,h)]);k=np.flatnonzero(e>.03*e.max())
    x=x[max(0,k[0]*h-int(.03*r)):k[-1]*h+int(.11*r)];q=int(.012*r);x[:q]*=np.linspace(0,1,q);q=int(.05*r);x[-q:]*=np.linspace(1,0,q)
    # silences internes ramenés à 0,2 s
    h=int(.01*r);e=np.array([np.sqrt(np.mean(x[i:i+h]**2)) for i in range(0,len(x)-h,h)]);z=e<.035*e.max();P=[];i=0
    while i<len(z):
        j=i
        while j<len(z) and z[j]==z[i]:j+=1
        y=x[i*h:(j*h if j<len(z) else len(x))]
        if z[i] and j-i>20 and i>0 and j<len(z):c=int(.1*r);w=int(.01*r);A=y[:c].copy();B=y[-c:].copy();A[-w:]*=np.linspace(1,0,w);B[:w]*=np.linspace(0,1,w);y=np.r_[A,B]
        P.append(y);i=j
    x=np.concatenate(P)
    x=resample_poly(x,147,r//300);a=np.abs(x)>.05*np.abs(x).max();x=np.tanh(x/np.sqrt(np.mean(x[a]**2))*.22)
    t=src+'/.tmp.wav';sf.write(t,x,44100,subtype='FLOAT');x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',t,'-af',f'atempo={VIT}','-f','f32le','-'],capture_output=True,check=True).stdout,'<f4')
    with wave.open(f'{dst}/{os.path.basename(f)}','wb') as o:o.setnchannels(1);o.setsampwidth(2);o.setframerate(44100);o.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes())
    n+=1
print(n,'voix posées')
