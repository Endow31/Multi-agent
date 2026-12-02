import sys
import numpy as np
sys.path.insert(0, r"sim")
import flap_v5 as f5
import scene_v5 as s5
for L in (0, 12, 24, 36, 44):
    P = f5.flap(L)
    Q = P.reshape(s5.NX, s5.NY, 3)
    j = s5.NY // 2
    xs = Q[:, j, 0]; zs = Q[:, j, 2]
    over = zs[(xs > 30) & (xs < 48)]
    print("L=%2d  x range %5.1f..%5.1f  zmax=%5.1f  z over ROI(30-48)=%s" % (
        L, xs.min(), xs.max(), zs.max(), np.round(over, 1)))
