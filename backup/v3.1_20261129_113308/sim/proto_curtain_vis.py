import numpy as np
src=open('sim/proto_curtain.py',encoding='utf-8-sig').read().split('z0=rest')[0]; exec(src)
tris=[]
for i in range(nx-1):
    for j in range(ny-1):
        a=nid(i,j);b=nid(i+1,j);c=nid(i+1,j+1);d=nid(i,j+1); tris+=[(a,b,c),(a,c,d)]
tris=np.array(tris)
def ray_hit(orig,dirs,tp,eps=1e-9):
    v0=tp[:,0]; e1=tp[:,1]-v0; e2=tp[:,2]-v0
    p=np.cross(dirs[:,None,:],e2[None,:,:]); det=(e1[None,:,:]*p).sum(-1)
    ok=np.abs(det)>eps; inv=np.where(ok,1/np.where(ok,det,1),0)
    tv=orig[None,None,:]-v0[None,:,:]; u=(tv*p).sum(-1)*inv
    q=np.cross(tv,e1[None,:,:]); v=(dirs[:,None,:]*q).sum(-1)*inv
    t=(e2[None,:,:]*q).sum(-1)*inv
    return (ok&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)&(t>1e-3)&(t<1-1e-3)).any(1)
gx,gy=np.meshgrid(np.linspace(-7,7,7),np.linspace(-7,7,7))
roi=np.stack([gx.ravel(),gy.ravel(),np.zeros(49)],1)
z0=rest[free].ravel(); P0=unpack(z0)
def solve(t,z0):
    o=Obj(t); r=minimize(o,z0,jac=o.jac,method='L-BFGS-B',options={'maxiter':2000,'maxfun':200000}); return unpack(r.x),r.x
for L in [0,10,20,30,40]:
    P,z0=solve(P0[grasp]+np.array([0,0,L]),z0); tp=P[tris]
    print('\nLIFT',L)
    for el in [-10,0,10,20,30,45]:
        row=[]
        for az in [0,30,60,90,120,150,180]:
            best=0; bd=0
            for dep in [40,55,70,85]:
                u=np.array([np.cos(np.deg2rad(el))*np.cos(np.deg2rad(az)),np.cos(np.deg2rad(el))*np.sin(np.deg2rad(az)),np.sin(np.deg2rad(el))])
                C=dep*u; dirs=roi-C; dist=np.linalg.norm(dirs,axis=1); dirs/=dist[:,None]
                vis=float((~ray_hit(C,dirs,tp)).mean())
                if vis>best: best=vis; bd=dep
            row.append(f'{best:.2f}')
        print(f' el{el:+03d}: '+' '.join(row))
