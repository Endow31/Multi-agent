# -*- coding: utf-8 -*-
"""E65: component timing of the v6 joint constrained QP.

Measures the exact pipeline used by e64:
  gradient (finite-difference Jacobian)
  QP construction + box solve (L-BFGS-B)
  exact true-model verification
  end-to-end step
p50/p99 are over repeated warm trials at a near-exposed state.  Wall-clock on
this host; the split is the point, not a cross-CPU claim.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
RES = os.path.join(HERE, "results")
import exp_v6_closed_loop as cl


def trial(x, port, kappa):
    t = dict(grad=0.0, qp=0.0, verify=0.0, prep=0.0)
    t0 = time.perf_counter()
    x_new, _, _ = cl.qp_step(x, port, kappa, t)
    e = cl.true_eval(x_new, port, kappa, t)
    total = time.perf_counter() - t0
    return t, total, e


def main():
    port = np.asarray(cl.s6.PORTS["U_mid"][0], float)
    states = [np.array([20.0, 180.0, 190.0, 0.0, 28.0, 12.0]),
              np.array([20.0, 180.0, 175.0, -20.0, 60.0, 10.0]),
              np.array([22.0, 180.0, 190.0, 0.0, 72.0, 16.0])]
    out = dict(version="v6.1", reps=40, states=[],
               note="wall-clock on this host; 6-D box QP")
    all_e2e = []
    for kappa in (1.0, 0.0):
        for x0 in states:
            acc = dict(grad=0.0, qp=0.0, verify=0.0, prep=0.0)
            e2e = []
            for _ in range(40):
                x = x0.copy()
                t, tot, e = trial(x, port, kappa)
                for k in acc:
                    acc[k] += t[k]
                e2e.append(tot)
            n = 40
            comp = 1000.0 * (acc["grad"] + acc["qp"] + acc["verify"] + acc["prep"]) / n
            rec = dict(kappa=kappa, x=[float(v) for v in x0],
                       grad_ms=1000 * acc["grad"] / n,
                       qp_ms=1000 * acc["qp"] / n,
                       verify_ms=1000 * acc["verify"] / n,
                       prep_ms=1000 * acc["prep"] / n,
                       other_ms=max(0.0, 1000.0 * float(np.mean(e2e)) - comp),
                       components_sum_ms=float(comp),
                       end_to_end_ms=1000 * float(np.mean(e2e)),
                       p50_ms=1000 * float(np.percentile(e2e, 50)),
                       p99_ms=1000 * float(np.percentile(e2e, 99)))
            all_e2e.extend(e2e)
            out["states"].append(rec)
            print("kappa %.0f x=%s grad %.2f qp %.2f verify %.2f e2e %.2f ms" %
                  (kappa, np.round(x0, 1), rec["grad_ms"], rec["qp_ms"],
                   rec["verify_ms"], rec["end_to_end_ms"]), flush=True)
            print("      components %.2f + other %.2f = %.2f ms (wall %.2f)" %
                  (rec["components_sum_ms"], rec["other_ms"],
                   rec["components_sum_ms"] + rec["other_ms"],
                   rec["end_to_end_ms"]), flush=True)
    out["p50_end_to_end_ms"] = float(1000 * np.percentile(all_e2e, 50))
    out["p99_end_to_end_ms"] = float(1000 * np.percentile(all_e2e, 99))
    json.dump(out, open(os.path.join(RES, "e65_v6_timing.json"), "w",
                        encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote e65_v6_timing.json p50 %.2f p99 %.2f ms" %
          (out["p50_end_to_end_ms"], out["p99_end_to_end_ms"]))


if __name__ == "__main__":
    main()
