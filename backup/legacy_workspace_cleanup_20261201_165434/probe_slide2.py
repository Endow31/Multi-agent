import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5, metrics_v5 as m, flap_v5 as f5
for L in (0,16,24,28,32,36,40,44):
    P=f5.flap(L); zf,ins=s5.flap_height(P,38,0)
    Q=P.reshape(s5.NX,s5.NY,3)
    print('L=%2d zROI=%5.1f inside=%s y=%.1f..%.1f z=%.1f..%.1f'%(L,float(zf),ins,Q[:,:,1].min(),Q[:,:,1].max(),Q[:,:,2].min(),Q[:,:,2].max()))
