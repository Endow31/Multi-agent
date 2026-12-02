import sys
import numpy as np

sys.path.insert(0, "sim")
import scene_v6 as s6


def clearance_tail(psi, rho, tail_mm):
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
    m = s <= (seg.sum() - tail_mm)
    i = int(np.argmin(np.where(m, dist, np.inf)))
    return float(dist[i] - s6.ROD_R), P[i], s[i], seg.sum()


for pr in ([78, 34, 66], [110, 60, 110], [120, 70, 120], [90, 55, 95], [130, 80, 130]):
    s6.P_R = np.array(pr, float)
    print("P_R", pr)
    for psi, rho in [(0, 12), (20, 12), (60, 12), (100, 12), (140, 12), (150, 12),
                     (60, 30), (100, 30), (150, 30)]:
        a = clearance_tail(psi, rho, 5.0)
        b = clearance_tail(psi, rho, 10.0)
        print("  ", psi, rho, "5mm", round(a[0], 2), "at", np.round(a[1], 1),
              "s", round(a[2], 1), "/", round(a[3], 1),
              "10mm", round(b[0], 2))
