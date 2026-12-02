import sys, numpy as np, time
sys.path.insert(0, "sim")
import scene_v6 as s6
D = {0.0: "0", 30.0: "30", 70.0: "70"}
for pn in s6.PORTS:
    p = np.asarray(s6.PORTS[pn][0], float)
    for rho in (12, 16, 20, 24):
        best = {0.0: None, 30.0: None, 70.0: None}
        for psi in (64, 72, 80, 100, 120, 150):
            pos, nrm, t, n = s6.target_patch(psi, rho, lam=1.0)
            if s6.separation(pos, psi, rho)[0].mean() < 0.9:
                continue
            for de in best:
                e = s6.search_pose(p, de, psi, rho, kappa=1.0, require_hard=False,
                                   n_polar=5, n_az=14, n_s=16, refine=0)
                if e is not None and (best[de] is None or e["V"] > best[de][0]):
                    best[de] = (e["V"], psi, e["usable_hard"], e["beta"], e["roll"])
        print(pn, "rho", rho, {D[k]: (None if v is None else (round(v[0],2), int(v[1]), v[2], round(v[3],1), round(v[4],1))) for k, v in best.items()}, flush=True)
