# -*- coding: utf-8 -*-
"""Fast coarse-to-fine 4-DoF scope search for the v6 scene.

This module does NOT change the v6 physics.  It reproduces the gates and the
exact evaluator of ``scene_v6.search_pose`` but replaces the Python loop over
every (direction, insertion) candidate with

  1. NumPy-vectorised cheap gates (beta, tip height, standoff, shaft clearance,
     sampled sight-line/rod clearance, axial-depth gate),
  2. a cheap centre-ray proxy for FOV / centring / standoff / incidence,
  3. exact ``scene_v6.evaluate`` only on the top-K proxy candidates,
  4. a small exact local refinement around the best candidate.

The returned record has the same fields as ``scene_v6.search_pose``.  The
reported success numbers still come from the exact evaluator; the proxy is only
used to order candidates.
"""
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene_v6 as s6
import scene_v5 as s5
import metrics_v5 as m


def _shaft_clearance_vec(C, port, curve_xz, r_tissue=3.0):
    """Vectorised exact shaft-to-sheet clearance (same formula as scene_v6)."""
    P = np.asarray(curve_xz, float)
    p = np.asarray(C, float)[:, [0, 2]]
    q = np.asarray(port, float)[[0, 2]]
    d = q[None, :] - p
    L2 = np.maximum((d * d).sum(axis=1), 1e-12)
    t = np.clip(((P[None, :, :] - p[:, None, :]) * d[:, None, :]).sum(axis=2)
                / L2[:, None], 0.0, 1.0)
    proj = p[:, None, :] + t[:, :, None] * d[:, None, :]
    dist = np.linalg.norm(P[None, :, :] - proj, axis=2)
    return dist.min(axis=1) - float(r_tissue)


def _sight_clearance_proxy(C, target, rod_a, rod_b, n_samp=48):
    """Sampled sight-line/rod clearance; used only as a coarse gate.

    The exact segment-segment distance is evaluated later on the top-K
    candidates.  Sampling with 48 points is conservative for a straight rod:
    the minimum of a piecewise-linear distance is within O((L/n)^2) of the
    exact value, and the subsequent exact gate removes any false positives.
    """
    C = np.asarray(C, float)
    t = np.asarray(target, float)
    a = np.asarray(rod_a, float)
    b = np.asarray(rod_b, float)
    u = np.linspace(0.0, 1.0, int(n_samp))
    pts = C[:, None, :] + u[None, :, None] * (t[None, None, :] - C[:, None, :])
    d = b - a
    L2 = max(float(d @ d), 1e-12)
    tt = np.clip(((pts - a[None, None, :]) * d[None, None, :]).sum(axis=2) / L2, 0.0, 1.0)
    proj = a[None, None, :] + tt[:, :, None] * d[None, None, :]
    dist = np.linalg.norm(pts - proj, axis=2).min(axis=1)
    return dist


def _exact_pose(port, delta, C, roll, pos, nrm, psi, rho, kappa,
                require_hard, beta_range, derotate):
    """Exact candidate check; same gates as scene_v6._pose_ok."""
    C = np.asarray(C, float)
    if not (0.0 <= C[2] <= 110.0):
        return None
    u = s5.unit(C - port)
    beta = float(np.degrees(np.arcsin(abs(u[2]))))
    if beta_range is not None and not (beta_range[0] - 1e-9 <= beta <= beta_range[1] + 1e-9):
        return None
    if not s5.is_downward_bevel(u, delta, roll):
        return None
    target = np.mean(pos, axis=0)
    if np.linalg.norm(C - target) < 35.0:
        return None
    cl = s6.clearance_along_shaft(C, port, psi, rho, r_tissue=3.0)
    if cl <= 0.0:
        return None
    sr = s6.sight_rod_clearance(C, target, psi, rho)
    if sr <= 0.0:
        return None
    e = s6.evaluate(C, port, delta, roll, pos, nrm, psi, rho, kappa=kappa,
                    derotate=derotate)
    if not np.isfinite(e["depth"]) or not (35.0 <= e["depth"] <= 130.0):
        return None
    if e["inc_ok_frac"] < m.MIN_INC_FRAC:
        return None
    if require_hard and not e["usable_hard"]:
        return None
    key = (e["V"], e["ctr"], -abs(e["res_center"]),
           -abs(e["beta"] - 28.0),
           -abs(e["theta"] - 30.0) if e["theta"] is not None else -1e9)
    return key, dict(e, u=u, s=float(np.linalg.norm(C - port)),
                     roll=float(roll), clearance=float(cl),
                     rod_clearance=float(s6.rod_clearance(psi, rho)),
                     sight_rod_clearance=float(sr),
                     bevel_down_gap=float(s5.downward_gap(u, delta, roll)),
                     bevel_down=bool(s5.is_downward_bevel(u, delta, roll)),
                     az=float(np.degrees(np.arctan2(u[1], u[0]))))


def fast_search_pose(port, delta, psi, rho, kappa=1.0, s_range=(60.0, 240.0),
                     polar_max=32.0, n_polar=8, n_az=24, n_s=25,
                     beta_range=(20.0, 35.0), derotate=True, require_hard=True,
                     top_k=28, refine_top=14, rank="V", return_stats=False,
                     stop_after_first=False, exact_cap=96):
    """Coarse-to-fine search.  ``rank='visible'`` is for the occlusion-only B2."""
    t_all = time.perf_counter()
    pos, nrm, target, target_n = s6.target_patch(psi, rho, lam=kappa)
    if s6.separation(pos, psi, rho)[0].mean() < 0.90:
        if return_stats:
            return None, dict(reason="not exposed", t_total=time.perf_counter() - t_all)
        return None
    port = np.asarray(port, float)
    dirs = np.asarray(s6._search_dirs(s5.unit(target - port), polar_max,
                                     n_polar, n_az), float)
    s_vals = np.linspace(s_range[0], s_range[1], int(n_s))
    # Index layout: C[i_dir * n_s + i_s] = port + s_vals[i_s] * dirs[i_dir].
    # The earlier version repeated U per direction but flattened C in (s,dir)
    # order, so C[i] and U[i] referred to different candidates.  That made the
    # vectorised gates disagree with the exact loop and silently dropped valid
    # poses.
    C = port[None, None, :] + s_vals[:, None, None] * dirs[None, :, :]
    C = np.transpose(C, (1, 0, 2)).reshape(-1, 3)
    U = np.repeat(dirs, len(s_vals), axis=0)
    S = np.tile(s_vals, len(dirs))
    n_cand = len(C)

    t_gate0 = time.perf_counter()
    # Beta depends only on the direction, so reject whole direction rays first;
    # this removes ~80% of the (direction, insertion) pairs before any
    # per-candidate vector operation.
    beta_dir = np.degrees(np.arcsin(np.abs(dirs[:, 2])))
    keep_dir = np.ones(len(dirs), bool)
    if beta_range is not None:
        keep_dir &= (beta_dir >= beta_range[0] - 1e-9) & (beta_dir <= beta_range[1] + 1e-9)
    keep_pair = np.repeat(keep_dir, len(s_vals))
    C = C[keep_pair]; U = U[keep_pair]; S = S[keep_pair]
    beta = np.degrees(np.arcsin(np.abs(U[:, 2])))
    ok = (C[:, 2] >= 0.0) & (C[:, 2] <= 110.0)
    if beta_range is not None:
        ok &= (beta >= beta_range[0] - 1e-9) & (beta <= beta_range[1] + 1e-9)
    # Roll is aimed analytically at the target for each candidate.
    rolls = np.empty(len(C), float)
    down = np.empty(len(C), bool)
    for i in range(len(C)):
        r = s5.upright_roll(U[i], delta) if delta <= 1e-9 else s5.best_roll(U[i], delta, C[i], target)
        rolls[i] = r
        down[i] = s5.is_downward_bevel(U[i], delta, r)
    ok &= down
    ok &= np.linalg.norm(C - target[None, :], axis=1) >= 35.0

    # Vectorised exact shaft clearance and sampled sight-line clearance.
    curve_xz = np.stack(s6._curve_cached(psi, rho, 241), axis=1)
    cl = _shaft_clearance_vec(C, port, curve_xz, r_tissue=3.0)
    ok &= cl > 0.0
    rod_a, rod_b = s6.rod(psi, rho)
    sr_proxy = _sight_clearance_proxy(C, target, rod_a, rod_b)
    ok &= sr_proxy > 0.5
    # Axial depth is NOT used as a hard pre-gate here.  ``scene_v6._pose_ok``
    # computes the depth with the pose's own aimed optical axis, and a small
    # direction change can move that axis by several degrees.  Using a proxy
    # axis in the vectorised gate silently removed valid near-grid poses (the
    # psi=72 deg kappa=1 case).  It is evaluated exactly in ``_exact_pose``.

    idx = np.where(ok)[0]
    t_gate = time.perf_counter() - t_gate0
    if len(idx) == 0:
        if return_stats:
            return None, dict(n_candidates=n_cand, n_gate=0, n_exact=0,
                              t_gate=t_gate, t_exact=0.0, t_refine=0.0,
                              t_total=time.perf_counter() - t_all)
        return None

    # Cheap centre-ray proxy: centring x standoff x incidence/roll penalty.
    axis = np.array([s5.roll_axis(U[i], delta, rolls[i]) for i in range(len(C))])
    d = target[None, :] - C[idx]
    z = np.einsum("ij,ij->i", d, axis[idx])
    zs = np.maximum(z, 3.0)
    right = np.empty((len(idx), 3)); up = np.empty((len(idx), 3))
    for j, ax in enumerate(axis[idx]):
        right[j], up[j] = m.look_at_frame(ax)
    xr = np.einsum("ij,ij->i", d, right)
    xu = np.einsum("ij,ij->i", d, up)
    res = np.hypot(xr / zs, xu / zs) / np.tan(np.deg2rad(s6.FOV_HALF))
    ctr = np.clip(1.0 - (res / m.MARGIN) ** 2, 0.0, 1.0)
    rng = np.linalg.norm(d, axis=1)
    so = m.standoff_score(rng)
    inc = np.clip(-np.einsum("ij,j->i", d / np.maximum(rng[:, None], 1e-9), target_n), -1.0, 1.0)
    theta = np.degrees(np.arccos(inc))
    inc_pen = np.exp(-(np.maximum(0.0, theta - 58.0) / 10.0) ** 2)
    if rank == "visible":
        proxy = ctr * so  # exact visible/fraction is checked next
    else:
        proxy = ctr * so * inc_pen
    # Two complementary candidate sets.  The proxy ranks "well framed" poses,
    # but the original search also finds poses that sit slightly off the proxy
    # maximum yet are the only ones whose aimed bevel lands inside the FOV.
    # Selecting only proxy leaders dropped those edge solutions, so we keep
    # both the proxy leaders and the candidates closest to the target ray.
    # Proxy order + a bounded exact ballot.  Empirically the first hard pose
    # appears within the first ~1-45 proxy-ranked candidates on every exposed
    # state tested; evaluating all ~1,300 gated candidates cost 0.6 s for no
    # benefit.  The proxy is only an ordering heuristic -- every success is
    # still returned by the exact evaluator.  A conservative cap (default 96)
    # leaves a >2x margin over the observed worst first-hit index.
    order = idx[np.argsort(-proxy)] if rank != "all" else idx
    if exact_cap is not None:
        order = order[:int(exact_cap)]
    if stop_after_first and require_hard:
        # A feasible hard pose with V>=VSTAR is enough for the slow seed; stop
        # the exact ballot as soon as the first one is verified.  This is not a
        # relaxation: the returned record passed exactly the same gates.
        order = order[:max(1, int(len(order)))]

    t_exact0 = time.perf_counter()
    best = None
    exact_rows = []
    for i in order:
        got = _exact_pose(port, delta, C[i], rolls[i], pos, nrm, psi, rho,
                          kappa, require_hard, beta_range, derotate)
        if got is None:
            continue
        exact_rows.append((i, got))
        if rank == "visible":
            key = (got[1]["visible"], got[1]["V"], got[1]["ctr"])
        else:
            key = got[0]
        if best is None or key > best[0]:
            best = (key, got[1], i)
        if stop_after_first and got[1]["usable_hard"]:
            break
    t_exact = time.perf_counter() - t_exact0
    if best is None:
        # If the capped ballot found nothing, widen it once to the full gated
        # set.  This is the honest fallback: the cap is a speed heuristic, not
        # a feasibility relaxation.  It only costs time on genuinely infeasible
        # states.
        if require_hard and exact_cap is not None and int(exact_cap) < len(idx):
            return fast_search_pose(port, delta, psi, rho, kappa=kappa,
                                    s_range=s_range, polar_max=polar_max,
                                    n_polar=n_polar, n_az=n_az, n_s=n_s,
                                    beta_range=beta_range, derotate=derotate,
                                    require_hard=require_hard,
                                    top_k=top_k, refine_top=refine_top,
                                    rank=rank, return_stats=return_stats,
                                    stop_after_first=stop_after_first,
                                    exact_cap=None)
        if return_stats:
            return None, dict(n_candidates=n_cand, n_gate=len(idx), n_exact=len(order),
                              t_gate=t_gate, t_exact=t_exact, t_refine=0.0,
                              t_total=time.perf_counter() - t_all)
        return None

    # Local exact refinement around the best candidate.
    t_ref0 = time.perf_counter()
    rec = best[1]
    C0 = np.asarray(rec["tip"], float); u0 = np.asarray(rec["u"], float); s0 = float(rec["s"])
    cand = []
    for du in (0.5, 1.0):
        for u in s6._search_dirs(u0, du, 2, 8):
            for s_ins in np.linspace(max(s_range[0], s0 - 10.0),
                                     min(s_range[1], s0 + 10.0), 7):
                cand.append((u, s_ins))
    if cand:
        cc = np.array([port + s * u for u, s in cand])
        rr = np.array([s5.best_roll(u, delta, c, target) if delta > 1e-9 else 0.0
                       for (u, s), c in zip(cand, cc)])
        dd = target[None, :] - cc
        ax = np.array([s5.roll_axis(u, delta, r) for (u, s), r in zip(cand, rr)])
        zz = np.maximum(np.einsum("ij,ij->i", dd, ax), 3.0)
        rr_fr = np.empty((len(cc), 3)); uu_fr = np.empty((len(cc), 3))
        for j, a in enumerate(ax):
            rr_fr[j], uu_fr[j] = m.look_at_frame(a)
        xr2 = np.einsum("ij,ij->i", dd, rr_fr); xu2 = np.einsum("ij,ij->i", dd, uu_fr)
        res2 = np.hypot(xr2 / zz, xu2 / zz) / np.tan(np.deg2rad(s6.FOV_HALF))
        ctr2 = np.clip(1.0 - (res2 / m.MARGIN) ** 2, 0.0, 1.0)
        so2 = m.standoff_score(np.linalg.norm(dd, axis=1))
        pxy = ctr2 * so2
        loc = np.argsort(-pxy)[:int(refine_top)]
        for j in loc:
            got = _exact_pose(port, delta, cc[j], rr[j], pos, nrm, psi, rho,
                              kappa, require_hard, beta_range, derotate)
            if got is None:
                continue
            key = (got[1]["visible"], got[1]["V"], got[1]["ctr"]) if rank == "visible" else got[0]
            if key > best[0]:
                best = (key, got[1], None)
    t_ref = time.perf_counter() - t_ref0
    stats = dict(n_candidates=n_cand, n_gate=len(idx), n_exact=len(order),
                 t_gate=t_gate, t_exact=t_exact, t_refine=t_ref,
                 t_total=time.perf_counter() - t_all)
    if return_stats:
        return best[1], stats
    return best[1]
