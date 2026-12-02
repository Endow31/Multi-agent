# -*- coding: utf-8 -*-
"""E68: non-convex / zero-gradient challenge for the v6.1 slow layer.

Motivation
----------
The fair e64 protocol shows that on a benign single trajectory C does not beat
C-local.  A fair test of a slow layer must therefore include a state where the
local QP provably stalls.  We use a REAL state of the same v6 scene (no new
physics):

    kappa=1, psi=70 deg, rho=16 mm, scope at the nominal pose.

At this state the ROI is fully exposed (geom_exposed=1.0) yet the local QP
converges to V~0.714 and stays there for 6 iterations -- a shallow plateau whose
gradient is below the trust-region scale.  At psi>=80 deg the same controller
escapes unaided.  The question is whether a slow-layer reference seed can pull
the psi=70 state out of that plateau.

Arms (identical initial state, identical action authority, identical success
gate as e64):
    C-local   no slow seed, local QP only, 12 iterations;
    C-slow    slow-layer seed from slow_plan_v6, then the same local QP;
    B2o       scope-only per-state oracle (upper bound on scope-only re-aim);
    B-reset   detect the plateau (no V gain for 3 steps), then re-seed from the
              slow plan and continue -- a realistic "stuck -> replan" policy.

Honesty rule: if C-slow does not exceed C-local, that is reported as a negative
result and written into the red lines.  No tuning is applied after seeing the
outcome.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
RES = os.path.join(HERE, "results")
import scene_v6 as s6
import exp_v6_closed_loop as cl
import fast_search_v6 as fs
import slow_plan_v6 as sp

PSI_TRAP = 70.0
RHO_TRAP = 16.0
NITER = 12
STALL_N = 3


def _seed_from_plan(port, kappa):
    t0 = time.perf_counter()
    x, info = sp.plan(port, s6.DELTAS[1], kappa,
                      n_proc=int(os.environ.get("V61_SLOW_PROCS", "12")))
    return x, info, time.perf_counter() - t0


def _iterate(x0, port, kappa, seed=None, niter=NITER, replan=False):
    """Run the local QP loop, optionally starting from / re-seeding with a plan."""
    x = np.asarray(x0, float).copy()
    psi = float(x[4])
    rows = []
    best_v = -1.0
    stall = 0
    replans = 0
    plan_sec = 0.0
    if seed is not None:
        x = cl.project(np.asarray(seed, float).copy())
        x[4] = psi
    for k in range(int(niter)):
        xt, _, _ = cl.qp_step(x, port, kappa,
                              dict(grad=0.0, qp=0.0, verify=0.0, prep=0.0,
                                   step=0.0, n=0, qp_iters=0))
        xt[4] = psi
        e_try = cl.true_eval(xt, port, kappa)
        e_old = cl.true_eval(x, port, kappa)
        best_x, best_e = xt, e_try
        for scale in (1.0, 0.6, 0.3, 0.1):
            xx = x + scale * (xt - x)
            xx[4] = psi
            xx = cl.project(xx)
            ee = cl.true_eval(xx, port, kappa)
            if cl._rank(ee) > cl._rank(best_e):
                best_x, best_e = xx, ee
        if cl._rank(best_e) > cl._rank(e_old):
            x, e = best_x, best_e
        else:
            e = e_old
        v = 0.0 if e is None else float(e["V"])
        if v > best_v + 1e-4:
            best_v = v
            stall = 0
        else:
            stall += 1
        if replan and stall >= STALL_N and not (e is not None and e["usable_hard"]):
            sx, sinfo, ssec = _seed_from_plan(port, kappa)
            plan_sec += ssec
            replans += 1
            if sx is not None:
                xx = cl.project(np.asarray(sx, float).copy())
                xx[4] = psi
                ee = cl.true_eval(xx, port, kappa)
                if cl._rank(ee) > cl._rank(e):
                    x, e = xx, ee
                    best_v = float(e["V"])
            stall = 0
        rows.append(dict(k=k, x=[float(v) for v in x],
                         V=None if e is None else float(e["V"]),
                         success=bool(e is not None and e["geom_exposed"] >= 0.90
                                      and e["usable_hard"]),
                         hard=bool(e is not None and e["usable_hard"]),
                         geom_exposed=None if e is None else float(e["geom_exposed"]),
                         beta=None if e is None else float(e["beta"]),
                         theta=None if e is None else e["theta"],
                         stall=int(stall)))
    return rows, dict(plan_sec=plan_sec, replans=replans)


def main():
    t_all = time.time()
    port = np.asarray(s6.PORTS["U_mid"][0], float)
    x0 = np.array([22.0, 180.0, 190.0, 0.0, PSI_TRAP, RHO_TRAP])
    out = dict(version="v6.1", port="U_mid", delta=s6.DELTAS[1],
               kappa=1.0, psi=PSI_TRAP, rho=RHO_TRAP, niter=NITER,
               initial=[float(v) for v in x0],
               arms={})
    e0 = cl.true_eval(x0, port, 1.0)
    out["initial_eval"] = dict(V=float(e0["V"]), hard=bool(e0["usable_hard"]),
                               geom_exposed=float(e0["geom_exposed"]))

    # Slow plan once (also gives the reference seed for C-slow/B-reset).
    seed, sinfo, ssec = _seed_from_plan(port, 1.0)
    out["slow_plan"] = dict(sec=float(ssec), feasible=bool(seed is not None),
                            info=sinfo,
                            x=None if seed is None else [float(v) for v in seed])

    # C-local: no seed
    rows, meta = _iterate(x0, port, 1.0, seed=None, niter=NITER, replan=False)
    out["arms"]["C-local"] = dict(rows=rows,
                                  final_V=float(rows[-1]["V"] or 0.0),
                                  success=bool(rows[-1]["success"]),
                                  **meta)
    # C-slow: seeded once
    rows, meta = _iterate(x0, port, 1.0, seed=seed, niter=NITER, replan=False)
    out["arms"]["C-slow"] = dict(rows=rows,
                                 final_V=float(rows[-1]["V"] or 0.0),
                                 success=bool(rows[-1]["success"]),
                                 **dict(meta, plan_sec=float(ssec)))
    # B-reset: detect stall, then replan
    rows, meta = _iterate(x0, port, 1.0, seed=None, niter=NITER, replan=True)
    out["arms"]["B-reset"] = dict(rows=rows,
                                  final_V=float(rows[-1]["V"] or 0.0),
                                  success=bool(rows[-1]["success"]), **meta)
    # B2o: scope-only per-state oracle at this very state
    bb = fs.fast_search_pose(port, s6.DELTAS[1], PSI_TRAP, RHO_TRAP,
                             kappa=1.0, require_hard=False, exact_cap=None,
                             polar_max=28.0, n_polar=7, n_az=20, n_s=22)
    xo = x0.copy()
    if bb is not None:
        xo = cl._apply_scope(xo, bb)
    eo = cl.true_eval(xo, port, 1.0)
    out["arms"]["B2o"] = dict(final_V=float(eo["V"]),
                              success=bool(eo["geom_exposed"] >= 0.90
                                           and eo["usable_hard"]),
                              beta=float(eo["beta"]),
                              theta=None if eo["theta"] is None else float(eo["theta"]))
    out["rescued"] = bool(out["arms"]["C-slow"]["success"]
                          and not out["arms"]["C-local"]["success"])
    out["wall_sec"] = float(time.time() - t_all)
    json.dump(out, open(os.path.join(RES, "e68_v6_nonconvex.json"), "w",
                        encoding="utf-8"), ensure_ascii=False, indent=1)
    for name in ("C-local", "C-slow", "B-reset", "B2o"):
        a = out["arms"][name]
        print("%-8s success=%s finalV=%.3f" %
              (name, a["success"], a["final_V"]), flush=True)
    print("rescued:", out["rescued"], "slow plan %.2f s" % ssec)
    print("wrote e68_v6_nonconvex.json")


if __name__ == "__main__":
    main()
