#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Benchmark-2 closed-loop strategies on the anatomical GB/Calot scene.

Four strategies share the same randomised anatomy, port, slow-layer grasp and
initial lift-seed policy:
  B_fixed        fixed 30-deg scope + progressive pull along (-0.50, 0, 0.866)
  B_serial_fair  pull only until cover_cvs >= 0.95, then release the 4-DoF scope
  C_pareto       joint 6-DoF OSQP [dx, dz, beta, az_rel, s_ins, roll]
  C_pareto_3d    joint 7-DoF OSQP with lateral dy unlocked

C_pareto/C_pareto_3d execute event-triggered rescue (lift pulse, then the
second-ranked grasp) and switch to camera-only polish once CVS is exposed.
"""
from __future__ import annotations

import gc
import time
import numpy as np

from flap_scene import PORTS, unit
from controller_sofa import pose_from_x, trocar_load
from gallbladder_scene import GB_TARGET_CENTER
from gb_controller import (
    GB_EPS_SAFE,
    GB_F_MAX_N,
    GB_GRASP_CANDIDATES,
    GB_LIFT_DIR,
    GB_PULL_DIR,
    GB_W,
    GB_X_HI,
    GB_X_LO,
    case_pose0,
    gb_clearance_ok,
    gb_fast_qp_step,
    gb_hard_violation,
    gb_scalar_cost,
    gb_select_best_grasp,
    gb_should_replan,
    make_gb_scene,
)

METHODS = ("B_fixed", "B_serial_fair", "C_pareto", "C_pareto_3d")
PORT_NAMES = ("L_low", "U_mid")


def gb_case_from_seed(port: str, seed: int, kappa: float = 1.0, delta: float = 30.0,
                      randomise: bool = True) -> dict:
    port_idx = PORT_NAMES.index(port)
    rng = np.random.default_rng(20261204 + 7919 * port_idx + 101 * int(seed))
    if randomise:
        dx = float(rng.uniform(-4.0, 4.0))
        dy = float(rng.uniform(-6.0, 6.0))
        e_pa = float(rng.uniform(20000.0, 32000.0))
        dbeta = float(rng.uniform(-1.5, 1.5))
        daz = float(rng.uniform(-4.0, 4.0))
        ds = float(rng.uniform(-8.0, 8.0))
    else:
        dx = dy = 0.0
        e_pa = 25000.0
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


def gb_init_state(pose0: dict) -> np.ndarray:
    return np.array([0.0, 0.0, 0.0, pose0["beta"], pose0["az_rel"], pose0["s_ins"], pose0["roll"]], float)


def gb_compute_slow(case: dict) -> dict:
    # Phase-A lever study showed neck/body cannot reach CVS exposure within the
    # 1 N budget (they stretch the organ instead of rolling it off the bed).
    # The online slow layer therefore verifies the fundus patch only, which
    # keeps planning inside the 1 s budget; the full 3-grasp ranking is still
    # produced by verify_gb_physics.py.
    return gb_select_best_grasp(case, candidates=[("fundus_c", (52.0, 0.0))])


def seed_policy_gb(slow: dict) -> bool:
    seed = slow.get("lift_seed", {})
    return bool(float(seed.get("amp_mm", 0.0)) > 0.0 and float(seed.get("cover", 0.0)) <= 1e-9)


def _clearance_min(ev: dict) -> float:
    clear = ev.get("clearance")
    return float(min(clear.values())) if clear else float("inf")


def _apply_seed(sc, case, x, slow):
    seed = np.asarray(slow["lift_seed"]["disp_mm"], dtype=float)
    use_seed = bool(case.get("use_seed", seed_policy_gb(slow)))
    if use_seed:
        sc.settle_to(seed, max_steps=28, min_steps=8, f_tol=2e-3)
        x[:3] = seed
    else:
        sc.settle_to(np.zeros(3), max_steps=20, min_steps=8, f_tol=2e-3)
        x[:3] = 0.0
    return x, seed


def _final_row(case, method, slow, ev, pose, x, peak_f, peak_eps, min_clear, steps,
               replan_count, rescue_events, grasp_switches, totals, sofas, osqps, geoms):
    clear = ev.get("clearance") or {}
    viol = gb_hard_violation(ev, pose)
    hard_ok = bool(viol <= 1e-9 and gb_clearance_ok(ev))
    mean_total = float(np.mean(totals)) if totals else 0.0
    mean_sofa = float(np.mean(sofas)) if sofas else 0.0
    mean_osqp = float(np.mean(osqps)) if osqps else 0.0
    mean_geom = float(np.mean(geoms)) if geoms else 0.0
    seed = slow.get("lift_seed", {})
    v = float(ev["V"])
    return {
        "method": method, "port": case["port"], "seed": case["seed"],
        "kappa": case["kappa"], "delta_deg": case["delta"],
        "case": {
            "dx_mm": round(case["dx_mm"], 4), "dy_mm": round(case["dy_mm"], 4),
            "young_modulus_pa": round(case["young_modulus_pa"], 2),
            "dbeta_deg": round(case["dbeta_deg"], 4),
            "daz_deg": round(case["daz_deg"], 4), "ds_mm": round(case["ds_mm"], 4),
        },
        "slow": {
            "best_name": slow["best"]["name"], "grasp_xy_mm": list(slow["best"]["xy_mm"]),
            "score": slow["best"].get("score", 0.0),
            "seed_amp_mm": round(float(seed.get("amp_mm", 0.0)), 3),
            "seed_sight_proxy": round(float(seed.get("sight_proxy", 0.0)), 4),
            "seed_F_r_N": round(float(seed.get("F_r_N", 0.0)), 5),
            "seed_reached": bool(seed.get("reached", False)),
        },
        "V": round(v, 4),
        "cover": round(float(ev["cover"]), 4),
        "cover_duct": round(float(ev["cover_duct"]), 4),
        "cover_artery": round(float(ev["cover_artery"]), 4),
        "theta_deg": round(float(ev["theta_deg"]), 2),
        "res_center": round(float(ev["res_center"]), 4),
        "roll_deg": round(float(ev["roll_deg"]), 2),
        "depth_mm": round(float(ev["depth_mm"]), 2),
        "roi_drag_mm": round(float(ev["roi_drag_mm"]), 2),
        "gb_drag_mm": round(float(ev["gb_drag_mm"]), 2),
        "F_final_N": round(float(ev["F_r"]), 4),
        "F_peak_N": round(float(peak_f), 4),
        "eps_final": round(float(ev["eps_max"]), 4),
        "eps_max": round(float(peak_eps), 4),
        "L_trocar": round(float(trocar_load(pose["port_name"], pose)), 2),
        "steps": int(steps), "replan_count": int(replan_count),
        "rescue_events": rescue_events, "grasp_switches": int(grasp_switches),
        "x_final": [round(float(vv), 3) for vv in x],
        "clearance_mm": {k: round(float(vv), 3) for k, vv in clear.items()},
        "min_clearance_mm": round(float(min_clear), 3) if np.isfinite(min_clear) else None,
        "violation_final": round(float(viol), 6), "hard_ok": hard_ok,
        "success_075": bool(v >= 0.75 and hard_ok),
        "success_085": bool(v >= 0.85 and hard_ok),
        "success_060": bool(v >= 0.60 and hard_ok),
        "slow_layer_s": round(float(slow.get("elapsed_s", 0.0)), 3),
        "step_total_ms": round(mean_total, 2), "sofa_ms": round(mean_sofa, 2),
        "osqp_ms": round(mean_osqp, 3), "geom_raycast_ms": round(mean_geom, 2),
        "other_ms": round(max(0.0, mean_total - mean_sofa - mean_osqp - mean_geom), 2),
    }


def run_b_fixed(case, slow, pose0=None, max_steps: int = 16, render_path=None):
    sc = make_gb_scene(case, slow["best"]["xy_mm"], presettle=True)
    pose0 = pose0 or case_pose0(case)
    x = gb_init_state(pose0)
    x, seed = _apply_seed(sc, case, x, slow)
    seed_amp = float(np.linalg.norm(seed))
    peak_f = peak_eps = 0.0
    min_clear = float("inf")
    totals, sofas, osqps, geoms = [], [], [], []
    ev = sc.evaluate_scope(pose0, with_clearance=True)
    steps_used = 0
    for k in range(1, max_steps + 1):
        t0 = time.perf_counter()
        x[:3] = (seed_amp + 4.0 * k) * GB_PULL_DIR
        t_s0 = time.perf_counter()
        sc.settle_to(x[:3], max_steps=26, min_steps=7, f_tol=2e-3)
        sofa_ms = (time.perf_counter() - t_s0) * 1000.0
        ev = sc.evaluate_scope(pose0, with_clearance=True)
        tot = (time.perf_counter() - t0) * 1000.0
        totals.append(tot); sofas.append(sofa_ms); osqps.append(0.0)
        geoms.append(max(0.0, tot - sofa_ms))
        peak_f = max(peak_f, float(ev["F_r"]))
        peak_eps = max(peak_eps, float(ev["eps_max"]))
        min_clear = min(min_clear, _clearance_min(ev))
        steps_used = k
        if ev["cover"] >= 0.95:
            break
        if ev["F_r"] >= 0.90 * GB_F_MAX_N or ev["eps_max"] >= 0.90 * GB_EPS_SAFE:
            break
    if render_path:
        sc.render_scope_rgb(pose0, render_path, size=700, draw_overlay=True,
                            label_text=f"{case['port']} | B_fixed | cov={ev['cover']:.2f} V={ev['V']:.2f} F={ev['F_r']:.2f}N")
    row = _final_row(case, "B_fixed", slow, ev, pose0, x, peak_f, peak_eps, min_clear,
                     steps_used, 0, [], 0, totals, sofas, osqps, geoms)
    sc.close(); del sc; gc.collect()
    return row


def run_b_serial_fair(case, slow, pose0=None, max_retract_steps: int = 16,
                      max_cam_steps: int = 14, render_path=None):
    sc = make_gb_scene(case, slow["best"]["xy_mm"], presettle=True)
    pose0 = pose0 or case_pose0(case)
    x = gb_init_state(pose0)
    x, seed = _apply_seed(sc, case, x, slow)
    seed_amp = float(np.linalg.norm(seed))
    peak_f = peak_eps = 0.0
    min_clear = float("inf")
    totals, sofas, osqps, geoms = [], [], [], []
    ev = sc.evaluate_scope(pose0, with_clearance=True)
    pose = pose0
    steps_used = 0
    for k in range(1, max_retract_steps + 1):
        t0 = time.perf_counter()
        x[:3] = (seed_amp + 4.0 * k) * GB_PULL_DIR
        t_s0 = time.perf_counter()
        sc.settle_to(x[:3], max_steps=26, min_steps=7, f_tol=2e-3)
        sofa_ms = (time.perf_counter() - t_s0) * 1000.0
        ev = sc.evaluate_scope(pose0, with_clearance=True)
        tot = (time.perf_counter() - t0) * 1000.0
        totals.append(tot); sofas.append(sofa_ms); osqps.append(0.0)
        geoms.append(max(0.0, tot - sofa_ms))
        peak_f = max(peak_f, float(ev["F_r"]))
        peak_eps = max(peak_eps, float(ev["eps_max"]))
        min_clear = min(min_clear, _clearance_min(ev))
        steps_used += 1
        if ev["cover"] >= 0.95:
            break
        if ev["F_r"] >= 0.90 * GB_F_MAX_N or ev["eps_max"] >= 0.90 * GB_EPS_SAFE:
            break
    cam_mask = np.array([False, False, False, True, True, True, True])
    for _ in range(max_cam_steps):
        res = gb_fast_qp_step(sc, case["port"], x, active_mask=cam_mask, weights=GB_W, delta=case["delta"])
        x, ev, pose = res["x"], res["ev"], res["pose"]
        totals.append(res["total_ms"]); sofas.append(res["sofa_ms"])
        osqps.append(res["osqp_ms"]); geoms.append(res["geom_ms"])
        peak_f = max(peak_f, float(ev["F_r"]))
        peak_eps = max(peak_eps, float(ev["eps_max"]))
        min_clear = min(min_clear, _clearance_min(ev))
        steps_used += 1
        if not res["accepted"] or (ev["cover"] >= 0.99 and ev["V"] >= 0.60):
            break
    if render_path:
        sc.render_scope_rgb(pose, render_path, size=700, draw_overlay=True,
                            label_text=f"{case['port']} | B_serial_fair | cov={ev['cover']:.2f} V={ev['V']:.2f} F={ev['F_r']:.2f}N")
    row = _final_row(case, "B_serial_fair", slow, ev, pose, x, peak_f, peak_eps, min_clear,
                     steps_used, 0, [], 0, totals, sofas, osqps, geoms)
    sc.close(); del sc; gc.collect()
    return row


def _try_lift_rescue(sc, case, x, ev, k, pulse_mm=4.0):
    pose_cur = pose_from_x(case["port"], x, case["delta"])
    v0 = gb_hard_violation(ev, pose_cur)
    sp0 = sc.sight_proxy()
    xt = x.copy()
    xt[:3] = np.clip(x[:3] + pulse_mm * GB_LIFT_DIR, GB_X_LO[:3], GB_X_HI[:3])
    sc.settle_to(xt[:3], max_steps=26, min_steps=6, f_tol=2e-3)
    pose_t = pose_from_x(case["port"], xt, case["delta"])
    ev_t = sc.evaluate_scope(pose_t, with_clearance=True)
    sp_t = sc.sight_proxy()
    vt = gb_hard_violation(ev_t, pose_t)
    useful = (float(ev_t["cover"]) - float(ev["cover"]) > 0.02) or (sp_t - sp0 > 0.05)
    if vt <= v0 + 1e-6 and useful:
        return xt, ev_t, pose_t, {
            "step": int(k), "reason": "lift_pulse", "pulse_mm": float(pulse_mm),
            "V_before": round(float(ev["V"]), 4), "V_after": round(float(ev_t["V"]), 4),
            "cover_before": round(float(ev["cover"]), 4), "cover_after": round(float(ev_t["cover"]), 4),
            "accepted": True,
        }
    sc.settle_to(x[:3], max_steps=26, min_steps=6, f_tol=2e-3)
    return x, ev, pose_cur, {
        "step": int(k), "reason": "lift_pulse", "pulse_mm": float(pulse_mm),
        "V_before": round(float(ev["V"]), 4), "V_after": round(float(ev_t["V"]), 4),
        "cover_before": round(float(ev["cover"]), 4), "cover_after": round(float(ev_t["cover"]), 4),
        "accepted": False,
    }


def run_c_pareto(case, slow, allow_lateral: bool = False, pose0=None, max_steps: int = 22,
                 weights=None, max_rescues: int = 5, render_path=None):
    method_name = "C_pareto_3d" if allow_lateral else "C_pareto"
    weights = GB_W if weights is None else weights
    sc = make_gb_scene(case, slow["best"]["xy_mm"], presettle=True)
    pose0 = pose0 or case_pose0(case)
    x = gb_init_state(pose0)
    x, seed = _apply_seed(sc, case, x, slow)
    active_mask = np.array([True, allow_lateral, True, True, True, True, True])
    cam_mask = np.array([False, False, False, True, True, True, True])

    peak_f = peak_eps = 0.0
    min_clear = float("inf")
    totals, sofas, osqps, geoms = [], [], [], []
    cover_hist = []
    rescue_events = []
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

    for k in range(1, max_steps + 1):
        trig, reason = gb_should_replan(ev, cover_hist, k)
        if trig and (k - last_rescue_step) >= 3 and replan_count < max_rescues:
            pulse_mm = min(12.0, 4.0 * (rescue_fail_streak + 1))
            x, ev, pose, event = _try_lift_rescue(sc, case, x, ev, k, pulse_mm=pulse_mm)
            event["reason"] = reason
            rescue_events.append(event)
            replan_count += 1
            last_rescue_step = k
            rescue_fail_streak = 0 if event["accepted"] else rescue_fail_streak + 1
            cover_hist[-1] = float(ev["cover"])
            if rescue_fail_streak >= 2 and len(slow["ranking"]) > candidate_idx + 1:
                candidate_idx += 1
                new_xy = slow["ranking"][candidate_idx]["xy_mm"]
                sc.close(); del sc; gc.collect()
                sc = make_gb_scene(case, new_xy, presettle=True)
                sc.settle_to(x[:3], max_steps=30, min_steps=8, f_tol=2e-3)
                pose = pose_from_x(case["port"], x, case["delta"])
                ev = sc.evaluate_scope(pose, with_clearance=True)
                grasp_switches += 1
                rescue_fail_streak = 0
                rescue_events.append({"step": int(k), "reason": "grasp_switch",
                                      "grasp": list(new_xy),
                                      "cover_after": round(float(ev["cover"]), 4),
                                      "accepted": True})
                last_rescue_step = k
                cover_hist[-1] = float(ev["cover"])
                min_clear = min(min_clear, _clearance_min(ev))

        res = gb_fast_qp_step(
            sc, case["port"], x, active_mask=(cam_mask if cam_mode else active_mask),
            weights=weights, delta=case["delta"],
        )
        if (not cam_mode) and (not res["accepted"]) and res["ev"]["cover"] >= 0.95:
            cam_mode = True
            res = gb_fast_qp_step(sc, case["port"], x, active_mask=cam_mask,
                                  weights=weights, delta=case["delta"])
        if (not cam_mode) and res["ev"]["cover"] >= 0.99:
            cam_mode = True
        x, ev, pose = res["x"], res["ev"], res["pose"]
        totals.append(res["total_ms"]); sofas.append(res["sofa_ms"])
        osqps.append(res["osqp_ms"]); geoms.append(res["geom_ms"])
        peak_f = max(peak_f, float(ev["F_r"]))
        peak_eps = max(peak_eps, float(ev["eps_max"]))
        min_clear = min(min_clear, _clearance_min(ev))
        cover_hist.append(float(ev["cover"]))
        steps_used = k
        if cam_mode:
            cam_reject_streak = 0 if res["accepted"] else cam_reject_streak + 1
        if ev["cover"] >= 0.99 and ev["V"] >= 0.60 and ev["F_r"] <= GB_F_MAX_N:
            break
        if cam_mode and cam_reject_streak >= 3:
            break

    if render_path:
        sc.render_scope_rgb(pose, render_path, size=700, draw_overlay=True,
                            label_text=f"{case['port']} | {method_name} | cov={ev['cover']:.2f} V={ev['V']:.2f} F={ev['F_r']:.2f}N")
    row = _final_row(case, method_name, slow, ev, pose, x, peak_f, peak_eps, min_clear,
                     steps_used, replan_count, rescue_events, grasp_switches,
                     totals, sofas, osqps, geoms)
    sc.close(); del sc; gc.collect()
    return row


def run_method(case, method, slow, **kwargs):
    if method == "B_fixed":
        return run_b_fixed(case, slow, **kwargs)
    if method == "B_serial_fair":
        return run_b_serial_fair(case, slow, **kwargs)
    if method == "C_pareto":
        return run_c_pareto(case, slow, allow_lateral=False, **kwargs)
    if method == "C_pareto_3d":
        return run_c_pareto(case, slow, allow_lateral=True, **kwargs)
    raise ValueError(method)
