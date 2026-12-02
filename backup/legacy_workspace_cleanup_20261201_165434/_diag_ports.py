import sys
import numpy as np

sys.path.insert(0, "sim")
import scene_v6 as s6
import scene_v5 as s5
import metrics_v5 as m

for portname, psi, delta in [("U_left", 80.0, 30.0), ("L_low", 80.0, 30.0),
                             ("U_mid", 80.0, 30.0)]:
    port = np.asarray(s6.PORTS[portname][0], float)
    pos, nrm, t, n = s6.target_patch(psi, 16.0, lam=1.0)
    u0 = s5.unit(t - port)
    print("===", portname, "port", np.round(port, 1), "target", np.round(t, 1),
          "u0", np.round(u0, 3), "beta0", round(float(np.degrees(np.arcsin(abs(u0[2])))), 2))
    for s_ins in [80, 100, 120, 140, 160, 180, 200]:
        C = port + s_ins * u0
        u = s5.unit(C - port)
        beta = float(np.degrees(np.arcsin(abs(u[2]))))
        r = s5.upright_roll(u, delta) if delta <= 1e-9 else s5.best_roll(u, delta, C, t)
        down = s5.is_downward_bevel(u, delta, r)
        cl = s6.clearance_along_shaft(C, port, psi, 16.0)
        sr = s6.sight_rod_clearance(C, t, psi, 16.0)
        e = s6.evaluate(C, port, delta, r, pos, nrm, psi, 16.0, kappa=1.0)
        print(" s", s_ins, "beta", round(beta, 1), "down", down,
              "cl", round(float(cl), 1), "sight", round(float(sr), 1),
              "V", round(e["V"], 3), "vis", round(e["visible"], 2),
              "theta", None if e["theta"] is None else round(e["theta"], 1),
              "hard", e["usable_hard"], "roll", round(r, 1))
