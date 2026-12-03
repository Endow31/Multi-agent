#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage 2 physical mechanism verification in SOFA (CPU-only 3D FEM).

Experiment A (Grasp-point lever arm verification, fixed U_mid 30-deg scope):
  Compare proximal / mid / distal grasp points when retracting to comparable
  exposure (cover >= 0.90), recording steady-state F_r (N), max strain, and drag.

Experiment B (Over-retraction & U-shaped visibility trade-off, fixed L_low 30-deg scope):
  Sweep retraction amplitude from 0 to 65 mm with kappa=1 elastic fascia coupling,
  recording F_r (N), ROI drag (mm), ROI tilt (deg), cover, centering error, and V.
  Exports 30-deg laparoscope RGB renders at peak visibility and over-retraction.
"""
from __future__ import annotations

import json
import os
import numpy as np

from flap_scene import (
    GRASP_PRESETS,
    ROI_CENTER_REST,
    SofaFlapExposureScene,
    framing_scope_pose,
    unit,
)


def run_experiment_a(out_dir: str) -> dict:
    """Experiment A: proximal vs mid vs distal grasp lever effect at fixed U_mid scope."""
    pose_umid = framing_scope_pose("U_mid", ROI_CENTER_REST, standoff_mm=78.0)
    print("\n=== Experiment A: Grasp-Point Lever Arm (Port: U_mid, 30-deg scope) ===")
    print(
        f"Fixed U_mid scope: beta={pose_umid['beta']:.1f} deg, az_rel={pose_umid['az_rel']:+.1f} deg, "
        f"s={pose_umid['s_ins']:.1f} mm, tip={np.round(pose_umid['tip'], 1).tolist()}"
    )

    # Upward-oblique lift direction (lift +z first, gently fold back -x)
    pull_dir = unit(np.array([-0.38, 0.0, 0.92], dtype=float))
    amps_mm = [8.0, 14.0, 20.0, 26.0, 32.0, 38.0, 44.0, 50.0, 56.0, 62.0]
    target_cover = 0.90

    rows = []
    step_times_ms = []

    for label in ("proximal", "mid", "distal"):
        gx, gy = GRASP_PRESETS[label]
        scene = SofaFlapExposureScene(
            grasp_xy_mm=(gx, gy),
            kappa=1.0,
            young_modulus_pa=12000.0,
            poisson_ratio=0.45,
            dt=0.01,
        )
        matched = None
        best = None
        for amp in amps_mm:
            disp_vec = amp * pull_dir
            tinfo = scene.pull_to(disp_vec, ramp_steps=20, settle_steps=25)
            step_times_ms.append(tinfo["ms_per_step"])
            ev = scene.evaluate_scope(pose_umid)
            row = {
                "grasp": label,
                "grasp_x_mm": gx,
                "pull_amp_mm": amp,
                "grasp_disp_mm": round(ev["grasp_disp_mm"], 2),
                "F_r_N": round(ev["F_r"], 4),
                "eps_max": round(ev["eps_max"], 4),
                "eps_p99": round(ev["eps_p99"], 4),
                "roi_drag_mm": round(ev["roi_drag_mm"], 2),
                "roi_tilt_deg": round(ev["roi_tilt_deg"], 2),
                "cover": round(ev["cover"], 4),
                "theta_deg": round(ev["theta_deg"], 2),
                "res_center": round(ev["res_center"], 4),
                "V": round(ev["V"], 4),
            }
            if best is None or ev["cover"] > best["cover"]:
                best = row
            if ev["cover"] >= target_cover:
                matched = row
                break
        chosen = matched if matched is not None else best
        rows.append(chosen)
        scene.close()
        print(
            f"  {label:8s} (x={gx:4.1f} mm) | amp={chosen['pull_amp_mm']:4.1f} mm | "
            f"cover={chosen['cover']:.3f} | V={chosen['V']:.3f} | "
            f"F_r={chosen['F_r_N']:.4f} N | eps_max={chosen['eps_max']:.4f} | "
            f"drag={chosen['roi_drag_mm']:.2f} mm"
        )

    return {
        "port": "U_mid",
        "scope_pose": {k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in pose_umid.items()},
        "rows": rows,
        "mean_ms_per_step": float(np.mean(step_times_ms)),
    }


def run_experiment_b(out_dir: str) -> dict:
    """Experiment B: over-retraction sweep and U-shaped visibility trade-off (Port: L_low)."""
    pose_llow = framing_scope_pose("L_low", ROI_CENTER_REST, standoff_mm=72.0)
    print("\n=== Experiment B: Over-Retraction & U-Shaped Trend (Port: L_low, kappa=1) ===")
    print(
        f"Fixed L_low scope: beta={pose_llow['beta']:.1f} deg, az_rel={pose_llow['az_rel']:+.1f} deg, "
        f"s={pose_llow['s_ins']:.1f} mm, tip={np.round(pose_llow['tip'], 1).tolist()}"
    )

    scene = SofaFlapExposureScene(
        grasp_xy_mm=GRASP_PRESETS["mid"],
        kappa=1.0,
        young_modulus_pa=12000.0,
        poisson_ratio=0.45,
        dt=0.01,
    )

    # Pull direction: upward-oblique lift (+z, backward -x, slight lateral +y)
    pull_dir = unit(np.array([-0.42, 0.14, 0.90], dtype=float))
    amps_mm = [0.0, 12.0, 24.0, 34.0, 44.0, 54.0, 64.0, 74.0, 84.0]

    rows = []
    step_times_ms = []
    peak_v = -1.0
    peak_amp = None

    # First sweep to collect curve and identify peak V
    for amp in amps_mm:
        if amp == 0.0:
            t_s = scene.step(20)
            step_times_ms.append(1000.0 * t_s / 20.0)
        else:
            tinfo = scene.pull_to(amp * pull_dir, ramp_steps=20, settle_steps=25)
            step_times_ms.append(tinfo["ms_per_step"])

        ev = scene.evaluate_scope(pose_llow)
        row = {
            "pull_amp_mm": amp,
            "grasp_disp_mm": round(ev["grasp_disp_mm"], 2),
            "F_r_N": round(ev["F_r"], 4),
            "eps_max": round(ev["eps_max"], 4),
            "roi_drag_mm": round(ev["roi_drag_mm"], 2),
            "roi_tilt_deg": round(ev["roi_tilt_deg"], 2),
            "cover": round(ev["cover"], 4),
            "visible": round(ev["visible"], 4),
            "theta_deg": round(ev["theta_deg"], 2),
            "res_center": round(ev["res_center"], 4),
            "V": round(ev["V"], 4),
        }
        rows.append(row)
        if ev["V"] > peak_v:
            peak_v = ev["V"]
            peak_amp = amp
        print(
            f"  amp={amp:4.1f} mm | F_r={row['F_r_N']:.4f} N | "
            f"drag={row['roi_drag_mm']:5.2f} mm | tilt={row['roi_tilt_deg']:4.1f} deg | "
            f"cover={row['cover']:.3f} | res_ctr={row['res_center']:.3f} | "
            f"theta={row['theta_deg']:4.1f} deg | V={row['V']:.3f}"
        )

    # Render over-retraction state (end of sweep, amp=66 mm)
    over_row = rows[-1]
    img_over = os.path.join(out_dir, "scope_view_overretract.png")
    scene.render_scope_rgb(
        pose_llow,
        img_over,
        size=640,
        draw_overlay=True,
        label_text=(
            f"L_low 30-deg | Over-retract ({over_row['pull_amp_mm']:.0f}mm) | "
            f"F={over_row['F_r_N']:.2f}N drag={over_row['roi_drag_mm']:.1f}mm "
            f"cov={over_row['cover']:.2f} V={over_row['V']:.2f}"
        ),
    )
    scene.close()

    # Re-create fresh scene at peak_amp to render optimal exposure view cleanly
    scene_opt = SofaFlapExposureScene(
        grasp_xy_mm=GRASP_PRESETS["mid"],
        kappa=1.0,
        young_modulus_pa=12000.0,
        poisson_ratio=0.45,
        dt=0.01,
    )
    scene_opt.pull_to(peak_amp * pull_dir, ramp_steps=40, settle_steps=35)
    ev_opt = scene_opt.evaluate_scope(pose_llow)
    img_opt = os.path.join(out_dir, "scope_view_optimal.png")
    scene_opt.render_scope_rgb(
        pose_llow,
        img_opt,
        size=640,
        draw_overlay=True,
        label_text=(
            f"L_low 30-deg | Optimal ({peak_amp:.0f}mm) | "
            f"F={ev_opt['F_r']:.2f}N drag={ev_opt['roi_drag_mm']:.1f}mm "
            f"cov={ev_opt['cover']:.2f} V={ev_opt['V']:.2f}"
        ),
    )
    scene_opt.close()

    print(f"[Render] Optimal view saved:      {img_opt}")
    print(f"[Render] Over-retract view saved: {img_over}")

    return {
        "port": "L_low",
        "scope_pose": {k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in pose_llow.items()},
        "peak_amp_mm": peak_amp,
        "peak_V": round(peak_v, 4),
        "rows": rows,
        "mean_ms_per_step": float(np.mean(step_times_ms)),
        "images": {"optimal": img_opt, "overretract": img_over},
    }


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    res_a = run_experiment_a(out_dir)
    res_b = run_experiment_b(out_dir)

    all_ms = 0.5 * (res_a["mean_ms_per_step"] + res_b["mean_ms_per_step"])
    summary = {
        "experiment_a": res_a,
        "experiment_b": res_b,
        "overall_ms_per_step": round(all_ms, 3),
        "overall_hz": round(1000.0 / max(all_ms, 1e-6), 1),
    }
    json_path = os.path.join(out_dir, "verify_physics_results.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(
        f"\n[Summary] Mean CPU step time: {summary['overall_ms_per_step']:.3f} ms/step "
        f"({summary['overall_hz']:.1f} Hz) | Results saved: {json_path}"
    )


if __name__ == "__main__":
    main()
