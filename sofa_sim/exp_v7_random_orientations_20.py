#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""20-trial orientation-agnostic generalization study across random gallbladder yaw in [-45, +45] deg.

Evaluates the full hierarchical pipeline without providing ground-truth yaw_deg to the controller:
  1. PCA on observed rest gallbladder surface point cloud -> local organ axis (neck -> fundus).
  2. Slow-layer automatic selection over 5 candidate grasp sites x 5 pull directions (+/-45 deg fan).
  3. Full 7-DoF Adaptive RLS + 4-DoF 30-deg Oblique Scope + Active-Subspace Robust DT-CBF (beta=1.0)
     with unlocked 3-D retraction and local organ-axis inextensible arc cone.
Saves complete per-trial and aggregate statistics to sofa_sim/results/v7_random_orientations_20.json.
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
sys.path.insert(0, HERE)

from flap_scene import unit  # noqa: E402
from gb_closed_loop import gb_case_from_seed  # noqa: E402
from gb_controller import GB_X_HI, GB_X_LO, gb_cost_vector  # noqa: E402
from test_random_orientations import orientation_agnostic_slow_layer  # noqa: E402
from v7_adaptive import run_adaptive  # noqa: E402


def main():
    os.makedirs(RES, exist_ok=True)
    rng = np.random.default_rng(20261208)
    n_trials = 20
    # Stratified random yaw across [-45, +45] deg for uniform coverage
    edges = np.linspace(-45.0, 45.0, n_trials + 1)
    yaws = [float(rng.uniform(edges[i], edges[i + 1])) for i in range(n_trials)]
    rng.shuffle(yaws)

    rows = []
    for idx, yaw in enumerate(yaws):
        case = gb_case_from_seed("U_mid", seed=100 + idx, kappa=1.0, delta=30.0, randomise=True)
        case["yaw_deg"] = round(yaw, 2)
        case["allow_lateral"] = True

        slow = orientation_agnostic_slow_layer(case)
        case["grasp_point_3d_mm"] = slow["best"]["grasp_3d_mm"]
        case["arc_axis_xy"] = tuple(slow["a_hat_xy"])

        x_lo = GB_X_LO.copy()
        x_hi = GB_X_HI.copy()
        x_lo[0], x_hi[0] = -36.0, 36.0
        x_lo[1], x_hi[1] = -36.0, 36.0
        lift_dir = unit(np.asarray(slow["best"]["pull_dir"], dtype=float))
        a_h = np.asarray(slow["a_hat_xy"], dtype=float)
        b_h = np.array([-a_h[1], a_h[0]], dtype=float)

        def _local_cost(ev, pose, x_vec, sp, _bh=b_h):
            c = gb_cost_vector(ev, pose, x_vec, sp)
            lat_mm = abs(float(x_vec[0]) * float(_bh[0]) + float(x_vec[1]) * float(_bh[1]))
            c[-1] = 0.20 * (abs(float(x_vec[6])) / 40.0) + 0.08 * (lat_mm / 25.0)
            return c

        res = run_adaptive(
            case,
            slow,
            model="B2",
            use_cbf=True,
            use_robust_cbf=True,
            robust_beta=1.0,
            record_trajectory=False,
            config_overrides={"x_lo": x_lo, "x_hi": x_hi, "lift_dir": lift_dir, "cost_fn": _local_cost},
        )
        pca_err = abs(float(slow["est_yaw_deg"]) - float(case["yaw_deg"]))
        row = {
            "trial": idx,
            "true_yaw_deg": case["yaw_deg"],
            "pca_est_yaw_deg": float(slow["est_yaw_deg"]),
            "pca_err_deg": round(pca_err, 3),
            "selected_grasp": slow["best"]["name"],
            "is_fundus": slow["best"]["name"].startswith("fundus"),
            "selected_dir_tag": slow["best"]["dir_tag"],
            "V": round(float(res["V"]), 4),
            "cover": round(float(res["cover"]), 4),
            "F_peak_N": round(float(res["F_peak_N"]), 4),
            "eps_max": round(float(res["eps_max"]), 4),
            "hard_ok": bool(res["hard_ok"]),
            "steps": int(res["steps"]),
            "step_total_ms": round(float(res["step_total_ms"]), 2),
        }
        rows.append(row)
        print(
            f"[{idx+1:2d}/{n_trials}] yaw={row['true_yaw_deg']:+6.2f} (err={row['pca_err_deg']:.2f}) | "
            f"grasp={row['selected_grasp']:8s} ({row['selected_dir_tag']:6s}) | "
            f"V={row['V']:.3f}, Cov={100*row['cover']:5.1f}%, F_pk={row['F_peak_N']:.2f}N, "
            f"eps={row['eps_max']:.3f}, safe={row['hard_ok']}"
        )

    summary = {
        "n_trials": n_trials,
        "yaw_range_deg": [-45.0, 45.0],
        "port": "U_mid",
        "kappa": 1.0,
        "robust_beta": 1.0,
        "hard_ok_count": sum(1 for r in rows if r["hard_ok"]),
        "hard_ok_pct": round(100.0 * sum(1 for r in rows if r["hard_ok"]) / n_trials, 1),
        "fundus_selected_count": sum(1 for r in rows if r["is_fundus"]),
        "fundus_selected_pct": round(100.0 * sum(1 for r in rows if r["is_fundus"]) / n_trials, 1),
        "pca_err_mean_deg": round(float(np.mean([r["pca_err_deg"] for r in rows])), 3),
        "pca_err_max_deg": round(float(np.max([r["pca_err_deg"] for r in rows])), 3),
        "V_mean": round(float(np.mean([r["V"] for r in rows])), 4),
        "V_std": round(float(np.std([r["V"] for r in rows])), 4),
        "cover_mean": round(float(np.mean([r["cover"] for r in rows])), 4),
        "cover_median": round(float(np.median([r["cover"] for r in rows])), 4),
        "cover_ge80_count": sum(1 for r in rows if r["cover"] >= 0.80),
        "F_peak_mean_N": round(float(np.mean([r["F_peak_N"] for r in rows])), 4),
        "F_peak_max_N": round(float(np.max([r["F_peak_N"] for r in rows])), 4),
        "eps_max_worst": round(float(np.max([r["eps_max"] for r in rows])), 4),
        "step_ms_mean": round(float(np.mean([r["step_total_ms"] for r in rows])), 2),
        "rows": rows,
    }
    out_path = os.path.join(RES, "v7_random_orientations_20.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print("=== SUMMARY ===")
    for k, v in summary.items():
        if k != "rows":
            print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
