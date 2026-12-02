import numpy as np
from scipy.optimize import minimize
LX,HY=55.0,28.0; NX,NY=17,15; ZFLOOR=-0.6
I,J=np.meshgrid(np.arange(NX),np.arange(NY),indexing='ij')
x=I.ravel()*LX/(NX-1); y=-HY+J.ravel()*2*HY/(NY-1)
zr=ZFLOOR+(-ZFLOOR)*(1-x/LX)**2
REST=np.stack([x,y,zr],1)
def nid(i,j): return i*NY+j
FIXED=np.where(I.ravel()==0)[0]; FREE=np.setdiff1d(np.arange(NX*NY),FIXED); GRASP=nid(NX-1,NY//2)
EE=[]
for i in range(NX):
    for j in range(NY):
        if i+1<NX: EE.append((nid(i,j),nid(i+1,j)))
        if j+1<NY: EE.append((nid(i,j),nid(i,j+1)))
        if i+1<NX and j+1<NY: EE.append((nid(i,j),nid(i+1,j+1)))
        if i+1<NX and j-1>=0: EE.append((nid(i,j),nid(i+1,j-1)))
EE=np.array(EE); L0=np.linalg.norm(REST[EE[:,1]]-REST[EE[:,0]],axis=1)
TR=[]
for i in range(NX-1):
    for j in range(NY-1):
        a,b,c,d=nid(i,j),nid(i+1,j),nid(i+1,j+1),nid(i,j+1); TR+=[(a,b,c),(a,c,d)]
TR=np.array(TR)
KE,ALP,KB,KG=0.25,8.0,0.005,6.7
def unpack(z):
    P=REST.copy(); P[FREE]=z.reshape(len(FREE),3); return P
def eg(z,t):
    P=unpack(z); A=P[EE[:,0]];B=P[EE[:,1]];d=B-A;l=np.linalg.norm(d,axis=1);s=l/L0-1
    Et=0.5*KE*np.sum(L0**2*(s**2+ALP*s**4)); co=KE*L0*(s+2*ALP*s**3)/np.maximum(l,1e-9)
    g=np.zeros_like(P); f=co[:,None]*d; np.add.at(g,EE[:,0],-f); np.add.at(g,EE[:,1],f)
    Z=P[:,2].reshape(NX,NY); bx=Z[:-2]-2*Z[1:-1]+Z[2:]; by=Z[:,:-2]-2*Z[:,1:-1]+Z[:,2:]
    Et+=0.5*KB*((bx**2).sum()+(by**2).sum()); gz=np.zeros((NX,NY))
    gz[:-2]+=KB*bx; gz[1:-1]+=-2*KB*bx; gz[2:]+=KB*bx
    gz[:,:-2]+=KB*by; gz[:,1:-1]+=-2*KB*by; gz[:,2:]+=KB*by; g[:,2]+=gz.ravel()
    diff=P[GRASP]-t; Et+=0.5*KG*diff@diff; g[GRASP]+=KG*diff
    below=np.maximum(0.0, ZFLOOR-0.2-P[:,2]); Et+=0.5*200.0*(below**2).sum(); g[:,2]+=-200.0*below
    return float(Et), g[FREE].ravel()
class O:
    def __init__(s,t): s.t=np.asarray(t,float); s.c=None
    def _e(s,z):
        if s.c is None or not np.array_equal(s.c[0],z): s.c=(z.copy(),eg(z,s.t))
        return s.c[1]
    def __call__(s,z): return s._e(z)[0]
    def jac(s,z): return s._e(z)[1]
BZ=REST[FREE].ravel(); P0=unpack(BZ); G0=P0[GRASP].copy()
def solve(t,steps=14):
    z=BZ.copy()
    for k in range(1,steps+1):
        tgt=G0+(t-G0)*k/steps; o=O(tgt); r=minimize(o,z,jac=o.jac,method='L-BFGS-B',options={'maxiter':1500,'maxfun':150000}); z=r.x
    return unpack(z)
def ray(orig,dirs,tp,eps=1e-9):
    v0=tp[:,0];e1=tp[:,1]-v0;e2=tp[:,2]-v0
    p=np.cross(dirs[:,None,:],e2[None,:,:]);det=(e1[None,:,:]*p).sum(-1)
    ok=np.abs(det)>eps;inv=np.where(ok,1/np.where(ok,det,1),0)
    tv=orig[None,None,:]-v0[None,:,:];u=(tv*p).sum(-1)*inv
    q=np.cross(tv,e1[None,:,:]);v=(dirs[:,None,:]*q).sum(-1)*inv
    t=(e2[None,:,:]*q).sum(-1)*inv
    return (ok&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)&(t>1e-6)).any(1)
ROI_C=np.array([38.,0.,ZFLOOR])
gx,gy=np.meshgrid(np.linspace(-8,8,9),np.linspace(-8,8,9)); ROI=ROI_C+np.stack([gx.ravel(),gy.ravel(),0*gx.ravel()],1)
print('lift | strain | force | vis@elev (azim0)')
for L in [0,5,10,15,20,25,30,40]:
    P=solve(G0+np.array([-0.25*L,0,L]))
    l=np.linalg.norm(P[EE[:,1]]-P[EE[:,0]],axis=1); st=l/L0-1
    tp=P[TR]
    row=[]
    for el in [5,10,15,20,25,30,40,50,60]:
        best=0
        for az in [0,30,60,90,120,180]:
            for r in [50,65,80,95]:
                a=np.deg2rad(el); b=np.deg2rad(az)
                C=ROI_C+r*np.array([np.cos(a)*np.cos(b),np.cos(a)*np.sin(b),np.sin(a)])
                dirs=ROI-C; dist=np.linalg.norm(dirs,axis=1); dirs/=dist[:,None]
                axis=(ROI_C-C)/np.linalg.norm(ROI_C-C)
                fov=(dirs@axis)>np.cos(np.deg2rad(37.5))
                v=float((fov&~ray(C,dirs,tp)).mean())
                best=max(best,v)
        row.append(f'{el}:{best:.2f}')
    print(f'L{L:02d} maxstrain{st.max()*100:5.1f}% | '+ ' '.join(row))
