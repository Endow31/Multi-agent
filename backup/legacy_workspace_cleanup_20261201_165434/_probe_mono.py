import sys
import numpy as np

sys.path.insert(0, "sim")
import scene_v6 as s6

for rho in [12, 16, 20, 24, 30]:
    print("rho", rho)
    for psi in np.arange(60, 151, 5):
        pos, nrm, t, n = s6.target_patch(psi, rho, lam=1.0)
        ok, gaps = s6.separation(pos, psi, rho)
        print("  psi", int(psi), "exposed", round(float(ok.mean()), 3),
              "center", np.round(t, 2))
