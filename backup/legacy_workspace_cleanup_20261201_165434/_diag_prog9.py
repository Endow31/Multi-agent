import sys, numpy as np
sys.path.insert(0, 'sim')
import scene_v6 as s6
for rho in (10, 12, 16, 20):
    for psi in (56, 60, 64, 68, 72, 80):
        pos, nrm, t, n = s6.target_patch(psi, rho, lam=1.0)
        q, cov, gaps = s6.exposure_progress(pos, psi, rho)
        print(rho, psi, 'q', round(float(q.mean()), 3), 'min', round(float(q.min()), 3), 'sep', round(float(s6.separation(pos, psi, rho)[0].mean()), 2), 'xmax', round(float(np.max(s6.curve(psi, rho, 481)[0])), 1), 'xmin_t', round(float(pos[:,0].min()), 1))
