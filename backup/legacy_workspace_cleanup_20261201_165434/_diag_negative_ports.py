import sys, numpy as np
sys.path.insert(0, "sim")
import scene_v6 as s6
for pn in ("U_left", "L_low"):
    p = np.asarray(s6.PORTS[pn][0], float)
    print("PORT", pn, np.round(p, 1), "beta", s6.PORTS[pn][1], "az", s6.PORTS[pn][2])
    for psi in (72, 100, 150):
        pos, nrm, t, n = s6.target_patch(psi, 16, lam=1.0)
        best = {}
        for beta in tuple(np.arange(20, 35.1, 2.5)):
            for az in np.arange(s6.PORTS[pn][2]-24, s6.PORTS[pn][2]+24.1, 8):
                u = np.array([np.cos(np.deg2rad(beta))*np.cos(np.deg2rad(az)), np.cos(np.deg2rad(beta))*np.sin(np.deg2rad(az)), -np.sin(np.deg2rad(beta))])
                for s in np.arange(80, 240.1, 20):
                    C = p + s*u
                    if not (0 <= C[2] <= 110): continue
                    cl = s6.clearance_along_shaft(C, p, psi, 16)
                    if cl <= 0: continue
                    for de in (30.0, 70.0):
                        r = s6.s5.best_roll(u, de, C, t)
                        if not s6.s5.is_downward_bevel(u, de, r): continue
                        si = s6.sight_rod_clearance(C, t, psi, 16)
                        if si <= 0: continue
                        e = s6.evaluate(C, p, de, r, pos, nrm, psi, 16, kappa=1.0)
                        key = (round(e["V"], 2), round(e["theta"], 1) if e["theta"] else None, round(e["depth"], 1), round(e["cover"], 2), round(e["visible"], 2))
                        best.setdefault(de, []).append(key)
        for de in (30.0, 70.0):
            vals = best.get(de, [])
            if not vals:
                print(" ", psi, de, "NO admissible")
            else:
                vals.sort(reverse=True, key=lambda z: z[0])
                print(" ", psi, de, "best", vals[0], "n", len(vals), "theta range", (min(v[1] for v in vals if v[1]), max(v[1] for v in vals if v[1])))
