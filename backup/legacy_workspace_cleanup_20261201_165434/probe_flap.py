import sys, numpy as np
sys.path.insert(0,'sim')
import scene_v5 as s5
for L in [0,16,24,32,40,44]:
 P=s5.mesh(L); Q=np.asarray(P).reshape(s5.NX,s5.NY,3)
 # free edge high x, center y
 print('L',L,'edge',np.round(Q[-1,s5.NY//2],2),'center',np.round(Q[s5.NX//2,s5.NY//2],2),'zminmax',np.round([Q[:,:,2].min(),Q[:,:,2].max()],2),'xmax',round(Q[:,:,0].max(),2))
