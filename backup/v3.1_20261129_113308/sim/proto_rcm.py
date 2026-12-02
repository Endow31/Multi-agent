import numpy as np
src=open('sim/proto_mech.py',encoding='utf-8-sig').read().split('z0=rest')[0]; exec(src)
tris=[]
for i in range(nx-1):
    for j in range(ny-1):
        a=nid(i,j); b=nid(i+1,j); c=nid(i+1,j+1); d=nid(i,j+1)
        tris+= [(a,b,c),(a,c,d)]
tris=np.array(tris)
def ray_hit(orig,dirs,tp,eps=1e-9):
    v0=tp[:,0]; e1=tp[:,1]-v0; e2=tp[:,2]-v0
    p=np.cross(dirs[:,None,:],e2[None,:,:]); det=(e1[None,:,:]*p).sum(-1)
    ok=np.abs(det)>eps; inv=np.where(ok,1.0/np.where(ok,det,1),0)
    tv=orig[None,None,:]-v0[None,:,:]; u=(tv*p).sum(-1)*inv
    q=np.cross(tv,e1[None,:,:]); v=(dirs[:,None,:]*q).sum(-1)*inv
    t=(e2[None,:,:]*q).sum(-1)*inv
    return (ok&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)&(t>1e-3)).any(1)
def seg_hits_tri(p0,p1,tp):
    d=p1-p0; L=np.linalg.norm(d); 
    if L<1e-9: return False
    return ray_hit(p0,(d/L)[None,:],tp).any()
Pt=np.array([110.,0.,55.]); roi_c=np.array([24.,0.,-8.])
gx,gy=np.meshgrid(np.linspace(-6,6,7),np.linspace(-6,6,7))
roi=roi_c+np.stack([0*gx.ravel(),gx.ravel(),gy.ravel()],1)
z0=rest[free].reshape(-1); P0=unpack(z0)
def solve(tgt,z0):
    o=Obj(tgt); r=minimize(o,z0,jac=o.jac,method='L-BFGS-B',options={'maxiter':1500,'maxfun':100000}); return unpack(r.x),r.x
for lift in [0,15,30,45]:
    P,z0=solve(P0[grasp]+np.array([0,0,lift]),z0)
    tp=P[tris]
    best=(-1,None)
    for tilt in range(-55,11,5):
        for pan in range(150,211,10):
            u=np.array([np.cos(np.deg2rad(tilt))*np.cos(np.deg2rad(pan)),np.cos(np.deg2rad(tilt))*np.sin(np.deg2rad(pan)),np.sin(np.deg2rad(tilt))])
            fovhalf=35
            axis=u
            dv=roi-roi_c
            for d in [35,45,55,65,75]:
                C=Pt+d*u
                dirs=roi-C; dist=np.linalg.norm(dirs,axis=1); dirs/=dist[:,None]
                cosv=(dirs@axis); infov=cosv>np.cos(np.deg2rad(fovhalf))
                occ=ray_hit(C,dirs,tp)
                vis=(infov&~occ).mean()
                if vis>best[0]: best=(vis,(tilt,pan,d,dist.mean(),infov.mean()))
    print('lift',lift,'BEST',round(best[0],2),best[1])
