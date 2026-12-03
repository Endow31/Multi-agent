#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Routes A + B (v2): Smooth-Physics Online RLS + Analytical Chain Rule + DT-CBF-OSQP.

Key T-RO methodological design:
  Route A (Smooth-Physics Online Adaptive Tissue Jacobian — Zero Simulator Rollbacks):
    - Instead of estimating derivatives of discontinuous binary ray-hit exposure `cover`,
      Forgetting-Factor RLS identifies ONLY the 7 strictly C^1-smooth physical observables:
          y_phys(p_g) = [O_x, O_y, O_z, lift_proxy, F_r, eps_max, d_clear]^T
      using real forward transitions (initialized via 2 tiny safe physical micro-probes).
    - Image-plane centering, standoff, incidence, and smooth exposure-lift gradients wrt p_g
      are then composed via EXACT ANALYTICAL CHAIN RULE from (J_O, J_lift, J_F, J_eps, J_clr)
      and the known calibrated 4-DoF RCM camera frame (C, n, right, up).
    - Zero simulator snapshots/rollbacks; cuts SOFA calls from ~5-8 solves to 1 step.

  Route B (Discrete-Time Control Barrier Function Safety Filter in OSQP):
    - Embeds 6 DT-CBF linear inequalities directly into OSQP with penalized slacks
      (guaranteed recursive feasibility):
          grad(h_i)^T du + slack_i >= -gamma_i * h_i(x_k),   slack_i >= 0
      for tissue force, max strain, multi-body clearance, incidence angle, and standoff.
"""
from __future__ import annotations

import time
import numpy as np
import scipy.sparse as sp
import osqp

from flap_scene import D_HI, D_LO, DELTA_DEFAULT, FOV_HALF, THETA_MAX
from controller_sofa import (
    EPS_SAFE,
    F_MAX_N,
    FD_DELTA,
    TRUST_STEP,
    W_DEFAULT,
    X_HI,
    X_LO,
    cost_vector,
    hard_violation,
    pose_from_x,
    scalar_cost,
)

# DT-CBF safety margins and decay rates gamma in (0, 1]
CLEAR_SAFE_MM = 0.80
CBF_GAMMA_FORCE = 0.55
CBF_GAMMA_STRAIN = 0.55
CBF_GAMMA_CLEAR = 0.45
CBF_GAMMA_THETA = 0.60
CBF_GAMMA_DEPTH = 0.65
CBF_GAMMA_EXP = 0.35

# Calmer tissue trust region for rollback-free online control (eliminates limit-cycle overshoot)
ONLINE_TRUST_STEP = np.array([3.5, 3.5, 4.0, 3.0, 6.0, 14.0, 10.0], dtype=float)


def _extract_obs(
    ev: dict,
    pose: dict,
    x: np.ndarray,
    sight_proxy: float,
    lift_floor: float = 0.0,
) -> dict:
    """Extract smooth physical vector y_phys (7,), Pareto residuals c_vec (9,), and barriers h_vec (7,)."""
    clear = ev.get("clearance") or {}
    min_clr = float(min(clear.values())) if clear else 50.0
    roi_c = np.asarray(ev["roi_centre_mm"], dtype=float)
    y_phys = np.array(
        [
            roi_c[0],
            roi_c[1],
            roi_c[2],
            float(sight_proxy),
            float(ev["F_r"]),
            float(ev["eps_max"]),
            min_clr,
        ],
        dtype=float,
    )
    c_vec = cost_vector(ev, pose, x, sight_proxy)
    # 7 DT-CBF barriers: [h_force, h_strain, h_clear, h_theta, h_dlo, h_dhi, h_exp]
    h_vec = np.array(
        [
            F_MAX_N - float(ev["F_r"]),
            EPS_SAFE - float(ev["eps_max"]),
            min_clr - CLEAR_SAFE_MM,
            THETA_MAX - float(ev["theta_deg"]),
            float(ev["depth_mm"]) - D_LO,
            D_HI - float(ev["depth_mm"]),
            float(sight_proxy) - float(lift_floor),
        ],
        dtype=float,
    )
    return {
        "y_phys": y_phys,
        "c_vec": c_vec,
        "h_vec": h_vec,
        "min_clear": min_clr,
        "cover": float(ev["cover"]),
        "lift": float(sight_proxy),
        "depth": float(ev["depth_mm"]),
        "theta": float(ev["theta_deg"]),
    }


def _chain_rule_tissue_jacobians(
    J_phys: np.ndarray,
    ev: dict,
    pose: dict,
    x: np.ndarray,
    sight_proxy: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Compose (J_c_tis [9x3], J_h_tis [6x3]) analytically from smooth J_phys [7x3]."""
    J_O = J_phys[0:3, :]        # (3, 3) d(ROI_centre_mm)/d(p_g)
    J_lift = J_phys[3, :]       # (3,)   d(sight_proxy)/d(p_g)
    J_F = J_phys[4, :]          # (3,)   d(F_r)/d(p_g)
    J_eps = J_phys[5, :]        # (3,)   d(eps_max)/d(p_g)
    J_clr = J_phys[6, :]        # (3,)   d(min_clear)/d(p_g)

    C = np.asarray(pose["tip"], dtype=float)
    n = np.asarray(pose["axis"], dtype=float)
    right = np.asarray(pose["right"], dtype=float)
    up = np.asarray(pose["up"], dtype=float)
    O = np.asarray(ev["roi_centre_mm"], dtype=float)
    n_O = np.asarray(ev["roi_normal"], dtype=float)

    d = O - C
    rng = max(float(np.linalg.norm(d)), 1e-6)
    z = max(float(d @ n), 3.0)
    xr = float(d @ right)
    xu = float(d @ up)
    rho_img = float(np.hypot(xr, xu))
    k_fov = float(np.tan(np.deg2rad(FOV_HALF)))

    # Analytical d(res_ctr)/dO
    if rho_img > 1e-6:
        dr_dO = ((xr * right + xu * up) / rho_img - (rho_img / z) * n) / (z * k_fov)
    else:
        dr_dO = np.zeros(3, dtype=float)
    J_ctr = dr_dO @ J_O  # (3,)

    # Analytical d(depth)/dO
    d_unit = d / rng
    J_depth = d_unit @ J_O  # (3,)

    # Analytical d(theta_deg)/dO (theta = arccos(-d_unit . n_O))
    cos_th = float(np.clip(-d_unit @ n_O, -0.9995, 0.9995))
    sin_th = max(float(np.sqrt(1.0 - cos_th ** 2)), 1e-4)
    # d(-d_unit . n_O)/dO = -(n_O - (d_unit . n_O) d_unit) / rng
    dcos_dO = -(n_O - (d_unit @ n_O) * d_unit) / rng
    dtheta_deg_dO = (-1.0 / sin_th) * np.degrees(1.0) * dcos_dO
    J_theta = dtheta_deg_dO @ J_O  # (3,)

    cover = float(ev["cover"])
    depth = float(ev["depth_mm"])
    theta = float(ev["theta_deg"])

    J_c_tis = np.zeros((9, 3), dtype=float)
    # Row 0 (r_cov = 1 - cover): smooth lift surrogate while occluded, 0 once exposed
    if cover < 0.99:
        J_c_tis[0, :] = -1.35 * J_lift
    # Row 1 (r_lift)
    if sight_proxy < 0.90:
        J_c_tis[1, :] = -(1.0 - 0.90 * cover) * J_lift
    # Row 2 (r_ctr)
    J_c_tis[2, :] = J_ctr
    # Row 3 (r_dep)
    if depth < 50.0:
        J_c_tis[3, :] = -J_depth / 30.0
    elif depth > 108.0:
        J_c_tis[3, :] = J_depth / 30.0
    # Row 4 (r_inc)
    if theta > 48.0:
        J_c_tis[4, :] = J_theta / 18.0
    # Row 5 (r_force)
    J_c_tis[5, :] = J_F / F_MAX_N
    # Row 6 (r_strain)
    J_c_tis[6, :] = J_eps / EPS_SAFE
    # Row 8 (r_skew lateral dy term)
    if abs(float(x[1])) > 1e-6:
        J_c_tis[8, 1] = 0.08 * np.sign(float(x[1])) / 20.0

    # CBF barrier Jacobians wrt p_g: [h_force, h_strain, h_clear, h_theta, h_dlo, h_dhi, h_exp]
    J_h_tis = np.zeros((7, 3), dtype=float)
    J_h_tis[0, :] = -J_F
    J_h_tis[1, :] = -J_eps
    J_h_tis[2, :] = J_clr
    J_h_tis[3, :] = -J_theta
    J_h_tis[4, :] = J_depth
    J_h_tis[5, :] = -J_depth
    J_h_tis[6, :] = J_lift

    return J_c_tis, J_h_tis


class OnlineSmoothRLSEstimator:
    """Route A: Model-free online RLS estimator for smooth physical sensitivities J_phys (7x3)."""

    def __init__(self, forget: float = 0.90, p0_scale: float = 2.0):
        self.forget = float(forget)
        self.P = np.eye(3, dtype=float) * float(p0_scale)
        self.J_phys = np.zeros((7, 3), dtype=float)
        self.initialized = False

    def initialize_with_micro_probes(
        self,
        scene,
        port_name: str,
        x0: np.ndarray,
        allow_lateral: bool = False,
        delta: float = DELTA_DEFAULT,
        probe_mm: float = 2.5,
    ) -> tuple[np.ndarray, dict, dict, float]:
        """Execute 2 (or 3) tiny safe forward micro-probes (NO simulator rollback)."""
        x_cur = x0.copy()
        pose_cur = pose_from_x(port_name, x_cur, delta=delta)
        ev_cur = scene.evaluate_scope(pose_cur, with_clearance=True)
        obs_cur = _extract_obs(ev_cur, pose_cur, x_cur, scene.sight_proxy())

        sofa_s = 0.0
        probe_axes = [(2, +probe_mm), (0, -probe_mm)]
        if allow_lateral:
            probe_axes.append((1, +probe_mm))

        for axis, step_val in probe_axes:
            x_next = x_cur.copy()
            x_next[axis] = np.clip(x_cur[axis] + step_val, X_LO[axis], X_HI[axis])
            dp = x_next[:3] - x_cur[:3]
            if abs(dp[axis]) < 1e-6:
                continue

            t0 = time.perf_counter()
            scene.settle_to(x_next[:3], max_steps=18, min_steps=6, f_tol=2e-3)
            sofa_s += time.perf_counter() - t0

            pose_next = pose_from_x(port_name, x_next, delta=delta)
            ev_next = scene.evaluate_scope(pose_next, with_clearance=True)
            obs_next = _extract_obs(ev_next, pose_next, x_next, scene.sight_proxy())

            self.J_phys[:, axis] = (obs_next["y_phys"] - obs_cur["y_phys"]) / dp[axis]
            x_cur, ev_cur, pose_cur, obs_cur = x_next, ev_next, pose_next, obs_next

        self.P = np.eye(3, dtype=float) * 1.5
        self.initialized = True
        return x_cur, ev_cur, pose_cur, sofa_s * 1000.0

    def update(self, dp_tis: np.ndarray, dy_phys: np.ndarray):
        """Forgetting-factor RLS update on strictly smooth physical transition."""
        dp = np.asarray(dp_tis, dtype=float)
        if float(np.linalg.norm(dp)) < 0.15:
            return
        P_dp = self.P @ dp
        denom = self.forget + float(dp @ P_dp)
        K = P_dp / max(denom, 1e-9)

        err = np.asarray(dy_phys, dtype=float) - self.J_phys @ dp
        self.J_phys += np.outer(err, K)
        self.P = (self.P - np.outer(K, P_dp)) / self.forget
        p_norm = float(np.linalg.norm(self.P, ord=2))
        if p_norm > 15.0:
            self.P *= 15.0 / p_norm


# Backward-compatible alias
OnlineBroydenEstimator = OnlineSmoothRLSEstimator


def _camera_jacobians(
    scene,
    port_name: str,
    x: np.ndarray,
    sp0: float,
    obs0: dict,
    delta: float = DELTA_DEFAULT,
    need_clearance: bool = False,
) -> tuple[np.ndarray, np.ndarray, float]:
    """Compute 4-DoF RCM camera Jacobians (J_c_cam, J_h_cam) with ZERO SOFA calls."""
    t0 = time.perf_counter()
    J_c_cam = np.zeros((9, 4), dtype=float)
    J_h_cam = np.zeros((7, 4), dtype=float)
    for k_cam in range(4):
        j = 3 + k_cam
        h = FD_DELTA[j]
        if need_clearance:
            # Forward diff when clearance mesh check is active (4 evals instead of 8)
            x_p = x.copy()
            step = h if (x[j] + h <= X_HI[j]) else -h
            x_p[j] = np.clip(x[j] + step, X_LO[j], X_HI[j])
            dh = x_p[j] - x[j]
            if abs(dh) < 1e-6:
                continue
            pose_p = pose_from_x(port_name, x_p, delta=delta)
            ev_p = scene.evaluate_scope(pose_p, with_clearance=True)
            obs_p = _extract_obs(ev_p, pose_p, x_p, sp0)
            J_c_cam[:, k_cam] = (obs_p["c_vec"] - obs0["c_vec"]) / dh
            J_h_cam[:, k_cam] = (obs_p["h_vec"] - obs0["h_vec"]) / dh
        else:
            x_hi = x.copy()
            x_lo = x.copy()
            x_hi[j] = np.clip(x[j] + h, X_LO[j], X_HI[j])
            x_lo[j] = np.clip(x[j] - h, X_LO[j], X_HI[j])
            dh = x_hi[j] - x_lo[j]
            if abs(dh) < 1e-6:
                continue
            pose_hi = pose_from_x(port_name, x_hi, delta=delta)
            pose_lo = pose_from_x(port_name, x_lo, delta=delta)
            ev_hi = scene.evaluate_scope(pose_hi, with_clearance=False)
            ev_lo = scene.evaluate_scope(pose_lo, with_clearance=False)
            obs_hi = _extract_obs(ev_hi, pose_hi, x_hi, sp0)
            obs_lo = _extract_obs(ev_lo, pose_lo, x_lo, sp0)
            J_c_cam[:, k_cam] = (obs_hi["c_vec"] - obs_lo["c_vec"]) / dh
            J_h_cam[:, k_cam] = (obs_hi["h_vec"] - obs_lo["h_vec"]) / dh
    geom_ms = (time.perf_counter() - t0) * 1000.0
    return J_c_cam, J_h_cam, geom_ms


def solve_cbf_osqp(
    c0: np.ndarray,
    h0: np.ndarray,
    J_c: np.ndarray,
    J_h: np.ndarray,
    x: np.ndarray,
    active_mask: np.ndarray,
    weights: np.ndarray = W_DEFAULT,
    trust: np.ndarray = TRUST_STEP,
    reg: float = 0.20,
    use_cbf: bool = True,
) -> tuple[np.ndarray, np.ndarray, float]:
    """Route B: Solve Pareto Gauss-Newton QP with embedded DT-CBF safety inequalities."""
    t0 = time.perf_counter()
    n_u = len(x)
    n_h = len(h0)
    W = np.diag(np.asarray(weights, dtype=float))

    H_u = 2.0 * (J_c.T @ W @ J_c + np.diag(reg / (trust ** 2)))
    H_u = 0.5 * (H_u + H_u.T)
    q_u = 2.0 * (J_c.T @ W @ c0)

    lb_u = np.maximum(-trust, X_LO - x)
    ub_u = np.minimum(trust, X_HI - x)
    lb_u = np.where(active_mask, lb_u, 0.0)
    ub_u = np.where(active_mask, ub_u, 0.0)

    if not use_cbf:
        P_csc = sp.csc_matrix(H_u)
        A_csc = sp.eye(n_u, format="csc")
        prob = osqp.OSQP()
        prob.setup(P=P_csc, q=q_u, A=A_csc, l=lb_u, u=ub_u, verbose=False, eps_abs=1e-6, eps_rel=1e-6, max_iter=400)
        res = prob.solve()
        ms = (time.perf_counter() - t0) * 1000.0
        du = np.clip(np.asarray(res.x, dtype=float), lb_u, ub_u) if (res.x is not None and np.all(np.isfinite(res.x))) else np.zeros(n_u)
        return du, np.zeros(n_h), ms

    h_scale = np.array([F_MAX_N, EPS_SAFE, 2.0, 15.0, 20.0, 20.0, 0.25], dtype=float)
    gammas = np.array(
        [CBF_GAMMA_FORCE, CBF_GAMMA_STRAIN, CBF_GAMMA_CLEAR, CBF_GAMMA_THETA, CBF_GAMMA_DEPTH, CBF_GAMMA_DEPTH, CBF_GAMMA_EXP],
        dtype=float,
    )
    h_norm = h0 / h_scale
    J_h_norm = J_h / h_scale[:, None]

    rho_s = 800.0
    M_s = 250.0
    P_full = sp.block_diag([sp.csc_matrix(H_u), sp.diags(np.full(n_h, 2.0 * rho_s), format="csc")], format="csc")
    q_full = np.concatenate([q_u, np.full(n_h, M_s)])

    # Constraints:
    # 1) Box on du:             lb_u <= du <= ub_u
    # 2) Non-neg on slack:      0 <= slack <= inf
    # 3) DT-CBF inequalities:   -gamma_i * h_norm[i] <= J_h_norm[i] du + slack_i <= inf
    # 4) Arc non-stretch cone:  dx + 0.38 * dz <= 0  (prevents vertical axial stretching of root-clamped flap)
    A_box = sp.eye(n_u + n_h, format="csc")
    A_cbf = sp.hstack([sp.csc_matrix(J_h_norm), sp.eye(n_h, format="csc")], format="csc")
    arc_row = np.zeros((1, n_u + n_h), dtype=float)
    arc_row[0, 0] = 1.0
    arc_row[0, 2] = 0.38
    A_arc = sp.csc_matrix(arc_row)
    A_full = sp.vstack([A_box, A_cbf, A_arc], format="csc")

    arc_rhs = -(float(x[0]) + 0.38 * float(x[2]))
    l_full = np.concatenate([lb_u, np.zeros(n_h), -gammas * h_norm, np.array([-np.inf])])
    u_full = np.concatenate([ub_u, np.full(n_h, np.inf), np.full(n_h, np.inf), np.array([arc_rhs])])

    prob = osqp.OSQP()
    prob.setup(
        P=P_full,
        q=q_full,
        A=A_full,
        l=l_full,
        u=u_full,
        verbose=False,
        eps_abs=1e-6,
        eps_rel=1e-6,
        max_iter=500,
    )
    res = prob.solve()
    osqp_ms = (time.perf_counter() - t0) * 1000.0

    if res.x is None or not np.all(np.isfinite(res.x)):
        return np.zeros(n_u, dtype=float), np.zeros(n_h, dtype=float), osqp_ms

    z = np.asarray(res.x, dtype=float)
    du = np.clip(z[:n_u], lb_u, ub_u)
    slacks = np.maximum(0.0, z[n_u:])
    return du, slacks, osqp_ms


def adaptive_cbf_step(
    scene,
    port_name: str,
    x: np.ndarray,
    ev_cur: dict,
    pose_cur: dict,
    estimator: OnlineSmoothRLSEstimator,
    active_mask: np.ndarray,
    weights: np.ndarray = W_DEFAULT,
    delta: float = DELTA_DEFAULT,
    use_cbf: bool = True,
    settle_max_steps: int = 20,
    lift_floor: float = 0.0,
) -> dict:
    """Execute ONE model-free Smooth-RLS + Chain-Rule + DT-CBF-OSQP step (zero rollbacks)."""
    t_total0 = time.perf_counter()
    sp0 = scene.sight_proxy()
    obs0 = _extract_obs(ev_cur, pose_cur, x, sp0, lift_floor=lift_floor)

    # 1. Analytical chain-rule tissue Jacobians from smooth RLS estimate
    J_c_tis, J_h_tis = _chain_rule_tissue_jacobians(estimator.J_phys, ev_cur, pose_cur, x, sp0)

    # 2. Pure-kinematic 4-DoF camera Jacobian (clearance check only when near boundary < 2.5 mm)
    need_clr_jac = bool(obs0["min_clear"] < 2.5)
    J_c_cam, J_h_cam, geom_ms = _camera_jacobians(
        scene, port_name, x, sp0, obs0, delta=delta, need_clearance=need_clr_jac
    )

    J_c = np.hstack([J_c_tis, J_c_cam])
    J_h = np.hstack([J_h_tis, J_h_cam])

    # 3. Solve DT-CBF-OSQP
    du, slacks, osqp_ms = solve_cbf_osqp(
        obs0["c_vec"], obs0["h_vec"], J_c, J_h, x, active_mask,
        weights=weights, trust=ONLINE_TRUST_STEP, use_cbf=use_cbf,
    )

    # 4. Apply single forward step on real physics (NO simulator snapshot/rollback!)
    x_new = np.clip(x + du, X_LO, X_HI)
    dp_tis = x_new[:3] - x[:3]

    sofa_ms = 0.0
    if float(np.linalg.norm(dp_tis)) > 1e-5:
        t_s0 = time.perf_counter()
        scene.settle_to(x_new[:3], max_steps=settle_max_steps, min_steps=6, f_tol=2e-3)
        sofa_ms = (time.perf_counter() - t_s0) * 1000.0

    # 5. Evaluate new state once & update smooth physical RLS
    t_g0 = time.perf_counter()
    pose_new = pose_from_x(port_name, x_new, delta=delta)
    ev_new = scene.evaluate_scope(pose_new, with_clearance=True)
    sp_new = scene.sight_proxy()
    obs_new = _extract_obs(ev_new, pose_new, x_new, sp_new)

    if float(np.linalg.norm(dp_tis)) >= 0.15:
        # Smooth physical observables (O, lift, F_r, eps, min_clear) are independent of camera pose
        # except min_clear (re-use pose_new clearance when camera step is small, or evaluate directly)
        estimator.update(dp_tis=dp_tis, dy_phys=obs_new["y_phys"] - obs0["y_phys"])
    geom_ms += (time.perf_counter() - t_g0) * 1000.0

    total_ms = (time.perf_counter() - t_total0) * 1000.0
    return {
        "x": x_new,
        "ev": ev_new,
        "pose": pose_new,
        "cost": scalar_cost(obs_new["c_vec"], weights),
        "viol": hard_violation(ev_new, pose_new),
        "min_clear": obs_new["min_clear"],
        "cbf_slack_max": float(np.max(slacks)),
        "du_norm": float(np.linalg.norm(du)),
        "total_ms": total_ms,
        "sofa_ms": sofa_ms,
        "osqp_ms": osqp_ms,
        "geom_ms": geom_ms,
    }
