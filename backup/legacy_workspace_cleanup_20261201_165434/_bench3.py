# -*- coding: utf-8 -*-
import sys, time
sys.path.insert(0, "sim")
import numpy as np
import scene_v6 as s6, scene_v5 as s5
port = np.asarray(s6.PORTS["U_mid"][0], float)
pos, nrm, tgt, n = s6.target_patch(80.0, 16.0, lam=1.0)
dirs = s6._search_dirs(s5.unit(tgt-port), 22.0, 5, 14)
ss = np.linspace(60.0, 240.0, 16)
n_eval = 0; n_beta = 0; n_cand = 0
t_eval = 0.0
for u in dirs:
    for s_ins in ss:
        n_cand += 1
        C = port + s_ins*u
        beta = np.degrees(np.arcsin(abs(u[2])))
        if not (20.0 <= beta <= 35.0):
            continue
        n_beta += 1
        r = s5.best_roll(u, 30.0, C, tgt)
        if not s5.is_downward_bevel(u, 30.0, r):
            continue
        if np.linalg.norm(C-tgt) < 35.0:
            continue
        if s6.clearance_along_shaft(C, port, 80.0, 16.0) <= 0:
            continue
        if s6.sight_rod_clearance(C, tgt, 80.0, 16.0) <= 0:
            continue
        t0=time.perf_counter(); e = s6.evaluate(C, port, 30.0, r, pos, nrm, 80.0, 16.0, kappa=1.0); t_eval += time.perf_counter()-t0
        n_eval += 1
print("cand", n_cand, "beta_pass", n_beta, "evaluate", n_eval, "eval_sec", round(t_eval,3))
