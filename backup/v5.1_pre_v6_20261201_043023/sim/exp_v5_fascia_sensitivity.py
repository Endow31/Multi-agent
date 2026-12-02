# -*- coding: utf-8 -*-
"""E59: sensitivity of the kappa=1 bed coupling to the fascia stiffness ratio.

The main chain uses k_fascia/k_bed = 1/4, i.e. the equilibrium fraction
lambda = (1/4)/(1+1/4) = 0.20.  This experiment re-runs the U_mid grid at
lambda in {0.15, 0.20, 0.25, 0.35} without touching any other parameter, so the
report can state whether the qualitative ranking of 0/30/70 deg scopes and the
first feasible pull depth depend on that choice.

Output: sim/results/e59_v5_fascia_sensitivity.json
"""
import json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
RES = os.path.join(HERE, "results")
import scene_v5 as s5

LAMBDAS = [0.15, 0.20, 0.25, 0.35]
LS = [8, 16, 20, 24, 28, 32, 36, 40, 44]
DELTAS = [0.0, 30.0, 70.0]
PORT_NAME = "U_mid"


def main():
    t0 = time.time(); rows = []
    port = np.array(s5.PORTS[PORT_NAME][0], float)
    u0 = s5.access_dir(PORT_NAME)
    orig = s5.BED_LAMBDA
    try:
        for lam in LAMBDAS:
            s5.BED_LAMBDA = float(lam)
            for delta in DELTAS:
                for L in LS:
                    P = s5.mesh(L)
                    pos, nrm, t, n = s5.target_patch(0, 0, P, lam=1.0)
                    best = s5.search_pose(P, port, delta, pos, nrm, t, u0,
                                          s_range=(60, 240), polar_max=30.0,
                                          n_polar=6, n_az=16, n_s=22,
                                          require_hard=True, kappa=1.0)
                    row = dict(lambda_=float(lam), port=PORT_NAME, delta=delta,
                               kappa=1.0, L=L, target=t.tolist(),
                               normal=n.tolist(), target_z=float(t[2]),
                               normal_z=float(n[2]), usable_hard=best is not None)
                    if best is None:
                        row.update(V=None, theta=None, depth=None, beta=None,
                                   roll=None, tip=None, bevel_down=False)
                    else:
                        row.update(V=float(best["V"]),
                                   theta=None if best["theta"] is None else float(best["theta"]),
                                   depth=float(best["depth"]),
                                   beta=float(best["beta"]),
                                   roll=float(best["roll"]),
                                   tip=np.asarray(best["tip"], float).tolist(),
                                   bevel_down=bool(best.get("bevel_down", False)))
                    rows.append(row)
                print("lambda=%.2f delta=%2.0f  %.1fs" % (lam, delta, time.time()-t0),
                      flush=True)
    finally:
        s5.BED_LAMBDA = orig
    out = dict(version="v5.1", port=PORT_NAME, kappa=1.0, lambdas=LAMBDAS,
               L=LS, deltas=DELTAS, rows=rows,
               wall_sec=float(time.time()-t0),
               note="BED_LAMBDA is the equilibrium fraction lambda=k_f/(k_b+k_f); "
                    "main chain uses lambda=0.20 (k_f/k_b=1/4).")
    json.dump(out, open(os.path.join(RES, "e59_v5_fascia_sensitivity.json"), "w",
                        encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote e59_v5_fascia_sensitivity.json rows=%d" % len(rows))


if __name__ == "__main__":
    main()