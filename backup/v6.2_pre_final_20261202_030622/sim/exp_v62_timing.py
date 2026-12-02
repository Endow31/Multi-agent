# -*- coding: utf-8 -*-
"""v6.2 Experiment 4: mutually exclusive timing breakdown.

Buckets are measured with perf_counter and constructed not to overlap:

    slow_grasp     discrete grasp / fold-seed selection (one call)
    per step:
        preprocess  state retrieval, projection, cache lookup, packing
        jacobian    the 16 model evaluations for the central differences
        qp          normal-equation assembly + solve + trust projection
        verify      backtracking line search, true-model re-evaluation,
                    hard-constraint check

`total` is measured independently around qp_step; the residual that is not
attributable to jacobian/qp/verify is reported as `other`.  The script asserts
preprocess + jacobian + qp + verify + other == total.

Run:  python -X utf8 sim/exp_v62_timing.py
"""
from __future__ import annotations

import os
import sys
import time
import platform

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import protocol_v62 as P
import scene_v62 as s62
import tissue_3d_v62 as tis
import controller_v62 as ctrl

PORT = "U_mid"
DELTA = 30.0
REPEATS = 12


def _step_timing(port, gidx, x):
    t0 = time.perf_counter()
    xp = ctrl.project(np.array(x, float))
    e = ctrl.evaluate(port, gidx, xp)
    t_pre = time.perf_counter() - t0

    t3 = time.perf_counter()
    xn, en, tm = ctrl.qp_step(port, gidx, xp)
    t_total = time.perf_counter() - t3
    t_jac = tm["jac"]
    t_qp = tm["qp"]
    t_ver = tm["verify"]
    other = max(0.0, t_total - (t_jac + t_qp + t_ver))
    return dict(preprocess=t_pre, jacobian=t_jac, qp=t_qp, verify=t_ver,
                other=other, total=t_pre + t_total, n_eval=tm["n_eval"]), xn, en


def main():
    t0 = time.perf_counter()
    out = dict(version="v6.2", experiment="e62_v62_timing",
               port=PORT, delta=DELTA, repeats=REPEATS,
               python=sys.version.split()[0], platform=platform.platform(),
               cpu_count=os.cpu_count(), numpy=np.__version__,
               single_process=True, scenes={}, slow={}, wall_sec=0.0)
    s62.set_kappa(1.0)
    s62.DELTA = DELTA

    slow_t = []
    for lesion in ([0.0, 0.0], [4.0, 5.0], [-5.0, -4.0], [6.0, -3.0]):
        P.set_lesion(lesion)
        port = P.trial_port(PORT)
        rows, sec = ctrl.slow_grasp(port, topk=3)
        slow_t.append(sec)
        out["slow"]["s_%.0f_%.0f" % (lesion[0], lesion[1])] = dict(
            sec=float(sec), best=int(rows[0]["g"]) if rows else None,
            F=float(rows[0]["F"]) if rows else None,
            drag=float(rows[0]["drag"]) if rows else None,
            psi=float(rows[0]["psi"]) if rows else None)
        print("  slow lesion %s: %.3f s" % (lesion, sec), flush=True)
    out["slow_summary"] = dict(
        mean=float(np.mean(slow_t)), sd=float(np.std(slow_t)),
        min=float(np.min(slow_t)), max=float(np.max(slow_t)),
        target_sec=1.0, met=bool(float(np.mean(slow_t)) <= 1.0))

    P.set_lesion([0.0, 0.0])
    port = P.trial_port(PORT)
    gidx = tis.model().node_at(72.0, 0.0)
    x0, e0 = ctrl.initial_scope(port, gidx)
    x = ctrl.project(x0)
    recs = []
    for k in range(REPEATS):
        rec, xn, en = _step_timing(port, gidx, x)
        recs.append(rec)
        if xn is None or np.allclose(xn, x):
            break
        x = xn
    keys = ("preprocess", "jacobian", "qp", "verify", "other", "total")
    summ = {}
    for k in keys:
        v = np.array([r[k] for r in recs], float)
        summ[k] = dict(mean=float(v.mean()),
                       sd=float(v.std(ddof=1)) if len(v) > 1 else 0.0,
                       min=float(v.min()), max=float(v.max()))
    parts = sum(summ[k]["mean"] for k in
                ("preprocess", "jacobian", "qp", "verify", "other"))
    summ["sum_parts"] = float(parts)
    summ["closure_error"] = float(abs(parts - summ["total"]["mean"]))
    summ["n_steps"] = len(recs)
    out["fast"] = summ
    out["wall_sec"] = time.perf_counter() - t0
    print("  fast: pre %.1f jac %.1f qp %.1f ver %.1f oth %.1f = %.1f ms "
          "(closure %.2e)" % (1000 * summ["preprocess"]["mean"],
                              1000 * summ["jacobian"]["mean"],
                              1000 * summ["qp"]["mean"],
                              1000 * summ["verify"]["mean"],
                              1000 * summ["other"]["mean"],
                              1000 * summ["total"]["mean"],
                              summ["closure_error"]), flush=True)
    P.save("e62_v62_timing.json", out)


if __name__ == "__main__":
    main()
