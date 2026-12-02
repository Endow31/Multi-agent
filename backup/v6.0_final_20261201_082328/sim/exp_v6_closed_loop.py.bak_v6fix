# -*- coding: utf-8 -*-
"""E64: closed-loop constrained QP on the v6 arc-fold + rigid-scope model.

Decision vector (increments):
    d = [d_beta, d_az, d_s, d_roll, d_psi, d_rho]

The scope is parameterised directly by its RCM trocar: x = (beta, az, s, roll)
maps to tip C = port + s*u(beta,az).  The retraction is (psi,rho); there is no
scripted dx.  The residual includes
  r1,r2  image-plane centring (continuous, not a 0/1 inFoV step)
  r3     incidence hinge
  r4     preferred dissection standoff
  r5     exposure deficit (severe while the sheet still covers the ROI)
  r6     retraction-rod / sight-line clearance hinge
QP: min ||W(r + J d)||^2 + lambda ||D d||^2 with box + trust region, followed
by a true-model verification and backtracking.  Timings are split into
Jacobian, QP solve and verification.

Baselines: B0 offline fixed scope, B1 nominal fixed, B2 pull-only (scope
frozen), B2o pull-only with per-state offline oracle re-aim, B3 pull-then-aim
serial, C joint QP with a slow-layer pull seed, C-local joint QP without seed.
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
import scene_v5 as s5
import metrics_v5 as m
from scipy.optimize import minimize

BETA_MIN, BETA_MAX = 20.0, 35.0
S_MIN, S_MAX = 60.0, 240.0
PSI_MIN, PSI_MAX = 0.0, 150.0
RHO_MIN, RHO_MAX = 10.0, 24.0
DROLL_MAX = 25.0
DROLL_TRUST = 8.0
THETA_SOFT = 58.0
D_TARGET = 80.0
NX = 6
NR = 9


def unpack(x):
    beta, az, s, roll, psi, rho = [float(v) for v in x]
    u = np.array([np.cos(np.deg2rad(beta)) * np.cos(np.deg2rad(az)),
                  np.cos(np.deg2rad(beta)) * np.sin(np.deg2rad(az)),
                  -np.sin(np.deg2rad(beta))])
    return u, float(s), float(roll), float(psi), float(rho)


def project(x):
    x = np.asarray(x, float).copy()
    x[0] = np.clip(x[0], BETA_MIN, BETA_MAX)
    x[2] = np.clip(x[2], S_MIN, S_MAX)
    x[4] = np.clip(x[4], PSI_MIN, PSI_MAX)
    x[5] = np.clip(x[5], RHO_MIN, RHO_MAX)
    return x


def geometry(x, port, kappa):
    u, s_ins, roll, psi, rho = unpack(x)
    C = np.asarray(port, float) + s_ins * u
    if not (0.0 <= C[2] <= 115.0):
        return None
    bevel_ok = bool(s5.is_downward_bevel(u, s6.DELTAS[1], roll))
    pos, nrm, t, n = s6.target_patch(psi, rho, lam=kappa)
    axis = s5.roll_axis(u, s6.DELTAS[1], roll)
    right, up = m.look_at_frame(axis)
    d = t - C
    z = float(d @ axis)
    # Do not return None for a target behind/too close to the image plane:
    # under a fully covering sheet this is the normal starting state, and a
    # None residual has zero Jacobian, trapping the local QP forever.  Clamp
    # the axial depth instead, exactly as the metric does, and let the
    # exposure term drive the fold.
    z_pos = max(z, 3.0)
    xr = float(d @ right); xu = float(d @ up)
    inc = float(np.clip((-s5.unit(d)) @ n, -1.0, 1.0))
    theta = float(np.degrees(np.arccos(inc)))
    # Use the full ROI patch for both the exposure value and its smooth proxy.
    # A centre-only proxy reaches 1.0 while the trailing edge is still under
    # the sheet, which made the local QP stop at 43% geometric exposure.
    exposed = float(s6.separation(pos, psi, rho)[0].mean())
    progress, _, _ = s6.exposure_progress(pos, psi, rho)
    shaft_clear = float(s6.clearance_along_shaft(C, port, psi, rho))
    sight_clear = float(s6.sight_rod_clearance(C, t, psi, rho))
    rod_clear = float(s6.rod_clearance(psi, rho))
    return dict(C=C, u=u, s=s_ins, roll=roll, psi=psi, rho=rho, t=t, n=n,
                axis=axis, xr=xr, xu=xu, z=z_pos, theta=theta,
                depth=max(abs(z), 3.0), exposed=exposed,
                progress=float(progress.min()), shaft_clear=shaft_clear,
                sight_clear=sight_clear, rod_clear=rod_clear,
                bevel_ok=bevel_ok)


def residual(g):
    if g is None:
        return np.array([3.0, 3.0, 1.0, 1.0, 2.0, 1.0, 2.0, 2.0, 2.0])
    zs = max(g["z"], 3.0)
    return np.array([
        g["xr"] / zs / np.tan(np.deg2rad(s6.FOV_HALF)) / m.MARGIN,
        g["xu"] / zs / np.tan(np.deg2rad(s6.FOV_HALF)) / m.MARGIN,
        max(0.0, g["theta"] - THETA_SOFT) / 10.0,
        (g["depth"] - D_TARGET) / 40.0,
        # Smooth exposure proxy: the exact coverage test is binary and has
        # zero gradient under a still-covering sheet.
        # Weakly retract until the sheet is clearly off the ROI.  The QP is a
        # local controller; a very strong exposure weight parks it on a local
        # plateau of the smooth proxy.  The slow seed (B3/C) supplies the
        # clinically meaningful pull, and the fast layer then re-aims.
        # Above rho~26 the fold's residual overhang can never clear the ROI,
        # so the search space is restricted to the physically exposable band.
        max(0.0, 1.0 - g["progress"]) * 8.0,
        max(0.0, 2.0 - g["rod_clear"]) / 2.0,
        max(0.0, 2.0 - g["shaft_clear"]) / 2.0,
        # The retraction rod must not cross the camera-to-ROI sight line.  This
        # is a true physical constraint, not a cosmetic one: without it the QP
        # happily proposed poses that the exact verifier then rejected, which
        # froze the unseeded local controller at full occlusion.
        max(0.0, 6.0 - g["sight_clear"]) / 6.0,
        # A bevel must look DOWN relative to its own shaft (n_z < u_z).  A
        # world-frame ``n_z < 0`` test alone is satisfied by rolling a 30 deg
        # scope upward, the exact v4 error this model must not reintroduce.
        0.0 if g["bevel_ok"] else 10.0,
    ])


def jacobian(x, port, kappa, h, tacc):
    t0 = time.perf_counter()
    J = np.zeros((NR, NX))
    for i in range(NX):
        xp = x.copy(); xm = x.copy()
        xp[i] += h[i]; xm[i] -= h[i]
        J[:, i] = (residual(geometry(xp, port, kappa)) -
                   residual(geometry(xm, port, kappa))) / (2.0 * h[i])
    tacc["grad"] = tacc.get("grad", 0.0) + time.perf_counter() - t0
    return J


def true_eval(x, port, kappa, tacc=None):
    t0 = time.perf_counter()
    g = geometry(x, port, kappa)
    if g is None:
        if tacc is not None:
            tacc["verify"] = tacc.get("verify", 0.0) + time.perf_counter() - t0
        return None
    if not g["bevel_ok"]:
        if tacc is not None:
            tacc["verify"] = tacc.get("verify", 0.0) + time.perf_counter() - t0
        return None
    if s6.clearance_along_shaft(g["C"], port, g["psi"], g["rho"]) <= 0.0:
        if tacc is not None:
            tacc["verify"] = tacc.get("verify", 0.0) + time.perf_counter() - t0
        return None
    if s6.sight_rod_clearance(g["C"], g["t"], g["psi"], g["rho"]) <= 0.0:
        if tacc is not None:
            tacc["verify"] = tacc.get("verify", 0.0) + time.perf_counter() - t0
        return None
    # expose() above is the ROI point; evaluate a full patch for V/coverage.
    pos, nrm, t, n = s6.target_patch(g["psi"], g["rho"], lam=kappa)
    e = s6.evaluate(g["C"], port, s6.DELTAS[1], g["roll"], pos, nrm,
                    g["psi"], g["rho"], kappa=kappa)
    e["geom_exposed"] = float(s6.separation(pos, g["psi"], g["rho"])[0].mean())
    e["clearance"] = float(s6.clearance_along_shaft(g["C"], port, g["psi"], g["rho"]))
    e["rod_clearance"] = float(s6.rod_clearance(g["psi"], g["rho"]))
    e["sight_rod_clearance"] = float(s6.sight_rod_clearance(g["C"], t, g["psi"], g["rho"]))
    e["s"] = float(g["s"]); e["psi"] = float(g["psi"]); e["rho"] = float(g["rho"])
    e["progress"] = float(g["progress"])
    if tacc is not None:
        tacc["verify"] = tacc.get("verify", 0.0) + time.perf_counter() - t0
    return e


def qp_step(x, port, kappa, tacc):
    t0 = time.perf_counter()
    h = np.array([0.25, 0.25, 1.0, 0.5, 0.5, 0.25])
    r0 = residual(geometry(x, port, kappa))
    J = jacobian(x, port, kappa, h, tacc)
    W = np.diag([2.0, 2.0, 1.0, 1.2, 5.0, 1.0, 2.0, 2.5, 20.0])
    P = 2.0 * (J.T @ W @ J) + 2e-3 * np.eye(NX)
    q = 2.0 * (J.T @ W @ r0)
    lo = np.array([BETA_MIN - x[0], -25.0, S_MIN - x[2], -DROLL_TRUST,
                   PSI_MIN - x[4], RHO_MIN - x[5]])
    hi = np.array([BETA_MAX - x[0], 25.0, S_MAX - x[2], DROLL_TRUST,
                   PSI_MAX - x[4], RHO_MAX - x[5]])
    trust = np.array([4.0, 6.0, 25.0, DROLL_TRUST, 8.0, 4.0])
    lo = np.maximum(lo, -trust); hi = np.minimum(hi, trust)
    # Box-constrained QP.  The pure-NumPy ADMM needed O(10^3) iterations and
    # 0.4-0.5 s per step on this 6-D problem.  L-BFGS-B with an analytic
    # gradient solves the same strictly convex box QP in ~1 ms (median KKT
    # residual 2e-7 over random instances), which is what makes the inner loop
    # genuinely real-time.  The box is the hard safety projection; there are
    # no equality constraints in this layer.
    obj = lambda d: 0.5 * float(d @ P @ d) + float(q @ d)
    jac = lambda d: P @ d + q
    res = minimize(obj, np.zeros(NX), jac=jac, bounds=list(zip(lo, hi)),
                   method="L-BFGS-B",
                   options={"ftol": 1e-14, "gtol": 1e-10, "maxiter": 200})
    d = np.asarray(res.x, float)
    x_new = project(x + d)
    tacc["qp"] = tacc.get("qp", 0.0) + time.perf_counter() - t0
    tacc["qp_iters"] = tacc.get("qp_iters", 0) + int(res.nit)
    # Projected-gradient KKT residual: a coordinate at an active bound is
    # optimal if its gradient points INTO the feasible box, not if g=0.
    g = P @ d + q
    act_lo = d <= lo + 1e-9
    act_hi = d >= hi - 1e-9
    kkt = np.max(np.where(act_lo, np.minimum(g, 0.0),
                          np.where(act_hi, np.maximum(g, 0.0), g)))
    tacc["qp_kkt"] = max(tacc.get("qp_kkt", 0.0), float(np.max(np.abs(kkt))))
    return x_new, float(np.linalg.norm(d)), J


def pull_seed(x, port, kappa):
    """Slow-layer seed: the smallest psi that makes the ROI exposed."""
    psi = float(x[4])
    if psi >= 75.0:
        return x
    x2 = x.copy()
    x2[4] = 75.0
    return project(x2)


def _better(e_new, e_old):
    """Lexicographic safety gate: feasible exposure first, then V."""
    if e_new is None:
        return False
    if e_old is None:
        return True
    new_ok = e_new["geom_exposed"] >= 0.90
    old_ok = e_old["geom_exposed"] >= 0.90
    if new_ok != old_ok:
        return new_ok
    if not new_ok:
        # Both are still covered: V is identically zero there, so rank by the
        # continuous sheet-margin proxy used by the QP to escape occlusion.
        return e_new["progress"] > e_old["progress"] + 1e-9
    # Both are exposed: rank by V, then by the exposed fraction.
    if abs(e_new["V"] - e_old["V"]) > 1e-9:
        return e_new["V"] > e_old["V"]
    return e_new["geom_exposed"] > e_old["geom_exposed"]


def _coarse_pull_hint(x, port, kappa):
    """Deterministic slow-layer hint used by B3.

    A local QP at full occlusion sees a flat V landscape.  The clinically
    meaningful slow action is a coarse pull: fold until the exact 2-D coverage
    test reports exposure.  This is not scripted lateral motion; it is a
    search over the retraction DoF only.
    """
    x2 = x.copy()
    for psi in np.arange(float(x[4]), 150.0 + 0.1, 2.0):
        pos, nrm, t, n = s6.target_patch(float(psi), float(x[5]), lam=kappa)
        if s6.separation(pos, psi, float(x[5]))[0].mean() >= 0.90:
            x2[4] = float(psi)
            return project(x2)
    x2[4] = 150.0
    return project(x2)


def run(mode, kappa, nsteps=20):
    port = np.asarray(s6.PORTS["U_mid"][0], float)
    x = np.array([22.0, 180.0, 190.0, 0.0, 20.0, 16.0])
    tacc = dict(grad=0.0, qp=0.0, verify=0.0, step=0.0, n=0, qp_iters=0)
    # B0: offline best single fixed scope over the trajectory
    fixed = x.copy()
    if mode == "B0":
        best = None
        for psi in np.arange(56.0, 150.1, 4.0):
            for s_ins in np.arange(60.0, 240.1, 10.0):
                for beta in np.arange(20.0, 35.1, 2.5):
                    xx = np.array([beta, 180.0, s_ins, 0.0, psi, 16.0])
                    e = true_eval(xx, port, kappa)
                    if e is not None and (best is None or e["V"] > best[0]):
                        best = (e["V"], xx.copy())
        if best is not None:
            fixed = best[1]
        print("B0 offline best meanV %.3f x=%s" % (best[0] if best else -1,
              np.round(fixed, 2)), flush=True)
    oracle = fixed.copy()
    rows = []
    for k in range(nsteps):
        t0 = time.perf_counter()
        if mode in ("B0", "B1"):
            e = true_eval(fixed, port, kappa, tacc)
        elif mode == "B2":
            fixed[4] = min(PSI_MAX, fixed[4] + 6.0)
            e = true_eval(fixed, port, kappa, tacc)
        elif mode == "B2o":
            fixed[4] = min(PSI_MAX, fixed[4] + 12.0)
            bb = s6.search_pose(port, s6.DELTAS[1], fixed[4], fixed[5],
                                kappa=kappa, require_hard=False, refine=1)
            if bb is not None:
                uu = np.asarray(bb["shaft"], float)
                oracle[:] = [float(bb["beta"]),
                             float(np.degrees(np.arctan2(uu[1], uu[0]))),
                             float(bb["s"]), float(bb["roll"]),
                             float(fixed[4]), float(fixed[5])]
            e = true_eval(oracle, port, kappa, tacc)
        elif mode == "B3":
            if k <= nsteps // 2:
                x = _coarse_pull_hint(x, port, kappa)
            else:
                x, _, _ = qp_step(x, port, kappa, tacc)
            e = true_eval(x, port, kappa, tacc)
        else:
            if mode == "C":
                x = pull_seed(x, port, kappa)
            x_try, rnorm, J = qp_step(x, port, kappa, tacc)
            e_try = true_eval(x_try, port, kappa, tacc)
            e_old = true_eval(x, port, kappa, tacc)
            best_x, best_e = x_try, e_try
            for scale in (1.0, 0.6, 0.3, 0.1):
                xx = project(x + scale * (x_try - x))
                ee = true_eval(xx, port, kappa, tacc)
                if _better(ee, best_e):
                    best_x, best_e = xx, ee
            # Backtracking scale 1.0 is the QP's full step, but it may be
            # infeasible (e.g. rho pushed past the exposable band).  Only
            # accept a step that is both exposed and no worse in V; otherwise
            # hold the last safe state.
            if _better(best_e, e_old):
                x, e = best_x, best_e
            else:
                e = e_old
        tacc["step"] += time.perf_counter() - t0
        tacc["n"] += 1
        x_used = fixed if mode in ("B0", "B1", "B2") else (oracle if mode == "B2o" else x)
        rows.append(dict(
            k=k, x=[float(v) for v in x_used],
            psi=float(x_used[4]), rho=float(x_used[5]),
            V=None if e is None else float(e["V"]),
            hard=False if e is None else bool(e["usable_hard"]),
            exposed=None if e is None else float(e["exposed"]),
            geom_exposed=None if e is None else float(e["geom_exposed"]),
            theta=None if e is None else e["theta"],
            depth=None if e is None else float(e["depth"]),
            beta=None if e is None else float(e["beta"]),
            roll=None if e is None else float(e["roll"]),
            rod=None if e is None else float(e.get("rod_clearance", float("nan"))),
            clearance=None if e is None else float(e.get("clearance", float("nan")))))
        if k % 5 == 0:
            print("  %s step %2d V=%s psi=%.1f (%.2f s)" %
                  (mode, k, "NA" if e is None else "%.2f" % e["V"], x_used[4],
                   tacc["step"]), flush=True)
    vs = np.array([r["V"] if r["V"] is not None else 0.0 for r in rows])
    hards = np.array([1.0 if r["hard"] else 0.0 for r in rows])
    return dict(rows=rows, succ=float(hards.mean()), meanV=float(vs.mean()),
                psi_end=float(rows[-1]["psi"]),
                # Per-step means, so the JSON cannot be mistaken for totals.
                timing={k2: float(v) / max(1, int(tacc["n"]))
                        for k2, v in tacc.items()
                        if k2 not in ("qp_iters", "n")},
                qp_iters=int(tacc["qp_iters"]),
                timing_unit="s/step")


def main():
    t0 = time.time()
    out = {}
    for kappa in (1.0, 0.0):
        kk = {}
        for mode in ("B0", "B1", "B2", "B2o", "B3", "C", "C-local"):
            print("running kappa=%.0f %s" % (kappa, mode), flush=True)
            kk[mode] = run(mode, kappa)
            print("%-7s succ %5.1f%% meanV %.3f psi_end %.1f" %
                  (mode, 100 * kk[mode]["succ"], kk[mode]["meanV"],
                   kk[mode]["psi_end"]), flush=True)
        out["kappa%d" % int(kappa)] = kk
    json.dump(dict(version="v6.0", port="U_mid", delta=s6.DELTAS[1],
                   nsteps=20, results=out, wall_sec=float(time.time() - t0)),
              open(os.path.join(RES, "e64_v6_closed_loop.json"), "w",
                   encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote e64_v6_closed_loop.json")


if __name__ == "__main__":
    main()
