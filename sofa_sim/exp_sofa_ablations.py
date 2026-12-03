#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase 3: Pareto weight sweep, grasp-point ablation, and scope-angle study.

Outputs ``sofa_sim/results/sofa_ablations.json`` plus a resumable JSONL
``sofa_sim/results/sofa_ablations.jsonl``.

1. Pareto weight sweep (L_low, kappa=1, 5 seeds):
   w_F in {0.3, 0.8, 1.8, 3.5, 6.0, 10.0}; compare (F_final, L_trocar) and
   (F_final, V) against B_serial_fair on the same seeds.
2. Grasp ablation (L_low, U_mid, 5 seeds):
   proximal_c / mid_c / distal_c / slow_layer_auto.
3. Scope angle (L_low, U_mid, 5 seeds): 0 / 30 / 70 deg rigid laparoscope.
"""
from __future__ import annotations

import argparse
import gc
import os
import sys
import time

import numpy as np

from closed_loop_methods import (
    case_from_seed,
    case_pose0,
    compute_slow,
    run_b_serial_fair,
    run_c_pareto,
)
from controller_sofa import GRASP_CANDIDATES, W_DEFAULT, _find_lift_seed
from exp_common import (
    append_jsonl,
    done_keys,
    ensure_dir,
    median_iqr,
    mean_std,
    read_jsonl,
    timestamp,
    write_json,
)

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
JSONL = os.path.join(RES, "sofa_ablations.jsonl")
OUT = os.path.join(RES, "sofa_ablations.json")

KEY_FIELDS = ("experiment", "port", "seed", "variant", "delta_deg", "kappa", "w_force")

GRASP_MAP = dict(GRASP_CANDIDATES)
PARETO_W = (0.3, 0.8, 1.8, 3.5, 6.0, 10.0)
SCOPE_DELTAS = (0.0, 30.0, 70.0)


def slow_with_fixed_grasp(case: dict, name: str) -> dict:
    xy = GRASP_MAP[name]
    seed = _find_lift_seed(
        case["port"], xy, kappa=case["kappa"],
        young_modulus_pa=case["young_modulus_pa"],
        roi_shift_xy_mm=(case["dx_mm"], case["dy_mm"]),
        delta=case["delta"],
    )
    return {
        "best": {"name": name, "xy_mm": xy, "score": 0.0},
        "ranking": [{"name": name, "xy_mm": xy, "score": 0.0}],
        "lift_seed": seed,
        "elapsed_s": 0.0,
    }


def record(**kw) -> dict:
    """Thin wrapper so every ablation row carries the same identifying fields."""
    return kw


def _stats(rows: list[dict]) -> dict:
    out = {"n": len(rows)}
    for metric in ("V", "cover", "F_final_N", "F_peak_N", "eps_max", "L_trocar",
                   "roi_drag_mm", "res_center", "theta_deg", "step_total_ms"):
        vals = [r.get(metric) for r in rows if r.get(metric) is not None]
        mu, sd = mean_std(vals)
        med, q1, q3 = median_iqr(vals)
        out[metric] = {"mean": round(mu, 4), "std": round(sd, 4),
                       "median": round(med, 4), "iqr": [round(q1, 4), round(q3, 4)]}
    out["success_075"] = round(float(np.mean([r["success_075"] for r in rows])), 4)
    out["success_085"] = round(float(np.mean([r["success_085"] for r in rows])), 4)
    return out


def aggregate(rows: list[dict]) -> dict:
    groups: dict[str, list[dict]] = {}
    for r in rows:
        k = (f"{r['experiment']}|{r['port']}|{r['variant']}|"
             f"delta={r['delta_deg']}|kappa={r['kappa']}|wF={r['w_force']}")
        groups.setdefault(k, []).append(r)
    agg = {k: _stats(v) for k, v in sorted(groups.items())}
    return agg


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--summary-only", action="store_true")
    args = ap.parse_args()
    ensure_dir(RES)

    if args.summary_only:
        rows = read_jsonl(JSONL)
        payload = {"generated": timestamp(), "n_trials": len(rows),
                   "groups": aggregate(rows), "rows": rows}
        write_json(OUT, payload)
        print(f"[Summary] {len(rows)} trials -> {OUT}")
        return 0

    seeds = list(range(args.seeds))
    done = done_keys(JSONL, KEY_FIELDS)
    t_start = time.perf_counter()
    ran = 0

    def key_of(experiment, port, seed, variant, delta, kappa, w_force):
        return (experiment, port, seed, variant, float(delta), float(kappa), float(w_force))

    # ---------------- 1. Pareto weight sweep -------------------------------
    for seed in seeds:
        case = case_from_seed("L_low", seed, kappa=1.0, delta=30.0)
        slow = compute_slow(case)
        pose0 = case_pose0(case)
        for w_f in PARETO_W:
            key = key_of("pareto_w", "L_low", seed, "C_pareto", 30.0, 1.0, w_f)
            if key in done:
                continue
            w = W_DEFAULT.copy()
            w[5] = float(w_f)
            t0 = time.perf_counter()
            row = run_c_pareto(case, slow, allow_lateral=False, pose0=pose0, weights=w)
            row.update(record(experiment="pareto_w", port="L_low", seed=seed,
                              variant="C_pareto", delta_deg=30.0, kappa=1.0, w_force=w_f))
            append_jsonl(JSONL, row)
            done.add(key); ran += 1
            print(f"[pareto_w] seed={seed} wF={w_f:4.1f} V={row['V']:.3f} "
                  f"F={row['F_final_N']:.4f} L={row['L_trocar']:.2f} ({time.perf_counter()-t0:.1f}s)")
        key = key_of("pareto_w", "L_low", seed, "B_serial_fair", 30.0, 1.0, 0.0)
        if key not in done:
            t0 = time.perf_counter()
            row = run_b_serial_fair(case, slow, pose0=pose0)
            row.update(record(experiment="pareto_w", port="L_low", seed=seed,
                              variant="B_serial_fair", delta_deg=30.0, kappa=1.0, w_force=0.0))
            append_jsonl(JSONL, row)
            done.add(key); ran += 1
            print(f"[pareto_w] seed={seed} B_serial V={row['V']:.3f} "
                  f"F={row['F_final_N']:.4f} L={row['L_trocar']:.2f} ({time.perf_counter()-t0:.1f}s)")

    # ---------------- 2. Grasp-point ablation ------------------------------
    for port in ("L_low", "U_mid"):
        for seed in seeds:
            case = case_from_seed(port, seed, kappa=1.0, delta=30.0)
            pose0 = case_pose0(case)
            slow_auto = compute_slow(case)
            for variant in ("proximal_c", "mid_c", "distal_c", "slow_layer_auto"):
                key = key_of("grasp", port, seed, variant, 30.0, 1.0, 0.0)
                if key in done:
                    continue
                slow = slow_auto if variant == "slow_layer_auto" else slow_with_fixed_grasp(case, variant)
                t0 = time.perf_counter()
                row = run_c_pareto(case, slow, allow_lateral=False, pose0=pose0)
                row.update(record(experiment="grasp", port=port, seed=seed,
                                  variant=variant, delta_deg=30.0, kappa=1.0, w_force=0.0))
                append_jsonl(JSONL, row)
                done.add(key); ran += 1
                print(f"[grasp] {port} seed={seed} {variant:15s} V={row['V']:.3f} "
                      f"F={row['F_final_N']:.4f} eps={row['eps_max']:.3f} ({time.perf_counter()-t0:.1f}s)")

    # ---------------- 3. Scope angle study ---------------------------------
    for port in ("L_low", "U_mid"):
        for delta in SCOPE_DELTAS:
            for seed in seeds:
                case = case_from_seed(port, seed, kappa=1.0, delta=float(delta))
                key = key_of("scope", port, seed, "C_pareto", delta, 1.0, 0.0)
                if key in done:
                    continue
                slow = compute_slow(case)
                pose0 = case_pose0(case)
                t0 = time.perf_counter()
                row = run_c_pareto(case, slow, allow_lateral=False, pose0=pose0)
                row.update(record(experiment="scope", port=port, seed=seed,
                                  variant="C_pareto", delta_deg=float(delta),
                                  kappa=1.0, w_force=0.0))
                append_jsonl(JSONL, row)
                done.add(key); ran += 1
                print(f"[scope] {port} delta={delta:4.0f} seed={seed} V={row['V']:.3f} "
                      f"cover={row['cover']:.3f} F={row['F_final_N']:.4f} ({time.perf_counter()-t0:.1f}s)")
            gc.collect()

    rows = read_jsonl(JSONL)
    payload = {"generated": timestamp(), "n_trials": len(rows),
               "params": {"seeds": seeds, "pareto_w": list(PARETO_W),
                          "scope_deltas": list(SCOPE_DELTAS), "grasps": list(GRASP_MAP)},
               "groups": aggregate(rows), "rows": rows,
               "wall_minutes": round((time.perf_counter() - t_start) / 60.0, 2)}
    write_json(OUT, payload)
    print(f"[Done] ran {ran} new trials; total={len(rows)} -> {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())