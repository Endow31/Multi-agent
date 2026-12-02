import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5, flap_v5 as f5
for L in (0,8,16,24,28,32,36,40,44):
    for name,P in [('raw',s5.mesh(L)),('curl',f5.flap(L))]:
        Q=P.reshape(s5.NX,s5.NY,3)
        dx=np.diff(Q[:,:,0],axis=0)
        mono=(dx>=-0.2).all()
        print('L=%2d %-4s xmin=%6.1f xmax=%6.1f zmin=%6.1f zmax=%6.1f x_mono=%s mindx=%5.2f'%(
            L,name,Q[:,:,0].min(),Q[:,:,0].max(),Q[:,:,2].min(),Q[:,:,2].max(),mono,dx.min()))
    print()
