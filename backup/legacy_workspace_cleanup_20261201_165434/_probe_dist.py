import sys
import numpy as np

sys.path.insert(0, "sim")
import scene_v6 as s6

for pr in ([78, 34, 66], [130, 50, 90], [120, 45, 100]):
    s6.P_R = np.array(pr, float)
    for psi, rho in [(10, 12), (20, 16), (40, 16), (80, 16), (140, 12)]:
        p0, gp = s6.rod(psi, rho)
        x, z = s6._curve_cached(psi, rho, 481)
        p = np.array([p0[0], p0[2]])
        q = np.array([gp[0], gp[2]])
        d = q - p
        P = np.stack([x, z], axis=1)
        t = np.clip((P - p) @ d / (d @ d), 0, 1)
        ds = np.linalg.norm(P - (p + t[:, None] * d), axis=1)
        i = int(ds.argmin())
        print(pr, psi, rho, "min", round(float(ds[i]), 2), "at", np.round(P[i], 2),
              "enddist", round(float(np.linalg.norm(P[-1] - q)), 2))
