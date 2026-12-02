import sys, numpy as np
sys.path.insert(0, "sim")
import scene_v6 as s6
p = np.asarray(s6.PORTS["U_mid"][0], float)
for psi in (64, 66, 68, 70, 72):
    pos, nrm, t, n = s6.target_patch(psi, 10.6, lam=1.0)
    q, cov, gaps = s6.exposure_progress(pos, psi, 10.6)
    print(psi, "q", round(float(q.mean()), 3), "sep", round(float(s6.separation(pos, psi, 10.6)[0].mean()), 2))
    for s in (150, 170, 190, 210):
        u = np.array([np.cos(np.deg2rad(20.))*np.cos(np.pi), np.cos(np.deg2rad(20.))*np.sin(np.pi), -np.sin(np.deg2rad(20.))])
        C = p + s * u
        print("  s", s, "clr", round(s6.clearance_along_shaft(C, p, psi, 10.6), 1), "sight", round(s6.sight_rod_clearance(C, t, psi, 10.6), 1))
