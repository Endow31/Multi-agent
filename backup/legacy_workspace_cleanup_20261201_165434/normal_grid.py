import numpy as np, sys
sys.path.insert(0,'sim')
import scene_v5 as s5
for L in [16,24,32,44]:
 P=s5.mesh(L)
 Q=np.asarray(P).reshape(17,15,3)
 # numerical normal at center from grid neighbors
 ii,jj=9,7
 di=Q[ii+1,jj]-Q[ii-1,jj]; dj=Q[ii,jj+1]-Q[ii,jj-1]
 for nname,n in [('cross(di,dj)',np.cross(di,dj)),('cross(dj,di)',np.cross(dj,di))]:
  print(L,nname,np.round(n/np.linalg.norm(n),3))
 print('tangent x',np.round(di/np.linalg.norm(di),3))
