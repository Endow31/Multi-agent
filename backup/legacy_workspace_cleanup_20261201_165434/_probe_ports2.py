import sys
import numpy as np

sys.path.insert(0, "sim")
import scene_v6 as s6
import scene_v5 as s5

pos, nrm, t, n = s6.target_patch(80.0, 16.0, lam=1.0)
for name in ["U_mid", "U_right"]:
    port = np.asarray(s6.PORTS[name][0], float)
    u0 = s5.unit(t - port)
    for delta in [0.0, 30.0, 70.0]:
        best = None
        for u in s6._search_dirs(u0, 32.0, 10, 32):
            for s_ins in np.linspace(60, 240, 37):
                C = port + s_ins * u
                if not (0 <= C[2] <= 110):
                    continue
                beta = float(np.degrees(np.arcsin(abs(s5.unit(C - port)[2]))))
                if not (20 <= beta <= 35):
                    continue
                if not s5.is_downward_bevel(s5.unit(C - port), delta, 0.0):
                    continue
                r = s5.upright_roll(s5.unit(C - port), delta) if delta <= 1e-9 else s5.best_roll(s5.unit(C - port), delta, C, t)
                if not s5.is_downward_bevel(s5.unit(C - port), delta, r):
                    continue
                if s6.clearance_along_shaft(C, port, 80.0, 16.0) <= 0:
                    continue
                if s6.sight_rod_clearance(C, t, 80.0, 16.0) <= 0:
                    continue
                e = s6.evaluate(C, port, delta, r, pos, nrm, 80.0, 16.0, kappa=1.0)
                if e["theta"] is None or e["inc_ok_frac"] < 0.6:
                    continue
                key = (e["V"], e["ctr"], -abs(e["beta"] - 28))
                if best is None or key > best[0]:
                    best = (key, e, r, C, s_ins)
        if best is None:
            print(name, delta, "none")
        else:
            e = best[1]
            print(name, delta, "V", round(e["V"], 3),
                  "hard", e["usable_hard"],
                  "theta", round(e["theta"], 1),
                  "beta", round(e["beta"], 1),
                  "phi", round(e["inplane_roll"], 1),
                  "depth", round(e["depth"], 1),
                  "s", round(best[4], 1), "C", np.round(best[3], 1))
