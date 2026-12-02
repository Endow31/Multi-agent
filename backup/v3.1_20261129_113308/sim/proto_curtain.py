import numpy as np
from scipy.optimize import minimize

# ROI at origin. Curtain above, fixed at x=-30 edge and y=+-25 edges, free at x=+30.
Lx, Hy = 60.0, 25.0
nx, ny = 15, 15
ii,jj=np.meshgrid(np.arange(nx),np.arange(ny),indexing='ij')
rest=np.stack([-Lx/2+ii.ravel()*Lx/(nx-1), -Hy+jj.ravel()*2*Hy/(ny-1), np.full(nx*ny,8.0)],1)
def nid(i,j): return i*ny+j
fixed=np.where((ii.ravel()==0)|(jj.ravel()==0)|(jj.ravel()==ny-1))[0]
free=np.setdiff1d(np.arange(nx*ny),fixed)
grasp=nid(nx-1, ny//2)
edges=[]
for i in range(nx):
    for j in range(ny):
        if i+1<nx: edges.append((nid(i,j),nid(i+1,j)))
        if j+1<ny: edges.append((nid(i,j),nid(i,j+1)))
        if i+1<nx and j+1<ny: edges.append((nid(i,j),nid(i+1,j+1)))
        if i+1<nx and j-1>=0: edges.append((nid(i,j),nid(i+1,j-1)))
edges=np.array(edges); l0=np.linalg.norm(rest[edges[:,1]]-rest[edges[:,0]],axis=1)
print('nodes',len(rest),'free',len(free),'edges',len(edges))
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
    o=Obj(t); r=minimize(o,z0,jac=o.jac,method='L-BFGS-B',options={'maxiter':2000,'maxfun':200000})
    return unpack(r.x),r.x,r.success
z0=rest[free].ravel(); P0=unpack(z0)
for L in [0,10,20,30,40]:
    P,z0,ok=solve(P0[grasp]+np.array([0,0,L]),z0)
    print('L',L,ok,'grasp',np.round(P[grasp],1),'zrange',round(P[:,2].min(),1),round(P[:,2].max(),1))
    print('   free edge z:',np.round(P[[nid(nx-1,j) for j in range(ny)],2],1))
