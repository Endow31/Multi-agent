import sys, numpy as np
sys.path.insert(0, "sim")
import scene_v6 as s6
for rho in (10.0, 10.2, 10.5, 10.8, 11.0, 11.5, 12.0):
    for psi in (64, 66, 68, 70):
        pos, nrm, t, n = s6.target_patch(psi, rho, lam=1.0)
        print(rho, psi, "sep", round(float(s6.separation(pos, psi, rho)[0].mean()), 2), "q", round(float(s6.exposure_progress(pos, psi, rho)[0].mean()), 2))
