import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
print('rest ROI', s5._rest_point(8,10))
print('target lam0', s5.target_patch(0,0,s5.mesh(28),lam=0)[2])
print('target lam1', s5.target_patch(0,0,s5.mesh(28),lam=1)[2])
for L in (0,8,16,24,32,40,44):
    P=s5.mesh(L); Q=P.reshape(s5.NX,s5.NY,3)
    print('L',L,'Q[8,10]',np.round(Q[8,10],2),'rest',np.round(s5._rest_point(8,10),2))
