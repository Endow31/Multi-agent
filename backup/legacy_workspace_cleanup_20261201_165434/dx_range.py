import sys,numpy as np
sys.path.insert(0,'sim')
import scene_v5 as s5
for L in [24,32,44]:
 P=s5.mesh(L)
 for dx in [0,-12,-24,-36]:
  pos,nrm,t,n=s5.target_patch(dx,0,P,lam=1)
  print('L',L,'dx',dx,'t',np.round(t,1),'n',np.round(n,2))
