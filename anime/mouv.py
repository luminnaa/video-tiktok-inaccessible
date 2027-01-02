# Applique un vrai mouvement filmé (fichier BVH) au squelette d'un personnage.
import numpy as np,json
def rx(a,ax):
    c,s=np.cos(a),np.sin(a);o=np.zeros(a.shape+(3,3));i,j=[(1,2),(2,0),(0,1)][ax];o[...,ax,ax]=1;o[...,i,i]=c;o[...,j,j]=c;o[...,i,j]=-s;o[...,j,i]=s;return o
def vers(a,b):   # rotation la plus courte de a vers b
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);v=np.cross(a,b);c=a@b;k=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+k+k@k/(1+c)
class BVH:
    def __init__(s,f):
        s.n=[];s.p=[];s.off=[];s.ch=[];st=[];L=open(f,errors='replace').read().split('\n');i=0
        while 'MOTION' not in L[i]:
            a=L[i].split()
            if a and a[0] in('ROOT','JOINT'):s.n.append(a[1]);s.p.append(st[-1] if st else -1);s.off.append(0);s.ch.append([]);cur=len(s.n)-1
            elif a and a[0]=='End':cur=-9
            elif a and a[0]=='{':st.append(cur)
            elif a and a[0]=='}':st.pop()
            elif a and a[0]=='OFFSET' and st[-1]>=0:s.off[st[-1]]=np.array(a[1:4],float)
            elif a and a[0]=='CHANNELS':s.ch[st[-1]]=a[2:]
            i+=1
        M=np.array([[float(x) for x in l.split()] for l in L[i+3:] if l.strip()]);s.M=M;T=len(M);s.R=np.zeros((T,len(s.n),3,3));s.P=np.zeros((T,len(s.n),3));k=0
        for j,c in enumerate(s.ch):
            r=np.broadcast_to(np.eye(3),(T,3,3)).copy();t=np.tile(s.off[j],(T,1))
            for q in c:
                v=M[:,k];k+=1;ax='XYZ'.index(q[0])
                if 'pos' in q:t[:,ax]=v if s.p[j]<0 else t[:,ax]+v
                else:r=r@rx(np.radians(v),ax)
            if s.p[j]<0:s.R[:,j]=r;s.P[:,j]=t
            else:s.R[:,j]=s.R[:,s.p[j]]@r;s.P[:,j]=s.P[:,s.p[j]]+np.einsum('tij,tj->ti',s.R[:,s.p[j]],t)
CARTE={'root':'Hips','spine05':'LowerBack','spine04':'LowerBack','spine03':'Spine','spine02':'Spine1','spine01':'Spine1','neck01':'Neck','neck02':'Neck1','neck03':'Head','head':'Head'}
for k,K in(('L','Left'),('R','Right')):
    for a,b in(('clavicle','Shoulder'),('shoulder01','Shoulder'),('upperarm01','Arm'),('upperarm02','Arm'),('lowerarm01','ForeArm'),('lowerarm02','ForeArm'),('wrist','Hand'),('upperleg01','UpLeg'),('upperleg02','UpLeg'),('lowerleg01','Leg'),('lowerleg02','Leg'),('foot','Foot')):CARTE[a+'.'+k]=K+b
class Acteur:
    def __init__(s,f):
        d=np.load(f);os_=json.loads(str(d['os']));s.m={k:{q:d[f'{k}/{q}'] for q in'VUFtw'}|{'M':{x.split('/')[2]:d[x] for x in d.files if x.startswith(k+'/M/')}} for k in json.loads(str(d['noms']))}
        s.os=os_;s.n=[o[0] for o in os_];s.i={n:k for k,n in enumerate(s.n)};s.pa=[o[1] for o in os_];s.h=np.array([o[2] for o in os_],float)
        for m in s.m.values():m['V']=m['V'].astype(float)
    def regle(s,b):   # aligne nos membres sur la pose de départ du mouvement
        s.b=b;J={n:k for k,n in enumerate(b.n)};s.J=J;s.A={}
        for k,K,x in(('L','Left',1),('R','Right',-1)):
            d=lambda a,c:s.h[s.i[c+'.'+k]]-s.h[s.i[a+'.'+k]];o=lambda q:b.off[J[K+q]]
            for a,v in(('upperarm01',vers(d('upperarm01','lowerarm01'),o('ForeArm'))),('lowerarm01',vers(d('lowerarm01','wrist'),o('Hand'))),('upperleg01',vers(d('upperleg01','lowerleg01'),o('Leg'))),('lowerleg01',vers(d('lowerleg01','foot'),o('Foot')))):s.A[a+'.'+k]=v;s.A[a.replace('01','02')+'.'+k]=v
            s.A['wrist.'+k]=s.A['lowerarm01.'+k];s.A['clavicle.'+k]=s.A['shoulder01.'+k]=np.eye(3)
        L=lambda a,c:np.linalg.norm(s.h[s.i[a]]-s.h[s.i[c]]);s.ech=(L('upperleg01.L','lowerleg01.L')+L('lowerleg01.L','foot.L'))/(np.linalg.norm(b.off[J['LeftLeg']])+np.linalg.norm(b.off[J['LeftFoot']]))
        s.sol=0;q=[s.pose(t)[1][[s.i['foot.L'],s.i['foot.R']],1].min() for t in np.linspace(0,len(b.M)-1,160)];s.sol=s.h[s.i['foot.L'],1]-np.percentile(q,12)
    def pose(s,t,plus=None):
        b=s.b;a=int(min(max(t,0),len(b.M)-1));R=b.R[a];G=np.zeros((len(s.n),3,3));P=np.zeros((len(s.n),3));plus=plus or {}
        for k,n in enumerate(s.n):
            p=s.pa[k];P[k]=(b.P[a,0]*s.ech+[0,s.sol,0]) if p<0 else P[p]+G[p]@(s.h[k]-s.h[p])
            if n in CARTE:G[k]=R[s.J[CARTE[n]]]@s.A.get(n,np.eye(3))
            else:G[k]=G[p]
            if n in plus:G[k]=G[k]@plus[n]
        if s.pa[0]<0:P[0]=b.P[a,0]*s.ech+[0,s.sol,0]
        return G,P
    def peau(s,G,P,k,visage=None):
        m=s.m[k];V=m['V']+sum(w*m['M'][q] for q,w in (visage or {}).items() if q in m['M']);T=P-np.einsum('bij,bj->bi',G,s.h);o=np.zeros_like(V)
        for c in range(m['t'].shape[1]):o+=m['w'][:,c,None]*(np.einsum('vij,vj->vi',G[m['t'][:,c]],V)+T[m['t'][:,c]])
        return o
