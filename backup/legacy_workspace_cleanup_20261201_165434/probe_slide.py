import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5, flap_v5 as f5
for L in (0,8,16,24,32,36,40,44):
    P=f5.flap(L); Q=P.reshape(s5.NX,s5.NY,3)
    print('L=%2d x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f'%(L,Q[:,:,0].min(),Q[:,:,0].max(),Q[:,:,1].min(),Q[:,:,1].max(),Q[:,:,2].min(),Q[:,:,2].max()))
    zf,ins=s5.flap_height(P,38,0)
    print('   height at ROI',round(float(zf),2),ins)
