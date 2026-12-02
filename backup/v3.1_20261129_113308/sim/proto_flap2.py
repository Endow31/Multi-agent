import numpy as np
from scipy.optimize import minimize
Lx,Hy=55.0,28.0; nx,ny=15,15; z0m=2.0
ii,jj=np.meshgrid(np.arange(nx),np.arange(ny),indexing='ij')
rest=np.stack([ii.ravel()*Lx/(nx-1), -Hy+jj.ravel()*2*Hy/(ny-1), np.full(nx*ny,z0m)],1)
def nid(i,j): return i*ny+j
fixed=np.where((ii.ravel()==0)|(jj.ravel()==0)|(jj.ravel()==ny-1))[0]
free=np.setdiff1d(np.arange(nx*ny),fixed); grasp=nid(nx-1,ny//2)
edges=[]
for i in range(nx):
    for j in range(ny):
        if i+1<nx: edges.append((nid(i,j),nid(i+1,j)))
        if j+1<ny: edges.append((nid(i,j),nid(i,j+1)))
        if i+1<nx and j+1<ny: edges.append((nid(i,j),nid(i+1,j+1)))
        if i+1<nx and j-1>=0: edges.append((nid(i,j),nid(i+1,j-1)))
edges=np.array(edges); l0=np.linalg.norm(rest[edges[:,1]]-rest[edges[:,0]],axis=1)
def unpack(z):
    P=rest.copy(); P[free]=z.reshape(len(free),3); return P
def eg(z,target,k=30.,alpha=8.,kb=0.6,kg=800.):
    P=unpack(z); A=P[edges[:,0]];B=P[edges[:,1]];d=B-A;l=np.linalg.norm(d,axis=1);s=l/l0-1
    E=0.5*k*np.sum(l0**2*(s**2+alpha*s**4))
    coef=k*l0*(s+2*alpha*s**3)/np.maximum(l,1e-9); g=np.zeros_like(P); f=coef[:,None]*d
    np.add.at(g,edges[:,0],-f); np.add.at(g,edges[:,1],f)
    Z=P[:,2].reshape(nx,ny); bx=Z[:-2]-2*Z[1:-1]+Z[2:]; by=Z[:,:-2]-2*Z[:,1:-1]+Z[:,2:]
    E+=0.5*kb*((bx**2).sum()+(by**2).sum()); gz=np.zeros((nx,ny))
    gz[:-2]+=kb*bx; gz[1:-1]+=-2*kb*bx; gz[2:]+=kb*bx
    gz[:,:-2]+=kb*by; gz[:,1:-1]+=-2*kb*by; gz[:,2:]+=kb*by; g[:,2]+=gz.ravel()
    diff=P[grasp]-target; E+=0.5*kg*diff@diff; g[grasp]+=kg*diff
    return float(E), g[free].ravel()
class Obj:
    def __init__(s,t): s.t=np.asarray(t,float); s.c=None
    def _e(s,z):
        if s.c is None or not np.array_equal(s.c[0],z): s.c=(z.copy(),eg(z,s.t))
        return s.c[1]
    def __call__(s,z): return s._e(z)[0]
    def jac(s,z): return s._e(z)[1]
def solve(t,z0):
    o=Obj(t); r=minimize(o,z0,jac=o.jac,method='L-BFGS-B',options={'maxiter':2000,'maxfun':200000}); return unpack(r.x),r.x,r.success
tris=[]
for i in range(nx-1):
    for j in range(ny-1):
        a=nid(i,j);b=nid(i+1,j);c=nid(i+1,j+1);d=nid(i,j+1); tris+=[(a,b,c),(a,c,d)]
tris=np.array(tris)
def ray_hit(orig,dirs,tp,eps=1e-9):
    v0=tp[:,0];e1=tp[:,1]-v0;e2=tp[:,2]-v0
    p=np.cross(dirs[:,None,:],e2[None,:,:]);det=(e1[None,:,:]*p).sum(-1)
    ok=np.abs(det)>eps;inv=np.where(ok,1/np.where(ok,det,1),0)
    tv=orig[None,None,:]-v0[None,:,:];u=(tv*p).sum(-1)*inv
    q=np.cross(tv,e1[None,:,:]);v=(dirs[:,None,:]*q).sum(-1)*inv
    t=(e2[None,:,:]*q).sum(-1)*inv
    return (ok&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)&(t>1e-6)).any(1)
roi_c=np.array([Lx*0.55,0.,-9.])
gx,gy=np.meshgrid(np.linspace(-7,7,7),np.linspace(-7,7,7))
roi=roi_c+np.stack([gx.ravel(),gy.ravel(),0*gx.ravel()],1)
z0=rest[free].ravel(); P0=unpack(z0)
for L in [0,10,20,30,40,50]:
    P,z0,ok=solve(P0[grasp]+np.array([0,0,L]),z0); tp=P[tris]
    print('\nLIFT',L,'ok',ok,'grasp',np.round(P[grasp],1))
    for el in [-10,0,10,20,30,45,60]:
        row=[]
        for az in [0,30,60,90,120,150,180]:
            best=-1
            for dep in [35,45,55,65,75,90]:
                u=np.array([np.cos(np.deg2rad(el))*np.cos(np.deg2rad(az)),np.cos(np.deg2rad(el))*np.sin(np.deg2rad(az)),np.sin(np.deg2rad(el))])
                C=roi_c+dep*u
                # camera must be on distal side, x positive-ish, and below-ish of lifted edge
                dirs=roi-C; dist=np.linalg.norm(dirs,axis=1); dirs/=dist[:,None]
                vis=float((~ray_hit(C,dirs,tp)).mean())
                if vis>best: best=vis
            row.append(f'{best:.2f}')
        print(f' el{el:+03d}: '+' '.join(row))
