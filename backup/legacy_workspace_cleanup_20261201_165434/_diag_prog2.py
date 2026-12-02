import sys
import numpy as np

sys.path.insert(0, "sim")
import scene_v6 as s6

for psi in [20, 21.6, 24, 28, 32, 40, 48, 56, 64, 70, 75, 80]:
    pos, nrm, t, n = s6.target_patch(psi, 15.2, lam=1.0)
    q, cov, g = s6.exposure_progress(t, psi, 15.2)
    x, _ = s6._curve_cached(psi, 15.2, 481)
    print(psi, "xmax", round(float(x.max()), 2), "xt", round(float(t[0]), 2),
          "q", round(float(q.mean()), 3),
          "exposed", s6.separation(t, psi, 15.2)[0].mean())
