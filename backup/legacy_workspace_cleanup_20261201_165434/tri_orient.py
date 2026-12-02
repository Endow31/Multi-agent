import numpy as np, sys
sys.path.insert(0,'sim')
import scene_v5 as s5
for P in [s5.mesh(0),s5.mesh(16),s5.mesh(24),s5.mesh(44)]:
 Q=np.asarray(P).reshape(17,15,3)
 tri=[]
 for i in range(16):
  for j in range(14):
   a=Q[i,j];b=Q[i+1,j];c=Q[i+1,j+1];d=Q[i,j+1]
   tri.append(np.cross(b-a,c-a));tri.append(np.cross(c-a,d-a))
 tri=np.array(tri); tri/=np.maximum(np.linalg.norm(tri,axis=1)[:,None],1e-12)
 print('z mean',tri.mean(0))
