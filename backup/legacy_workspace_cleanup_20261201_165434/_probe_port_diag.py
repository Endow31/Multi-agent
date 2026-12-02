import sys, numpy as np
sys.path.insert(0, "sim")
import scene_v6 as s6
for pn in ("U_mid", "U_left", "U_right", "L_low"):
    p = np.asarray(s6.PORTS[pn][0], float)
    for psi in (80, 120, 150):
        pos, nrm, t, n = s6.target_patch(psi, 16, lam=1.0)
        u = s6.s5.unit(t - p)
        print(pn, psi, "t", np.round(t, 1), "u", np.round(u, 3), "beta_nom", s6.PORTS[pn][1])
        best = None
        for beta in (20, 22, 25, 28):
            for az in np.arange(-40, 40.1, 10) + s6.PORTS[pn][2]:
                uu = np.array([np.cos(np.deg2rad(beta))*np.cos(np.deg2rad(az)), np.cos(np.deg2rad(beta))*np.sin(np.deg2rad(az)), -np.sin(np.deg2rad(beta))])
                for s in (100, 130, 160, 190):
                    C = p + s*uu
                    for roll in (0,):
                        if not s6.s5.is_downward_bevel(uu, 30, roll):
                            continue
                        cl = s6.clearance_along_shaft(C, p, psi, 16)
                        si = s6.sight_rod_clearance(C, t, psi, 16)
                        e = s6.evaluate(C, p, 30, roll, pos, nrm, psi, 16, kappa=1.0)
                        key = (e["V"], cl, si, e["usable_hard"], beta, az, s, e["depth"])
                        if cl > 0 and si > 0 and (best is None or key > best):
                            best = key
        print("   best", None if best is None else (round(best[0], 2), best[3], best[4], round(best[5], 1), best[6], round(best[7], 1)))
