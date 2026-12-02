import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
P=s5.mesh(40); Q=P.reshape(s5.NX,s5.NY,3)
print('ROI rest pt',s5._rest_point(11,7))
print('current pt at i11 j7',Q[11,7])
print('nearest to ROI in xy:')
d2=(Q[:,:,0]-38)**2+(Q[:,:,1]-0)**2
i,j=np.unravel_index(np.argmin(d2),(17,15)); print(i,j,Q[i,j])
print('normal frame i,j',s5.material_frame(P,s5.ROI0).i,s5.material_frame(P,s5.ROI0).j,s5.material_frame(P,s5.ROI0).n)
