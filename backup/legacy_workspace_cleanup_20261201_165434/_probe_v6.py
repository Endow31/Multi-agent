import sys
import numpy as np

sys.path.insert(0, "sim")
import scene_v6 as s6

print("psi rho target normal covered gap rod")
for psi in [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 100, 120, 140, 150]:
    pos, nrm, t, n = s6.target_patch(psi, 16.0, lam=1.0)
    gaps, cov = s6.sheet_gaps(t[None, :], psi, 16.0)
    print(psi, np.round(t, 3), np.round(n, 3), cov.mean(),
          round(float(gaps[0]), 3), round(s6.rod_clearance(psi, 16.0), 3))

print("--- candidate P_R ---")
for pr in ([78, 34, 66], [110, 60, 110], [100, 50, 100], [120, 70, 120],
           [90, 55, 95], [130, 50, 90], [120, 45, 100], [140, 60, 100]):
    s6.P_R = np.array(pr, float)
    vals = []
    for psi in np.arange(10, 151, 10):
        for rho in [12, 16, 20, 24, 30]:
            vals.append((s6.rod_clearance(psi, rho), psi, rho))
    m = min(vals)
    print(pr, "min", round(m[0], 2), "at", m[1], m[2])
