import sys
import numpy as np

sys.path.insert(0, "sim")
import scene_v6 as s6

for rho in [10, 12, 14, 16, 18, 20, 24, 30]:
    print("rho", rho)
    for psi in [0, 20, 30, 35, 40, 45, 50, 56, 60]:
        pos, nrm, t, n = s6.target_patch(psi, rho, lam=1.0)
        q, cov, g = s6.exposure_progress(t, psi, rho)
        print("  psi", psi, "t", np.round(t, 1), "q", round(float(q.mean()), 3),
              "cov", cov.mean(), "gap", None if not np.isfinite(g).any() else round(float(g.min()), 1))
