# Assemble les images, la finition pellicule, les textes et le son -> gerard-bande-annonce.mp4
import sys,os,subprocess,numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from multiprocessing import Pool
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from pellicule import *
NP,NT=186,142;T=NP/24;FT=lambda s:ImageFont.truetype('tex/anton.ttf',s);BL,JA=(255,244,228),(255,206,92)
TX=[(.35,1.55,'CETTE ANNÉE…',96,BL,1330),(2.0,2.98,'UN HOMME.',112,BL,1330),(3.1,4.2,'UNE BAGUETTE.',112,BL,1330),(4.40,6.22,'ET UNE SEULE MISSION.',88,BL,1400),(6.48,7.72,'J’ai oublié le beurre.',84,JA,1400),
 (T+.55,T+2.35,'MISSION BAGUETTE',58,(255,206,150),640),(T+1.15,T+2.35,'BIENTÔT AU CINÉMA',74,BL,1480),(T+2.45,T+2.90,'ENFIN…',74,BL,1480),(T+2.95,T+5.5,'S’IL SE RÉVEILLE.',84,BL,1480)]
def textes(t):
    c=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(c);ok=0
    for a,b,s,z,col,y in TX:
        if a<=t<b:
            ok=1;k=min(1,(t-a)/.16)*min(1,(b-t)/.12);f=FT(z);e=z*(.05 if col==JA else .10)+(t-a)*z*.022;L=[f.getlength(q) for q in s];x=(W-sum(L)-e*(len(s)-1))/2;y0=y-z*.62
            for q,l in zip(s,L):d.text((x,y0),q,font=f,fill=(*col,int(255*max(0,k))));x+=l+e
    if not ok:return None
    o=np.asarray(c).astype('f4')/255;s=np.asarray(c.split()[3].filter(ImageFilter.GaussianBlur(13))).astype('f4')/255;return o,np.clip(s*1.7,0,.72)
def une(i):
    t=i/24;f=f'f/{i:04d}.png' if i<NP else f'g/{i-NP:04d}.png';y=finition(lis(f),i);q=textes(t)
    if q:o,s=q;y=y*(1-s[...,None]);a=o[...,3:];y=y*(1-a)+o[...,:3]*a
    y=y*min(1,t/.35)*min(1,((NP+NT)/24-t)/.3);return (np.clip(y,0,1)*255+.5).astype('u1').tobytes()
if __name__=='__main__':
    if len(sys.argv)>1:
        for i in map(int,sys.argv[1].split(',')):Image.frombytes('RGB',(W,H),une(i)).save(f'm{i:04d}.jpg',quality=93)
        sys.exit()
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-i','a.wav','-c:v','libx264','-preset','slow','-crf','17','-maxrate','22M','-bufsize','40M','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-af','loudnorm=I=-14:TP=-1.5:LRA=11','-ar','48000','-c:a','aac','-b:a','224k','-shortest','-movflags','+faststart','gerard-bande-annonce.mp4'],stdin=subprocess.PIPE)
    with Pool(4) as P:
        for b in P.imap(une,range(NP+NT),chunksize=2):p.stdin.write(b)
    p.stdin.close();p.wait()
