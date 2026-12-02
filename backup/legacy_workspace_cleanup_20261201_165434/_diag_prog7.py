import sys, numpy as np
sys.path.insert(0, 'sim')
import scene_v6 as s6
for rho in (10, 12, 16):
    for psi in (48, 52, 56, 60, 64, 68, 72):
        pos, nrm, t, n = s6.target_patch(psi, rho, lam=1.0)
        x, z, *_ = s6.curve(psi, rho, 481)
        q, cov, gaps = s6.exposure_progress(t, psi, rho)
        print(rho, psi, 'xmax', round(float(np.max(x)), 2), 'tx', round(t[0], 2), 'q', round(float(q[0]), 2), 'sep', round(float(s6.separation(pos, psi, rho)[0].mean()), 2))
