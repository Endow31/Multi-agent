#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared Stage-4 closed-loop methods, case randomisation, and trial recording.

All four strategies start from the *same* randomised tissue/port state and the
same slow-layer decision (grasp point + mild lift seed).  The seed is part of
the slow layer and is given to every method so that the initial physical state
is identical; it removes the fully-occluded flat start that previously trapped
C_pareto in a zero-gradient basin.

Methods
-------
B_fixed       : fixed scope + progressive retraction along (-0.40, 0, 0.92)
B_serial_fair : retract only until cover >= 0.95, then release the 4-DoF scope
C_pareto      : joint 6-DoF OSQP [dx, dz, beta, az_rel, s_ins, roll]
C_pareto_3d   : joint 7-DoF OSQP with lateral dy unlocked

C_pareto / C_pareto_3d additionally execute event-triggered rescue (lift pulse,
then a fallback to the 2nd-ranked grasp) instead of merely logging the event.
"""
from __future__ import annotations

import gc
import time
import numpy as np

from flap_scene import PORTS, ROI_CENTER_REST, framing_scope_pose, scope_pose, unit
from controller_sofa import (
    EPS_SAFE,
    F_MAX_N,
    GRASP_CANDIDATES,
    LIFT_SEED_DIR,
    L_TROCAR_MAX,
    PROBE_PULL_DIR,
    SOFA_E_PA,
    W_DEFAULT,
    X_HI,
    X_LO,
    clearance_ok,
    fast_qp_step,
    hard_violation,
    make_calibrated_scene,
    pose_from_x,
    select_best_grasp,
    should_replan,
    trocar_load,
)

METHODS = ("B_fixed", "B_serial_fair", "C_pareto", "C_pareto_3d")
PORT_NAMES = ("L_low", "U_mid", "U_left", "U_right")


# ---------------------------------------------------------------------------
# Case sampling
# ---------------------------------------------------------------------------
def case_from_seed(
    port: str,
    seed: int,
    kappa: float = 1.0,
    delta: float = 30.0,
    randomise: bool = True,
) -> dict:
    """Deterministic randomised case.  The RNG stream is independent of kappa
    so that kappa=0 and kappa=1 are matched pairs for the same (port, seed)."""
    port_idx = PORT_NAMES.index(port)
    rng = np.random.default_rng(20261203 + 7919 * port_idx + 101 * int(seed))
    if randomise:
        dx = float(rng.uniform(-4.0, 4.0))
        dy = float(rng.uniform(-7.0, 7.0))
        e_pa = float(rng.uniform(22000.0, 38000.0))
        dbeta = float(rng.uniform(-1.5, 1.5))
        daz = float(rng.uniform(-4.0, 4.0))
        ds = float(rng.uniform(-8.0, 8.0))
    else:
        dx = dy = 0.0
        e_pa = SOFA_E_PA
        dbeta = daz = ds = 0.0
    return {
        "port": port,
        "seed": int(seed),
        "kappa": float(kappa),
        "delta": float(delta),
        "randomise": bool(randomise),
        "dx_mm": dx,
        "dy_mm": dy,
        "young_modulus_pa": e_pa,
        "dbeta_deg": dbeta,
        "daz_deg": daz,
        "ds_mm": ds,
    }


def case_pose0(case: dict) -> dict:
    """Framing 4-DoF RCM pose for the (possibly shifted) ROI, with micro-perturbation."""
    roi_center = ROI_CENTER_REST + np.array([case["dx_mm"], case["dy_mm"], 0.0])
    base = framing_scope_pose(
        case["port"], roi_center, standoff_mm=76.0, delta=case["delta"]
    )
    beta = float(np.clip(base["beta"] + case["dbeta_deg"], 20.0, 35.0))
    az = float(np.clip(base["az_rel"] + case["daz_deg"], -20.0, 20.0))
    s_ins = float(np.clip(base["s_ins"] + case["ds_mm"], 110.0, 235.0))
    return scope_pose(case["port"], beta, az, s_ins, roll=0.0, delta=case["delta"])


def init_state_vector(pose0: dict) -> np.ndarray:
    return np.array(
        [0.0, 0.0, 0.0, pose0["beta"], pose0["az_rel"], pose0["s_ins"], pose0["roll"]],
        dtype=float,
    )


def compute_slow(case: dict, candidates=GRASP_CANDIDATES, with_seed: bool = True) -> dict:
    return select_best_grasp(
        case["port"],
        candidates=candidates,
        kappa=case["kappa"],
        young_modulus_pa=case["young_modulus_pa"],
        roi_shift_xy_mm=(case["dx_mm"], case["dy_mm"]),
        delta=case["delta"],
        with_seed=with_seed,
    )


def _new_scene(case: dict, grasp_xy):
    return make_calibrated_scene(
        tuple(grasp_xy),
        kappa=case["kappa"],
        young_modulus_pa=case["young_modulus_pa"],
        roi_shift_xy_mm=(case["dx_mm"], case["dy_mm"]),
        delta_deg=case["delta"],
    )


def seed_policy(slow: dict) -> bool:
    """Apply the lift seed only when the selected grasp still has zero exposure
    at the seed amplitude (i.e. the QP would start in a fully-occluded,
    zero-gradient basin).  When the seed already exposes an edge, the fast layer
    has a usable gradient and starts from the untouched initial state."""
    seed = slow.get("lift_seed", {})
    return bool(float(seed.get("amp_mm", 0.0)) > 0.0 and float(seed.get("cover", 0.0)) <= 1e-9)


def _clearance_min(ev: dict) -> float:
    clear = ev.get("clearance")
    if not clear:
        return float("inf")
    return float(min(clear.values()))


def _final_row(
    case: dict,
    method: str,
    slow: dict,
    ev: dict,
    pose: dict,
    x: np.ndarray,
    peak_f: float,
    peak_eps: float,
    min_clear: float,
    steps: int,
    replan_count: int,
    rescue_events: list,
    grasp_switches: int,
    step_total_ms: list,
    step_sofa_ms: list,
    step_osqp_ms: list,
    step_geom_ms: list,
) -> dict:
    clear = ev.get("clearance") or {}
    viol = hard_violation(ev, pose)
    v = float(ev["V"])
    hard_ok = bool(viol <= 1e-9 and clearance_ok(ev))
    mean_total = float(np.mean(step_total_ms)) if step_total_ms else 0.0
    mean_sofa = float(np.mean(step_sofa_ms)) if step_sofa_ms else 0.0
    mean_osqp = float(np.mean(step_osqp_ms)) if step_osqp_ms else 0.0
    mean_geom = float(np.mean(step_geom_ms)) if step_geom_ms else 0.0
    seed = slow.get("lift_seed", {})
    return {
        "method": method,
        "port": case["port"],
        "seed": case["seed"],
        "kappa": case["kappa"],
        "delta_deg": case["delta"],
        "case": {
            "dx_mm": round(case["dx_mm"], 4),
            "dy_mm": round(case["dy_mm"], 4),
            "young_modulus_pa": round(case["young_modulus_pa"], 2),
            "dbeta_deg": round(case["dbeta_deg"], 4),
            "daz_deg": round(case["daz_deg"], 4),
            "ds_mm": round(case["ds_mm"], 4),
        },
        "slow": {
            "best_name": slow["best"]["name"],
            "grasp_xy_mm": list(slow["best"]["xy_mm"]),
            "score": slow["best"]["score"],
            "seed_amp_mm": round(float(seed.get("amp_mm", 0.0)), 3),
            "seed_sight_proxy": round(float(seed.get("sight_proxy", 0.0)), 4),
            "seed_F_r_N": round(float(seed.get("F_r_N", 0.0)), 5),
            "seed_reached": bool(seed.get("reached", False)),
        },
        "V": round(v, 4),
        "cover": round(float(ev["cover"]), 4),
        "theta_deg": round(float(ev["theta_deg"]), 2),
        "res_center": round(float(ev["res_center"]), 4),
        "roll_deg": round(float(ev["roll_deg"]), 2),
        "depth_mm": round(float(ev["depth_mm"]), 2),
        "roi_drag_mm": round(float(ev["roi_drag_mm"]), 2),
        "roi_tilt_deg": round(float(ev["roi_tilt_deg"]), 2),
        "F_final_N": round(float(ev["F_r"]), 4),
        "F_peak_N": round(float(peak_f), 4),
        "eps_final": round(float(ev["eps_max"]), 4),
        "eps_max": round(float(peak_eps), 4),
        "L_trocar": round(float(trocar_load(pose["port_name"], pose)), 2),
        "steps": int(steps),
        "replan_count": int(replan_count),
        "rescue_events": rescue_events,
        "grasp_switches": int(grasp_switches),
        "x_final": [round(float(vv), 3) for vv in x],
        "clearance_mm": {k: round(float(vv), 3) for k, vv in clear.items()},
        "min_clearance_mm": round(float(min_clear), 3) if np.isfinite(min_clear) else None,
        "violation_final": round(float(viol), 6),
        "hard_ok": hard_ok,
        "success_075": bool(v >= 0.75 and hard_ok),
        "success_085": bool(v >= 0.85 and hard_ok),
        "slow_layer_s": round(float(slow.get("elapsed_s", 0.0)), 3),
        "step_total_ms": round(mean_total, 2),
        "sofa_ms": round(mean_sofa, 2),
        "osqp_ms": round(mean_osqp, 3),
        "geom_raycast_ms": round(mean_geom, 2),
        "other_ms": round(max(0.0, mean_total - mean_sofa - mean_osqp - mean_geom), 2),
    }


# ---------------------------------------------------------------------------
# Method 1: B_fixed
# ---------------------------------------------------------------------------
def run_b_fixed(
    case: dict,
    slow: dict,
    pose0: dict | None = None,
    max_steps: int = 16,
    render_path: str | None = None,
) -> dict:
    sc = _new_scene(case, slow["best"]["xy_mm"])
    pose0 = pose0 or case_pose0(case)
    x = init_state_vector(pose0)
    seed = np.asarray(slow["lift_seed"]["disp_mm"], dtype=float)
    use_seed = bool(case.get("use_seed", seed_policy(slow)))
    if use_seed:
        sc.settle_to(seed, max_steps=30, min_steps=8, f_tol=2e-3)
        x[:3] = seed
    else:
        seed = np.zeros(3)
        sc.settle_to(np.zeros(3), max_steps=20, min_steps=8, f_tol=2e-3)
        x[:3] = 0.0

    peak_f = 0.0
    peak_eps = 0.0
    min_clear = float("inf")
    totals, sofas, osqps, geoms = [], [], [], []
    ev = sc.evaluate_scope(pose0, with_clearance=True)
    min_clear = min(min_clear, _clearance_min(ev))
    seed_amp = float(np.linalg.norm(seed))
    steps_used = 0

    for k in range(1, max_steps + 1):
        t0 = time.perf_counter()
        amp = seed_amp + 4.0 * k
        x[:3] = amp * PROBE_PULL_DIR
        t_s0 = time.perf_counter()
        sc.settle_to(x[:3], max_steps=24, min_steps=6, f_tol=2e-3)
        sofa_ms = (time.perf_counter() - t_s0) * 1000.0
        ev = sc.evaluate_scope(pose0, with_clearance=True)
        tot_ms = (time.perf_counter() - t0) * 1000.0

        totals.append(tot_ms)
        sofas.append(sofa_ms)
        osqps.append(0.0)
        geoms.append(max(0.0, tot_ms - sofa_ms))
        peak_f = max(peak_f, float(ev["F_r"]))
        peak_eps = max(peak_eps, float(ev["eps_max"]))
        min_clear = min(min_clear, _clearance_min(ev))
        steps_used = k
        if ev["cover"] >= 0.95:
            break
        # Fair safety stop: an aggressive baseline must not keep pulling past
        # the same hard force/strain red lines the proposed method respects.
        if ev["F_r"] >= 0.90 * F_MAX_N or ev["eps_max"] >= 0.90 * EPS_SAFE:
            break

    if render_path:
        sc.render_scope_rgb(
            pose0, render_path, size=700, draw_overlay=True,
            label_text=(f"{case['port']} | B_fixed | cov={ev['cover']:.2f} "
                        f"V={ev['V']:.2f} F={ev['F_r']:.2f}N th={ev['theta_deg']:.0f}deg"),
        )
    row = _final_row(
        case, "B_fixed", slow, ev, pose0, x, peak_f, peak_eps, min_clear,
        steps_used, 0, [], 0, totals, sofas, osqps, geoms,
    )
    sc.close()
    del sc
    gc.collect()
    return row


# ---------------------------------------------------------------------------
# Method 2: B_serial_fair
# ---------------------------------------------------------------------------
def run_b_serial_fair(
    case: dict,
    slow: dict,
    pose0: dict | None = None,
    max_retract_steps: int = 16,
    max_cam_steps: int = 14,
    render_path: str | None = None,
) -> dict:
    sc = _new_scene(case, slow["best"]["xy_mm"])
    pose0 = pose0 or case_pose0(case)
    x = init_state_vector(pose0)
    seed = np.asarray(slow["lift_seed"]["disp_mm"], dtype=float)
    use_seed = bool(case.get("use_seed", seed_policy(slow)))
    if use_seed:
        sc.settle_to(seed, max_steps=30, min_steps=8, f_tol=2e-3)
        x[:3] = seed
    else:
        seed = np.zeros(3)
        sc.settle_to(np.zeros(3), max_steps=20, min_steps=8, f_tol=2e-3)
        x[:3] = 0.0

    peak_f = 0.0
    peak_eps = 0.0
    min_clear = float("inf")
    totals, sofas, osqps, geoms = [], [], [], []
    ev = sc.evaluate_scope(pose0, with_clearance=True)
    min_clear = min(min_clear, _clearance_min(ev))
    seed_amp = float(np.linalg.norm(seed))
    steps_used = 0
    pose = pose0

    for k in range(1, max_retract_steps + 1):
        t0 = time.perf_counter()
        amp = seed_amp + 4.0 * k
        x[:3] = amp * PROBE_PULL_DIR
        t_s0 = time.perf_counter()
        sc.settle_to(x[:3], max_steps=24, min_steps=6, f_tol=2e-3)
        sofa_ms = (time.perf_counter() - t_s0) * 1000.0
        ev = sc.evaluate_scope(pose0, with_clearance=True)
        tot_ms = (time.perf_counter() - t0) * 1000.0

        totals.append(tot_ms)
        sofas.append(sofa_ms)
        osqps.append(0.0)
        geoms.append(max(0.0, tot_ms - sofa_ms))
        peak_f = max(peak_f, float(ev["F_r"]))
        peak_eps = max(peak_eps, float(ev["eps_max"]))
        min_clear = min(min_clear, _clearance_min(ev))
        steps_used += 1
        if ev["cover"] >= 0.95:
            break
        # Same fair safety cap as the fixed-camera baseline.
        if ev["F_r"] >= 0.90 * F_MAX_N or ev["eps_max"] >= 0.90 * EPS_SAFE:
            break

    cam_mask = np.array([False, False, False, True, True, True, True], dtype=bool)
    for _ in range(max_cam_steps):
        res = fast_qp_step(
            sc, case["port"], x, active_mask=cam_mask, weights=W_DEFAULT, delta=case["delta"]
        )
        x = res["x"]
        ev = res["ev"]
        pose = res["pose"]
        totals.append(res["total_ms"])
        sofas.append(res["sofa_ms"])
        osqps.append(res["osqp_ms"])
        geoms.append(res["geom_ms"])
        peak_f = max(peak_f, float(ev["F_r"]))
        peak_eps = max(peak_eps, float(ev["eps_max"]))
        min_clear = min(min_clear, _clearance_min(ev))
        steps_used += 1
        if not res["accepted"] or (ev["cover"] >= 0.99 and ev["V"] >= 0.92):
            break

    if render_path:
        sc.render_scope_rgb(
            pose, render_path, size=700, draw_overlay=True,
            label_text=(f"{case['port']} | B_serial_fair | cov={ev['cover']:.2f} "
                        f"V={ev['V']:.2f} F={ev['F_r']:.2f}N th={ev['theta_deg']:.0f}deg"),
        )
    row = _final_row(
        case, "B_serial_fair", slow, ev, pose, x, peak_f, peak_eps, min_clear,
        steps_used, 0, [], 0, totals, sofas, osqps, geoms,
    )
    sc.close()
    del sc
    gc.collect()
    return row


# ---------------------------------------------------------------------------
# Method 3/4: C_pareto / C_pareto_3d with real event rescue
# ---------------------------------------------------------------------------
def _try_lift_rescue(sc, case, x, ev, k, pulse_mm=4.0):
    pose_cur = pose_from_x(case["port"], x, case["delta"])
    v0 = hard_violation(ev, pose_cur)
    sp0 = sc.sight_proxy()
    xt = x.copy()
    xt[:3] = np.clip(x[:3] + pulse_mm * LIFT_SEED_DIR, X_LO[:3], X_HI[:3])
    sc.settle_to(xt[:3], max_steps=24, min_steps=6, f_tol=2e-3)
    pose_t = pose_from_x(case["port"], xt, case["delta"])
    ev_t = sc.evaluate_scope(pose_t, with_clearance=True)
    sp_t = sc.sight_proxy()
    vt = hard_violation(ev_t, pose_t)
    gain_cover = float(ev_t["cover"]) - float(ev["cover"])
    gain_sp = sp_t - sp0
    safe = vt <= v0 + 1e-6
    useful = (gain_cover > 0.02) or (gain_sp > 0.05)
    if safe and useful:
        return xt, ev_t, pose_t, {
            "step": int(k),
            "reason": "lift_pulse",
            "pulse_mm": float(pulse_mm),
            "V_before": round(float(ev["V"]), 4),
            "V_after": round(float(ev_t["V"]), 4),
            "cover_before": round(float(ev["cover"]), 4),
            "cover_after": round(float(ev_t["cover"]), 4),
            "accepted": True,
        }
    # rollback: re-settle the pre-rescue displacement
    sc.settle_to(x[:3], max_steps=24, min_steps=6, f_tol=2e-3)
    return x, ev, pose_cur, {
        "step": int(k),
        "reason": "lift_pulse",
        "pulse_mm": float(pulse_mm),
        "V_before": round(float(ev["V"]), 4),
        "V_after": round(float(ev_t["V"]), 4),
        "cover_before": round(float(ev["cover"]), 4),
        "cover_after": round(float(ev_t["cover"]), 4),
        "accepted": False,
    }


def run_c_pareto(
    case: dict,
    slow: dict,
    allow_lateral: bool = False,
    pose0: dict | None = None,
    max_steps: int = 24,
    weights: np.ndarray = W_DEFAULT,
    max_rescues: int = 4,
    render_path: str | None = None,
) -> dict:
    method_name = "C_pareto_3d" if allow_lateral else "C_pareto"
    sc = _new_scene(case, slow["best"]["xy_mm"])
    pose0 = pose0 or case_pose0(case)
    x = init_state_vector(pose0)
    seed = np.asarray(slow["lift_seed"]["disp_mm"], dtype=float)
    use_seed = bool(case.get("use_seed", seed_policy(slow)))
    if use_seed:
        sc.settle_to(seed, max_steps=30, min_steps=8, f_tol=2e-3)
        x[:3] = seed
    else:
        sc.settle_to(np.zeros(3), max_steps=20, min_steps=8, f_tol=2e-3)
        x[:3] = 0.0
    active_mask = np.array([True, allow_lateral, True, True, True, True, True], dtype=bool)

    peak_f = 0.0
    peak_eps = 0.0
    min_clear = float("inf")
    totals, sofas, osqps, geoms = [], [], [], []
    cover_hist: list[float] = []
    rescue_events: list[dict] = []
    replan_count = 0
    grasp_switches = 0
    last_rescue_step = -99
    rescue_fail_streak = 0
    candidate_idx = 0

    pose = pose0
    ev = sc.evaluate_scope(pose, with_clearance=True)
    min_clear = min(min_clear, _clearance_min(ev))
    cover_hist.append(float(ev["cover"]))
    steps_used = 0
    cam_mode = False
    cam_reject_streak = 0
    cam_mask = np.array([False, False, False, True, True, True, True], dtype=bool)

    for k in range(1, max_steps + 1):
        trig, reason = should_replan(ev, cover_hist, k)
        if trig and (k - last_rescue_step) >= 3 and replan_count < max_rescues:
            pulse_mm = min(12.0, 4.0 * (rescue_fail_streak + 1))
            x, ev, pose, event = _try_lift_rescue(sc, case, x, ev, k, pulse_mm=pulse_mm)
            event["reason"] = reason
            rescue_events.append(event)
            replan_count += 1
            last_rescue_step = k
            if event["accepted"]:
                rescue_fail_streak = 0
            else:
                rescue_fail_streak += 1
            cover_hist[-1] = float(ev["cover"])
            # Fallback: switch to the 2nd-ranked grasp after repeated failures
            if rescue_fail_streak >= 2 and len(slow["ranking"]) > candidate_idx + 1:
                candidate_idx += 1
                new_xy = slow["ranking"][candidate_idx]["xy_mm"]
                sc.close()
                del sc
                gc.collect()
                sc = _new_scene(case, new_xy)
                sc.settle_to(x[:3], max_steps=30, min_steps=8, f_tol=2e-3)
                pose = pose_from_x(case["port"], x, case["delta"])
                ev = sc.evaluate_scope(pose, with_clearance=True)
                grasp_switches += 1
                rescue_fail_streak = 0
                rescue_events.append(
                    {
                        "step": int(k),
                        "reason": "grasp_switch",
                        "grasp": str(new_xy),
                        "cover_after": round(float(ev["cover"]), 4),
                        "accepted": True,
                    }
                )
                last_rescue_step = k
                cover_hist[-1] = float(ev["cover"])
                min_clear = min(min_clear, _clearance_min(ev))

        res = fast_qp_step(
            sc,
            case["port"],
            x,
            active_mask=(cam_mask if cam_mode else active_mask),
            weights=weights,
            delta=case["delta"],
        )
        # Once the flap is exposed, switch to a pure 4-DoF camera polish so that
        # centering / standoff / incidence keep improving after tissue retraction
        # has done its job.
        if (not cam_mode) and (not res["accepted"]) and res["ev"]["cover"] >= 0.95:
            cam_mode = True
            res = fast_qp_step(
                sc, case["port"], x, active_mask=cam_mask, weights=weights, delta=case["delta"]
            )

        x = res["x"]
        ev = res["ev"]
        pose = res["pose"]

        totals.append(res["total_ms"])
        sofas.append(res["sofa_ms"])
        osqps.append(res["osqp_ms"])
        geoms.append(res["geom_ms"])
        peak_f = max(peak_f, float(ev["F_r"]))
        peak_eps = max(peak_eps, float(ev["eps_max"]))
        min_clear = min(min_clear, _clearance_min(ev))
        cover_hist.append(float(ev["cover"]))
        steps_used = k

        if cam_mode:
            cam_reject_streak = 0 if res["accepted"] else cam_reject_streak + 1
        if ev["cover"] >= 0.99 and ev["V"] >= 0.93 and ev["F_r"] <= F_MAX_N:
            break
        if cam_mode and cam_reject_streak >= 3:
            break
        if (not cam_mode) and (not res["accepted"]) and ev["cover"] >= 0.95:
            cam_mode = True

    if render_path:
        sc.render_scope_rgb(
            pose, render_path, size=700, draw_overlay=True,
            label_text=(f"{case['port']} | {method_name} | cov={ev['cover']:.2f} "
                        f"V={ev['V']:.2f} F={ev['F_r']:.2f}N th={ev['theta_deg']:.0f}deg"),
        )
    row = _final_row(
        case, method_name, slow, ev, pose, x, peak_f, peak_eps, min_clear,
        steps_used, replan_count, rescue_events, grasp_switches,
        totals, sofas, osqps, geoms,
    )
    sc.close()
    del sc
    gc.collect()
    return row


def run_method(case: dict, method: str, slow: dict, **kwargs) -> dict:
    if method == "B_fixed":
        return run_b_fixed(case, slow, **kwargs)
    if method == "B_serial_fair":
        return run_b_serial_fair(case, slow, **kwargs)
    if method == "C_pareto":
        return run_c_pareto(case, slow, allow_lateral=False, **kwargs)
    if method == "C_pareto_3d":
        return run_c_pareto(case, slow, allow_lateral=True, **kwargs)
    raise ValueError(f"unknown method {method!r}")