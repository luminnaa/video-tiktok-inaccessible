# interpole.py SORTIE : plans lents calculés une image sur deux ; fabrique les images du milieu en suivant le mouvement (flux optique).
import sys,os,json,cv2,numpy as np
from multiprocessing import Pool
D=os.path.dirname(os.path.abspath(__file__))+'/';S=sys.argv[1];cv2.setNumThreads(1)
def milieu(A,B):
    g=[cv2.cvtColor((np.clip((x.astype('f4')/(65535 if x.dtype==np.uint16 else 255))**.7,0,1)*255).astype('u1'),cv2.COLOR_BGR2GRAY) if x.ndim==3 else (x/(257 if x.dtype==np.uint16 else 1)).astype('u1') for x in(A,B)]
    o=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM);f,r=o.calc(g[0],g[1],None),o.calc(g[1],g[0],None);h,w=g[0].shape;X,Y=np.meshgrid(np.arange(w,dtype='f4'),np.arange(h,dtype='f4'));q=lambda I,F:cv2.remap(I.astype('f4'),X-F[...,0]*.5,Y-F[...,1]*.5,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    return np.clip((q(A,f)+q(B,r))/2,0,65535 if A.dtype==np.uint16 else 255).round().astype(A.dtype)
def une(i):
    for d in 'fm':
        a,b,c=(f'{S}/{d}/{k:04d}.png' for k in(i-1,i+1,i))
        if os.path.exists(a) and os.path.exists(b) and not os.path.exists(c):
            A,B=(cv2.imread(x,cv2.IMREAD_UNCHANGED) for x in(a,b));A,B=(x[...,:3] if x.ndim==3 else x for x in(A,B));cv2.imwrite(c[:-4]+'.tmp.png',milieu(A,B));os.replace(c[:-4]+'.tmp.png',c)
    a,b,c=(f'{S}/y/{k:04d}.json' for k in(i-1,i+1,i))
    if os.path.exists(a) and os.path.exists(b) and not os.path.exists(c):json.dump(((np.array(json.load(open(a)))+np.array(json.load(open(b))))/2).round(1).tolist(),open(c,'w'))
if __name__=='__main__':
    M=json.load(open(D+'son/minutage.json'));I=[i for p in M['plans'] if p['plan']!=3 for i in range(p['image_debut']+1,p['image_fin']-1) if not os.path.exists(f'{S}/f/{i:04d}.png')]
    with Pool(4) as P:P.map(une,I)
    print('fabriquées',sum(os.path.exists(f'{S}/f/{i:04d}.png') for i in I),'sur',len(I))
