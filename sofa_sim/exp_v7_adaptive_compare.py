#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase 1.3: unified B1+B2 comparison of C_adaptive_cbf / nocbf vs baselines.

New adaptive trials are appended to results/v7_adaptive_compare.jsonl (fsync,
resumable).  Existing B1/B2 baselines are read (not modified) from
sofa_compare.jsonl / gb_compare.jsonl, same ports/seeds/kappa=1.
"""
from __future__ import annotations

import argparse
import gc
import json
import os
import sys
import time

import numpy as np

from exp_common import (
    append_jsonl, done_keys, ensure_dir, median_iqr, mean_std,
    read_jsonl, timestamp, write_json,
)
from v7_adaptive import run_adaptive, model_components

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
JSONL = os.path.join(RES, "v7_adaptive_compare.jsonl")
SUMMARY = os.path.join(RES, "v7_adaptive_summary.json")
KEY_FIELDS = ("benchmark", "port", "seed", "method", "kappa", "delta_deg")

PORTS_B1 = ("L_low", "U_mid", "U_left", "U_right")
PORTS_B2 = ("L_low", "U_mid")
METHODS = ("C_adaptive_cbf", "C_adaptive_nocbf")
METRICS = ("V", "cover", "F_final_N", "F_peak_N", "eps_max", "roi_drag_mm",
           "hard_ok", "steps", "step_total_ms", "sofa_ms", "osqp_ms", "geom_ms",
           "min_clear_mm", "probe_sofa_ms")


def load_slow_cache(path):
    out = {}
    for r in read_jsonl(path):
        out[(r["port"], int(r["seed"]), float(r["kappa"]), float(r["delta_deg"]))] = r["slow"]
    return out


def _slow_key(port, seed, kappa=1.0, delta=30.0):
    return (port, int(seed), float(kappa), float(delta))


def _norm_row(r, benchmark):
    out = dict(r)
    out["benchmark"] = benchmark
    out.setdefault("kappa", 1.0)
    out.setdefault("delta_deg", 30.0)
    out.setdefault("cover", r.get("cover", 0.0))
    out["success_060"] = bool(r.get("success_060", float(r.get("V", 0)) >= 0.60 and r.get("hard_ok", False)))
    out["success_075"] = bool(r.get("success_075", float(r.get("V", 0)) >= 0.75 and r.get("hard_ok", False)))
    out["success_085"] = bool(r.get("success_085", float(r.get("V", 0)) >= 0.85 and r.get("hard_ok", False)))
    return out


def _block(rows):
    block = {"n": len(rows)}
    for m in METRICS:
        vals = [r.get(m) for r in rows if r.get(m) is not None]
        mu, sd = mean_std(vals)
        med, q1, q3 = median_iqr(vals)
        block[m] = {"mean": round(mu, 4), "std": round(sd, 4),
                    "median": round(med, 4), "iqr": [round(q1, 4), round(q3, 4)]}
    for key in ("success_060", "success_075", "success_085", "hard_ok"):
        block[key] = round(float(np.mean([bool(r.get(key, False)) for r in rows])), 4)
    return block


def _wilcoxon(a, b):
    from scipy.stats import wilcoxon, rankdata
    n = min(len(a), len(b))
    if n < 5:
        return {"n": n, "p": None}
    x, y = np.asarray(a[:n], float), np.asarray(b[:n], float)
    diff = x - y
    if np.allclose(diff, 0.0):
        return {"n": n, "p": 1.0, "median_diff": 0.0, "rank_biserial": 0.0}
    try:
        res = wilcoxon(x, y, zero_method="wilcox", alternative="two-sided")
        p, stat = float(res.pvalue), float(res.statistic)
    except ValueError:
        return {"n": n, "p": None}
    ranks = rankdata(np.abs(diff))
    pos, neg = float(np.sum(ranks[diff > 0])), float(np.sum(ranks[diff < 0]))
    denom = pos + neg
    return {"n": n, "p": round(p, 6), "statistic": round(stat, 3),
            "median_diff": round(float(np.median(diff)), 4),
            "rank_biserial": round((pos - neg) / denom if denom else 0.0, 4)}


def build_summary(new_rows):
    baseline = []
    for r in read_jsonl(os.path.join(RES, "sofa_compare.jsonl")):
        if r.get("kappa") == 1.0 and r.get("delta_deg") == 30.0 and r["seed"] <= 9:
            baseline.append(_norm_row(r, "B1"))
    for r in read_jsonl(os.path.join(RES, "gb_compare.jsonl")):
        if r.get("kappa") == 1.0 and r.get("delta_deg") == 30.0 and r["seed"] <= 9:
            baseline.append(_norm_row(r, "B2"))
    all_rows = baseline + new_rows
    groups = {}
    for r in all_rows:
        key = f"{r['benchmark']}|{r['port']}|kappa={r.get('kappa',1.0)}|delta={r.get('delta_deg',30.0)}|{r['method']}"
        groups.setdefault(key, []).append(r)
    summary = {"generated": timestamp(), "n_new_trials": len(new_rows),
               "n_all_rows": len(all_rows),
               "groups": {k: _block(sorted(v, key=lambda x: x["seed"])) for k, v in sorted(groups.items())},
               "tests": {}}
    combos = sorted({(r["benchmark"], r["port"]) for r in all_rows})
    for bench, port in combos:
        idx = {}
        for r in all_rows:
            if r["benchmark"] == bench and r["port"] == port and r.get("kappa") == 1.0:
                idx.setdefault(r["method"], {})[r["seed"]] = r
        prop = "C_adaptive_cbf"
        if prop not in idx:
            continue
        for base in ("B_fixed", "B_serial_fair", "C_pareto", "C_adaptive_nocbf"):
            if base not in idx:
                continue
            seeds = sorted(set(idx[prop]) & set(idx[base]))
            if len(seeds) < 5:
                continue
            entry = {"n_pairs": len(seeds), "seeds": seeds}
            for metric in ("V", "F_final_N", "eps_max", "cover", "step_total_ms"):
                entry[metric] = _wilcoxon([idx[prop][s].get(metric, float("nan")) for s in seeds],
                                          [idx[base][s].get(metric, float("nan")) for s in seeds])
            summary["tests"][f"{bench}|{port}|{prop}_vs_{base}"] = entry
    return summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--benchmarks", default="B1,B2")
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--methods", default="C_adaptive_cbf,C_adaptive_nocbf")
    ap.add_argument("--max-cases", type=int, default=0)
    ap.add_argument("--summary-only", action="store_true")
    args = ap.parse_args()
    ensure_dir(RES)
    if args.summary_only:
        rows = read_jsonl(JSONL)
        summary = build_summary(rows)
        write_json(SUMMARY, summary)
        print(f"[Summary] {len(rows)} new rows -> {SUMMARY}")
        return
    methods = [m.strip() for m in args.methods.split(",") if m.strip()]
    seeds = list(range(args.seeds))
    b1_slow = load_slow_cache(os.path.join(RES, "sofa_compare_slow.jsonl"))
    b2_slow = load_slow_cache(os.path.join(RES, "gb_compare_slow.jsonl"))
    from closed_loop_methods import case_from_seed as b1_case
    from gb_closed_loop import gb_case_from_seed as b2_case
    cases = []
    for benchmark in [b.strip() for b in args.benchmarks.split(",") if b.strip()]:
        if benchmark == "B1":
            for port in PORTS_B1:
                for s in seeds:
                    cases.append(("B1", port, s, b1_case(port, s, kappa=1.0, delta=30.0)))
        else:
            for port in PORTS_B2:
                for s in seeds:
                    cases.append(("B2", port, s, b2_case(port, s, kappa=1.0, delta=30.0)))
    if args.max_cases:
        cases = cases[: args.max_cases]
    done = done_keys(JSONL, KEY_FIELDS)
    t_start = time.perf_counter()
    ran = 0
    for ci, (benchmark, port, seed, case) in enumerate(cases, 1):
        cache = b1_slow if benchmark == "B1" else b2_slow
        slow = cache.get(_slow_key(port, seed))
        if slow is None:
            print(f"[WARN] missing slow cache for {benchmark}/{port}/{seed}; skip")
            continue
        missing = [m for m in methods if (benchmark, port, seed, m, 1.0, 30.0) not in done]
        if not missing:
            continue
        print(f"[{ci}/{len(cases)}] {benchmark} {port} seed={seed} methods={missing}")
        for method in missing:
            use_cbf = method.endswith("_cbf") and not method.endswith("_nocbf")
            t0 = time.perf_counter()
            try:
                row = run_adaptive(case, slow, model=benchmark, use_cbf=use_cbf)
                row["benchmark"] = benchmark
                row["kappa"] = 1.0
                row["delta_deg"] = 30.0
            except Exception as exc:
                import traceback
                row = {"benchmark": benchmark, "port": port, "seed": seed,
                       "method": method, "kappa": 1.0, "delta_deg": 30.0,
                       "error": f"{type(exc).__name__}: {exc}",
                       "traceback": traceback.format_exc(),
                       "V": 0.0, "cover": 0.0, "hard_ok": False}
            append_jsonl(JSONL, row)
            done.add((benchmark, port, seed, method, 1.0, 30.0))
            ran += 1
            if "error" in row:
                print(f"    {method:17s} ERROR {row['error']}")
            else:
                print(f"    {method:17s} V={row['V']:.3f} cov={row['cover']:.3f} "
                      f"F={row['F_final_N']:.3f} eps={row['eps_max']:.2f} "
                      f"hard={row['hard_ok']} {row['step_total_ms']:.1f}ms "
                      f"({time.perf_counter()-t0:.1f}s)")
        gc.collect()
    rows = read_jsonl(JSONL)
    summary = build_summary(rows)
    summary["wall_minutes"] = round((time.perf_counter() - t_start) / 60.0, 2)
    write_json(SUMMARY, summary)
    print(f"[Done] ran {ran} in {(time.perf_counter()-t_start)/60:.1f} min; "
          f"total new={len(rows)} -> {SUMMARY}")


if __name__ == "__main__":
    main()
