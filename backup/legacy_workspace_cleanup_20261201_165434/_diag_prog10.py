import sys, numpy as np
sys.path.insert(0, "sim")
import scene_v6 as s6
p = np.asarray(s6.PORTS["U_mid"][0], float)
for psi in (58, 60, 62, 64, 68, 72, 76, 80):
    pos, nrm, t, n = s6.target_patch(psi, 11.8, lam=1.0)
    q, cov, gaps = s6.exposure_progress(pos, psi, 11.8)
    print(psi, "q", round(float(q.mean()), 3), "min", round(float(q.min()), 3), "sep", round(float(s6.separation(pos, psi, 11.8)[0].mean()), 2), "t", np.round(t, 1))
