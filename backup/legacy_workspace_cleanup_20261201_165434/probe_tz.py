import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5, flap_v5 as f5
# find required elevation to see ROI across the flap leading edge, as a function of lift
for TZ in (24,18,14,10,6):
    f5.TZ=TZ
    for L in (24,32,36,40,44):
        P=f5.flap(L); Q=P.reshape(s5.NX,s5.NY,3)
        zf,ins=s5.flap_height(P,38,0)
        print('TZ=%d L=%d zROI=%.1f minY=%.1f maxY=%.1f'%(TZ,L,float(zf),Q[:,:,1].min(),Q[:,:,1].max()))
    print()
