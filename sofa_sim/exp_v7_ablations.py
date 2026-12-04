#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.0 full-stack component ablations on B2 L_low (8 variants x 10 seeds).

Reads nothing from the 120-trial main comparison; writes only
results/v7_ablations.jsonl and results/v7_ablations_summary.json.
"""
from __future__ import annotations

import argparse
import gc
import json
import os
import sys
import time

import numpy as np

from exp_common import append_jsonl, done_keys, mean_std, read_jsonl, timestamp, write_json
from v7_adaptive import run_adaptive

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
JSONL = os.path.join(RES, "v7_ablations.jsonl")
SUMMARY = os.path.join(RES, "v7_ablations_summary.json")
PORT = "L_low"
KAPPA = 1.0
DELTA = 30.0
SEEDS = tuple(range(10))
VARIANTS = [
    ("Full_v7", "full", {}),
    ("No_Slow_Layer", "slow", dict(override_grasp_xy=(34.0, 0.0), use_lift_seed=False)),
    ("No_Concave_Rcov", "fast", dict(use_concave_rcov=False)),
    ("No_2D_Denoise", "fast", dict(use_2d_center_denoise=False)),
    ("No_Arc_Cone", "safety", dict(use_arc_cone=False)),
    ("No_CBF", "safety", dict(use_cbf=False)),
    ("RLS_lam_0.80", "hyper", dict(rls_forget=0.80)),
    ("RLS_lam_0.98", "hyper", dict(rls_forget=0.98)),
]
METRICS = ("V", "cover", "F_final_N", "F_peak_N", "eps_max", "roi_drag_mm",
           "hard_ok", "steps", "rescue_count", "cam_path_deg", "tis_backtrack_mm",
           "step_total_ms", "sofa_ms", "osqp_ms", "geom_ms")


def key(rec):
    return (rec["variant"], rec["port"], int(rec["seed"]), float(rec["kappa"]), float(rec["delta_deg"]))


def wilcoxon(a, b):
    from scipy.stats import wilcoxon as w, rankdata
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = min(len(a), len(b))
    if n < 5:
        return {"n": n, "p": None, "median_diff": None}
    a, b = a[:n], b[:n]
    diff = a - b
    if np.allclose(diff, 0):
        return {"n": n, "p": 1.0, "median_diff": 0.0, "rank_biserial": 0.0}
    try:
        res = w(a, b, zero_method="wilcox", alternative="two-sided")
        p = float(res.pvalue)
    except ValueError:
        p = None
    ranks = rankdata(np.abs(diff))
    pos, neg = float(np.sum(ranks[diff > 0])), float(np.sum(ranks[diff < 0]))
    rb = (pos - neg) / (pos + neg) if (pos + neg) else 0.0
    return {"n": n, "p": p, "median_diff": float(np.median(diff)), "rank_biserial": float(rb)}


def summarize(rows):
    by = {}
    for r in rows:
        by.setdefault(r["variant"], []).append(r)
    full = {int(r["seed"]): r for r in by.get("Full_v7", [])}
    variants = {}
    for name, _layer, _cfg in VARIANTS:
        rr = by.get(name, [])
        if not rr:
            continue
        entry = {"n": len(rr), "layer": rr[0]["layer"]}
        for m in METRICS:
            vals = [float(r[m]) for r in rr if r.get(m) is not None]
            if not vals:
                continue
            if m == "hard_ok":
                entry["hard_ok_rate_pct"] = float(np.mean(vals) * 100.0)
                entry["hard_n"] = int(np.sum(vals))
            else:
                entry[m] = {
                    "mean": float(np.mean(vals)),
                    "std": float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0,
                    "median": float(np.median(vals)),
                    "min": float(np.min(vals)),
                    "max": float(np.max(vals)),
                }
        entry["rescue_events"] = int(sum(int(r["rescue_count"]) for r in rr))
        entry["rescue_seeds"] = int(sum(1 for r in rr if int(r["rescue_count"]) > 0))
        variants[name] = entry
    tests = {}
    for name, _layer, _cfg in VARIANTS:
        if name == "Full_v7" or name not in variants:
            continue
        rr = by[name]
        idx = {int(r["seed"]): r for r in rr}
        seeds = sorted(set(full) & set(idx))
        if not seeds:
            continue
        t = {}
        for metric in ("V", "F_peak_N", "cam_path_deg"):
            t[metric] = wilcoxon([idx[s].get(metric, np.nan) for s in seeds],
                                 [full[s].get(metric, np.nan) for s in seeds])
        tests[f"{name}_vs_Full_v7"] = t
    return {
        "generated": timestamp(),
        "port": PORT, "kappa": KAPPA, "delta_deg": DELTA, "seeds": list(SEEDS),
        "n_trials": len(rows), "variants": variants, "tests": tests,
        "config": {name: cfg for name, _layer, cfg in VARIANTS},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", action="store_true", help="ignore existing rows and restart")
    args = ap.parse_args()
    if args.fresh:
        for p in (JSONL, SUMMARY):
            if os.path.exists(p):
                os.remove(p)
    existing = read_jsonl(JSONL) if os.path.exists(JSONL) else []
    done = {key(r) for r in existing}
    print(f"[ablations] existing {len(existing)} rows; target {len(VARIANTS)*len(SEEDS)}")
    t0 = time.perf_counter()
    for seed in SEEDS:
        for name, layer, cfg in VARIANTS:
            k = (name, PORT, seed, KAPPA, DELTA)
            if k in done:
                continue
            from gb_closed_loop import gb_case_from_seed, gb_compute_slow
            case = gb_case_from_seed(PORT, seed, kappa=KAPPA, delta=DELTA, randomise=True)
            slow = gb_compute_slow(case)
            use_cbf = bool(cfg.get("use_cbf", True))
            kwargs = {kk: vv for kk, vv in cfg.items() if kk != "use_cbf"}
            try:
                r = run_adaptive(case, slow, model="B2", use_cbf=use_cbf, **kwargs)
                rec = {
                    "benchmark": "B2", "variant": name, "layer": layer,
                    "port": PORT, "seed": int(seed), "kappa": float(KAPPA),
                    "delta_deg": float(DELTA), "config": cfg,
                }
                rec.update({m: r.get(m) for m in METRICS})
                rec.update({
                    "V": round(float(r["V"]), 4), "cover": round(float(r["cover"]), 4),
                    "F_final_N": round(float(r["F_final_N"]), 4),
                    "F_peak_N": round(float(r["F_peak_N"]), 4),
                    "eps_max": round(float(r["eps_max"]), 4),
                    "cam_path_deg": round(float(r["cam_path_deg"]), 3),
                    "tis_backtrack_mm": round(float(r["tis_backtrack_mm"]), 3),
                })
            except Exception as exc:
                rec = {"benchmark": "B2", "variant": name, "layer": layer,
                       "port": PORT, "seed": int(seed), "kappa": KAPPA, "delta_deg": DELTA,
                       "config": cfg, "error": f"{type(exc).__name__}: {exc}"}
            append_jsonl(JSONL, rec)
            print(f"[{name:16s} seed={seed}] " + (f"V={rec.get('V')} cover={rec.get('cover')} "
                  f"hard={rec.get('hard_ok')} rescue={rec.get('rescue_count')} "
                  f"cam={rec.get('cam_path_deg')} bt={rec.get('tis_backtrack_mm')} "
                  f"ms={rec.get('step_total_ms')}") if "error" not in rec else f"ERROR {rec['error']}")
            gc.collect()
    rows = read_jsonl(JSONL)
    summary = summarize(rows)
    write_json(SUMMARY, summary)
    print(f"[done] {len(rows)} rows in {time.perf_counter()-t0:.1f}s -> {SUMMARY}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
