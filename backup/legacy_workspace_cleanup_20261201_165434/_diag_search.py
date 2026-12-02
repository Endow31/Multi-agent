import sys
import numpy as np

sys.path.insert(0, "sim")
import scene_v6 as s6
import scene_v5 as s5

for portname in ["U_left", "L_low"]:
    port = np.asarray(s6.PORTS[portname][0], float)
    pos, nrm, t, n = s6.target_patch(80.0, 16.0, lam=1.0)
    u0 = s5.unit(t - port)
    print("===", portname)
    best = []
    for u in s6._search_dirs(u0, 32.0, 8, 24):
        for s_ins in np.linspace(60, 240, 25):
            C = port + s_ins * u
            if not (0 <= C[2] <= 110):
                continue
            beta = float(np.degrees(np.arcsin(abs(s5.unit(C - port)[2]))))
            if not (20 <= beta <= 35):
                continue
            r = s5.best_roll(s5.unit(C - port), 30.0, C, t)
            down = s5.is_downward_bevel(s5.unit(C - port), 30.0, r)
            e = s6.evaluate(C, port, 30.0, r, pos, nrm, 80.0, 16.0, kappa=1.0)
            cl = s6.clearance_along_shaft(C, port, 80.0, 16.0)
            sr = s6.sight_rod_clearance(C, t, 80.0, 16.0)
            best.append((e["V"], down, cl, sr, e["visible"],
                         e["theta"], beta, s_ins, r, C))
    best.sort(key=lambda z: z[0], reverse=True)
    for b in best[:8]:
        print("V", round(b[0], 3), "down", b[1], "cl", round(b[2], 1),
              "sight", round(b[3], 1), "vis", round(b[4], 2),
              "theta", None if b[5] is None else round(b[5], 1),
              "beta", round(b[6], 1), "s", round(b[7], 1),
              "roll", round(b[8], 1), "C", np.round(b[9], 1))
