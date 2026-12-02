import sys,numpy as np
sys.path.insert(0,'sim')
import scene_v5 as s5
for L in [16,20,24,28,32,36,40,44]:
 P=s5.mesh(L)
 pos,nrm,t,n=s5.target_patch(0,0,P,lam=1); sep,clr=s5.separation_mask(P,pos,4)
 print('L',L,'exp',round(sep.mean(),2),'t',np.round(t,1),'n',np.round(n,2))
