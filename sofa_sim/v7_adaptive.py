#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unified v7.0 zero-rollback Smooth-RLS + DT-CBF runner for B1 and B2.

Route A: forgetting-factor RLS identifies only the 7 C^1 smooth observables
(ROI centre, lift, force, strain, clearance); camera/image quantities are
composed by analytical chain rule.  Zero simulator snapshots/rollbacks.
Route B: optional 7-barrier discrete-time CBF inequalities embedded in OSQP
(with slacks); `use_cbf=False` gives the CBF-ablation baseline.
"""
from __future__ import annotations

import copy
import gc
import time
import numpy as np

from controller_adaptive_cbf import (
    ONLINE_TRUST_STEP,
    OnlineSmoothRLSEstimator,
    _extract_obs,
    adaptive_cbf_step,
)
from controller_sofa import (
    EPS_SAFE,
    F_MAX_N,
    LIFT_SEED_DIR,
    W_DEFAULT,
    X_HI,
    X_LO,
    cost_vector,
    hard_violation,
    pose_from_x,
    should_replan,
)

MODEL_CONFIG = {
    "B1": {
        "f_max": F_MAX_N,
        "eps_safe": EPS_SAFE,
        "x_lo": X_LO,
        "x_hi": X_HI,
        "weights": W_DEFAULT,
        "cost_fn": cost_vector,
        "viol_fn": hard_violation,
        "should_fn": should_replan,
        "lift_dir": LIFT_SEED_DIR,
        "trust": ONLINE_TRUST_STEP,
        "arc_slope": 0.38,
        "rcov_gain": 1.35,
        "clear_safe_mm": 0.80,
        "pulse_mm": 5.0,
        "target_V": 0.93,
        "lift_cover": 0.95,
        "max_steps": 24,
    },
    "B2": {
        # Control-side CBF margins are deliberately tighter than the hard
        # acceptance thresholds (1.50 N / 0.60) so discrete-time overshoot
        # cannot cross the hard line.
        "f_max": 1.45,
        "eps_safe": 0.57,
        "x_lo": np.array([-30.0, -24.0, 0.0, 20.0, -45.0, 105.0, -60.0]),
        "x_hi": np.array([0.0, 24.0, 40.0, 35.0, 45.0, 240.0, 60.0]),
        "weights": np.array([18.0, 12.0, 10.0, 3.0, 6.0, 1.8, 1.0, 0.25, 0.15]),
        "cost_fn": None,          # filled below (avoid import cycle at module load)
        "viol_fn": None,
        "should_fn": None,
        "lift_dir": None,
        "trust": np.array([2.0, 2.0, 2.5, 2.5, 5.0, 10.0, 8.0]),
        "arc_slope": 0.50,
        "rcov_gain": 4.0,
        "clear_safe_mm": 0.55,
        "pulse_mm": 2.5,
        "target_V": 0.70,
        "lift_cover": 0.95,
        "max_steps": 36,
    },
}

# Late binding for B2 to keep the module importable without B2 side effects.
def _b2_bind():
    from gb_controller import (
        GB_EPS_SAFE, GB_F_MAX_N, GB_LIFT_DIR, GB_W, GB_X_HI, GB_X_LO,
        gb_cost_vector, gb_hard_violation, gb_should_replan,
    )
    cfg = MODEL_CONFIG["B2"]
    cfg.update({
        "x_lo": GB_X_LO, "x_hi": GB_X_HI, "weights": GB_W,
        "cost_fn": gb_cost_vector, "viol_fn": gb_hard_violation,
        "should_fn": gb_should_replan, "lift_dir": GB_LIFT_DIR,
    })
    return cfg


def _b1_bind():
    return MODEL_CONFIG["B1"]


def model_components(model: str):
    if model == "B2":
        cfg = _b2_bind()
        from gb_closed_loop import (
            gb_case_from_seed, gb_compute_slow, gb_init_state,
            seed_policy_gb, make_gb_scene,
        )
        from gb_controller import case_pose0 as pose_fn
        return cfg, gb_case_from_seed, gb_compute_slow, gb_init_state, seed_policy_gb, make_gb_scene, pose_fn
    cfg = _b1_bind()
    from closed_loop_methods import (
        _new_scene as make_scene, case_from_seed as case_fn,
        case_pose0 as pose_fn, compute_slow as slow_fn,
        init_state_vector as init_fn, seed_policy,
    )
    return cfg, case_fn, slow_fn, init_fn, seed_policy, make_scene, pose_fn


def _clearance_min(ev: dict) -> float:
    clear = ev.get("clearance")
    return float(min(clear.values())) if clear else float("inf")


def run_adaptive(
    case: dict,
    slow: dict,
    model: str = "B1",
    use_cbf: bool = True,
    pose0=None,
    config_overrides: dict | None = None,
    verbose: bool = False,
    record_trajectory: bool = False,
    rls_forget: float = 0.90,
    use_concave_rcov: bool = True,
    use_2d_center_denoise: bool = True,
    use_arc_cone: bool = True,
    override_grasp_xy: tuple[float, float] | None = None,
    use_lift_seed: bool | None = None,
    use_robust_cbf: bool = False,
    robust_beta: float = 1.5,
    robust_active_subspace: bool = True,
    record_diagnostics: bool = False,
    sensor_noise: dict | None = None,
    obs_delay_steps: int = 0,
    shock_cfg: dict | None = None,
    vision_obs_fn=None,
) -> dict:
    cfg, _case_fn, _slow_fn, init_fn, seed_policy, make_scene, pose_fn = model_components(model)
    cfg = dict(cfg)
    if config_overrides:
        cfg.update(config_overrides)
    f_max = float(cfg["f_max"])
    eps_safe = float(cfg["eps_safe"])
    x_lo, x_hi = np.asarray(cfg["x_lo"]), np.asarray(cfg["x_hi"])

    grasp_xy = tuple(override_grasp_xy) if override_grasp_xy is not None else slow["best"]["xy_mm"]
    run_adaptive._shock_done = False
    run_adaptive._last_ctrl = None
    sc = make_scene(case, grasp_xy)
    pose0 = pose0 or pose_fn(case)
    x = init_fn(pose0)
    seed = np.asarray(slow["lift_seed"]["disp_mm"], dtype=float)
    use_seed = bool(use_lift_seed) if use_lift_seed is not None else bool(case.get("use_seed", seed_policy(slow)))
    if use_seed:
        sc.settle_to(seed, max_steps=30, min_steps=8, f_tol=2e-3)
        x[:3] = seed
    else:
        sc.settle_to(np.zeros(3), max_steps=20, min_steps=8, f_tol=2e-3)
        x[:3] = 0.0

    trajectory = []

    def _snap(tag, kk, ms=0.0, ev_cur=None, pose_cur=None):
        if not record_trajectory:
            return
        ev_use = ev if ev_cur is None else ev_cur
        pose_use = pose if pose_cur is None else pose_cur
        trajectory.append({
            "tag": tag, "k": int(kk), "ms": float(ms),
            "gb": np.asarray(sc.gb_mo.position.value, dtype=float).copy(),
            "calot": np.asarray(sc.calot_mo.position.value, dtype=float).copy(),
            "grasper": np.asarray(sc.grasper_mo.position.value, dtype=float).copy(),
            "pose": {key: (np.asarray(v, dtype=float).copy() if isinstance(v, np.ndarray) else v)
                     for key, v in pose_use.items()},
            "ev": {key: (np.asarray(v, dtype=float).copy() if isinstance(v, np.ndarray) else v)
                   for key, v in ev_use.items()},
            "x": np.asarray(x, dtype=float).copy(),
        })

    if record_trajectory:
        ev0 = sc.evaluate_scope(pose0, with_clearance=True)
        _snap("initial", 0, 0.0, ev_cur=ev0, pose_cur=pose0)

    allow_lat = bool(case.get("allow_lateral", False))
    est = OnlineSmoothRLSEstimator(forget=float(rls_forget), p0_scale=2.0)
    x, ev, pose, probe_sofa_ms = est.initialize_with_micro_probes(
        sc, case["port"], x, allow_lateral=allow_lat, delta=case["delta"], probe_mm=2.0,
        x_lo=x_lo, x_hi=x_hi, f_max=f_max, eps_safe=eps_safe, cost_fn=cfg["cost_fn"],
        clear_safe_mm=float(cfg.get("clear_safe_mm", 0.80)),
        use_concave_rcov=use_concave_rcov, use_2d_center_denoise=use_2d_center_denoise,
    )
    active_mask = np.array([True, allow_lat, True, True, True, True, True], dtype=bool)
    cam_mask = np.array([False, False, False, True, True, True, True], dtype=bool)

    peak_f = float(ev["F_r"])
    peak_eps = float(ev["eps_max"])
    min_clear = _clearance_min(ev)
    totals, sofas, osqps, geoms = [], [], [], []
    cover_hist = [float(ev["cover"])]
    cam_mode = False
    steps_used = 0
    last_rescue = -99
    lift_floor = 0.0
    diagnostics = []
    n_rescue = 0
    cam_path_deg = 0.0
    tis_backtrack_mm = 0.0
    prev_x = x.copy()

    _snap("probe", 0, probe_sofa_ms)
    for k in range(1, int(cfg["max_steps"]) + 1):
        if ev["cover"] >= float(cfg["lift_cover"]) and lift_floor <= 0.0:
            lift_floor = max(0.0, sc.sight_proxy() - 0.03)
        trig, _reason = cfg["should_fn"](ev, cover_hist, k)
        if trig and (k - last_rescue) >= 3 and ev["F_r"] < 0.78 * f_max:
            obs_prev = _extract_obs(ev, pose, x, sc.sight_proxy(), lift_floor=lift_floor,
                                    f_max=f_max, eps_safe=eps_safe, cost_fn=cfg["cost_fn"],
                                    use_concave_rcov=use_concave_rcov, use_2d_center_denoise=use_2d_center_denoise)
            x_pulse = x.copy()
            x_pulse[:3] = np.clip(x[:3] + float(cfg["pulse_mm"]) * np.asarray(cfg["lift_dir"]),
                                  x_lo[:3], x_hi[:3])
            dp = x_pulse[:3] - x[:3]
            sc.settle_to(x_pulse[:3], max_steps=20, min_steps=6, f_tol=2e-3)
            ev_p = sc.evaluate_scope(pose, with_clearance=True)
            obs_p = _extract_obs(ev_p, pose, x_pulse, sc.sight_proxy(), lift_floor=lift_floor,
                                 f_max=f_max, eps_safe=eps_safe, cost_fn=cfg["cost_fn"],
                                 use_concave_rcov=use_concave_rcov, use_2d_center_denoise=use_2d_center_denoise)
            est.update(dp, obs_p["y_phys"] - obs_prev["y_phys"])
            x, ev = x_pulse, ev_p
            last_rescue = k
            n_rescue += 1
            _snap("pulse", k, 0.0)

        # Optional sensor-noise / delay hooks (default None/0 leaves the original path untouched)
        ev_ctrl, pose_ctrl = ev, pose
        if vision_obs_fn is not None:
            ev_ctrl = copy.deepcopy(ev)
            ev_ctrl["roi_centre_mm"] = np.asarray(vision_obs_fn(sc, pose, ev), float)
        if sensor_noise is not None or obs_delay_steps:
            _rng = np.random.default_rng(7919 * int(case.get("seed", 0)) + 104729 * int(k) + 17)
            ev_ctrl = copy.deepcopy(ev); pose_ctrl = copy.deepcopy(pose)
            if sensor_noise:
                for key, sig in (("roi_centre_mm", sensor_noise.get("sigma_O", 0.0)),
                                 ("F_r", sensor_noise.get("sigma_F", 0.0)),
                                 ("eps_max", sensor_noise.get("sigma_eps", 0.0))):
                    if sig:
                        ev_ctrl[key] = np.asarray(ev_ctrl[key], float) + _rng.normal(0.0, sig, np.asarray(ev_ctrl[key]).shape)
                if sensor_noise.get("sigma_d", 0.0) and ev_ctrl.get("clearance"):
                    for ck in ev_ctrl["clearance"]:
                        ev_ctrl["clearance"][ck] = float(ev_ctrl["clearance"][ck]) + float(_rng.normal(0.0, sensor_noise["sigma_d"]))
                if sensor_noise.get("outlier_frac", 0.0) and _rng.random() < float(sensor_noise["outlier_frac"]):
                    ev_ctrl["roi_centre_mm"] = np.asarray(ev_ctrl["roi_centre_mm"], float) + np.array([3.0, 0.0, 0.0])
            if obs_delay_steps > 0 and k > 1 and hasattr(run_adaptive, "_last_ctrl"):
                prev = run_adaptive._last_ctrl
                ev_ctrl["roi_centre_mm"] = np.array(prev["O"], float)
                ev_ctrl["cover"] = float(prev["cover"])
            run_adaptive._last_ctrl = {"O": np.asarray(ev_ctrl["roi_centre_mm"], float).copy(),
                                       "cover": float(ev_ctrl.get("cover", 0.0))}
        if shock_cfg is not None and int(k) == int(shock_cfg.get("at_step", 5)) and not getattr(run_adaptive, "_shock_done", False):
            try:
                obj = sc.root.CoupledAnatomy.fascia_bidirectional
                obj.stiffness.value = [float(x) * float(shock_cfg.get("mult", 3.0)) for x in obj.stiffness.value]
                run_adaptive._shock_done = True
            except Exception:
                pass
        res = adaptive_cbf_step(
            sc, case["port"], x, ev_ctrl, pose_ctrl, est,
            active_mask=(cam_mask if cam_mode else active_mask),
            weights=cfg["weights"], delta=case["delta"], use_cbf=use_cbf,
            settle_max_steps=20, lift_floor=lift_floor,
            x_lo=x_lo, x_hi=x_hi, f_max=f_max, eps_safe=eps_safe,
            cost_fn=cfg["cost_fn"], viol_fn=cfg["viol_fn"],
            arc_slope=float(cfg["arc_slope"]),
            arc_axis_xy=tuple(case.get("arc_axis_xy", (1.0, 0.0))),
            trust=np.asarray(cfg["trust"]),
            rcov_gain=float(cfg["rcov_gain"]), clear_safe_mm=float(cfg.get("clear_safe_mm", 0.80)),
            use_concave_rcov=use_concave_rcov, use_2d_center_denoise=use_2d_center_denoise,
            use_arc_cone=use_arc_cone, use_robust_cbf=use_robust_cbf, robust_beta=robust_beta,
            robust_active_subspace=robust_active_subspace,
        )
        dx_step = np.asarray(res["x"], dtype=float) - prev_x
        cam_path_deg += abs(float(dx_step[3])) + abs(float(dx_step[4])) + abs(float(dx_step[6]))
        tis_backtrack_mm += max(0.0, -float(dx_step[2]))
        prev_x = np.asarray(res["x"], dtype=float).copy()
        if record_diagnostics:
            diagnostics.append({"k": int(k), "V": float(ev.get("V", 0.0)), "cover": float(ev.get("cover", 0.0)),
                                "F": float(ev.get("F_r", 0.0)), "eps": float(ev.get("eps_max", 0.0)),
                                "lam_P": res.get("lam_P"), "lam_A": res.get("lam_A"), "delta_h": res.get("delta_h"),
                                "innov_norm": res.get("innov_norm", 0.0)})
        x, ev, pose = res["x"], res["ev"], res["pose"]
        if verbose:
            print(f"    k={k:2d} x={np.round(x[:3],2)} cov={ev['cover']:.2f} "
                  f"sp={sc.sight_proxy():.2f} V={ev['V']:.2f} F={ev['F_r']:.2f} "
                  f"eps={ev['eps_max']:.2f} dep={ev['depth_mm']:.1f} th={ev['theta_deg']:.1f} "
                  f"clr={res['min_clear']:.2f} du={res['du_norm']:.2f} cbf={res['cbf_slack_max']:.3f}")
        _snap("step", k, res["total_ms"])
        totals.append(res["total_ms"]); sofas.append(res["sofa_ms"])
        osqps.append(res["osqp_ms"]); geoms.append(res["geom_ms"])
        peak_f = max(peak_f, float(ev["F_r"]))
        peak_eps = max(peak_eps, float(ev["eps_max"]))
        min_clear = min(min_clear, float(res["min_clear"]))
        cover_hist.append(float(ev["cover"]))
        steps_used = k

        if ev["cover"] >= 0.99 and ev["V"] >= float(cfg["target_V"]) and ev["F_r"] <= f_max:
            break
        if (not cam_mode) and ev["cover"] >= 0.98 and res["du_norm"] < 0.25:
            cam_mode = True
        if cam_mode and res["du_norm"] < 0.15:
            break

    viol = cfg["viol_fn"](ev, pose)
    clear = ev.get("clearance") or {}
    hard_ok = bool(viol <= 1e-9 and (min(clear.values()) >= 0.5 if clear else True))
    out = {
        "model": model,
        "method": "C_adaptive_cbf" if use_cbf else "C_adaptive_nocbf",
        "port": case["port"], "seed": case["seed"], "kappa": case["kappa"],
        "delta_deg": case["delta"],
        "V": round(float(ev["V"]), 4),
        "cover": round(float(ev["cover"]), 4),
        "F_final_N": round(float(ev["F_r"]), 4),
        "F_peak_N": round(float(peak_f), 4),
        "eps_max": round(float(peak_eps), 4),
        "roi_drag_mm": round(float(ev["roi_drag_mm"]), 2),
        "roll_deg": round(float(ev["roll_deg"]), 2),
        "min_clear_mm": round(float(min_clear), 3),
        "final_clear_mm": round(float(min(clear.values())), 3) if clear else None,
        "hard_ok": hard_ok,
        "steps": steps_used, "rescue_count": n_rescue,
        "probe_sofa_ms": round(probe_sofa_ms, 1),
        "step_total_ms": round(float(np.mean(totals)), 2),
        "sofa_ms": round(float(np.mean(sofas)), 2),
        "osqp_ms": round(float(np.mean(osqps)), 3),
        "geom_ms": round(float(np.mean(geoms)), 2),
        "cam_path_deg": round(float(cam_path_deg), 3),
        "tis_backtrack_mm": round(float(tis_backtrack_mm), 3),
    }
    if record_trajectory:
        out["trajectory"] = trajectory
    if record_diagnostics:
        out["diagnostics"] = diagnostics
    if "cover_duct" in ev:
        out["cover_duct"] = round(float(ev["cover_duct"]), 4)
        out["cover_artery"] = round(float(ev["cover_artery"]), 4)
    sc.close()
    del sc
    gc.collect()
    return out
