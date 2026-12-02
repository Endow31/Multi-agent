import sys
import numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
for L in (0, 12, 24, 36, 44):
    P = s5.mesh(L)
    Q = P.reshape(s5.NX, s5.NY, 3)
    z = Q[:, :, 2]
    # slope along x at the middle row, and at the left edge
    j = s5.NY // 2
    dzdx_mid = np.diff(z[:, j])
    print("L=%2d  zmax=%6.1f  z@x=38(interp)=%5.1f  z@x=55=%5.1f  slope_mid_max=%5.2f  z_edge(y)=%s" % (
        L, z.max(), np.interp(38.0, Q[:, j, 0], z[:, j]), z[-1, j],
        dzdx_mid.max(), np.round(z[0, ::4], 1)))
