#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Benchmark-2 controller adapter: same hierarchical OSQP logic, GB thresholds.

The fast layer is a thin Benchmark-2 copy of ``controller_sofa.fast_qp_step``:
7-DoF decision vector ``[dx, dy, dz, beta, az_rel, s_ins, roll]``, decoupled
finite-difference Jacobian (true SOFA snapshot/restore for tissue DOFs, exact
geometry for camera DOFs), OSQP box QP, then true-SOFA backtracking with hard
force/strain/standoff/incidence/trocar/clearance gates.

Calibration (from verify_gb_physics.py, fundus full exposure):
  L_low  fundus (-8,-8,22) mm: F ~ 0.86 N, eps ~ 0.32
  U_mid  fundus (-16,0,26) mm: F ~ 1.04 N, eps ~ 0.52
  => F_MAX = 1.45 N (~1.7x L_low exposure), EPS_SAFE = 0.55 (~1.7x L_low)
"""
from __future__ import annotations

import time
import numpy as np

from flap_scene import DELTA_DEFAULT, FOV_HALF, MIN_CLEAR_MM, PORTS, framing_scope_pose, scope_pose, unit
from controller_sofa import pose_from_x, solve_osqp_step, trocar_load
from gallbladder_scene import (
    GB_EPS_SAFE,
    GB_F_MAX_N,
    GB_GRASP_PRESETS,
    GB_TARGET_CENTER,
    SofaGallbladderScene,
    gb_profile,
)

GB_F_MAX_N = 1.50
GB_EPS_SAFE = 0.60
GB_L_TROCAR_MAX = 60.0

# Decision vector [dx, dy, dz, beta, az_rel, s_ins, roll]
GB_X_LO = np.array([-30.0, -24.0, 0.0, 20.0, -45.0, 105.0, -60.0], dtype=float)
GB_X_HI = np.array([0.0, 24.0, 40.0, 35.0, 45.0, 240.0, 60.0], dtype=float)
GB_TRUST = np.array([6.0, 6.0, 7.0, 3.0, 6.0, 14.0, 10.0], dtype=float)
GB_FD_DELTA = np.array([-2.5, 2.5, 2.5, 0.8, 1.5, 3.5, 3.0], dtype=float)
GB_W = np.array([18.0, 12.0, 10.0, 3.0, 6.0, 1.8, 1.0, 0.25, 0.15], dtype=float)

GB_PULL_DIR = unit(np.array([-0.50, 0.0, 0.866], dtype=float))
GB_LIFT_DIR = unit(np.array([-0.45, 0.0, 0.893], dtype=float))

GB_GRASP_CANDIDATES = [
    ("neck", (14.0, 0.0)),
    ("body", (34.0, 0.0)),
    ("fundus_c", (52.0, 0.0)),
]



def gb_framing_pose(port_name: str, target_mm, standoff_mm: float = 76.0,
                    delta: float = DELTA_DEFAULT) -> dict:
    """Fast coarse-to-fine framing search (~0.06 s vs ~1.4 s full grid).

    The full Benchmark-1 grid is 31x21x51 = 33k poses; the anatomy only needs a
    tenth of that resolution to land on the same beta/az/standoff basin.
    """
    port, b0, a0 = PORTS[port_name]
    target_mm = np.asarray(target_mm, dtype=float)

    def score_of(pose):
        d = target_mm - pose["tip"]
        dist = float(np.linalg.norm(d))
        z = float(d @ pose["axis"])
        if z < 35.0 or dist < 48.0 or dist > 108.0:
            return None
        rad = float(np.hypot(d @ pose["right"], d @ pose["up"]) / z / np.tan(np.deg2rad(FOV_HALF)))
        return (
            25.0 * rad ** 2
            + 0.5 * ((dist - standoff_mm) / 40.0) ** 2
            + 0.01 * ((pose["beta"] - b0) / 10.0) ** 2
        )

    best = (1e18, None)
    for beta in np.linspace(20.0, 35.0, 7):
        for az in np.linspace(-20.0, 20.0, 11):
            for s in np.linspace(110.0, 230.0, 16):
                pose = scope_pose(port_name, beta, az, s, roll=0.0, delta=delta)
                sc = score_of(pose)
                if sc is not None and sc < best[0]:
                    best = (sc, (beta, az, s))
    beta0, az0, s0 = best[1]
    for beta in np.clip(np.linspace(beta0 - 1.0, beta0 + 1.0, 5), 20.0, 35.0):
        for az in np.linspace(az0 - 3.0, az0 + 3.0, 5):
            for s in np.linspace(s0 - 8.0, s0 + 8.0, 5):
                pose = scope_pose(port_name, beta, az, s, roll=0.0, delta=delta)
                sc = score_of(pose)
                if sc is not None and sc < best[0]:
                    best = (sc, (beta, az, s))
    return scope_pose(port_name, *best[1], roll=0.0, delta=delta)

def gb_grasp_point(x_mm: float, y_mm: float) -> np.ndarray:
    u = float(np.clip((x_mm - 5.0) / 53.0, 0.0, 1.0))
    _, _, rz = gb_profile(u)
    z_bottom = -8.0 + 1.1 * np.sin(np.pi * u) ** 2
    return np.array([x_mm, y_mm, z_bottom + rz], dtype=float)


def make_gb_scene(
    case: dict,
    grasp_xy: tuple[float, float],
    presettle: bool = True,
    **kwargs,
) -> SofaGallbladderScene:
    gp = case.get("grasp_point_3d_mm")
    if gp is None:
        gp = gb_grasp_point(float(grasp_xy[0]), float(grasp_xy[1]))
    else:
        gp = tuple(float(v) for v in gp)
    return SofaGallbladderScene(
        grasp_point_mm=gp,
        kappa=case["kappa"],
        young_modulus_pa=case["young_modulus_pa"],
        anatomy_shift_xy_mm=(case["dx_mm"], case["dy_mm"]),
        anatomy_yaw_deg=float(case.get("yaw_deg", 0.0)),
        delta_deg=case["delta"],
        presettle=presettle,
        **kwargs,
    )


def gb_clearance_violation(ev: dict) -> float:
    clear = ev.get("clearance") or {}
    v = 0.0
    for key in ("scope_tissue", "rod_tissue", "sight_rod"):
        v += max(0.0, MIN_CLEAR_MM - float(clear.get(key, MIN_CLEAR_MM))) / MIN_CLEAR_MM
    return float(v)


def gb_clearance_ok(ev: dict) -> bool:
    clear = ev.get("clearance") or {}
    return bool(clear) and all(float(clear[k]) >= MIN_CLEAR_MM for k in ("scope_tissue", "rod_tissue", "sight_rod"))


def gb_hard_violation(ev: dict, pose: dict) -> float:
    v = 0.0
    v += max(0.0, float(ev["F_r"]) - GB_F_MAX_N) / GB_F_MAX_N
    v += max(0.0, float(ev["eps_max"]) - GB_EPS_SAFE) / GB_EPS_SAFE
    v += max(0.0, float(ev["theta_deg"]) - 65.0) / 15.0
    depth = float(ev["depth_mm"])
    v += max(0.0, 35.0 - depth) / 20.0
    v += max(0.0, depth - 120.0) / 20.0
    v += max(0.0, trocar_load(pose["port_name"], pose) - GB_L_TROCAR_MAX) / 20.0
    v += gb_clearance_violation(ev)
    return float(v)


def gb_cost_vector(ev: dict, pose: dict, x: np.ndarray, sight_proxy: float) -> np.ndarray:
    cover = float(ev["cover"])
    r_cov = 1.0 - cover
    r_lift = max(0.0, 0.90 - float(sight_proxy)) * (1.0 - 0.90 * cover)
    r_ctr = float(ev["res_center"])
    depth = float(ev["depth_mm"])
    theta = float(ev["theta_deg"])
    r_dep = (max(0.0, 50.0 - depth) + max(0.0, depth - 108.0)) / 30.0
    r_inc = max(0.0, theta - 48.0) / 18.0
    r_force = float(ev["F_r"]) / GB_F_MAX_N
    r_strain = float(ev["eps_max"]) / GB_EPS_SAFE
    l_tro = trocar_load(pose["port_name"], pose)
    r_tro = 0.5 * (l_tro / 30.0) + 0.25 * (abs(float(x[4])) / 35.0)
    r_skew = 0.20 * (abs(float(x[6])) / 40.0) + 0.08 * (abs(float(x[1])) / 20.0)
    return np.array(
        [r_cov, r_lift, r_ctr, r_dep, r_inc, r_force, r_strain, r_tro, r_skew], dtype=float
    )


def gb_scalar_cost(c: np.ndarray, weights: np.ndarray = GB_W) -> float:
    return float(np.sum(np.asarray(weights, float) * (np.asarray(c, float) ** 2)))


def gb_should_replan(ev: dict, cover_hist: list[float], step_idx: int) -> tuple[bool, str]:
    if step_idx >= 6 and float(ev["cover"]) < 0.05:
        if max(cover_hist[-4:]) < 0.05:
            return True, "zero_gradient"
    if float(ev["F_r"]) > 0.95 * GB_F_MAX_N and float(ev["cover"]) < 0.90:
        return True, "force_limit"
    if step_idx >= 10 and float(ev["cover"]) < 0.995:
        if max(cover_hist[-5:]) - min(cover_hist[-5:]) < 0.01:
            return True, "stall"
    return False, ""


def _find_lift_seed(case: dict, grasp_xy, max_amp: float = 28.0) -> dict:
    pose0 = case_pose0(case)
    sc = make_gb_scene(case, grasp_xy, presettle=True)
    f_budget = 0.7 * GB_F_MAX_N
    best = {
        "amp_mm": 0.0,
        "disp_mm": [0.0, 0.0, 0.0],
        "sight_proxy": float(sc.sight_proxy()),
        "F_r_N": float(sc.evaluate_scope(pose0)["F_r"]),
        "cover": 0.0,
        "reached": False,
    }
    for amp in np.arange(3.0, max_amp + 0.1, 3.0):
        disp = float(amp) * GB_LIFT_DIR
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
            "reached": bool(sp >= 0.35 or ev["cover"] >= 0.02),
        }
        if best["reached"]:
            break
    sc.close()
    del sc
    return best


def gb_select_best_grasp(
    case: dict,
    candidates=GB_GRASP_CANDIDATES,
    with_seed: bool = True,
    probe_amp: float = 26.0,
) -> dict:
    t0 = time.perf_counter()
    pose0 = case_pose0(case)
    probe = probe_amp * GB_PULL_DIR
    scored = []
    best_scene = None
    best_score = -1e9
    for name, xy in candidates:
        sc = make_gb_scene(case, xy, presettle=False)
        sc.settle_to(probe, max_steps=26, min_steps=7, f_tol=2e-3)
        ev = sc.evaluate_scope(pose0)
        f_r = max(float(ev["F_r"]), 0.05)
        score = (
            1.6 * float(ev["cover"])
            + 0.15 * (float(ev["cover"]) / f_r)
            - 0.08 * float(ev["roi_drag_mm"])
            - 1.5 * float(ev["eps_max"])
            - 2.5 * max(0.0, float(ev["F_r"]) - GB_F_MAX_N)
        )
        scored.append(
            {
                "name": name,
                "xy_mm": list(xy),
                "score": round(float(score), 4),
                "cover": round(float(ev["cover"]), 4),
                "F_r_N": round(float(ev["F_r"]), 4),
                "eps_max": round(float(ev["eps_max"]), 4),
                "drag_mm": round(float(ev["roi_drag_mm"]), 2),
                "cover_duct": round(float(ev["cover_duct"]), 4),
                "cover_artery": round(float(ev["cover_artery"]), 4),
            }
        )
        if score > best_score:
            if best_scene is not None:
                best_scene.close()
                del best_scene
            best_scene = sc
            best_score = score
        else:
            sc.close()
            del sc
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
    if with_seed and best_scene is not None:
        # Reuse the winning probe scene for a cheap 10 mm warm start (no extra
        # scene build), keeping the slow layer under its 1 s budget.
        amp = 10.0
        disp = amp * GB_LIFT_DIR
        best_scene.settle_to(disp, max_steps=16, min_steps=5, f_tol=2e-3)
        ev = best_scene.evaluate_scope(pose0)
        seed = {
            "amp_mm": amp,
            "disp_mm": [float(v) for v in disp],
            "sight_proxy": float(best_scene.sight_proxy()),
            "F_r_N": float(ev["F_r"]),
            "cover": float(ev["cover"]),
            "reached": bool(ev["cover"] >= 0.02),
        }
    if best_scene is not None:
        best_scene.close()
        del best_scene
    return {
        "best": best,
        "ranking": scored,
        "lift_seed": seed,
        "elapsed_s": float(time.perf_counter() - t0),
    }


def case_pose0(case: dict) -> dict:
    shift = np.array([case["dx_mm"], case["dy_mm"], 0.0])
    base = gb_framing_pose(
        case["port"], GB_TARGET_CENTER + shift, standoff_mm=76.0, delta=case["delta"]
    )
    beta = float(np.clip(base["beta"] + case["dbeta_deg"], 20.0, 35.0))
    az = float(np.clip(base["az_rel"] + case["daz_deg"], -20.0, 20.0))
    s_ins = float(np.clip(base["s_ins"] + case["ds_mm"], 110.0, 235.0))
    return scope_pose(case["port"], beta, az, s_ins, roll=0.0, delta=case["delta"])


def gb_fast_qp_step(
    scene: SofaGallbladderScene,
    port_name: str,
    x: np.ndarray,
    active_mask: np.ndarray,
    weights: np.ndarray = GB_W,
    settle_max_steps: int = 24,
    delta: float = DELTA_DEFAULT,
    trust: np.ndarray = GB_TRUST,
) -> dict:
    """One fast-layer step: FD Jacobian + OSQP + true-SOFA backtracking."""
    t_total0 = time.perf_counter()
    sofa_time_s = 0.0
    geom_time_s = 0.0

    pose0 = pose_from_x(port_name, x, delta)
    t_g = time.perf_counter()
    ev0 = scene.evaluate_scope(pose0, with_clearance=True)
    sp0 = scene.sight_proxy()
    geom_time_s += time.perf_counter() - t_g
    c0 = gb_cost_vector(ev0, pose0, x, sp0)
    J0 = gb_scalar_cost(c0, weights)
    v0 = gb_hard_violation(ev0, pose0)
    snap0 = scene.snapshot()

    J = np.zeros((len(c0), 7), dtype=float)
    for j in range(7):
        if not active_mask[j]:
            continue
        if j < 3:
            h = GB_FD_DELTA[j]
            if x[j] + h > GB_X_HI[j] or x[j] + h < GB_X_LO[j]:
                h = -h
            x_p = x.copy()
            x_p[j] = np.clip(x[j] + h, GB_X_LO[j], GB_X_HI[j])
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
            J[:, j] = (gb_cost_vector(ev_p, pose0, x_p, sp_p) - c0) / dh
        else:
            h = GB_FD_DELTA[j]
            x_hi = x.copy()
            x_lo = x.copy()
            x_hi[j] = np.clip(x[j] + h, GB_X_LO[j], GB_X_HI[j])
            x_lo[j] = np.clip(x[j] - h, GB_X_LO[j], GB_X_HI[j])
            dh = x_hi[j] - x_lo[j]
            if abs(dh) < 1e-6:
                continue
            pose_hi = pose_from_x(port_name, x_hi, delta)
            pose_lo = pose_from_x(port_name, x_lo, delta)
            t_g = time.perf_counter()
            c_hi = gb_cost_vector(scene.evaluate_scope(pose_hi), pose_hi, x_hi, sp0)
            c_lo = gb_cost_vector(scene.evaluate_scope(pose_lo), pose_lo, x_lo, sp0)
            geom_time_s += time.perf_counter() - t_g
            J[:, j] = (c_hi - c_lo) / dh

    du, osqp_ms = solve_osqp_step(
        c0, J, x, active_mask, weights=weights, trust=trust
    )
    # solve_osqp_step uses controller_sofa.X_LO/X_HI for global bounds; clip the
    # resulting step against the GB box here to be safe.
    du = np.clip(du, GB_X_LO - x, GB_X_HI - x)

    accepted = False
    x_new = x.copy()
    ev_new = ev0
    pose_new = pose0
    cost_new = J0
    viol_new = v0

    if np.linalg.norm(du) > 1e-6:
        for alpha in (1.0, 0.5, 0.25, 0.125, 0.0625):
            x_try = np.clip(x + alpha * du, GB_X_LO, GB_X_HI)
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
            c_try = gb_cost_vector(ev_try, pose_try, x_try, sp_try)
            J_try = gb_scalar_cost(c_try, weights)
            v_try = gb_hard_violation(ev_try, pose_try)
            safe_ok = v_try <= v0 + 1e-6
            improved = (J_try < J0 - 1e-5) or (v_try < v0 - 1e-4)
            if safe_ok and improved:
                x_new, ev_new, pose_new = x_try, ev_try, pose_try
                cost_new, viol_new, accepted = J_try, v_try, True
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