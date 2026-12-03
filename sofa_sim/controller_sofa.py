#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage 4 hierarchical dual-arm controller for SOFA 3D FEM exposure.

Architecture (ported from v6.2 to SOFA + OSQP):
  - Slow layer: discrete surface grasp-point selection (proximal / mid / distal
    + lateral candidates) ranked on true SOFA 3D FEM steady-state force, strain,
    drag, and exposure.  It additionally returns a *mild lift seed* along
    (-0.35, 0, 0.94) that takes the flap out of the fully-occluded flat state
    (sight_proxy >= 0.35 or first edge exposure) while keeping
    F_r < 0.7 * F_MAX_N.  This is the Stage-4 fix for the zero-gradient trap.
  - Fast layer: 7-DoF continuous decision vector
        x = [dx, dy, dz, beta, az_rel, s_ins, roll]
    using decoupled finite-difference Jacobian (SOFA snapshot/restore for active
    retraction DOFs + zero-physics geometric ray-cast for 4-DoF RCM camera DOFs),
    solved via OSQP with trust-region & box bounds, followed by true-SOFA binary
    backtracking line search that enforces safety hard constraints.
  - Safety layer: hard force/strain/theta/standoff/trocar gates plus the three
    geometric clearances (scope-tissue, rod-tissue, sight-rod >= 0.5 mm).

The event-triggered rescue itself lives in ``closed_loop_methods.py`` so that
both the single-sample gate and the long batch experiments share one code path.
"""
from __future__ import annotations

import time
import numpy as np
import scipy.sparse as sp
import osqp

from flap_scene import (
    D_HI,
    D_LO,
    DELTA_DEFAULT,
    MIN_CLEAR_MM,
    PORTS,
    ROI_CENTER_REST,
    THETA_MAX,
    SofaFlapExposureScene,
    framing_scope_pose,
    scope_pose,
    unit,
)

# ---------------------------------------------------------------------------
# Calibrated SOFA 3D FEM physical & safety parameters (E = 30 kPa, dt = 0.025 s)
# Distal full-exposure steady-state: F_r ~ 0.11-0.14 N, eps_max ~ 0.19
# Hard limits set at ~1.8x distal full-exposure steady-state.
# ---------------------------------------------------------------------------
SOFA_E_PA = 30000.0
SOFA_NU = 0.45
SOFA_DT = 0.025
SOFA_RAYLEIGH_K = 0.04
SOFA_RAYLEIGH_M = 0.08

F_MAX_N = 0.30          # N, calibrated hard retraction force limit (~1.6-1.8x exposure peak)
EPS_SAFE = 0.35         # max tet principal strain hard limit
L_TROCAR_MAX = 60.0     # trocar load proxy hard limit

# Decision vector bounds: x = [dx, dy, dz, beta, az_rel, s_ins, roll]
# dx <= 0 prevents forward axial stretching of the root-clamped flap
X_LO = np.array([-45.0, -24.0,  0.0, 20.0, -45.0, 105.0, -60.0], dtype=float)
X_HI = np.array([  0.0,  24.0, 48.0, 35.0,  45.0, 240.0,  60.0], dtype=float)

# Per-step trust region
TRUST_STEP = np.array([4.5, 4.5, 6.5, 3.0, 6.0, 14.0, 10.0], dtype=float)

# Finite-difference perturbation steps (dx negative = fold-back direction)
FD_DELTA = np.array([-2.5, 2.5, 2.5, 0.8, 1.5, 3.5, 3.0], dtype=float)

# 9-component Gauss-Newton residual weights:
# [r_cov, r_lift, r_ctr, r_dep, r_inc, r_force, r_strain, r_tro, r_skew]
W_DEFAULT = np.array([18.0, 12.0, 10.0, 3.0, 6.0, 1.8, 1.0, 0.25, 0.15], dtype=float)

# Slow-layer surface grasp candidates (x_mm, y_mm)
GRASP_CANDIDATES = [
    ("proximal_c", (32.0,   0.0)),
    ("mid_c",      (44.0,   0.0)),
    ("mid_l",      (44.0, -14.0)),
    ("mid_r",      (44.0,  14.0)),
    ("distal_c",   (56.0,   0.0)),
    ("distal_l",   (56.0, -14.0)),
    ("distal_r",   (56.0,  14.0)),
]

# Mild lift seed direction used by the slow layer (Stage-4 zero-gradient fix)
LIFT_SEED_DIR = unit(np.array([-0.35, 0.0, 0.94], dtype=float))
LIFT_SEED_SP = 0.35              # target sight proxy of the seed
LIFT_SEED_F_FRAC = 0.70          # F_r must stay below this fraction of F_MAX_N
PROBE_PULL_DIR = unit(np.array([-0.40, 0.0, 0.92], dtype=float))


def make_calibrated_scene(
    grasp_xy_mm: tuple[float, float],
    kappa: float = 1.0,
    young_modulus_pa: float = SOFA_E_PA,
    roi_shift_xy_mm: tuple[float, float] = (0.0, 0.0),
    delta_deg: float = DELTA_DEFAULT,
) -> SofaFlapExposureScene:
    """Create a Stage 3/4 calibrated quasi-static SOFA 3D FEM scene."""
    return SofaFlapExposureScene(
        grasp_xy_mm=grasp_xy_mm,
        kappa=kappa,
        young_modulus_pa=young_modulus_pa,
        poisson_ratio=SOFA_NU,
        dt=SOFA_DT,
        rayleigh_stiffness=SOFA_RAYLEIGH_K,
        rayleigh_mass=SOFA_RAYLEIGH_M,
        roi_shift_xy_mm=roi_shift_xy_mm,
        delta_deg=delta_deg,
    )


def trocar_load(port_name: str, pose: dict) -> float:
    """v6.2 trocar load proxy: angular deviation from clinical access + excess depth."""
    _, b0, a0 = PORTS[port_name]
    b_rad, a_rad = np.deg2rad(b0), np.deg2rad(a0)
    a_nom = np.array([np.cos(b_rad) * np.cos(a_rad), np.cos(b_rad) * np.sin(a_rad), -np.sin(b_rad)])
    lat = float(np.degrees(np.arccos(np.clip(float(pose["shaft"] @ a_nom), -1.0, 1.0))))
    depth = max(0.0, float(pose["s_ins"]) - 170.0)
    return lat + 0.25 * depth


def pose_from_x(port_name: str, x: np.ndarray, delta: float = DELTA_DEFAULT) -> dict:
    return scope_pose(
        port_name,
        beta=float(x[3]),
        az_rel=float(x[4]),
        s_ins=float(x[5]),
        roll=float(x[6]),
        delta=delta,
    )


def cost_vector(ev: dict, pose: dict, x: np.ndarray, sight_proxy: float) -> np.ndarray:
    """9-component full-rank Pareto residual vector (lower is better).

    [r_cov, r_lift, r_ctr, r_dep, r_inc, r_force, r_strain, r_tro, r_skew]
    """
    cover = float(ev["cover"])
    res_ctr = float(ev["res_center"])
    depth = float(ev["depth_mm"])
    theta = float(ev["theta_deg"])
    f_r = float(ev["F_r"])
    eps = float(ev["eps_max"])

    r_cov = 1.0 - cover
    r_lift = max(0.0, 0.90 - float(sight_proxy)) * (1.0 - 0.90 * cover)
    r_ctr = res_ctr
    r_dep = (max(0.0, 50.0 - depth) + max(0.0, depth - 108.0)) / 30.0
    r_inc = max(0.0, theta - 48.0) / 18.0
    r_force = f_r / F_MAX_N
    r_strain = eps / EPS_SAFE
    l_tro = trocar_load(pose["port_name"], pose)
    r_tro = 0.5 * (l_tro / 30.0) + 0.25 * (abs(float(x[4])) / 35.0)
    r_skew = 0.20 * (abs(float(x[6])) / 40.0) + 0.08 * (abs(float(x[1])) / 20.0)

    return np.array(
        [r_cov, r_lift, r_ctr, r_dep, r_inc, r_force, r_strain, r_tro, r_skew],
        dtype=float,
    )


def scalar_cost(c_vec: np.ndarray, weights: np.ndarray = W_DEFAULT) -> float:
    return float(np.sum(np.asarray(weights, dtype=float) * (c_vec ** 2)))


def clearance_violation(ev: dict) -> float:
    """Normalised hard violation of the three geometric clearances (0 = safe)."""
    clear = ev.get("clearance")
    if not clear:
        return 0.0
    v = 0.0
    for key in ("scope_tissue", "rod_tissue", "sight_rod"):
        v += max(0.0, MIN_CLEAR_MM - float(clear[key])) / MIN_CLEAR_MM
    return float(v)


def clearance_ok(ev: dict) -> bool:
    clear = ev.get("clearance")
    if not clear:
        return False
    return all(float(clear[k]) >= MIN_CLEAR_MM for k in ("scope_tissue", "rod_tissue", "sight_rod"))


def hard_violation(ev: dict, pose: dict) -> float:
    """Non-negative sum of normalized hard safety violations (0.0 = strictly feasible)."""
    v = 0.0
    v += max(0.0, float(ev["F_r"]) - F_MAX_N) / F_MAX_N
    v += max(0.0, float(ev["eps_max"]) - EPS_SAFE) / EPS_SAFE
    v += max(0.0, float(ev["theta_deg"]) - THETA_MAX) / 15.0
    depth = float(ev["depth_mm"])
    v += max(0.0, D_LO - depth) / 20.0
    v += max(0.0, depth - D_HI) / 20.0
    v += max(0.0, trocar_load(pose["port_name"], pose) - L_TROCAR_MAX) / 20.0
    v += clearance_violation(ev)
    return float(v)


# ---------------------------------------------------------------------------
# Slow Layer: Discrete Grasp-Point Selection + Lift Seed + Event Detector
# ---------------------------------------------------------------------------
def _find_lift_seed(
    port_name: str,
    grasp_xy: tuple[float, float],
    kappa: float = 1.0,
    young_modulus_pa: float = SOFA_E_PA,
    roi_shift_xy_mm: tuple[float, float] = (0.0, 0.0),
    delta: float = DELTA_DEFAULT,
) -> dict:
    """Search a mild lift seed along LIFT_SEED_DIR for the selected grasp point.

    Contract: sight_proxy >= 0.35 (or the first exposed edge) while strictly
    F_r < 0.7 * F_MAX_N.  If even the smallest seed exceeds the force budget the
    largest safe amplitude is returned instead (never an unsafe seed).
    """
    roi_center = ROI_CENTER_REST + np.array([roi_shift_xy_mm[0], roi_shift_xy_mm[1], 0.0])
    pose0 = framing_scope_pose(port_name, roi_center, standoff_mm=76.0, delta=delta)
    sc = make_calibrated_scene(grasp_xy, kappa, young_modulus_pa, roi_shift_xy_mm, delta)
    sc.settle_to(np.zeros(3), max_steps=20, min_steps=8, f_tol=2e-3)
    f_budget = LIFT_SEED_F_FRAC * F_MAX_N
    best = {
        "amp_mm": 0.0,
        "disp_mm": [0.0, 0.0, 0.0],
        "sight_proxy": float(sc.sight_proxy()),
        "F_r_N": float(sc.evaluate_scope(pose0)["F_r"]),
        "cover": 0.0,
        "reached": False,
    }
    for amp in np.arange(2.0, 30.5, 2.0):
        disp = float(amp) * LIFT_SEED_DIR
        sc.settle_to(disp, max_steps=18, min_steps=5, f_tol=2e-3)
        ev = sc.evaluate_scope(pose0)
        sp = float(sc.sight_proxy())
        f_r = float(ev["F_r"])
        if f_r >= f_budget:
            break
        best = {
            "amp_mm": float(amp),
            "disp_mm": [float(v) for v in disp],
            "sight_proxy": sp,
            "F_r_N": f_r,
            "cover": float(ev["cover"]),
            "reached": bool(sp >= LIFT_SEED_SP or ev["cover"] >= 0.02),
        }
        if best["reached"]:
            break
    sc.close()
    return best


def select_best_grasp(
    port_name: str,
    candidates: list[tuple[str, tuple[float, float]]] = GRASP_CANDIDATES,
    kappa: float = 1.0,
    young_modulus_pa: float = SOFA_E_PA,
    roi_shift_xy_mm: tuple[float, float] = (0.0, 0.0),
    delta: float = DELTA_DEFAULT,
    with_seed: bool = True,
) -> dict:
    """Score candidate surface grasp points on true SOFA 3D FEM probe retraction."""
    t0 = time.perf_counter()
    roi_center = ROI_CENTER_REST + np.array([roi_shift_xy_mm[0], roi_shift_xy_mm[1], 0.0])
    pose0 = framing_scope_pose(port_name, roi_center, standoff_mm=76.0, delta=delta)
    probe_disp = 26.0 * PROBE_PULL_DIR

    scored = []
    for name, xy in candidates:
        sc = make_calibrated_scene(xy, kappa, young_modulus_pa, roi_shift_xy_mm, delta)
        sc.settle_to(probe_disp, max_steps=35, min_steps=10, f_tol=2e-3)
        ev = sc.evaluate_scope(pose0)
        clear = sc.clearance_terms(pose0)
        sc.close()

        f_r = max(float(ev["F_r"]), 0.02)
        cover = float(ev["cover"])
        drag = float(ev["roi_drag_mm"])
        eps = float(ev["eps_max"])

        # Balanced lever-arm + exposure + drag + strain priority (matches v6.2 slow layer)
        score = (
            1.6 * cover
            + 0.12 * (cover / f_r)
            - 0.12 * drag
            - 2.8 * eps
            - 2.5 * max(0.0, f_r - F_MAX_N)
        )
        scored.append(
            {
                "name": name,
                "xy_mm": xy,
                "score": round(float(score), 4),
                "cover": round(cover, 4),
                "F_r_N": round(f_r, 4),
                "eps_max": round(eps, 4),
                "drag_mm": round(drag, 2),
                "clearance_mm": {k: round(float(v), 3) for k, v in clear.items()},
            }
        )

    scored.sort(key=lambda r: r["score"], reverse=True)
    best = scored[0]
    seed = {
        "amp_mm": 0.0,
        "disp_mm": [0.0, 0.0, 0.0],
        "sight_proxy": 0.0,
        "F_r_N": 0.0,
        "cover": 0.0,
        "reached": False,
    }
    if with_seed:
        seed = _find_lift_seed(
            port_name,
            tuple(best["xy_mm"]),
            kappa=kappa,
            young_modulus_pa=young_modulus_pa,
            roi_shift_xy_mm=roi_shift_xy_mm,
            delta=delta,
        )
    elapsed_s = time.perf_counter() - t0
    return {
        "best": best,
        "ranking": scored,
        "lift_seed": seed,
        "elapsed_s": elapsed_s,
    }


def should_replan(ev: dict, cover_hist: list[float], step_idx: int) -> tuple[bool, str]:
    """Event-triggered slow-layer replanning detector (zero-gradient / force / stall)."""
    if step_idx >= 6 and float(ev["cover"]) < 0.05:
        if max(cover_hist[-4:]) < 0.05:
            return True, "zero_gradient"
    if float(ev["F_r"]) > 0.95 * F_MAX_N and float(ev["cover"]) < 0.90:
        return True, "force_limit"
    if step_idx >= 10 and float(ev["cover"]) < 0.995:
        if max(cover_hist[-5:]) - min(cover_hist[-5:]) < 0.01:
            return True, "stall"
    return False, ""


# ---------------------------------------------------------------------------
# Fast Layer: Finite-Difference Jacobian + OSQP + Binary Backtracking
# ---------------------------------------------------------------------------
def solve_osqp_step(
    c0: np.ndarray,
    J: np.ndarray,
    x: np.ndarray,
    active_mask: np.ndarray,
    weights: np.ndarray = W_DEFAULT,
    trust: np.ndarray = TRUST_STEP,
    reg: float = 0.15,
) -> tuple[np.ndarray, float]:
    """Solve box-constrained Gauss-Newton QP via OSQP. Returns (du, solve_ms)."""
    t0 = time.perf_counter()
    n = len(x)
    W = np.diag(np.asarray(weights, dtype=float))

    # Quadratic objective: min ||W^{1/2}(c0 + J du)||^2 + reg * ||du / trust||^2
    H_scale = np.diag(reg / (trust ** 2))
    P_dense = 2.0 * (J.T @ W @ J + H_scale)
    P_dense = 0.5 * (P_dense + P_dense.T)
    q = 2.0 * (J.T @ W @ c0)

    # Combine trust-region bounds, global box bounds, and active DOF mask
    lb = np.maximum(-trust, X_LO - x)
    ub = np.minimum(trust, X_HI - x)
    lb = np.where(active_mask, lb, 0.0)
    ub = np.where(active_mask, ub, 0.0)

    P_csc = sp.csc_matrix(P_dense)
    A_csc = sp.eye(n, format="csc")

    prob = osqp.OSQP()
    prob.setup(
        P=P_csc,
        q=q,
        A=A_csc,
        l=lb,
        u=ub,
        verbose=False,
        eps_abs=1e-6,
        eps_rel=1e-6,
        max_iter=400,
    )
    res = prob.solve()
    solve_ms = (time.perf_counter() - t0) * 1000.0

    if res.x is None or not np.all(np.isfinite(res.x)):
        return np.zeros(n, dtype=float), solve_ms
    du = np.clip(np.asarray(res.x, dtype=float), lb, ub)
    return du, solve_ms


def fast_qp_step(
    scene: SofaFlapExposureScene,
    port_name: str,
    x: np.ndarray,
    active_mask: np.ndarray,
    weights: np.ndarray = W_DEFAULT,
    settle_max_steps: int = 24,
    delta: float = DELTA_DEFAULT,
    trust: np.ndarray = TRUST_STEP,
) -> dict:
    """Execute one fast-layer closed-loop step (FD Jacobian + OSQP + backtracking)."""
    t_total0 = time.perf_counter()
    sofa_time_s = 0.0
    geom_time_s = 0.0

    # Current state evaluation (already settled on entry)
    pose0 = pose_from_x(port_name, x, delta)
    t_g = time.perf_counter()
    ev0 = scene.evaluate_scope(pose0, with_clearance=True)
    sp0 = scene.sight_proxy()
    geom_time_s += time.perf_counter() - t_g
    c0 = cost_vector(ev0, pose0, x, sp0)
    J0 = scalar_cost(c0, weights)
    v0 = hard_violation(ev0, pose0)

    snap0 = scene.snapshot()

    # 1. Decoupled finite-difference Jacobian (9 x 7)
    J = np.zeros((len(c0), 7), dtype=float)
    for j in range(7):
        if not active_mask[j]:
            continue
        if j < 3:
            # Tissue retraction DOF: run SOFA quasi-static perturbation then restore
            h = FD_DELTA[j]
            if x[j] + h > X_HI[j] or x[j] + h < X_LO[j]:
                h = -h
            x_p = x.copy()
            x_p[j] = np.clip(x[j] + h, X_LO[j], X_HI[j])
            dh = x_p[j] - x[j]
            if abs(dh) < 1e-6:
                continue
            t_s0 = time.perf_counter()
            scene.settle_to(x_p[:3], max_steps=settle_max_steps, min_steps=6, f_tol=2e-3)
            sofa_time_s += time.perf_counter() - t_s0
            t_g = time.perf_counter()
            ev_p = scene.evaluate_scope(pose0)
            sp_p = scene.sight_proxy()
            geom_time_s += time.perf_counter() - t_g
            scene.restore(snap0)
            c_p = cost_vector(ev_p, pose0, x_p, sp_p)
            J[:, j] = (c_p - c0) / dh
        else:
            # Camera RCM DOF: exact central difference, zero SOFA physics needed!
            h = FD_DELTA[j]
            x_hi = x.copy()
            x_lo = x.copy()
            x_hi[j] = np.clip(x[j] + h, X_LO[j], X_HI[j])
            x_lo[j] = np.clip(x[j] - h, X_LO[j], X_HI[j])
            dh = x_hi[j] - x_lo[j]
            if abs(dh) < 1e-6:
                continue
            pose_hi = pose_from_x(port_name, x_hi, delta)
            pose_lo = pose_from_x(port_name, x_lo, delta)
            t_g = time.perf_counter()
            c_hi = cost_vector(scene.evaluate_scope(pose_hi), pose_hi, x_hi, sp0)
            c_lo = cost_vector(scene.evaluate_scope(pose_lo), pose_lo, x_lo, sp0)
            geom_time_s += time.perf_counter() - t_g
            J[:, j] = (c_hi - c_lo) / dh

    # 2. OSQP solve
    du, osqp_ms = solve_osqp_step(c0, J, x, active_mask, weights=weights, trust=trust)

    # 3. True-SOFA binary backtracking line search with hard safety gate
    accepted = False
    x_new = x.copy()
    ev_new = ev0
    pose_new = pose0
    cost_new = J0
    viol_new = v0

    if np.linalg.norm(du) > 1e-6:
        for alpha in (1.0, 0.5, 0.25, 0.125, 0.0625):
            x_try = np.clip(x + alpha * du, X_LO, X_HI)
            tissue_moved = np.linalg.norm(x_try[:3] - x[:3]) > 1e-5
            if tissue_moved:
                t_s0 = time.perf_counter()
                scene.settle_to(x_try[:3], max_steps=settle_max_steps, min_steps=6, f_tol=2e-3)
                sofa_time_s += time.perf_counter() - t_s0
            pose_try = pose_from_x(port_name, x_try, delta)
            t_g = time.perf_counter()
            ev_try = scene.evaluate_scope(pose_try, with_clearance=True)
            sp_try = scene.sight_proxy() if tissue_moved else sp0
            geom_time_s += time.perf_counter() - t_g
            c_try = cost_vector(ev_try, pose_try, x_try, sp_try)
            J_try = scalar_cost(c_try, weights)
            v_try = hard_violation(ev_try, pose_try)

            # Accept if safety does not worsen AND (cost drops OR violation strictly drops)
            safe_ok = (v_try <= v0 + 1e-6)
            improved = (J_try < J0 - 1e-5) or (v_try < v0 - 1e-4)
            if safe_ok and improved:
                x_new = x_try
                ev_new = ev_try
                pose_new = pose_try
                cost_new = J_try
                viol_new = v_try
                accepted = True
                break
            if tissue_moved:
                scene.restore(snap0)

    total_ms = (time.perf_counter() - t_total0) * 1000.0
    return {
        "x": x_new,
        "ev": ev_new,
        "pose": pose_new,
        "cost": cost_new,
        "viol": viol_new,
        "accepted": accepted,
        "total_ms": total_ms,
        "sofa_ms": sofa_time_s * 1000.0,
        "osqp_ms": osqp_ms,
        "geom_ms": geom_time_s * 1000.0,
    }