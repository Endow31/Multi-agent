import numpy as np
src=open('sim/proto_mech.py',encoding='utf-8-sig').read().split('z0=rest')[0]; exec(src)
tris=[]
for i in range(nx-1):
    for j in range(ny-1):
        a=nid(i,j); b=nid(i+1,j); c=nid(i+1,j+1); d=nid(i,j+1); tris+=[(a,b,c),(a,c,d)]
tris=np.array(tris)

def ray_tri(orig,dirs,tp,eps=1e-9):
    v0=tp[:,0]; e1=tp[:,1]-v0; e2=tp[:,2]-v0
    p=np.cross(dirs[:,None,:],e2[None,:,:]); det=(e1[None,:,:]*p).sum(-1)
    ok=np.abs(det)>eps; inv=np.where(ok,1.0/np.where(ok,det,1),0)
    tv=orig[None,None,:]-v0[None,:,:]; u=(tv*p).sum(-1)*inv
    q=np.cross(tv,e1[None,:,:]); v=(dirs[:,None,:]*q).sum(-1)*inv
    t=(e2[None,:,:]*q).sum(-1)*inv
    return (ok&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)&(t>1e-3)&(t<1-1e-3)).any(1)

def ray_seg_dist(orig,dirs,a,b):
    ab=b-a; ab2=float(ab@ab); w0=orig-a
    # analytic in closed form: solve 2x2 but independently
    A11, A12, A22 = 1.0, float(dirs.mean(0)@ab), ab2
    b1, b2 = dirs@w0, float(w0@ab)
    detm=A11*A22-A12*A12
    if abs(detm)<1e-12: return np.full(len(dirs),1e9)
    t=(-b1*A22 + b2*A12)/detm
    s=(-b2*A11 + b1*A12)/detm
    t=np.maximum(t,0.0); s=np.clip(s,0.0,1.0)
    p=orig+t[:,None]*dirs; q=a+s[:,None]*ab
    return np.linalg.norm(p-q,axis=1)

Pcam=np.array([95.,-25.,50.]); Pret=np.array([55.,42.,50.])
roi_c=np.array([26.,0.,-10.])
gx,gy=np.meshgrid(np.linspace(-6,6,7),np.linspace(-6,6,7))
roi=roi_c+np.stack([gx.ravel(),gy.ravel(),0*gx.ravel()],1)
z0=rest[free].reshape(-1); P0=unpack(z0)
def solve(tgt,z0):
    o=Obj(tgt); r=minimize(o,z0,jac=o.jac,method='L-BFGS-B',options={'maxiter':1500,'maxfun':100000}); return unpack(r.x),r.x

for theta in [30,60]:
  for phi in [-60,0,60]:
    for L in [0,15,30,45,60]:
        dvec=np.array([np.cos(np.deg2rad(theta))*np.cos(np.deg2rad(phi)),np.cos(np.deg2rad(theta))*np.sin(np.deg2rad(phi)),np.sin(np.deg2rad(theta))])
        P,z0=solve(P0[grasp]+L*dvec,z0)
        tp=P[tris]; gp=P[grasp]
        best=(-1,None)
        for al in range(-80,-5,5):
            for be in range(90,271,10):
                for dep in [40,55,70,85]:
                    u=np.array([np.cos(np.deg2rad(al))*np.cos(np.deg2rad(be)),np.cos(np.deg2rad(al))*np.sin(np.deg2rad(be)),np.sin(np.deg2rad(al))])
                    C=Pcam+dep*u
                    dirs=roi-C; dist=np.linalg.norm(dirs,axis=1); dirs=dirs/dist[:,None]
                    look=roi_c-C; look/=np.linalg.norm(look)
                    infov=(dirs@look)>np.cos(np.deg2rad(37.5))
                    occ=ray_tri(C,dirs,tp)|(ray_seg_dist(C,dirs,Pret,gp)<2.5)
                    vis=float((infov&~occ).mean())
                    if vis>best[0]: best=(vis,(al,be,dep,round(float(dist.mean()),1)))
        print(f'theta{theta} phi{phi:+d} L{L:02d} vis{best[0]:.2f} best{best[1]} grasp{np.round(gp,1)}')
