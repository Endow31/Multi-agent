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

# Calmer tissue + smooth camera trust region for rollback-free online control
ONLINE_TRUST_STEP = np.array([3.5, 3.5, 4.0, 1.5, 2.5, 5.0, 3.0], dtype=float)
CAM_TRUST_CAP = np.array([2.0, 3.0, 6.0, 4.0], dtype=float)
REG_PER_DOF = np.array([0.20, 0.20, 0.20, 0.60, 0.60, 0.60, 0.80], dtype=float)


def _signed_center_2d(ev: dict, pose: dict) -> tuple[float, float]:
    """Smooth 2D signed image-plane offset (e_x, e_y) in FoV fractions (zero kink at origin)."""
    C = np.asarray(pose["tip"], dtype=float)
    n = np.asarray(pose["axis"], dtype=float)
    right = np.asarray(pose["right"], dtype=float)
    up = np.asarray(pose["up"], dtype=float)
    O = np.asarray(ev["roi_centre_mm"], dtype=float)
    d = O - C
    z = max(float(d @ n), 3.0)
    k = z * float(np.tan(np.deg2rad(FOV_HALF)))
    return float((d @ right) / k), float((d @ up) / k)


def _expand_c10(c9: np.ndarray, ex: float, ey: float) -> np.ndarray:
    """Replace 1D norm c9[2]=r_ctr with smooth 2D signed (ex, ey) -> 10-element residual."""
    return np.array(
        [c9[0], c9[1], ex, ey, c9[3], c9[4], c9[5], c9[6], c9[7], c9[8]],
        dtype=float,
    )


def _expand_w10(w9: np.ndarray) -> np.ndarray:
    w9 = np.asarray(w9, dtype=float)
    if len(w9) == 10:
        return w9
    return np.array(
        [w9[0], w9[1], w9[2], w9[2], w9[3], w9[4], w9[5], w9[6], w9[7], w9[8]],
        dtype=float,
    )


def _extract_obs(
    ev: dict,
    pose: dict,
    x: np.ndarray,
    sight_proxy: float,
    lift_floor: float = 0.0,
    f_max: float = F_MAX_N,
    eps_safe: float = EPS_SAFE,
    cost_fn=cost_vector,
    clear_safe_mm: float = CLEAR_SAFE_MM,
    use_concave_rcov: bool = True,
    use_2d_center_denoise: bool = True,
) -> dict:
    """Extract smooth physical vector y_phys (7,), 10-D smooth Pareto residuals c_vec, and barriers h_vec (7,)."""
    clear = ev.get("clearance") or {}
    if clear:
        # Track smooth inter-arm & scope-tissue collision clearance (scope_tissue, sight_rod)
        # continuously in RLS/CBF. Excluding self-contact `rod_tissue` (grasper shaft vs the
        # fundus it is actively lifting) prevents non-convex initial-unfolding dips and avoids
        # mid-episode sensor switching discontinuities in RLS; `hard_ok` still verifies all pairs.
        non_self = [v for k, v in clear.items() if k != "rod_tissue"]
        min_clr = float(min(non_self)) if non_self else float(min(clear.values()))
    else:
        min_clr = 50.0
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
    c9 = cost_fn(ev, pose, x, sight_proxy)
    ex, ey = _signed_center_2d(ev, pose)
    if use_2d_center_denoise:
        c_vec = _expand_c10(c9, ex, ey)
    else:
        # v6.2-compatible ablation: 1D norm centering, no signed e_y row.
        c_vec = np.zeros(10, dtype=float)
        c_vec[0:3] = c9[0:3]
        c_vec[4:] = c9[3:]
    # Non-vanishing concave exposure residual: prevents quadratic gradient vanishing
    # at cover=0.93 (1-cover=0.07) so retraction smoothly finishes to cover=1.00
    # without stalling and waiting for a discrete rescue pulse.
    if use_concave_rcov and c_vec[0] > 0.01:
        c_vec[0] = float(np.sqrt(c_vec[0]))
    # 7 DT-CBF barriers: [h_force, h_strain, h_clear, h_theta, h_dlo, h_dhi, h_exp]
    h_vec = np.array(
        [
            float(f_max) - float(ev["F_r"]),
            float(eps_safe) - float(ev["eps_max"]),
            min_clr - float(clear_safe_mm),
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
    f_max: float = F_MAX_N,
    eps_safe: float = EPS_SAFE,
    rcov_gain: float = 1.35,
    use_2d_center_denoise: bool = True,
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

    if use_2d_center_denoise:
        # Exact analytical d(e_x)/dO and d(e_y)/dO (smooth across origin, zero V-kink!)
        dex_dO = (right - (xr / z) * n) / (z * k_fov)
        dey_dO = (up - (xu / z) * n) / (z * k_fov)
        J_ex = dex_dO @ J_O  # (3,)
        J_ey = dey_dO @ J_O  # (3,)
    else:
        # v6.2-compatible 1D norm centering Jacobian.
        if rho_img > 1e-6:
            dr_dO = ((xr * right + xu * up) / rho_img - (rho_img / z) * n) / (z * k_fov)
        else:
            dr_dO = np.zeros(3, dtype=float)
        J_ctr = dr_dO @ J_O

    # Analytical d(depth)/dO
    d_unit = d / rng
    J_depth = d_unit @ J_O  # (3,)

    # Analytical d(theta_deg)/dO (theta = arccos(-d_unit . n_O))
    cos_th = float(np.clip(-d_unit @ n_O, -0.9995, 0.9995))
    sin_th = max(float(np.sqrt(1.0 - cos_th ** 2)), 1e-4)
    dcos_dO = -(n_O - (d_unit @ n_O) * d_unit) / rng
    dtheta_deg_dO = (-1.0 / sin_th) * np.degrees(1.0) * dcos_dO
    J_theta = dtheta_deg_dO @ J_O  # (3,)

    cover = float(ev["cover"])
    depth = float(ev["depth_mm"])
    theta = float(ev["theta_deg"])

    J_c_tis = np.zeros((10, 3), dtype=float)
    # Row 0 (r_cov = 1 - cover): smooth lift surrogate while occluded, 0 once exposed
    if cover < 0.99:
        J_c_tis[0, :] = -float(rcov_gain) * J_lift
    # Row 1 (r_lift)
    if sight_proxy < 0.90:
        J_c_tis[1, :] = -(1.0 - 0.90 * cover) * J_lift
    if use_2d_center_denoise:
        # Rows 2, 3 (smooth signed 2D centering e_x, e_y)
        J_c_tis[2, :] = J_ex
        J_c_tis[3, :] = J_ey
    else:
        # 1D norm centering only; row 3 is inactive.
        J_c_tis[2, :] = J_ctr
        J_c_tis[3, :] = 0.0
    # Row 4 (r_dep)
    if depth < 50.0:
        J_c_tis[4, :] = -J_depth / 30.0
    elif depth > 108.0:
        J_c_tis[4, :] = J_depth / 30.0
    # Row 5 (r_inc)
    if theta > 48.0:
        J_c_tis[5, :] = J_theta / 18.0
    # Row 6 (r_force)
    J_c_tis[6, :] = J_F / float(f_max)
    # Row 7 (r_strain)
    J_c_tis[7, :] = J_eps / float(eps_safe)
    # Row 9 (r_skew lateral dy term)
    if abs(float(x[1])) > 1e-6:
        J_c_tis[9, 1] = 0.08 * np.sign(float(x[1])) / 20.0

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
        # Per-channel innovation scale (EWMA RMS of prediction error per unit step)
        # for uncertainty-aware Robust DT-CBF margin delta_{i,k} (Theorem 1).
        self.sigma_y = np.array([0.15, 0.15, 0.15, 0.008, 0.015, 0.008, 0.08], dtype=float)
        self.initialized = False

    def initialize_with_micro_probes(
        self,
        scene,
        port_name: str,
        x0: np.ndarray,
        allow_lateral: bool = False,
        delta: float = DELTA_DEFAULT,
        probe_mm: float = 2.5,
        x_lo: np.ndarray = X_LO,
        x_hi: np.ndarray = X_HI,
        f_max: float = F_MAX_N,
        eps_safe: float = EPS_SAFE,
        cost_fn=cost_vector,
        clear_safe_mm: float = CLEAR_SAFE_MM,
        use_concave_rcov: bool = True,
        use_2d_center_denoise: bool = True,
    ) -> tuple[np.ndarray, dict, dict, float]:
        """Execute 2 (or 3) tiny safe forward micro-probes (NO simulator rollback)."""
        x_cur = x0.copy()
        pose_cur = pose_from_x(port_name, x_cur, delta=delta)
        ev_cur = scene.evaluate_scope(pose_cur, with_clearance=True)
        obs_cur = _extract_obs(ev_cur, pose_cur, x_cur, scene.sight_proxy(), f_max=f_max, eps_safe=eps_safe, cost_fn=cost_fn, clear_safe_mm=clear_safe_mm, use_concave_rcov=use_concave_rcov, use_2d_center_denoise=use_2d_center_denoise)

        sofa_s = 0.0
        probe_axes = [(2, +probe_mm), (0, -probe_mm)]
        if allow_lateral:
            probe_axes.append((1, +probe_mm))

        for axis, step_val in probe_axes:
            x_next = x_cur.copy()
            x_next[axis] = np.clip(x_cur[axis] + step_val, x_lo[axis], x_hi[axis])
            dp = x_next[:3] - x_cur[:3]
            if abs(dp[axis]) < 1e-6:
                continue

            t0 = time.perf_counter()
            scene.settle_to(x_next[:3], max_steps=18, min_steps=6, f_tol=2e-3)
            sofa_s += time.perf_counter() - t0

            pose_next = pose_from_x(port_name, x_next, delta=delta)
            ev_next = scene.evaluate_scope(pose_next, with_clearance=True)
            obs_next = _extract_obs(ev_next, pose_next, x_next, scene.sight_proxy(), f_max=f_max, eps_safe=eps_safe, cost_fn=cost_fn, clear_safe_mm=clear_safe_mm, use_concave_rcov=use_concave_rcov, use_2d_center_denoise=use_2d_center_denoise)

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
        step_norm = max(float(np.linalg.norm(dp)), 0.15)
        err_per_mm = np.abs(err) / step_norm
        # EWMA update of per-channel Jacobian residual scale
        self.sigma_y = np.sqrt(
            self.forget * (self.sigma_y ** 2) + (1.0 - self.forget) * (err_per_mm ** 2)
        )
        self.J_phys += np.outer(err, K)
        self.P = (self.P - np.outer(K, P_dp)) / self.forget
        p_norm = float(np.linalg.norm(self.P, ord=2))
        if p_norm > 15.0:
            self.P *= 15.0 / p_norm

    def robust_barrier_margins(
        self,
        trust_tis: np.ndarray,
        active_tis_mask: np.ndarray | None = None,
        f_max: float = F_MAX_N,
        eps_safe: float = EPS_SAFE,
        beta: float = 1.0,
        lip_h: tuple[float, float, float] = (0.002, 0.001, 0.008),
    ) -> np.ndarray:
        """Compute Theorem 1 covariance-tightened DT-CBF margins delta_{i,k} >= 0 (7,).

        Projects the RLS covariance onto the active tissue subspace A (where du_m != 0),
        so unexcited locked axes (e.g., dy=0) do not artificially inflate lambda_max(P_A):
            delta_{i,k} = beta * sigma_{i,k} * sqrt(lambda_max(P_{A,k})) * ||tau_{A}||_2
                          + 0.5 * L_{h,i} * ||tau_{A}||_2^2
        """
        if active_tis_mask is None:
            idx = np.array([0, 1, 2], dtype=int)
        else:
            idx = np.flatnonzero(np.asarray(active_tis_mask[:3], dtype=bool))
        if len(idx) == 0:
            return np.zeros(7, dtype=float)
        P_sub = self.P[np.ix_(idx, idx)]
        lam_max = float(np.max(np.linalg.eigvalsh(0.5 * (P_sub + P_sub.T))))
        p_rad = float(np.sqrt(max(lam_max, 0.0)))
        tau_p = float(np.linalg.norm(np.asarray(trust_tis, dtype=float)[idx]))
        # Map y_phys channels: 4=F_r, 5=eps_max, 6=d_clear
        d_f = float(beta) * self.sigma_y[4] * p_rad * tau_p + 0.5 * lip_h[0] * (tau_p ** 2)
        d_e = float(beta) * self.sigma_y[5] * p_rad * tau_p + 0.5 * lip_h[1] * (tau_p ** 2)
        d_c = float(beta) * self.sigma_y[6] * p_rad * tau_p + 0.5 * lip_h[2] * (tau_p ** 2)
        d_f = min(d_f, 0.08 * float(f_max))
        d_e = min(d_e, 0.08 * float(eps_safe))
        d_c = min(d_c, 0.15)
        return np.array([d_f, d_e, d_c, 0.0, 0.0, 0.0, 0.0], dtype=float)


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
    x_lo: np.ndarray = X_LO,
    x_hi: np.ndarray = X_HI,
    f_max: float = F_MAX_N,
    eps_safe: float = EPS_SAFE,
    cost_fn=cost_vector,
    lift_floor: float = 0.0,
    clear_safe_mm: float = CLEAR_SAFE_MM,
    use_2d_center_denoise: bool = True,
) -> tuple[np.ndarray, np.ndarray, float]:
    """Compute smooth 4-DoF RCM camera Jacobians (J_c_cam [10x4], J_h_cam [7x4]) with ZERO SOFA calls."""
    t0 = time.perf_counter()
    J_c_cam = np.zeros((10, 4), dtype=float)
    J_h_cam = np.zeros((7, 4), dtype=float)
    for k_cam in range(4):
        j = 3 + k_cam
        h = FD_DELTA[j]
        if need_clearance:
            x_p = x.copy()
            step = h if (x[j] + h <= x_hi[j]) else -h
            x_p[j] = np.clip(x[j] + step, x_lo[j], x_hi[j])
            dh = x_p[j] - x[j]
            if abs(dh) < 1e-6:
                continue
            pose_p = pose_from_x(port_name, x_p, delta=delta)
            ev_p = scene.evaluate_scope(pose_p, with_clearance=True)
            obs_p = _extract_obs(ev_p, pose_p, x_p, sp0, lift_floor=lift_floor, f_max=f_max, eps_safe=eps_safe, cost_fn=cost_fn, clear_safe_mm=clear_safe_mm, use_2d_center_denoise=use_2d_center_denoise)
            J_c_cam[:, k_cam] = (obs_p["c_vec"] - obs0["c_vec"]) / dh
            J_h_cam[:, k_cam] = (obs_p["h_vec"] - obs0["h_vec"]) / dh
        else:
            x_hi_p = x.copy()
            x_lo_p = x.copy()
            x_hi_p[j] = np.clip(x[j] + h, x_lo[j], x_hi[j])
            x_lo_p[j] = np.clip(x[j] - h, x_lo[j], x_hi[j])
            dh = x_hi_p[j] - x_lo_p[j]
            if abs(dh) < 1e-6:
                continue
            pose_hi = pose_from_x(port_name, x_hi_p, delta=delta)
            pose_lo = pose_from_x(port_name, x_lo_p, delta=delta)
            ev_hi = scene.evaluate_scope(pose_hi, with_clearance=False)
            ev_lo = scene.evaluate_scope(pose_lo, with_clearance=False)
            obs_hi = _extract_obs(ev_hi, pose_hi, x_hi_p, sp0, lift_floor=lift_floor, f_max=f_max, eps_safe=eps_safe, cost_fn=cost_fn, clear_safe_mm=clear_safe_mm)
            obs_lo = _extract_obs(ev_lo, pose_lo, x_lo_p, sp0, lift_floor=lift_floor, f_max=f_max, eps_safe=eps_safe, cost_fn=cost_fn, clear_safe_mm=clear_safe_mm)
            J_c_cam[:, k_cam] = (obs_hi["c_vec"] - obs_lo["c_vec"]) / dh
            J_h_cam[:, k_cam] = (obs_hi["h_vec"] - obs_lo["h_vec"]) / dh
    # Zero out discontinuous binary ray-hit cover row on camera Jacobian so occlusion
    # edge flips never kick the camera into sawtooth thrashing.  In the No_2D_Denoise
    # ablation this row is deliberately restored (finite-difference binary hit).
    if use_2d_center_denoise:
        J_c_cam[0, :] = 0.0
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
    x_lo: np.ndarray = X_LO,
    x_hi: np.ndarray = X_HI,
    f_max: float = F_MAX_N,
    eps_safe: float = EPS_SAFE,
    arc_slope: float = 0.38,
    arc_axis_xy: tuple[float, float] = (1.0, 0.0),
    use_arc_cone: bool = True,
    use_cam_cap: bool = True,
    delta_h: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray, float]:
    """Route B: Solve Pareto Gauss-Newton QP with embedded DT-CBF safety inequalities."""
    t0 = time.perf_counter()
    n_u = len(x)
    n_h = len(h0)
    w_use = _expand_w10(weights)
    W = np.diag(w_use)

    trust_eff = np.asarray(trust, dtype=float).copy()
    if use_cam_cap:
        trust_eff[3:] = np.minimum(trust_eff[3:], CAM_TRUST_CAP)
    reg_vec = REG_PER_DOF * (float(reg) / 0.20)
    H_u = 2.0 * (J_c.T @ W @ J_c + np.diag(reg_vec / (trust_eff ** 2)))
    H_u = 0.5 * (H_u + H_u.T)
    q_u = 2.0 * (J_c.T @ W @ c0)

    lb_u = np.maximum(-trust_eff, x_lo - x)
    ub_u = np.minimum(trust_eff, x_hi - x)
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

    h_scale = np.array([float(f_max), float(eps_safe), 2.0, 15.0, 20.0, 20.0, 0.25], dtype=float)
    gammas = np.array(
        [CBF_GAMMA_FORCE, CBF_GAMMA_STRAIN, CBF_GAMMA_CLEAR, CBF_GAMMA_THETA, CBF_GAMMA_DEPTH, CBF_GAMMA_DEPTH, CBF_GAMMA_EXP],
        dtype=float,
    )
    h_norm = h0 / h_scale
    J_h_norm = J_h / h_scale[:, None]
    delta_norm = np.zeros(n_h, dtype=float) if delta_h is None else (np.asarray(delta_h, dtype=float) / h_scale)
    cbf_lb = -gammas * h_norm + delta_norm

    rho_s = 800.0
    M_s = 250.0
    P_full = sp.block_diag([sp.csc_matrix(H_u), sp.diags(np.full(n_h, 2.0 * rho_s), format="csc")], format="csc")
    q_full = np.concatenate([q_u, np.full(n_h, M_s)])

    A_box = sp.eye(n_u + n_h, format="csc")
    A_cbf = sp.hstack([sp.csc_matrix(J_h_norm), sp.eye(n_h, format="csc")], format="csc")
    ax_x, ax_y = float(arc_axis_xy[0]), float(arc_axis_xy[1])
    arc_row = np.zeros((1, n_u + n_h), dtype=float)
    arc_row[0, 0] = ax_x
    arc_row[0, 1] = ax_y
    arc_row[0, 2] = float(arc_slope)
    A_arc = sp.csc_matrix(arc_row)
    if use_arc_cone:
        A_full = sp.vstack([A_box, A_cbf, A_arc], format="csc")
        arc_rhs = -(ax_x * float(x[0]) + ax_y * float(x[1]) + float(arc_slope) * float(x[2]))
        l_full = np.concatenate([lb_u, np.zeros(n_h), cbf_lb, np.array([-np.inf])])
        u_full = np.concatenate([ub_u, np.full(n_h, np.inf), np.full(n_h, np.inf), np.array([arc_rhs])])
    else:
        A_full = sp.vstack([A_box, A_cbf], format="csc")
        l_full = np.concatenate([lb_u, np.zeros(n_h), cbf_lb])
        u_full = np.concatenate([ub_u, np.full(n_h, np.inf), np.full(n_h, np.inf)])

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
    x_lo: np.ndarray = X_LO,
    x_hi: np.ndarray = X_HI,
    f_max: float = F_MAX_N,
    eps_safe: float = EPS_SAFE,
    cost_fn=cost_vector,
    viol_fn=hard_violation,
    arc_slope: float = 0.38,
    arc_axis_xy: tuple[float, float] = (1.0, 0.0),
    trust: np.ndarray | None = None,
    rcov_gain: float = 1.35,
    clear_safe_mm: float = CLEAR_SAFE_MM,
    use_concave_rcov: bool = True,
    use_2d_center_denoise: bool = True,
    use_arc_cone: bool = True,
    use_robust_cbf: bool = False,
    robust_beta: float = 1.5,
    robust_active_subspace: bool = True,
) -> dict:
    """Execute ONE model-free Smooth-RLS + Chain-Rule + DT-CBF-OSQP step (zero rollbacks)."""
    t_total0 = time.perf_counter()
    sp0 = scene.sight_proxy()
    obs0 = _extract_obs(ev_cur, pose_cur, x, sp0, lift_floor=lift_floor, f_max=f_max, eps_safe=eps_safe,
                        cost_fn=cost_fn, clear_safe_mm=clear_safe_mm,
                        use_concave_rcov=use_concave_rcov, use_2d_center_denoise=use_2d_center_denoise)

    J_c_tis, J_h_tis = _chain_rule_tissue_jacobians(
        estimator.J_phys, ev_cur, pose_cur, x, sp0, f_max=f_max, eps_safe=eps_safe,
        rcov_gain=rcov_gain, use_2d_center_denoise=use_2d_center_denoise,
    )

    need_clr_jac = bool(obs0["min_clear"] < 2.5)
    J_c_cam, J_h_cam, geom_ms = _camera_jacobians(
        scene, port_name, x, sp0, obs0, delta=delta, need_clearance=need_clr_jac,
        x_lo=x_lo, x_hi=x_hi, f_max=f_max, eps_safe=eps_safe, cost_fn=cost_fn, lift_floor=lift_floor,
        clear_safe_mm=clear_safe_mm, use_2d_center_denoise=use_2d_center_denoise,
    )

    J_c = np.hstack([J_c_tis, J_c_cam])
    J_h = np.hstack([J_h_tis, J_h_cam])

    # Clinical exposure-hold deadband: once CVS is 100% exposed within safe force/strain,
    # hold the retraction grasper steady (preventing micro-breathing across the cover=0.93<->1.00 edge)
    # while letting the 4-DoF laparoscope smoothly finish centering & framing.
    eff_mask = np.asarray(active_mask, dtype=bool).copy()
    if (
        float(ev_cur["cover"]) >= 0.99
        and float(ev_cur["F_r"]) <= 0.98 * float(f_max)
        and float(ev_cur["eps_max"]) <= 0.98 * float(eps_safe)
        and float(obs0["min_clear"]) >= float(clear_safe_mm)
    ):
        eff_mask[:3] = False

    trust_use = ONLINE_TRUST_STEP if trust is None else np.asarray(trust, dtype=float)
    delta_h = None
    if use_robust_cbf and use_cbf:
        _active = eff_mask[:3] if robust_active_subspace else np.ones(3, dtype=bool)
        delta_h = estimator.robust_barrier_margins(
            trust_use[:3], active_tis_mask=_active, f_max=f_max, eps_safe=eps_safe, beta=robust_beta,
        )

    du, slacks, osqp_ms = solve_cbf_osqp(
        obs0["c_vec"], obs0["h_vec"], J_c, J_h, x, eff_mask,
        weights=weights, trust=trust_use, use_cbf=use_cbf,
        x_lo=x_lo, x_hi=x_hi, f_max=f_max, eps_safe=eps_safe, arc_slope=arc_slope,
        arc_axis_xy=arc_axis_xy, use_arc_cone=use_arc_cone, use_cam_cap=use_2d_center_denoise,
        delta_h=delta_h,
    )

    x_new = np.clip(x + du, x_lo, x_hi)
    dp_tis = x_new[:3] - x[:3]

    sofa_ms = 0.0
    if float(np.linalg.norm(dp_tis)) > 1e-5:
        t_s0 = time.perf_counter()
        scene.settle_to(x_new[:3], max_steps=settle_max_steps, min_steps=6, f_tol=2e-3)
        sofa_ms = (time.perf_counter() - t_s0) * 1000.0

    t_g0 = time.perf_counter()
    # Zero-SOFA pure-kinematic camera guard: never step the camera into an occlusion cliff or hard violation
    if use_2d_center_denoise:
        ev_after_tis = scene.evaluate_scope(pose_cur, with_clearance=True)
        cov_base = float(ev_after_tis["cover"])
        viol_base = float(viol_fn(ev_after_tis, pose_cur))
        pose_new = pose_cur
        ev_new = ev_after_tis
        x_cam_accepted = x[3:].copy()
        dq_cam = x_new[3:] - x[3:]
        if float(np.linalg.norm(dq_cam)) > 1e-6:
            for a_cam in (1.0, 0.5, 0.25):
                xc_try = np.clip(x[3:] + a_cam * dq_cam, x_lo[3:], x_hi[3:])
                x_try = np.concatenate([x_new[:3], xc_try])
                p_try = pose_from_x(port_name, x_try, delta=delta)
                e_try = scene.evaluate_scope(p_try, with_clearance=True)
                v_try = float(viol_fn(e_try, p_try))
                if float(e_try["cover"]) >= cov_base - 0.04 and v_try <= viol_base + 1e-6:
                    pose_new = p_try
                    ev_new = e_try
                    x_cam_accepted = xc_try
                    break
        x_new = np.concatenate([x_new[:3], x_cam_accepted])
    else:
        # Ablation: no Camera Guard and no CAM_TRUST_CAP.
        pose_new = pose_from_x(port_name, x_new, delta=delta)
        ev_new = scene.evaluate_scope(pose_new, with_clearance=True)

    sp_new = scene.sight_proxy()
    obs_new = _extract_obs(ev_new, pose_new, x_new, sp_new, lift_floor=lift_floor, f_max=f_max, eps_safe=eps_safe,
                           cost_fn=cost_fn, clear_safe_mm=clear_safe_mm,
                           use_concave_rcov=use_concave_rcov, use_2d_center_denoise=use_2d_center_denoise)

    if float(np.linalg.norm(dp_tis)) >= 0.15:
        estimator.update(dp_tis=dp_tis, dy_phys=obs_new["y_phys"] - obs0["y_phys"])
    geom_ms += (time.perf_counter() - t_g0) * 1000.0

    total_ms = (time.perf_counter() - t_total0) * 1000.0
    return {
        "x": x_new,
        "ev": ev_new,
        "pose": pose_new,
        "cost": scalar_cost(obs_new["c_vec"], _expand_w10(weights)),
        "viol": viol_fn(ev_new, pose_new),
        "min_clear": obs_new["min_clear"],
        "cbf_slack_max": float(np.max(slacks)),
        "du_norm": float(np.linalg.norm(x_new - x)),
        "total_ms": total_ms,
        "sofa_ms": sofa_ms,
        "osqp_ms": osqp_ms,
        "geom_ms": geom_ms,
        "lam_P": float(np.max(np.linalg.eigvalsh(0.5 * (estimator.P + estimator.P.T)))),
        "lam_A": float(np.max(np.linalg.eigvalsh(0.5 * (estimator.P[np.ix_(np.flatnonzero(eff_mask[:3] if robust_active_subspace else np.ones(3, dtype=bool)), np.flatnonzero(eff_mask[:3] if robust_active_subspace else np.ones(3, dtype=bool)))] + 0.0)))) if np.any(eff_mask[:3] if robust_active_subspace else np.ones(3, dtype=bool)) else 0.0,
        "delta_h": (None if delta_h is None else np.asarray(delta_h, dtype=float).tolist()),
        "innov_norm": float(getattr(estimator, "last_err_norm", 0.0)),
    }
