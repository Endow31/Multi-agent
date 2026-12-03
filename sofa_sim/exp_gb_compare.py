#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase B: anatomical GB/Calot randomised comparison (2 ports x 10 seeds).

Runs 4 strategies x kappa 0/1 on L_low and U_mid, appending each trial to
sofa_sim/results/gb_compare.jsonl (fsync, resumable by port/seed/method/kappa).
No OpenGL is initialised here; the end-state triptychs are rendered separately.

Writes sofa_sim/results/gb_compare_summary.json.
"""
from __future__ import annotations

import argparse
import gc
import json
import os
import sys
import time

import numpy as np

from gb_closed_loop import (
    METHODS,
    PORT_NAMES,
    gb_case_from_seed,
    gb_compute_slow,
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
JSONL = os.path.join(RES, "gb_compare.jsonl")
SLOW_JSONL = os.path.join(RES, "gb_compare_slow.jsonl")
SUMMARY = os.path.join(RES, "gb_compare_summary.json")
KEY_FIELDS = ("port", "seed", "method", "kappa", "delta_deg")

METRICS = (
    "V", "cover", "cover_duct", "cover_artery", "theta_deg", "res_center",
    "roll_deg", "F_final_N", "F_peak_N", "eps_max", "eps_final", "roi_drag_mm",
    "gb_drag_mm", "L_trocar", "steps", "replan_count", "slow_layer_s",
    "step_total_ms", "sofa_ms", "osqp_ms", "geom_raycast_ms", "other_ms",
    "min_clearance_mm",
)


def load_slow_cache() -> dict:
    cache = {}
    for row in read_jsonl(SLOW_JSONL):
        cache[(row["port"], int(row["seed"]), float(row["kappa"]), float(row["delta_deg"]))] = row["slow"]
    return cache


def slow_for(case: dict, cache: dict) -> dict:
    key = (case["port"], int(case["seed"]), float(case["kappa"]), float(case["delta"]))
    if key in cache:
        return cache[key]
    slow = gb_compute_slow(case)
    cache[key] = slow
    append_jsonl(SLOW_JSONL, {
        "port": case["port"], "seed": int(case["seed"]),
        "kappa": float(case["kappa"]), "delta_deg": float(case["delta"]),
        "elapsed_s": slow["elapsed_s"], "slow": slow,
    })
    return slow


def _metric_block(rows: list[dict]) -> dict:
    block = {"n": len(rows)}
    for m in METRICS:
        vals = [r.get(m) for r in rows if r.get(m) is not None]
        mu, sd = mean_std(vals)
        med, q1, q3 = median_iqr(vals)
        block[m] = {"mean": round(mu, 4), "std": round(sd, 4),
                    "median": round(med, 4), "iqr": [round(q1, 4), round(q3, 4)]}
    for key in ("success_060", "success_075", "success_085", "hard_ok"):
        block[key] = round(float(np.mean([bool(r.get(key, False)) for r in rows])), 4)
    reasons: dict[str, int] = {}
    for r in rows:
        if r.get("success_060"):
            continue
        if r.get("cover", 0.0) < 0.99:
            reason = "incomplete_exposure"
        elif not r.get("hard_ok", False):
            reason = "hard_violation"
        elif r.get("V", 0.0) < 0.60:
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
    x = np.asarray(a[:n], float)
    y = np.asarray(b[:n], float)
    diff = x - y
    if np.allclose(diff, 0.0):
        return {"n": n, "p": 1.0, "statistic": 0.0, "rank_biserial": 0.0, "median_diff": 0.0}
    try:
        res = wilcoxon(x, y, zero_method="wilcox", alternative="two-sided")
        p, stat = float(res.pvalue), float(res.statistic)
    except ValueError:
        return {"n": n, "p": None, "note": "degenerate"}
    ranks = rankdata(np.abs(diff))
    pos = float(np.sum(ranks[diff > 0]))
    neg = float(np.sum(ranks[diff < 0]))
    denom = pos + neg
    return {"n": n, "p": round(p, 6), "statistic": round(stat, 3),
            "rank_biserial": round((pos - neg) / denom if denom else 0.0, 4),
            "median_diff": round(float(np.median(diff)), 4)}


def build_summary(rows: list[dict]) -> dict:
    groups: dict[str, list[dict]] = {}
    for r in rows:
        key = f"{r['port']}|kappa={r['kappa']}|delta={r['delta_deg']}|{r['method']}"
        groups.setdefault(key, []).append(r)
    summary = {"generated": timestamp(), "n_trials": len(rows),
               "groups": {k: _metric_block(sorted(v, key=lambda r: r["seed"])) for k, v in sorted(groups.items())},
               "tests": {}}
    combos = sorted({(r["port"], r["kappa"], r["delta_deg"]) for r in rows})
    for port, kappa, delta in combos:
        idx: dict[str, dict[int, dict]] = {}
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
                entry = {"n_pairs": len(seeds), "seeds": seeds}
                for metric in ("V", "F_final_N", "eps_max", "roi_drag_mm", "cover", "L_trocar"):
                    entry[metric] = _wilcoxon(
                        [idx[proposed][s][metric] for s in seeds],
                        [idx[baseline][s][metric] for s in seeds],
                    )
                summary["tests"][f"{port}|kappa={kappa}|delta={delta}|{proposed}_vs_{baseline}"] = entry
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ports", default="L_low,U_mid")
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--kappa", default="0.0,1.0")
    ap.add_argument("--methods", default=",".join(METHODS))
    ap.add_argument("--delta", type=float, default=30.0)
    ap.add_argument("--max-cases", type=int, default=0)
    ap.add_argument("--summary-only", action="store_true")
    args = ap.parse_args()

    ensure_dir(RES)
    rows_existing = read_jsonl(JSONL)
    if args.summary_only:
        summary = build_summary(rows_existing)
        write_json(SUMMARY, summary)
        print(f"[Summary] {summary['n_trials']} trials -> {SUMMARY}")
        return 0

    methods = [m.strip() for m in args.methods.split(",") if m.strip()]
    kappas = [float(k) for k in args.kappa.split(",") if k.strip()]
    ports = [p.strip() for p in args.ports.split(",") if p.strip()]
    seeds = list(range(args.seeds))
    cases = [gb_case_from_seed(p, s, kappa=k, delta=args.delta, randomise=True)
             for p in ports for k in kappas for s in seeds]
    if args.max_cases:
        cases = cases[: args.max_cases]
    done = done_keys(JSONL, KEY_FIELDS)
    slow_cache = load_slow_cache()
    print(f"[Plan] {len(cases)} cases x {len(methods)} methods; done keys={len(done)}")
    t_start = time.perf_counter()
    ran = 0
    for ci, case in enumerate(cases, 1):
        missing = [m for m in methods
                   if (case["port"], case["seed"], m, case["kappa"], case["delta"]) not in done]
        if not missing:
            continue
        slow = slow_for(case, slow_cache)
        print(f"[{ci}/{len(cases)}] {case['port']} seed={case['seed']} kappa={case['kappa']} "
              f"E={case['young_modulus_pa']:.0f} shift=({case['dx_mm']:+.1f},{case['dy_mm']:+.1f}) "
              f"best={slow['best']['name']} slow={slow['elapsed_s']:.2f}s missing={missing}")
        for method in missing:
            t0 = time.perf_counter()
            try:
                row = run_method(case, method, slow)
            except Exception as exc:
                import traceback
                row = {
                    "method": method, "port": case["port"], "seed": case["seed"],
                    "kappa": case["kappa"], "delta_deg": case["delta"],
                    "case": {k: case[k] for k in ("dx_mm", "dy_mm", "young_modulus_pa", "dbeta_deg", "daz_deg", "ds_mm")},
                    "slow": {"best_name": slow["best"]["name"], "grasp_xy_mm": list(slow["best"]["xy_mm"])},
                    "error": f"{type(exc).__name__}: {exc}", "traceback": traceback.format_exc(),
                    "V": 0.0, "cover": 0.0, "hard_ok": False,
                    "success_060": False, "success_075": False, "success_085": False,
                    "violation_final": 1.0,
                }
            append_jsonl(JSONL, row)
            done.add((case["port"], case["seed"], method, case["kappa"], case["delta"]))
            ran += 1
            if "error" in row:
                print(f"    {method:13s} ERROR {row['error']}")
            else:
                print(f"    {method:13s} V={row['V']:.3f} cov={row['cover']:.3f} "
                      f"d/a={row['cover_duct']:.2f}/{row['cover_artery']:.2f} "
                      f"F={row['F_final_N']:.3f}N eps={row['eps_max']:.2f} "
                      f"drag={row['roi_drag_mm']:.2f} steps={row['steps']:2d} "
                      f"replan={row['replan_count']} hard={row['hard_ok']} ({time.perf_counter()-t0:.1f}s)")
        gc.collect()

    all_rows = read_jsonl(JSONL)
    summary = build_summary(all_rows)
    summary["wall_hours"] = round((time.perf_counter() - t_start) / 3600.0, 3)
    write_json(SUMMARY, summary)
    print(f"[Done] ran {ran} new trials in {(time.perf_counter()-t_start)/60:.1f} min; "
          f"total={summary['n_trials']} -> {SUMMARY}")
    return 0


if __name__ == "__main__":
    sys.exit(main())