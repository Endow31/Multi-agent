import numpy as np, time
src=open('sim/proto_mech.py',encoding='utf-8-sig').read().split('z0=rest')[0]; exec(src)
# triangles
tris=[]
for i in range(nx-1):
    for j in range(ny-1):
        a=nid(i,j); b=nid(i+1,j); c=nid(i+1,j+1); d=nid(i,j+1)
        tris.append((a,b,c)); tris.append((a,c,d))
tris=np.array(tris)
print('tris',tris.shape)

def ray_tri(orig, dirs, tri_pts, eps=1e-9):
    # dirs (N,3), tri (M,3,3) -> hit mask N
    v0=tri_pts[:,0]; e1=tri_pts[:,1]-v0; e2=tri_pts[:,2]-v0
    p=np.cross(dirs[:,None,:], e2[None,:,:])
    det=(e1[None,:,:]*p).sum(-1)
    ok=np.abs(det)>eps
    inv=np.where(ok,1.0/np.where(ok,det,1),0)
    tvec=orig[None,None,:]-v0[None,:,:]
    u=(tvec*p).sum(-1)*inv
    q=np.cross(tvec,e1[None,:,:])
    v=(dirs[:,None,:]*q).sum(-1)*inv
    t=(e2[None,:,:]*q).sum(-1)*inv
    hit=ok&(u>=-1e-7)&(u<=1+1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)&(t>1e-4)
    return hit.any(1)

def solve(target, z0):
    o=Obj(target)
    r=minimize(o,z0,jac=o.jac,method='L-BFGS-B',options={'maxiter':1500,'maxfun':100000})
    return unpack(r.x), r.x, float(r.fun)

roi_c=np.array([24.0,0.0,-8.0])
gx,gy=np.meshgrid(np.linspace(-6,6,7),np.linspace(-6,6,7))
roi=(roi_c+np.stack([gx.ravel()*0.0, gx.ravel(), gy.ravel()],1))
print('roi pts',roi.shape)
z0=rest[free].reshape(-1); P0=unpack(z0)
for lift in [0,15,30,45]:
    P,z0,_=solve(P0[grasp]+np.array([0,0,lift]),z0)
    tri_pts=P[tris]
    print('lift',lift,'grasp',np.round(P[grasp],1))
    for el in [15,30,45,60]:
        for az in [0,60,120,180]:
            R=60.0
            azr=np.deg2rad(az); elr=np.deg2rad(el)
            cam=roi_c+R*np.array([np.cos(elr)*np.cos(azr),np.cos(elr)*np.sin(azr),np.sin(elr)])
            look=roi_c-cam; look/=np.linalg.norm(look)
            d=roi-cam; dist=np.linalg.norm(d,axis=1); dirs=d/dist[:,None]
            cosang=(dirs@look)
            infov=cosang>np.cos(np.deg2rad(35))
            occ=ray_tri(cam,dirs,tri_pts)
            vis=(infov&~occ).mean()
            print(f'  el{el} az{az} vis {vis:.2f} infov {infov.mean():.2f} occ {occ.mean():.2f}')


