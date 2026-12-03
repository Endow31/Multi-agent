#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Head-to-head verification of Route A (Online Broyden) + Route B (DT-CBF-OSQP)
against Stage 4 baseline C_pareto (FD-QP + snapshot/rollback) on Benchmark 1.

Tests L_low (seeds 0, 1, 2, 3, 11 — note seed 11 had the 0.121 mm transient
clearance dip in Stage 4!) and U_mid (seeds 0, 1, 2, 3, 4).
"""
from __future__ import annotations

import gc
import json
import os
import numpy as np

from closed_loop_methods import (
    _clearance_min,
    _new_scene,
    case_from_seed,
    case_pose0,
    compute_slow,
    init_state_vector,
    run_c_pareto,
    seed_policy,
)
from controller_sofa import F_MAX_N, LIFT_SEED_DIR, W_DEFAULT, X_HI, X_LO, hard_violation, pose_from_x, should_replan
from controller_adaptive_cbf import (
    OnlineBroydenEstimator,
    _extract_obs,
    adaptive_cbf_step,
)


def run_adaptive_cbf(
    case: dict,
    slow: dict,
    pose0: dict | None = None,
    max_steps: int = 24,
    use_cbf: bool = True,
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
        sc.settle_to(np.zeros(3), max_steps=20, min_steps=8, f_tol=2e-3)
        x[:3] = 0.0

    # Route A: initialize smooth-physics online RLS estimator with 2 tiny real micro-probes (NO rollback!)
    est = OnlineBroydenEstimator(forget=0.90, p0_scale=2.0)
    x, ev, pose, probe_sofa_ms = est.initialize_with_micro_probes(
        sc, case["port"], x, allow_lateral=False, delta=case["delta"], probe_mm=2.5
    )

    active_mask = np.array([True, False, True, True, True, True, True], dtype=bool)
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

    for k in range(1, max_steps + 1):
        # Lock visibility-preservation CBF floor once exposed (prevents drop-back chattering!)
        if ev["cover"] >= 0.95 and lift_floor <= 0.0:
            lift_floor = max(0.0, sc.sight_proxy() - 0.03)

        # Fair forward-only event rescue if stalled under occlusion (no rollback!)
        trig, _reason = should_replan(ev, cover_hist, k)
        if trig and (k - last_rescue) >= 3 and ev["F_r"] < 0.78 * F_MAX_N:
            obs_prev = _extract_obs(ev, pose, x, sc.sight_proxy(), lift_floor=lift_floor)
            x_pulse = x.copy()
            x_pulse[:3] = np.clip(x[:3] + 5.0 * LIFT_SEED_DIR, X_LO[:3], X_HI[:3])
            dp = x_pulse[:3] - x[:3]
            sc.settle_to(x_pulse[:3], max_steps=20, min_steps=6, f_tol=2e-3)
            ev_p = sc.evaluate_scope(pose, with_clearance=True)
            obs_p = _extract_obs(ev_p, pose, x_pulse, sc.sight_proxy(), lift_floor=lift_floor)
            est.update(dp, obs_p["y_phys"] - obs_prev["y_phys"])
            x, ev = x_pulse, ev_p
            last_rescue = k

        res = adaptive_cbf_step(
            sc,
            case["port"],
            x,
            ev,
            pose,
            est,
            active_mask=(cam_mask if cam_mode else active_mask),
            weights=W_DEFAULT,
            delta=case["delta"],
            use_cbf=use_cbf,
            lift_floor=lift_floor,
        )
        x, ev, pose = res["x"], res["ev"], res["pose"]
        totals.append(res["total_ms"])
        sofas.append(res["sofa_ms"])
        osqps.append(res["osqp_ms"])
        geoms.append(res["geom_ms"])

        peak_f = max(peak_f, float(ev["F_r"]))
        peak_eps = max(peak_eps, float(ev["eps_max"]))
        min_clear = min(min_clear, float(res["min_clear"]))
        cover_hist.append(float(ev["cover"]))
        steps_used = k

        if ev["cover"] >= 0.99 and ev["V"] >= 0.93 and ev["F_r"] <= F_MAX_N:
            break
        if (not cam_mode) and ev["cover"] >= 0.98 and res["du_norm"] < 0.25:
            cam_mode = True
        if cam_mode and res["du_norm"] < 0.15:
            break

    viol = hard_violation(ev, pose)
    clear = ev.get("clearance") or {}
    hard_ok = bool(viol <= 1e-9 and (min(clear.values()) >= 0.5 if clear else True))

    out = {
        "method": "C_adaptive_cbf" if use_cbf else "C_adaptive_nocbf",
        "port": case["port"],
        "seed": case["seed"],
        "V": round(float(ev["V"]), 4),
        "cover": round(float(ev["cover"]), 4),
        "F_final_N": round(float(ev["F_r"]), 4),
        "F_peak_N": round(float(peak_f), 4),
        "eps_max": round(float(peak_eps), 4),
        "roi_drag_mm": round(float(ev["roi_drag_mm"]), 2),
        "min_clear_mm": round(float(min_clear), 3),
        "final_clear_mm": round(float(min(clear.values())), 3) if clear else None,
        "hard_ok": hard_ok,
        "steps": steps_used,
        "probe_sofa_ms": round(probe_sofa_ms, 1),
        "step_total_ms": round(float(np.mean(totals)), 2),
        "sofa_ms": round(float(np.mean(sofas)), 2),
        "osqp_ms": round(float(np.mean(osqps)), 3),
        "geom_ms": round(float(np.mean(geoms)), 2),
    }
    sc.close()
    del sc
    gc.collect()
    return out


def main():
    suites = [
        ("L_low", [0, 1, 2, 3, 11]),
        ("U_mid", [0, 1, 2, 3, 4]),
    ]
    all_rows = []
    for port, seeds in suites:
        print(f"\n================ {port} (seeds={seeds}) ================")
        fd_list, ac_list = [], []
        for s in seeds:
            case = case_from_seed(port, s, kappa=1.0, delta=30.0, randomise=True)
            slow = compute_slow(case, with_seed=True)
            pose0 = case_pose0(case)

            r_fd = run_c_pareto(case, slow, allow_lateral=False, pose0=pose0)
            r_ac = run_adaptive_cbf(case, slow, pose0=pose0, use_cbf=True)

            fd_list.append(r_fd)
            ac_list.append(r_ac)
            all_rows.extend([
                {
                    "method": "C_pareto_FD",
                    "port": port,
                    "seed": s,
                    "V": r_fd["V"],
                    "cover": r_fd["cover"],
                    "F_final_N": r_fd["F_final_N"],
                    "F_peak_N": r_fd["F_peak_N"],
                    "eps_max": r_fd["eps_max"],
                    "min_clear_mm": r_fd["min_clearance_mm"],
                    "hard_ok": r_fd["hard_ok"],
                    "steps": r_fd["steps"],
                    "step_total_ms": r_fd["step_total_ms"],
                    "sofa_ms": r_fd["sofa_ms"],
                    "osqp_ms": r_fd["osqp_ms"],
                },
                r_ac,
            ])
            print(
                f"  seed={s:2d} | FD-QP: V={r_fd['V']:.3f} cov={r_fd['cover']:.2f} "
                f"F={r_fd['F_final_N']:.3f}N clr_min={r_fd['min_clearance_mm']:.2f}mm "
                f"{r_fd['step_total_ms']:5.1f}ms (SOFA {r_fd['sofa_ms']:5.1f}) || "
                f"Broyden+CBF: V={r_ac['V']:.3f} cov={r_ac['cover']:.2f} "
                f"F={r_ac['F_final_N']:.3f}N clr_min={r_ac['min_clear_mm']:.2f}mm "
                f"{r_ac['step_total_ms']:5.1f}ms (SOFA {r_ac['sofa_ms']:4.1f}, OSQP {r_ac['osqp_ms']:.2f})"
            )

        print(f"--- {port} Mean Summary ---")
        for name, lst in [("C_pareto_FD ", fd_list), ("Broyden+CBF ", ac_list)]:
            print(
                f"  {name} | V={np.mean([r['V'] for r in lst]):.3f} | "
                f"cov={np.mean([r['cover'] for r in lst]):.3f} | "
                f"F_final={np.mean([r['F_final_N'] for r in lst]):.4f} N | "
                f"hard_ok={np.mean([r['hard_ok'] for r in lst])*100:.0f}% | "
                f"step={np.mean([r['step_total_ms'] for r in lst]):5.1f} ms "
                f"(SOFA {np.mean([r['sofa_ms'] for r in lst]):5.1f} ms)"
            )

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "verify_adaptive_cbf.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(all_rows, f, indent=2)
    print(f"\n[Saved] {out_path}")


if __name__ == "__main__":
    main()
