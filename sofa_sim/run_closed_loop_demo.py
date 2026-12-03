#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage 3 SOFA closed-loop benchmark comparing 4 strategies on L_low and U_mid.

Strategies (all starting from identical initial 30-deg RCM pose & slow-layer grasp):
  1. B_fixed       : Fixed scope + progressive retraction until exposure or step cap.
  2. B_serial_fair : Fair causal serial baseline — Phase 1 retracts ONLY until
                     exposure (cover >= 0.95) is just reached, then stops; Phase 2
                     releases the 4-DoF RCM scope to track/center the exposed ROI.
  3. C_pareto      : Hierarchical joint control (slow grasp + fast 6-DoF OSQP
                     [dx, dz, beta, az_rel, s_ins, roll] + safety backtracking).
  4. C_pareto_3d   : Full 7-DoF joint control with 3D lateral retraction (dy)
                     unlocked, testing whether lateral windowing lowers force/strain
                     in true 3D continuum FEM.
"""
from __future__ import annotations

import json
import os
import time
import numpy as np
from PIL import Image, ImageDraw

from flap_scene import ROI_CENTER_REST, framing_scope_pose, unit
from controller_sofa import (
    EPS_SAFE,
    F_MAX_N,
    W_DEFAULT,
    fast_qp_step,
    make_calibrated_scene,
    pose_from_x,
    select_best_grasp,
    should_replan,
)


def init_state_vector(pose0: dict) -> np.ndarray:
    return np.array(
        [0.0, 0.0, 0.0, pose0["beta"], pose0["az_rel"], pose0["s_ins"], pose0["roll"]],
        dtype=float,
    )


def run_b_fixed(
    port_name: str,
    grasp_xy: tuple[float, float],
    pose0: dict,
    max_steps: int = 16,
    render_path: str | None = None,
) -> dict:
    """B_fixed: fixed scope + progressive retraction (no active camera)."""
    sc = make_calibrated_scene(grasp_xy, kappa=1.0)
    x = init_state_vector(pose0)
    pull_dir = unit(np.array([-0.40, 0.0, 0.92], dtype=float))

    peak_f = 0.0
    peak_eps = 0.0
    step_total_ms = []
    step_sofa_ms = []
    step_osqp_ms = []
    ev = sc.evaluate_scope(pose0)

    steps_used = 0
    for k in range(1, max_steps + 1):
        t0 = time.perf_counter()
        amp = 4.0 * k
        x[:3] = amp * pull_dir
        t_s0 = time.perf_counter()
        sc.settle_to(x[:3], max_steps=24, min_steps=6, f_tol=2e-3)
        sofa_ms = (time.perf_counter() - t_s0) * 1000.0
        ev = sc.evaluate_scope(pose0)
        tot_ms = (time.perf_counter() - t0) * 1000.0

        step_total_ms.append(tot_ms)
        step_sofa_ms.append(sofa_ms)
        step_osqp_ms.append(0.0)
        peak_f = max(peak_f, float(ev["F_r"]))
        peak_eps = max(peak_eps, float(ev["eps_max"]))
        steps_used = k

        if ev["cover"] >= 0.95:
            break

    if render_path:
        sc.render_scope_rgb(
            pose0,
            render_path,
            size=520,
            draw_overlay=True,
            label_text=(
                f"{port_name} | B_fixed | cov={ev['cover']:.2f} V={ev['V']:.2f} "
                f"F={ev['F_r']:.2f}N th={ev['theta_deg']:.0f}deg"
            ),
        )
    sc.close()

    return {
        "method": "B_fixed",
        "port": port_name,
        "V": round(float(ev["V"]), 4),
        "cover": round(float(ev["cover"]), 4),
        "theta_deg": round(float(ev["theta_deg"]), 2),
        "res_center": round(float(ev["res_center"]), 4),
        "roi_drag_mm": round(float(ev["roi_drag_mm"]), 2),
        "F_final_N": round(float(ev["F_r"]), 4),
        "F_peak_N": round(float(peak_f), 4),
        "eps_max": round(float(peak_eps), 4),
        "steps": steps_used,
        "ms_per_step": round(float(np.mean(step_total_ms)), 2),
        "sofa_ms": round(float(np.mean(step_sofa_ms)), 2),
        "osqp_ms": round(float(np.mean(step_osqp_ms)), 3),
    }


def run_b_serial_fair(
    port_name: str,
    grasp_xy: tuple[float, float],
    pose0: dict,
    max_retract_steps: int = 16,
    max_cam_steps: int = 14,
    render_path: str | None = None,
) -> dict:
    """B_serial_fair: retract ONLY until cover >= 0.95, then lock tissue & track with 4-DoF scope."""
    sc = make_calibrated_scene(grasp_xy, kappa=1.0)
    x = init_state_vector(pose0)
    pull_dir = unit(np.array([-0.40, 0.0, 0.92], dtype=float))

    peak_f = 0.0
    peak_eps = 0.0
    step_total_ms = []
    step_sofa_ms = []
    step_osqp_ms = []
    ev = sc.evaluate_scope(pose0)
    pose = pose0
    steps_used = 0

    # Phase 1: Retract-only until cover >= 0.95 (stop immediately once exposed!)
    for k in range(1, max_retract_steps + 1):
        t0 = time.perf_counter()
        amp = 4.0 * k
        x[:3] = amp * pull_dir
        t_s0 = time.perf_counter()
        sc.settle_to(x[:3], max_steps=24, min_steps=6, f_tol=2e-3)
        sofa_ms = (time.perf_counter() - t_s0) * 1000.0
        ev = sc.evaluate_scope(pose0)
        tot_ms = (time.perf_counter() - t0) * 1000.0

        step_total_ms.append(tot_ms)
        step_sofa_ms.append(sofa_ms)
        step_osqp_ms.append(0.0)
        peak_f = max(peak_f, float(ev["F_r"]))
        peak_eps = max(peak_eps, float(ev["eps_max"]))
        steps_used += 1

        if ev["cover"] >= 0.95:
            break

    # Phase 2: Lock tissue retraction, release 4-DoF RCM scope via OSQP
    cam_mask = np.array([False, False, False, True, True, True, True], dtype=bool)
    for _ in range(max_cam_steps):
        res = fast_qp_step(sc, port_name, x, active_mask=cam_mask, weights=W_DEFAULT)
        x = res["x"]
        ev = res["ev"]
        pose = res["pose"]
        step_total_ms.append(res["total_ms"])
        step_sofa_ms.append(res["sofa_ms"])
        step_osqp_ms.append(res["osqp_ms"])
        peak_f = max(peak_f, float(ev["F_r"]))
        peak_eps = max(peak_eps, float(ev["eps_max"]))
        steps_used += 1
        if not res["accepted"] or (ev["cover"] >= 0.99 and ev["V"] >= 0.92):
            break

    if render_path:
        sc.render_scope_rgb(
            pose,
            render_path,
            size=520,
            draw_overlay=True,
            label_text=(
                f"{port_name} | B_serial_fair | cov={ev['cover']:.2f} V={ev['V']:.2f} "
                f"F={ev['F_r']:.2f}N th={ev['theta_deg']:.0f}deg"
            ),
        )
    sc.close()

    return {
        "method": "B_serial_fair",
        "port": port_name,
        "V": round(float(ev["V"]), 4),
        "cover": round(float(ev["cover"]), 4),
        "theta_deg": round(float(ev["theta_deg"]), 2),
        "res_center": round(float(ev["res_center"]), 4),
        "roi_drag_mm": round(float(ev["roi_drag_mm"]), 2),
        "F_final_N": round(float(ev["F_r"]), 4),
        "F_peak_N": round(float(peak_f), 4),
        "eps_max": round(float(peak_eps), 4),
        "steps": steps_used,
        "ms_per_step": round(float(np.mean(step_total_ms)), 2),
        "sofa_ms": round(float(np.mean(step_sofa_ms)), 2),
        "osqp_ms": round(float(np.mean(step_osqp_ms)), 3),
    }


def run_c_pareto(
    port_name: str,
    grasp_xy: tuple[float, float],
    pose0: dict,
    allow_lateral: bool = False,
    max_steps: int = 20,
    render_path: str | None = None,
) -> dict:
    """C_pareto (6-DoF) / C_pareto_3d (7-DoF with lateral dy): joint OSQP + backtracking."""
    method_name = "C_pareto_3d" if allow_lateral else "C_pareto"
    sc = make_calibrated_scene(grasp_xy, kappa=1.0)
    sc.settle_to(np.zeros(3), max_steps=20, min_steps=8, f_tol=2e-3)
    x = init_state_vector(pose0)
    active_mask = np.array([True, allow_lateral, True, True, True, True, True], dtype=bool)

    peak_f = 0.0
    peak_eps = 0.0
    step_total_ms = []
    step_sofa_ms = []
    step_osqp_ms = []
    cover_hist = []
    replan_events = []

    pose = pose0
    ev = sc.evaluate_scope(pose)
    steps_used = 0

    for k in range(1, max_steps + 1):
        res = fast_qp_step(sc, port_name, x, active_mask=active_mask, weights=W_DEFAULT)
        # If joint step rejected once exposed, allow pure 4-DoF camera polish
        if (not res["accepted"]) and res["ev"]["cover"] >= 0.95:
            cam_mask = np.array([False, False, False, True, True, True, True], dtype=bool)
            res = fast_qp_step(sc, port_name, x, active_mask=cam_mask, weights=W_DEFAULT)

        x = res["x"]
        ev = res["ev"]
        pose = res["pose"]

        step_total_ms.append(res["total_ms"])
        step_sofa_ms.append(res["sofa_ms"])
        step_osqp_ms.append(res["osqp_ms"])
        peak_f = max(peak_f, float(ev["F_r"]))
        peak_eps = max(peak_eps, float(ev["eps_max"]))
        cover_hist.append(float(ev["cover"]))
        steps_used = k

        trig, reason = should_replan(ev, cover_hist, k)
        if trig:
            replan_events.append((k, reason))

        if (not res["accepted"] and ev["cover"] >= 0.95) or (
            ev["cover"] >= 0.99 and ev["V"] >= 0.93 and ev["F_r"] <= F_MAX_N
        ):
            break

    if render_path:
        sc.render_scope_rgb(
            pose,
            render_path,
            size=520,
            draw_overlay=True,
            label_text=(
                f"{port_name} | {method_name} | cov={ev['cover']:.2f} V={ev['V']:.2f} "
                f"F={ev['F_r']:.2f}N th={ev['theta_deg']:.0f}deg"
            ),
        )
    sc.close()

    return {
        "method": method_name,
        "port": port_name,
        "V": round(float(ev["V"]), 4),
        "cover": round(float(ev["cover"]), 4),
        "theta_deg": round(float(ev["theta_deg"]), 2),
        "res_center": round(float(ev["res_center"]), 4),
        "roi_drag_mm": round(float(ev["roi_drag_mm"]), 2),
        "F_final_N": round(float(ev["F_r"]), 4),
        "F_peak_N": round(float(peak_f), 4),
        "eps_max": round(float(peak_eps), 4),
        "final_dy_mm": round(float(x[1]), 2),
        "steps": steps_used,
        "replan_events": replan_events,
        "ms_per_step": round(float(np.mean(step_total_ms)), 2),
        "sofa_ms": round(float(np.mean(step_sofa_ms)), 2),
        "osqp_ms": round(float(np.mean(step_osqp_ms)), 3),
    }


def make_comparison_panel(img_paths: list[str], out_path: str):
    """Stitch 30-deg laparoscope final renders side-by-side into one comparison PNG."""
    imgs = [Image.open(p) for p in img_paths]
    w, h = imgs[0].size
    pad = 12
    canvas = Image.new("RGB", (len(imgs) * w + (len(imgs) + 1) * pad, h + 2 * pad), (18, 20, 24))
    for i, im in enumerate(imgs):
        canvas.paste(im, (pad + i * (w + pad), pad))
    canvas.save(out_path)


def run_port_suite(port_name: str, out_dir: str, render_compare: bool = False) -> dict:
    print(f"\n================ Port: {port_name} (F_max={F_MAX_N:.2f} N, eps_safe={EPS_SAFE:.2f}) ================")
    slow = select_best_grasp(port_name, kappa=1.0)
    best_g = slow["best"]
    print(
        f"[Slow Layer] Best grasp: {best_g['name']} at {best_g['xy_mm']} mm "
        f"(score={best_g['score']:.3f}, probe F_r={best_g['F_r_N']:.4f} N, "
        f"eps={best_g['eps_max']:.3f}, drag={best_g['drag_mm']:.2f} mm) "
        f"in {slow['elapsed_s']:.2f} s"
    )

    pose0 = framing_scope_pose(port_name, ROI_CENTER_REST, standoff_mm=76.0)
    grasp_xy = tuple(best_g["xy_mm"])

    p_fixed = os.path.join(out_dir, f"cl_{port_name}_B_fixed.png") if render_compare else None
    p_serial = os.path.join(out_dir, f"cl_{port_name}_B_serial_fair.png") if render_compare else None
    p_pareto = os.path.join(out_dir, f"cl_{port_name}_C_pareto.png") if render_compare else None

    rows = [
        run_b_fixed(port_name, grasp_xy, pose0, render_path=p_fixed),
        run_b_serial_fair(port_name, grasp_xy, pose0, render_path=p_serial),
        run_c_pareto(port_name, grasp_xy, pose0, allow_lateral=False, render_path=p_pareto),
        run_c_pareto(port_name, grasp_xy, pose0, allow_lateral=True, render_path=None),
    ]

    for r in rows:
        print(
            f"  {r['method']:13s} | V={r['V']:.3f} | cov={r['cover']:.3f} | "
            f"th={r['theta_deg']:4.1f} deg | ctr={r['res_center']:.3f} | "
            f"F_pk={r['F_peak_N']:.4f} N | eps={r['eps_max']:.3f} | "
            f"steps={r['steps']:2d} | {r['ms_per_step']:5.1f} ms/st "
            f"(SOFA {r['sofa_ms']:5.1f} + OSQP {r['osqp_ms']:.2f} ms)"
        )

    panel_path = None
    if render_compare:
        panel_path = os.path.join(out_dir, f"closed_loop_{port_name}_compare.png")
        make_comparison_panel([p_fixed, p_serial, p_pareto], panel_path)
        print(f"[Render] Saved comparison panel: {panel_path}")

    return {
        "port": port_name,
        "slow_layer": slow,
        "rows": rows,
        "panel_path": panel_path,
        "individual_renders": [p_fixed, p_serial, p_pareto] if render_compare else [],
    }


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    res_llow = run_port_suite("L_low", out_dir, render_compare=True)
    res_umid = run_port_suite("U_mid", out_dir, render_compare=False)

    out_json = os.path.join(out_dir, "closed_loop_demo_results.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(
            {
                "calibration": {"F_max_N": F_MAX_N, "eps_safe": EPS_SAFE},
                "L_low": res_llow,
                "U_mid": res_umid,
            },
            f,
            indent=2,
        )
    print(f"\n[Done] Full results saved to: {out_json}")


if __name__ == "__main__":
    main()
