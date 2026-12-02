import sys
import numpy as np

sys.path.insert(0, "sim")
import scene_v6 as s6


def rod_dist(psi, rho):
    pr, gp = s6.rod(psi, rho)
    x, z = s6._curve_cached(psi, rho, 481)
    P = np.stack([x, z], axis=1)
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    s = np.r_[0.0, np.cumsum(seg)]
    p = np.array([pr[0], pr[2]])
    q = np.array([gp[0], gp[2]])
    d = q - p
    t = np.clip((P - p) @ d / (d @ d), 0, 1)
    dist = np.linalg.norm(P - (p + t[:, None] * d), axis=1)
    m = s <= seg.sum() - 8.0
    i = int(np.argmin(np.where(m, dist, np.inf)))
    return dist[i], P[i], s[i], seg.sum()


for psi in [0, 40, 80, 120, 150]:
    for rho in [10, 12, 16, 30]:
        d, pp, ss, tot = rod_dist(psi, rho)
        print(psi, rho, "d", round(float(d), 3), "at", np.round(pp, 1),
              "s", round(ss, 1), "/", round(tot, 1))
