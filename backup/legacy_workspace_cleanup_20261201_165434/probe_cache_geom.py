import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
# examine raw cache geometry L=0 and L=44
for L in (0,24,44):
  P=s5.mesh(L); Q=P.reshape(s5.NX,s5.NY,3)
  print('L',L)
  print(' x grid',np.round(Q[:,7,0],1))
  print(' z grid',np.round(Q[:,7,2],1))
  print(' rest x',np.round(np.array([s5._rest_point(i,7)[0] for i in range(s5.NX)]),1))
  print(' rest z',np.round(np.array([s5._rest_point(i,7)[2] for i in range(s5.NX)]),1))
