import numpy as np
src=open('sim/proto_flap3.py',encoding='utf-8-sig').read()
head=src.split("tris=[]")[0]
exec(head)
z=rest[free].ravel(); P0=unpack(z)
print('grasp0',P0[grasp],'free',len(free))
for L in [0,5,10,15,20,25,30,35,40,45,50,60]:
    P,z,ok=solve(P0[grasp]+np.array([0,0,L]),z)
    l=np.linalg.norm(P[edges[:,1]]-P[edges[:,0]],axis=1)
    strain=l/l0-1
    force=800*np.linalg.norm(P[grasp]-(P0[grasp]+np.array([0,0,L])))
    print(f'L{L:02d} ok{int(ok)} maxstrain{strain.max()*100:6.2f}% p95{np.percentile(strain,95)*100:6.2f}% force{force:6.2f}N zmax{P[:,2].max():6.1f} gx{P[grasp,0]:6.1f}')
