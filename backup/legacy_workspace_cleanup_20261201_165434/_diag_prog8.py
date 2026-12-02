import sys, numpy as np
sys.path.insert(0, 'sim')
import scene_v6 as s6
for rho in (10, 12, 16):
    for psi in (56, 60, 64, 68, 72):
        pos, nrm, t, n = s6.target_patch(psi, rho, lam=1.0)
        q, cov, gaps = s6.exposure_progress(pos, psi, rho)
        print(rho, psi, 'qmean', round(float(q.mean()), 3), 'min', round(float(q.min()), 3), 'max', round(float(q.max()), 3), 'cov', round(float(cov.mean()), 2))
