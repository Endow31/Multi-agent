#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase 2: multi-port x multi-seed main comparison on the true SOFA 3D FEM.

Runs (by default)
  * 4 clinical ports  x 15 fixed seeds x 4 methods, kappa = 1.0
  * L_low             x 15 fixed seeds x 4 methods, kappa = 0.0  (matched control)

All monetary... err, all numeric results are appended trial-by-trial to
``sofa_sim/results/sofa_compare.jsonl`` (fsync) and resumed by the key
(port, seed, method, kappa, delta).  The slow-layer decision is cached in
``sofa_sim/results/sofa_compare_slow.jsonl`` so a restart does not re-plan.

No rendering / pygame / OpenGL is touched here: that is Phase 4 only.
"""
from __future__ import annotations

import argparse
import gc
import json
import os
import sys
import time

import numpy as np

from closed_loop_methods import (
    METHODS,
    PORT_NAMES,
    case_from_seed,
    case_pose0,
    compute_slow,
    run_method,
)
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
JSONL = os.path.join(RES, "sofa_compare.jsonl")
SLOW_JSONL = os.path.join(RES, "sofa_compare_slow.jsonl")
SUMMARY = os.path.join(RES, "sofa_compare_summary.json")

KEY_FIELDS = ("port", "seed", "method", "kappa", "delta_deg")


# ---------------------------------------------------------------------------
# Resume cache for the slow layer
# ---------------------------------------------------------------------------
def load_slow_cache() -> dict:
    cache = {}
    for row in read_jsonl(SLOW_JSONL):
        key = (row["port"], int(row["seed"]), float(row["kappa"]), float(row["delta_deg"]))
        cache[key] = row["slow"]
    return cache


def slow_for(case: dict, cache: dict) -> dict:
    key = (case["port"], int(case["seed"]), float(case["kappa"]), float(case["delta"]))
    if key in cache:
        slow = cache[key]
        # tuples arrive as lists from JSON; methods only index them, so this is fine
        return slow
    slow = compute_slow(case)
    cache[key] = slow
    append_jsonl(
        SLOW_JSONL,
        {
            "port": case["port"],
            "seed": int(case["seed"]),
            "kappa": float(case["kappa"]),
            "delta_deg": float(case["delta"]),
            "elapsed_s": slow["elapsed_s"],
            "slow": slow,
        },
    )
    return slow


# ---------------------------------------------------------------------------
# Summary statistics
# ---------------------------------------------------------------------------
METRICS = (
    "V", "cover", "theta_deg", "res_center", "F_final_N", "F_peak_N",
    "eps_max", "eps_final", "roi_drag_mm", "L_trocar", "steps", "replan_count",
    "slow_layer_s", "step_total_ms", "sofa_ms", "osqp_ms", "geom_raycast_ms",
    "other_ms", "min_clearance_mm",
)


def _metric_block(rows: list[dict]) -> dict:
    block = {"n": len(rows)}
    for m in METRICS:
        vals = [r.get(m) for r in rows if r.get(m) is not None]
        mu, sd = mean_std(vals)
        med, q1, q3 = median_iqr(vals)
        block[m] = {
            "mean": round(mu, 4),
            "std": round(sd, 4),
            "median": round(med, 4),
            "iqr": [round(q1, 4), round(q3, 4)],
        }
    block["success_075"] = round(float(np.mean([r["success_075"] for r in rows])), 4)
    block["success_085"] = round(float(np.mean([r["success_085"] for r in rows])), 4)
    block["hard_ok_rate"] = round(float(np.mean([r["hard_ok"] for r in rows])), 4)
    reasons: dict[str, int] = {}
    for r in rows:
        if r["success_085"]:
            continue
        if r["cover"] < 0.99:
            reason = "incomplete_exposure"
        elif not r["hard_ok"]:
            reason = "hard_violation"
        elif r["V"] < 0.85:
            reason = "low_V"
        else:
            reason = "other"
        reasons[reason] = reasons.get(reason, 0) + 1
    block["failure_reasons"] = reasons
    return block


def _wilcoxon(a: list[float], b: list[float]) -> dict:
    from scipy.stats import wilcoxon, rankdata

    n = min(len(a), len(b))
    if n < 5:
        return {"n": n, "p": None, "note": "n<5"}
    x = np.asarray(a[:n], dtype=float)
    y = np.asarray(b[:n], dtype=float)
    diff = x - y
    if np.allclose(diff, 0.0):
        return {"n": n, "p": 1.0, "statistic": 0.0, "rank_biserial": 0.0, "median_diff": 0.0}
    try:
        res = wilcoxon(x, y, zero_method="wilcox", alternative="two-sided")
        p = float(res.pvalue)
        stat = float(res.statistic)
    except ValueError:
        return {"n": n, "p": None, "note": "degenerate"}
    ranks = rankdata(np.abs(diff))
    pos = float(np.sum(ranks[diff > 0]))
    neg = float(np.sum(ranks[diff < 0]))
    denom = pos + neg
    rb = (pos - neg) / denom if denom > 0 else 0.0
    return {
        "n": n,
        "p": round(p, 6),
        "statistic": round(stat, 3),
        "rank_biserial": round(rb, 4),
        "median_diff": round(float(np.median(diff)), 4),
        "median_diff_pct": round(float(np.median(diff) / (abs(np.median(y)) + 1e-12) * 100.0), 2),
    }


def build_summary(rows: list[dict]) -> dict:
    groups: dict[str, list[dict]] = {}
    for r in rows:
        key = f"{r['port']}|kappa={r['kappa']}|delta={r['delta_deg']}|{r['method']}"
        groups.setdefault(key, []).append(r)

    summary = {
        "generated": timestamp(),
        "n_trials": len(rows),
        "keys": list(KEY_FIELDS),
        "groups": {},
        "tests": {},
    }
    for key, grp in sorted(groups.items()):
        grp_sorted = sorted(grp, key=lambda r: r["seed"])
        summary["groups"][key] = _metric_block(grp_sorted)

    # Paired tests per port / kappa / delta: C_pareto and C_pareto_3d vs baselines
    combos = sorted({(r["port"], r["kappa"], r["delta_deg"]) for r in rows})
    for port, kappa, delta in combos:
        idx = {}
        for r in rows:
            if r["port"] == port and r["kappa"] == kappa and r["delta_deg"] == delta:
                idx.setdefault(r["method"], {})[r["seed"]] = r
        for proposed in ("C_pareto", "C_pareto_3d"):
            if proposed not in idx:
                continue
            for baseline in ("B_fixed", "B_serial_fair"):
                if baseline not in idx:
                    continue
                seeds = sorted(set(idx[proposed]) & set(idx[baseline]))
                if len(seeds) < 5:
                    continue
                test_key = f"{port}|kappa={kappa}|delta={delta}|{proposed}_vs_{baseline}"
                entry = {"n_pairs": len(seeds), "seeds": seeds}
                for metric in ("V", "F_final_N", "eps_max", "roi_drag_mm", "L_trocar", "res_center"):
                    a = [idx[proposed][s][metric] for s in seeds]
                    b = [idx[baseline][s][metric] for s in seeds]
                    entry[metric] = _wilcoxon(a, b)
                summary["tests"][test_key] = entry
    return summary


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------
def cases_from_args(args) -> list[dict]:
    cases = []
    ports = [p.strip() for p in args.ports.split(",") if p.strip()]
    seeds = list(range(args.seed_start, args.seed_start + args.seeds))
    for port in ports:
        for seed in seeds:
            cases.append(case_from_seed(port, seed, kappa=1.0, delta=args.delta, randomise=True))
    for port in [p.strip() for p in args.kappa0_ports.split(",") if p.strip()]:
        for seed in seeds:
            cases.append(case_from_seed(port, seed, kappa=0.0, delta=args.delta, randomise=True))
    return cases


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ports", default=",".join(PORT_NAMES))
    ap.add_argument("--seeds", type=int, default=15)
    ap.add_argument("--seed-start", type=int, default=0)
    ap.add_argument("--methods", default=",".join(METHODS))
    ap.add_argument("--delta", type=float, default=30.0)
    ap.add_argument("--kappa0-ports", default="L_low")
    ap.add_argument("--max-cases", type=int, default=0)
    ap.add_argument("--summary-only", action="store_true")
    args = ap.parse_args()

    ensure_dir(RES)
    methods = [m.strip() for m in args.methods.split(",") if m.strip()]
    rows_existing = read_jsonl(JSONL)
    done = done_keys(JSONL, KEY_FIELDS)
    slow_cache = load_slow_cache()

    if args.summary_only:
        summary = build_summary(rows_existing)
        write_json(SUMMARY, summary)
        print(f"[Summary] {summary['n_trials']} trials -> {SUMMARY}")
        return 0

    cases = cases_from_args(args)
    if args.max_cases:
        cases = cases[: args.max_cases]
    print(f"[Plan] {len(cases)} cases x {len(methods)} methods; already done keys={len(done)}")
    t_start = time.perf_counter()
    ran = 0
    for ci, case in enumerate(cases, 1):
        missing = [
            m for m in methods
            if (case["port"], case["seed"], m, case["kappa"], case["delta"]) not in done
        ]
        if not missing:
            continue
        slow = slow_for(case, slow_cache)
        pose0 = case_pose0(case)
        print(
            f"[{ci}/{len(cases)}] {case['port']} seed={case['seed']} kappa={case['kappa']} "
            f"E={case['young_modulus_pa']:.0f}Pa dxy=({case['dx_mm']:+.1f},{case['dy_mm']:+.1f}) "
            f"grasp={slow['best']['name']} seed_amp={slow['lift_seed']['amp_mm']:.1f}mm "
            f"missing={missing}"
        )
        for method in missing:
            t0 = time.perf_counter()
            try:
                row = run_method(case, method, slow, pose0=pose0)
            except Exception as exc:  # keep the batch alive, record the failure
                import traceback
                row = {
                    "method": method,
                    "port": case["port"],
                    "seed": case["seed"],
                    "kappa": case["kappa"],
                    "delta_deg": case["delta"],
                    "case": {k: case[k] for k in ("dx_mm", "dy_mm", "young_modulus_pa", "dbeta_deg", "daz_deg", "ds_mm")},
                    "slow": {"best_name": slow["best"]["name"], "grasp_xy_mm": list(slow["best"]["xy_mm"])},
                    "error": f"{type(exc).__name__}: {exc}",
                    "traceback": traceback.format_exc(),
                    "V": 0.0, "cover": 0.0, "hard_ok": False,
                    "success_075": False, "success_085": False,
                    "violation_final": 1.0,
                }
            append_jsonl(JSONL, row)
            done.add((case["port"], case["seed"], method, case["kappa"], case["delta"]))
            ran += 1
            if "error" in row:
                print(f"    {method:13s} ERROR {row['error']}")
            else:
                print(
                    f"    {method:13s} V={row['V']:.3f} cov={row['cover']:.3f} "
                    f"F={row['F_final_N']:.4f}N eps={row['eps_max']:.3f} "
                    f"steps={row['steps']:2d} replan={row['replan_count']} "
                    f"succ85={row['success_085']} ({time.perf_counter()-t0:.1f}s)"
                )
        gc.collect()

    all_rows = read_jsonl(JSONL)
    summary = build_summary(all_rows)
    summary["wall_hours"] = round((time.perf_counter() - t_start) / 3600.0, 3)
    write_json(SUMMARY, summary)
    print(f"[Done] ran {ran} new trials in {(time.perf_counter()-t_start)/60:.1f} min")
    print(f"[Done] total trials={summary['n_trials']} -> {SUMMARY}")
    return 0


if __name__ == "__main__":
    sys.exit(main())