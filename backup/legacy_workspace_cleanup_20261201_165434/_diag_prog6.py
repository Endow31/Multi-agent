import sys, numpy as np
sys.path.insert(0, 'sim')
import scene_v6 as s6
for rho in (10, 12, 16):
    for psi in (0, 4, 8, 12, 16):
        pos, nrm, t, n = s6.target_patch(psi, rho, lam=1.0)
        x, z, *_ = s6.curve(psi, rho, 481)
        q, cov, gaps = s6.exposure_progress(t, psi, rho)
        print(rho, psi, 'xmax', round(float(np.max(x)), 1), 'tx', round(t[0], 1), 'q', round(float(q[0]), 2), 'cov', bool(cov[0]))
