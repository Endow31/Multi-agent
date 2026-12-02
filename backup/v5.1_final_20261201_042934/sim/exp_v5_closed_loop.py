# -*- coding: utf-8 -*-
"""E55: closed-loop constrained visual-servo QP on the v5 rigid-scope +
elastic-coupling model.

Decision vector (increments):
    d = [d_beta, d_az, d_s, d_roll, d_L]

Task residual (smooth everywhere, unlike the 0/1 FOV test):
    r1,r2  ROI-centre image coordinates (x_r/z, x_u/z) -> centred frame
    r3     incidence hinge  max(0, theta_c - 58 deg)/10
    r4     standoff error   (depth - 85)/40
    r5     exposure deficit max(0, 24 - L)/8

QP:  min_d ||W (r + J d)||^2 + lam ||D d||^2
     s.t. box: beta in [20,35], s in [60,240], L in [18,44],
               |d_roll| <= 25 deg, trust region on all DoF.
The true model then verifies the step (V, FOV coverage, incidence, clearance)
and backtracks if the linearisation overshot.  Timings are accumulated for
Jacobian, QP solve and verification separately.

Baselines
  B0 offline-best single fixed pose over the whole trajectory
  B1 fixed nominal pose (searched once at L=24, dx=0), never re-aimed
  B2 occlusion-only fixed scope (ramp L, keep the nominal pose)
  B2o occlusion-only with a free scope: re-solve the best admissible pose
      for every state after each pull (an oracle, not a causal controller)
  B3 serial "pull first, then aim"
  C  joint constrained QP with slow-layer pull seed (scope + pull together)
  C-local same QP without the slow-layer seed
"""
import json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
RES = os.path.join(HERE, "results")
import scene_v5 as s5
import metrics_v5 as m
import qp_admm

VSTAR = s5.VSTAR
DELTA = 30.0
KAPPA = float(os.environ.get("V5_KAPPA", "1.0"))
PORT_NAME = "U_mid"
NX = 5
BETA_MIN, BETA_MAX = 20.0, 35.0
S_MIN, S_MAX = 60.0, 240.0
L_MIN, L_MAX = 18.0, 44.0
DROLL_MAX = 25.0
L_EXPOSED = 24.0
D_TARGET = 85.0
THETA_SOFT = 58.0


def x_to_pose(x, port):
    beta, az, s, roll, L = x
    u = np.array([np.cos(np.deg2rad(beta)) * np.cos(np.deg2rad(az)),
                  np.cos(np.deg2rad(beta)) * np.sin(np.deg2rad(az)),
                  -np.sin(np.deg2rad(beta))])
    return port + s * u, float(roll), float(L)


def geometry(x, port, dx):
    """Return continuous geometry + a true-model evaluation."""
    C, roll, L = x_to_pose(x, port)
    if not (0.0 <= C[2] <= 85.0):
        return None
    # finite differences may step just outside the cached range; clamp so the
    # Jacobian is defined at the boundary instead of raising.
    L = float(np.clip(L, 0.0, 44.0))
    P = s5.mesh(L)
    pos, nrm, t, n = s5.target_patch(dx, 0, P, lam=KAPPA)
    ax = s5.roll_axis(s5.unit(C - port), DELTA, roll)
    if not s5.is_downward_bevel(s5.unit(C - port), DELTA, roll):
        return None
    right, up = m.look_at_frame(ax)
    d = t - C
    z = float(d @ ax)
    zs = max(z, 3.0)
    xr = float(d @ right); xu = float(d @ up)
    inc = float(np.clip((-s5.unit(d)) @ n, -1.0, 1.0))
    theta = float(np.degrees(np.arccos(inc)))
    return dict(P=P, pos=pos, nrm=nrm, t=t, n=n, C=C, roll=roll, L=L,
                axis=ax, z=z, xr=xr, xu=xu, theta=theta, theta_max=theta,
                depth=abs(z))


def residual(g):
    if g is None:
        return np.array([3.0, 3.0, 1.0, 1.0, 1.0])
    zs = max(g["z"], 3.0)
    return np.array([
        g["xr"] / zs / np.tan(np.deg2rad(s5.FOV_HALF)) / m.MARGIN,
        g["xu"] / zs / np.tan(np.deg2rad(s5.FOV_HALF)) / m.MARGIN,
        max(0.0, g["theta"] - THETA_SOFT) / 10.0,
        (g["depth"] - D_TARGET) / 40.0,
        max(0.0, L_EXPOSED - g["L"]) / 8.0,
    ])


def jacobian(x, port, dx, h, tacc):
    t0 = time.perf_counter()
    J = np.zeros((5, NX))
    for i in range(NX):
        xp = x.copy(); xm = x.copy()
        xp[i] += h[i]; xm[i] -= h[i]
        J[:, i] = (residual(geometry(xp, port, dx)) -
                   residual(geometry(xm, port, dx))) / (2.0 * h[i])
    tacc["grad"] += time.perf_counter() - t0
    return J


def true_eval(x, port, dx):
    C, roll, L = x_to_pose(x, port)
    if not (0.0 <= C[2] <= 85.0):
        return None
    L = float(np.clip(L, 0.0, 44.0))
    P = s5.mesh(L)
    pos, nrm, t, n = s5.target_patch(dx, 0, P, lam=KAPPA)
    ax = s5.roll_axis(s5.unit(C - port), DELTA, roll)
    if not s5.is_downward_bevel(s5.unit(C - port), DELTA, roll):
        return None
    cl = m.clearance_along_shaft(P, C, port)
    if cl <= 0:
        return None
    e = m.evaluate(P, C, port, DELTA, roll, pos, nrm, kappa=KAPPA)
    e["clearance"] = cl
    e["tip"] = C; e["axis"] = ax
    return e


def true_eval_timed(x, port, dx, tacc):
    """true_eval with its own timing, so the phases do not double count.

    The old loop timed the whole step and called it "verify"; because that
    window contains the Jacobian and the QP too, adding grad+qp+verify
    counted the same work twice (the report quoted 31.1 ms instead of the
    actual wall time).  Keeping a dedicated timer makes the decomposition
    ``step_total = grad + qp + verify + other`` honest.
    """
    t0 = time.perf_counter()
    out = true_eval(x, port, dx)
    tacc["verify"] += time.perf_counter() - t0
    return out


def qp_step(x, port, dx, tacc):
    h = np.array([0.5, 0.5, 2.0, 1.0, 1.0])
    J = jacobian(x, port, dx, h, tacc)
    r = residual(geometry(x, port, dx))
    W = np.diag([1.0, 1.0, 1.5, 0.5, 0.8])
    D = np.diag([1.0, 1.0, 0.05, 0.2, 0.5])
    lam = 0.08
    H = J.T @ W @ J + lam * D
    q = J.T @ W @ r
    # incremental box: trust region + hard physical limits
    lo = np.array([BETA_MIN - x[0], -18.0, S_MIN - x[2], -DROLL_MAX, L_MIN - x[4]])
    hi = np.array([BETA_MAX - x[0],  18.0, S_MAX - x[2],  DROLL_MAX, L_MAX - x[4]])
    A = np.vstack([np.eye(NX), -np.eye(NX)])
    ub = np.concatenate([hi, -lo])
    t0 = time.perf_counter()
    solver = qp_admm.ADMMQP(H, q, A, np.full(len(ub), -1e12), ub,
                            max_iter=1500, eps_abs=1e-7, eps_rel=1e-7,
                            adapt=True, stall=60)
    d = solver.solve(z0=np.zeros(NX))
    tacc["qp"] += time.perf_counter() - t0
    tacc["qp_iters"] += solver.iters
    return project_safe(x + d), float(np.linalg.norm(r)), J


def project_safe(x):
    x = np.array(x, float)
    x[0] = np.clip(x[0], BETA_MIN, BETA_MAX)
    x[2] = np.clip(x[2], S_MIN, S_MAX)
    x[4] = np.clip(x[4], L_MIN, L_MAX)
    return x


DX_END = -24.0


def coarse_L_seed(x, port, dx, tacc):
    """Slow-layer probe: a local QP cannot see an occlusion cliff ahead.
    Evaluate a few pull depths at the current pose and move L to the best one
    before the fast QP refines the remaining DoF.  This is the hierarchical
    "slow planning + fast QP" layer from the report, not a tuned trick."""
    best = (true_eval_timed(x, port, dx, tacc), x[4])
    cands = sorted({min(L_MAX, x[4] + d) for d in (4.0, 8.0, 12.0, 16.0)} | {L_MAX})
    t0 = time.perf_counter()
    for Lc in cands:
        xx = x.copy(); xx[4] = Lc
        e = true_eval_timed(xx, port, dx, tacc)
        if e is not None and (best[0] is None or e["V"] > best[0]["V"] + 0.01):
            best = (e, Lc)
    if best[0] is not None and best[1] != x[4]:
        x = x.copy(); x[4] = best[1]
    return x


def run(mode, nsteps=20, dx_end=None):
    dx_end = DX_END if dx_end is None else float(dx_end)
    port = np.array(s5.PORTS[PORT_NAME][0], float)
    u0 = s5.access_dir(PORT_NAME)
    az0 = s5.PORTS[PORT_NAME][2]
    P0 = s5.mesh(L_EXPOSED)
    pos0, nrm0, t0, n0 = s5.target_patch(0, 0, P0, lam=KAPPA)
    b0 = s5.search_pose(P0, port, DELTA, pos0, nrm0, t0, u0,
                        s_range=(60, 240), polar_max=30.0, n_polar=6,
                        n_az=16, n_s=22, require_hard=True, kappa=KAPPA)
    if b0 is None:
        raise RuntimeError("no admissible initial pose")
    u_init = s5.unit(np.asarray(b0["tip"], float) - port)
    x = np.array([float(np.degrees(np.arcsin(abs(u_init[2])))),
                  float(np.degrees(np.arctan2(u_init[1], u_init[0]))),
                  float(b0["s"]), float(b0["roll"]), L_EXPOSED])
    tacc = dict(grad=0.0, qp=0.0, verify=0.0, step=0.0, qp_iters=0, n=0)
    fixed = x.copy()
    if mode == "B0":
        best = None
        for b in np.linspace(23.0, 34.0, 5):
            for az in np.linspace(az0 - 15, az0 + 15, 7):
                for s in np.linspace(100, 220, 7):
                    for L in (24.0, 32.0, 40.0, 44.0):
                        for roll in (-180.0, -120.0, -60.0, 0.0, 60.0, 120.0):
                            xx = np.array([b, az, s, roll, L])
                            sc = 0.0
                            for k in range(nsteps):
                                e = true_eval(xx, port, dx_end * k / (nsteps - 1))
                                sc += 0.0 if e is None else float(e["V"])
                            sc /= nsteps
                            if best is None or sc > best[0]:
                                best = (sc, xx.copy())
        fixed = best[1]
        print("B0 offline best meanV %.3f x=%s" % (best[0], np.round(fixed, 2)), flush=True)
    rows = []
    oracle = fixed.copy()
    for k in range(nsteps):
        dx = dx_end * k / (nsteps - 1)
        t0 = time.perf_counter()
        if mode in ("B0", "B1"):
            e = true_eval_timed(fixed, port, dx, tacc)
        elif mode == "B2":
            fixed[4] = min(L_MAX, fixed[4] + 1.5)
            e = true_eval_timed(fixed, port, dx, tacc)
        elif mode == "B2o":
            fixed[4] = min(L_MAX, fixed[4] + 1.5)
            P = s5.mesh(fixed[4])
            pos, nrm, tt, _ = s5.target_patch(dx, 0, P, lam=KAPPA)
            bb = s5.search_pose(P, port, DELTA, pos, nrm, tt, u0,
                                s_range=(60, 240), polar_max=30.0, n_polar=6,
                                n_az=16, n_s=22, require_hard=False, kappa=KAPPA)
            if bb is not None:
                uu = s5.unit(np.asarray(bb["tip"], float) - port)
                oracle[:] = [float(np.degrees(np.arcsin(abs(uu[2])))),
                             float(np.degrees(np.arctan2(uu[1], uu[0]))),
                             float(bb["s"]), float(bb["roll"]), fixed[4]]
            e = true_eval_timed(oracle, port, dx, tacc)
        elif mode == "B3":
            if k <= nsteps // 2:
                x[4] = min(L_MAX, x[4] + 5.0)
            else:
                x, _, _ = qp_step(x, port, dx, tacc)
            e = true_eval_timed(x, port, dx, tacc)
        else:
            if mode == "C":
                x = coarse_L_seed(x, port, dx, tacc)
            x_try, rnorm, J = qp_step(x, port, dx, tacc)
            e = true_eval_timed(x_try, port, dx, tacc)
            e_old = true_eval_timed(x, port, dx, tacc)
            # verify + backtrack on the *true* V
            best_x, best_e = x_try, e
            for scale in (1.0, 0.6, 0.3, 0.1):
                xx = x + scale * (x_try - x)
                xx = project_safe(xx)
                ee = true_eval_timed(xx, port, dx, tacc)
                if ee is not None and (best_e is None or ee["V"] > best_e["V"]):
                    best_x, best_e = xx, ee
            if best_e is not None and (e_old is None or best_e["V"] >= e_old["V"] - 0.01):
                x, e = best_x, best_e
            else:
                e = e_old
        tacc["step"] += time.perf_counter() - t0
        tacc["n"] += 1
        x_used = fixed if mode in ("B0", "B1", "B2") else (oracle if mode == "B2o" else x)
        rows.append(dict(k=k, dx=float(dx), x=[float(v) for v in x_used],
                         exposed=None if e is None else float(e.get("exposed", float("nan"))),
                         V=None if e is None else float(e["V"]),
                         hard=bool(False if e is None else e["usable_hard"]),
                         theta=None if e is None else e["theta"],
                         alpha=None if e is None else float(e["alpha"]),
                         depth=None if e is None else float(e["depth"]),
                         L=float(x_used[4]), roll=float(x_used[3]),
                         clearance=None if e is None else float(e["clearance"])))
        if k % 5 == 0:
            print("  %s step %2d V=%s L=%.1f (%.2f s)" %
                  (mode, k, "NA" if e is None else "%.2f" % e["V"], x_used[4],
                   tacc["step"]), flush=True)
    vs = np.array([r["V"] if r["V"] is not None else 0.0 for r in rows])
    hards = np.array([1.0 if r["hard"] else 0.0 for r in rows])
    return dict(rows=rows, succ=float(hards.mean()), meanV=float(vs.mean()),
                Lend=float(rows[-1]["L"]),
                churn=float(sum(abs(rows[i]["L"] - rows[i - 1]["L"]) for i in range(1, len(rows)))),
                timing={k: float(v) for k, v in tacc.items() if k != "qp_iters"},
                qp_iters=int(tacc["qp_iters"]))


def main():
    t0 = time.time(); out = {}
    for mode in ("B0", "B1", "B2", "B2o", "B3", "C", "C-local"):
        print("running", mode, flush=True)
        out[mode] = run(mode)
        print("%-3s succ %5.1f%% meanV %.3f Lend %.1f churn %.1f"
              % (mode, 100 * out[mode]["succ"], out[mode]["meanV"],
                 out[mode]["Lend"], out[mode]["churn"]), flush=True)
    json.dump(dict(version="v5.1", Vstar=VSTAR, delta=DELTA, kappa=KAPPA,
                   port=PORT_NAME, port_xyz=s5.PORTS[PORT_NAME][0],
                   dx_end=DX_END, nsteps=20, results=out, wall_sec=float(time.time()-t0)),
              open(os.path.join(RES, "e55_v5_closed_loop%s.json" %
                                ("" if abs(KAPPA-1.0) < 1e-9 else "_k0")), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("wrote e55_v5_closed_loop%s.json" % ("" if abs(KAPPA-1.0) < 1e-9 else "_k0"))


if __name__ == "__main__":
    main()
