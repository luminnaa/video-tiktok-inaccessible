# Finition cinéma : halo des lumières, franges, vignettage, teinte et grain. pellicule.py SOURCE SORTIE images...
import sys,numpy as np,subprocess,os
from scipy.ndimage import gaussian_filter as G,zoom
W,H=1080,1920
def lis(f):
    p=subprocess.run(['ffmpeg','-v','error','-i',f,'-vf',f'scale={W}:{H}:flags=lanczos','-f','rawvideo','-pix_fmt','rgb48le','-'],capture_output=True,check=True).stdout;return np.frombuffer(p,'<u2').reshape(H,W,3).astype('f4')/65535
yy,xx=np.mgrid[0:H,0:W].astype('f4');vg=1-.42*np.clip((((xx-W/2)/(W*.78))**2+((yy-H*.47)/(H*.66))**2),0,1)**1.6
def finition(x,k):
    lin=x**2.2;p=lin[::4,::4];l=p.max(-1,keepdims=True);b=p*np.clip((l-.45)/.4,0,1)
    h=sum(w*np.stack([G(b[...,c],s) for c in range(3)],-1) for s,w in((3,.30),(11,.26),(38,.30)));h*=[1.08,.96,1.0];h=np.stack([zoom(h[...,c],4,order=1)[:H,:W] for c in range(3)],-1)
    y=np.clip(lin+h*.34,0,None);y=1-np.exp(-y*.55);y/=1-np.exp(-.55);y=np.clip(y,0,1)**(1/2.2)
    L=(y*[.3,.59,.11]).sum(-1,keepdims=True);y=y+(1-L)**3*np.array([-.016,-.006,.008])+L**2*np.array([.018,.004,-.022]);y=y+(y-.5)*.10*(1-abs(2*y-1))
    y[:,1:-1,0]=y[:,1:-1,0]*.6+y[:,2:,0]*.4;y[:,1:-1,2]=y[:,1:-1,2]*.6+y[:,:-2,2]*.4
    r=np.random.default_rng(k);g=G(r.normal(0,1,(H,W)).astype('f4'),.7)*1.9;return np.clip(y*vg[...,None]+g[...,None]*.017*(1-.6*L),0,1)
if __name__=='__main__':
    a,o=sys.argv[1:3];os.makedirs(o,exist_ok=True)
    for f in sys.argv[3:]:
        y=finition(lis(f'{a}/{f}.png'),int(f));subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-i','-','-q:v','1',f'{o}/{f}.jpg'],input=(y*255+.5).astype('u1').tobytes(),check=True)
