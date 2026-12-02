import numpy as np
from scipy.optimize import minimize

Lx, W = 40.0, 40.0
nx, ny = 13, 13
i_idx, j_idx = np.meshgrid(np.arange(nx), np.arange(ny), indexing="ij")
rest = np.stack([i_idx.ravel()*Lx/(nx-1), -W/2 + j_idx.ravel()*W/(ny-1), np.zeros(nx*ny)], axis=1)
fixed = np.where(i_idx.ravel()==0)[0]
free = np.setdiff1d(np.arange(nx*ny), fixed)
grasp = (nx-1)*ny + ny//2
def nid(i,j): return i*ny+j
edges=[]
for i in range(nx):
    for j in range(ny):
        if i+1<nx: edges.append((nid(i,j),nid(i+1,j)))
        if j+1<ny: edges.append((nid(i,j),nid(i,j+1)))
        if i+1<nx and j+1<ny: edges.append((nid(i,j),nid(i+1,j+1)))
        if i+1<nx and j-1>=0: edges.append((nid(i,j),nid(i+1,j-1)))
edges=np.array(edges); l0=np.linalg.norm(rest[edges[:,1]]-rest[edges[:,0]],axis=1)
def unpack(z):
    P=rest.copy(); P[free]=z.reshape(-1,3); return P
def energy_grad(z, target, k=40.0, alpha=8.0, kb=0.8, kg=600.0, kf=800.0):
    P=unpack(z)
    A=P[edges[:,0]]; B=P[edges[:,1]]; d=B-A; l=np.linalg.norm(d,axis=1); s=l/l0-1.0
    E=float(0.5*k*np.sum(l0**2*(s**2+alpha*s**4)))
    coef=k*l0*(s+2*alpha*s**3)/np.maximum(l,1e-9)
    g=np.zeros_like(P); f=coef[:,None]*d
    np.add.at(g,edges[:,0],-f); np.add.at(g,edges[:,1],f)
    Z=P[:,2].reshape(nx,ny); bx=Z[:-2,:]-2*Z[1:-1,:]+Z[2:,:]; by=Z[:,:-2]-2*Z[:,1:-1]+Z[:,2:]
    E+=0.5*kb*(bx**2).sum()+0.5*kb*(by**2).sum()
    gz=np.zeros((nx,ny))
    gz[:-2,:]+=kb*bx; gz[1:-1,:]+=-2*kb*bx; gz[2:,:]+=kb*bx
    gz[:,:-2]+=kb*by; gz[:,1:-1]+=-2*kb*by; gz[:,2:]+=kb*by
    g[:,2]+=gz.ravel()
    diff=P[grasp]-np.array(target); E+=0.5*kg*diff.dot(diff); g[grasp]+=kg*diff
    below=np.maximum(0.0, -8.0-P[:,2]); E+=0.5*kf*(below**2).sum(); g[:,2]+=-kf*below
    return E, g[free].ravel()
class Obj:
    def __init__(self,target): self.target=np.asarray(target); self.cache=None
    def __call__(self,z):
        if self.cache is None or not np.array_equal(self.cache[0],z):
            self.cache=(z.copy(), energy_grad(z,self.target))
        return self.cache[1][0]
    def jac(self,z):
        if self.cache is None or not np.array_equal(self.cache[0],z):
            self.cache=(z.copy(), energy_grad(z,self.target))
        return self.cache[1][1]
z0=rest[free].reshape(-1); P0=unpack(z0); target0=P0[grasp]
for lift in [0,10,20,30,45]:
    target=target0+np.array([0,0,lift])
    o=Obj(target)
    r=minimize(o, z0, jac=o.jac, method="L-BFGS-B", options={"maxiter":1500,"maxfun":100000})
    P=unpack(r.x); z0=r.x
    print(lift, r.success, round(float(r.fun),1), "grasp",np.round(P[grasp],1), "maxz", round(float(P[:,2].max()),1))
