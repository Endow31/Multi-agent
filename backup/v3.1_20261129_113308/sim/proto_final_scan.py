import numpy as np, time
from scipy.optimize import minimize

LX, HY, Z0 = 55.0, 30.0, 2.0
NX, NY = 15, 15
I,J = np.meshgrid(np.arange(NX),np.arange(NY),indexing='ij')
REST = np.stack([I.ravel()*LX/(NX-1), -HY+J.ravel()*2*HY/(NY-1), np.full(NX*NY,Z0)],1)
def nid(i,j): return i*NY+j
FIXED = np.where(I.ravel()==0)[0]
FREE = np.setdiff1d(np.arange(NX*NY),FIXED)
GRASP = nid(NX-1, NY//2)
E=[]
for i in range(NX):
    for j in range(NY):
        if i+1<NX: E.append((nid(i,j),nid(i+1,j)))
        if j+1<NY: E.append((nid(i,j),nid(i,j+1)))
        if i+1<NX and j+1<NY: E.append((nid(i,j),nid(i+1,j+1)))
        if i+1<NX and j-1>=0: E.append((nid(i,j),nid(i+1,j-1)))
E=np.array(E); L0=np.linalg.norm(REST[E[:,1]]-REST[E[:,0]],axis=1)
TRIS=[]
for i in range(NX-1):
    for j in range(NY-1):
        a=nid(i,j);b=nid(i+1,j);c=nid(i+1,j+1);d=nid(i,j+1); TRIS+=[(a,b,c),(a,c,d)]
TRIS=np.array(TRIS)
K_EDGE, ALPHA, K_BEND, K_GRASP = 30.0, 8.0, 0.6, 800.0

def unpack(z):
    P=REST.copy(); P[FREE]=z.reshape(len(FREE),3); return P
def energy_grad(z,target):
    P=unpack(z); A=P[E[:,0]];B=P[E[:,1]];d=B-A;l=np.linalg.norm(d,axis=1);s=l/L0-1
    Et=0.5*K_EDGE*np.sum(L0**2*(s**2+ALPHA*s**4))
    coef=K_EDGE*L0*(s+2*ALPHA*s**3)/np.maximum(l,1e-9); g=np.zeros_like(P); f=coef[:,None]*d
    np.add.at(g,E[:,0],-f); np.add.at(g,E[:,1],f)
    Z=P[:,2].reshape(NX,NY); bx=Z[:-2]-2*Z[1:-1]+Z[2:]; by=Z[:,:-2]-2*Z[:,1:-1]+Z[:,2:]
    Et+=0.5*K_BEND*((bx**2).sum()+(by**2).sum()); gz=np.zeros((NX,NY))
    gz[:-2]+=K_BEND*bx; gz[1:-1]+=-2*K_BEND*bx; gz[2:]+=K_BEND*bx
    gz[:,:-2]+=K_BEND*by; gz[:,1:-1]+=-2*K_BEND*by; gz[:,2:]+=K_BEND*by
    g[:,2]+=gz.ravel()
    diff=P[GRASP]-target; Et+=0.5*K_GRASP*diff@diff; g[GRASP]+=K_GRASP*diff
    return float(Et), g[FREE].ravel()
class Obj:
    def __init__(s,t): s.t=np.asarray(t,float); s.c=None
    def _e(s,z):
        if s.c is None or not np.array_equal(s.c[0],z): s.c=(z.copy(),energy_grad(z,s.t))
        return s.c[1]
    def __call__(s,z): return s._e(z)[0]
    def jac(s,z): return s._e(z)[1]
BASE=REST[FREE].ravel(); P0=unpack(BASE); G0=P0[GRASP].copy()
def solve_cont(target,steps=12):
    z=BASE.copy()
    for k in range(1,steps+1):
        t=G0+(target-G0)*k/steps
        o=Obj(t); r=minimize(o,z,jac=o.jac,method='L-BFGS-B',options={'maxiter':1200,'maxfun':120000}); z=r.x
    return unpack(z)
def ray_hit(orig,dirs,tp,eps=1e-9):
    v0=tp[:,0];e1=tp[:,1]-v0;e2=tp[:,2]-v0
    p=np.cross(dirs[:,None,:],e2[None,:,:]);det=(e1[None,:,:]*p).sum(-1)
    ok=np.abs(det)>eps;inv=np.where(ok,1/np.where(ok,det,1),0)
    tv=orig[None,None,:]-v0[None,:,:];u=(tv*p).sum(-1)*inv
    q=np.cross(tv,e1[None,:,:]);v=(dirs[:,None,:]*q).sum(-1)*inv
    t=(e2[None,:,:]*q).sum(-1)*inv
    return (ok&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)&(t>1e-6)).any(1)
def seg_closest(p0,p1,a,b):
    # min distance segment p0p1 to segment ab
    d1=p1-p0; d2=b-a; r=p0-a
    a11=d1@d1; a22=d2@d2; a12=d1@d2; b1=d1@r; b2=d2@r
    den=a11*a22-a12*a12
    if den<1e-12: s=0.0; t=np.clip(b2/a22,0,1)
    else:
        s=np.clip((a12*b2-a22*b1)/den,0,1); t=np.clip((a11*b2-a12*b1)/den,0,1)
    return float(np.linalg.norm((p0+s*d1)-(a+t*d2)))
def seg_occl(orig,dirs,a,b,r=2.5):
    # approximate: treat shaft as capsule, use closest distance between ray points and segment
    ab=b-a; A11=1.0; A12=float(dirs[0]@ab); A22=ab@ab; w=orig-a
    b1=dirs@w; b2=float(w@ab); det=A11*A22-A12*A12
    if abs(det)<1e-12: return np.zeros(len(dirs),bool)
    t=np.maximum((b2*A12-b1*A22)/det,0.0); s=np.clip((b1*A12-b2*A11)/det,0,1)
    P=orig+t[:,None]*dirs; Q=a+s[:,None]*ab
    return np.linalg.norm(P-Q,axis=1)<r

ROI_C=np.array([38.,0.,-8.])
gx,gy=np.meshgrid(np.linspace(-8,8,9),np.linspace(-8,8,9))
ROI=ROI_C+np.stack([gx.ravel(),gy.ravel(),0*gx.ravel()],1)
CAM_PORT=np.array([100.,-55.,48.]); RET_PORT=np.array([70.,60.,58.])
FOV=37.5

def vis_of(P,C):
    tp=P[TRIS]; gp=P[GRASP]
    dirs=ROI-C; dist=np.linalg.norm(dirs,axis=1); dirs=dirs/dist[:,None]
    look=ROI_C-C; look/=np.linalg.norm(look)
    infov=(dirs@look)>np.cos(np.deg2rad(FOV))
    occ=ray_hit(C,dirs,tp)|seg_occl(C,dirs,RET_PORT,gp)
    return float((infov&~occ).mean()), float(occ.mean()), float(dist.mean())

t0=time.time()
for L in [0,10,20,30,40,50]:
    P=solve_cont(G0+np.array([0,0,L]))
    l=np.linalg.norm(P[E[:,1]]-P[E[:,0]],axis=1); st=l/L0-1
    print(f'\nLIFT {L} maxstrain {st.max()*100:.1f}% p95 {np.percentile(st,95)*100:.1f}% grasp {np.round(P[GRASP],1)} glen {np.linalg.norm(P[GRASP]-RET_PORT):.0f}')
    for tilt in [0,10,20,30,45,60]:
        row=[]
        for pan in [-30,0,30,60,90,120]:
            best=-1;bd=0
            for d in [60,75,90,105]:
                u=np.array([np.cos(np.deg2rad(tilt))*np.cos(np.deg2rad(pan)),np.cos(np.deg2rad(tilt))*np.sin(np.deg2rad(pan)),np.sin(np.deg2rad(tilt))])
                C=CAM_PORT+d*u
                v,o,dist=vis_of(P,C)
                if v>best: best=v;bd=d
            row.append(f'{best:.2f}')
        print(f' tilt{tilt:02d}: '+' '.join(row))
print('elapsed',time.time()-t0)
