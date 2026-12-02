# -*- coding: utf-8 -*-
"""E58: isolated per-phase timing benchmark for the v5 closed-loop QP.

The closed-loop JSON (e55) accumulates wall time while other jobs may share the
machine.  Those numbers are needed for the success/L trajectories, but they are
not a valid real-time claim: when two OpenBLAS processes overlapped, the same
step took ~20x longer.  This benchmark runs the exact C step on a quiet
machine, warm-starts it, and reports the distribution (p50/p90/p99) of
gradient/Jacobian, QP and true-model verification separately.

Run:  python -X utf8 sim/exp_v5_timing.py
"""
import json, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene_v5 as s5
import exp_v5_closed_loop as E

REPS = int(os.environ.get("V5_TIMING_REPS", "60"))


def one_step(x, port, dx):
    tacc = dict(grad=0.0, qp=0.0, verify=0.0, step=0.0, qp_iters=0, n=0)
    t0 = time.perf_counter()
    x_try, _, _ = E.qp_step(x, port, dx, tacc)
    t_qp_end = time.perf_counter()
    E.true_eval_timed(x_try, port, dx, tacc)
    E.true_eval_timed(x, port, dx, tacc)
    for scale in (1.0, 0.6, 0.3, 0.1):
        xx = E.project_safe(x + scale * (x_try - x))
        E.true_eval_timed(xx, port, dx, tacc)
    t1 = time.perf_counter()
    return dict(grad=1000 * tacc["grad"], qp=1000 * tacc["qp"],
                verify=1000 * tacc["verify"], end_to_end=1000 * (t1 - t0),
                qp_to_end=1000 * (t_qp_end - t0), iters=tacc["qp_iters"])


def main():
    port = np.array(s5.PORTS[E.PORT_NAME][0], float)
    P0 = s5.mesh(E.L_EXPOSED)
    pos0, nrm0, t0, n0 = s5.target_patch(0, 0, P0, lam=E.KAPPA)
    b0 = s5.search_pose(P0, port, E.DELTA, pos0, nrm0, t0, s5.access_dir(E.PORT_NAME),
                        s_range=(60, 240), polar_max=30.0, n_polar=6, n_az=16,
                        n_s=22, require_hard=True, kappa=E.KAPPA)
    if b0 is None:
        raise SystemExit("no admissible initial pose")
    u = s5.unit(np.asarray(b0["tip"], float) - port)
    x = np.array([float(np.degrees(np.arcsin(abs(u[2])))),
                  float(np.degrees(np.arctan2(u[1], u[0]))),
                  float(b0["s"]), float(b0["roll"]), E.L_EXPOSED])
    # warm-up: JIT / BLAS / page cache
    for k in range(5):
        one_step(x, port, -24.0 * k / 19.0)
    rows = []
    for k in range(REPS):
        dx = -24.0 * (k % 20) / 19.0
        r = one_step(x, port, dx)
        rows.append(r)
    arr = {k: np.array([r[k] for r in rows]) for k in
           ("grad", "qp", "verify", "end_to_end", "qp_to_end", "iters")}
    stats = {k: dict(p50=float(np.percentile(v, 50)),
                     p90=float(np.percentile(v, 90)),
                     p99=float(np.percentile(v, 99)),
                     mean=float(v.mean())) for k, v in arr.items()}
    out = dict(version="v5.0", reps=REPS, kappa=E.KAPPA, delta=E.DELTA,
               port=E.PORT_NAME, stats=stats, rows=rows,
               note="isolated single-process benchmark; e55 wall times may be inflated by co-running jobs")
    p = os.path.join(HERE, "results", "e58_v5_timing.json")
    json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote e58_v5_timing.json  reps=%d" % REPS)
    for k in ("grad", "qp", "verify", "end_to_end"):
        print("  %-12s p50 %.2f  p90 %.2f  p99 %.2f ms" %
              (k, stats[k]["p50"], stats[k]["p90"], stats[k]["p99"]))


if __name__ == "__main__":
    main()