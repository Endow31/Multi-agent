#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage-4 acceptance QA: consistency, safety, figures, and workspace hygiene.

Checks (all must pass):
  * sofa_compare.jsonl: 300 unique keys, 75/method, 60 kappa=0 trials
  * summary groups recompute from raw rows (n, success rates, V mean)
  * 20 paired Wilcoxon test entries; p in [0,1]
  * sofa_ablations.json: 105 trials, 30 pareto + 5 baseline + 40 grasp + 30 scope
  * timing components add up (<=0.1 ms rounding)
  * phase1_gate.json pass == true
  * six figures exist, non-trivial size, 300 DPI PNG
  * STAGE4_REPORT.md exists, no banned wording, all tables column-consistent,
    all referenced sofa_sim paths exist
  * git status shows no modification outside sofa_sim/

Exit 0 iff everything passes.  Writes sofa_sim/results/qa_stage4.json.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image

from exp_common import read_jsonl, write_json

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
FIG = os.path.join(HERE, "figures")
ROOT = os.path.dirname(HERE)


def check(cond, msg, detail=None):
    return {"ok": bool(cond), "msg": msg, "detail": detail}


def main() -> int:
    checks = []
    rows = read_jsonl(os.path.join(RES, "sofa_compare.jsonl"))
    with open(os.path.join(RES, "sofa_compare_summary.json"), "r", encoding="utf-8") as f:
        summary = json.load(f)

    # ---- raw compare ----
    keys = [(r["port"], r["seed"], r["method"], r["kappa"], r["delta_deg"]) for r in rows]
    checks.append(check(len(rows) == 300, "compare rows == 300", len(rows)))
    checks.append(check(len(set(keys)) == len(keys), "compare keys unique", len(set(keys))))
    counts = {m: sum(1 for r in rows if r["method"] == m) for m in
              ("B_fixed", "B_serial_fair", "C_pareto", "C_pareto_3d")}
    checks.append(check(all(v == 75 for v in counts.values()), "75 trials per method", counts))
    checks.append(check(sum(1 for r in rows if r["kappa"] == 0.0) == 60,
                        "60 kappa=0 trials", sum(1 for r in rows if r["kappa"] == 0.0)))
    bad_nan = []
    for r in rows:
        for f in ("V", "cover", "F_final_N", "F_peak_N", "eps_max", "res_center",
                  "theta_deg", "L_trocar", "steps", "replan_count", "step_total_ms",
                  "sofa_ms", "osqp_ms", "geom_raycast_ms", "min_clearance_mm"):
            v = r.get(f)
            if v is None:
                continue
            try:
                if not np.isfinite(float(v)):
                    bad_nan.append((r["port"], r["seed"], r["method"], f, v))
            except (TypeError, ValueError):
                bad_nan.append((r["port"], r["seed"], r["method"], f, v))
    checks.append(check(not bad_nan, "no non-finite key metrics", bad_nan[:5]))
    time_bad = [r for r in rows
                if abs(r["sofa_ms"] + r["osqp_ms"] + r["geom_raycast_ms"] + r["other_ms"]
                       - r["step_total_ms"]) > 0.12]
    checks.append(check(not time_bad, "timing components sum to total (<=0.12 ms)",
                        len(time_bad)))
    final_clear_bad = [r for r in rows
                       if r.get("clearance_mm") and
                       min(r["clearance_mm"].values()) < 0.5]
    checks.append(check(not final_clear_bad, "all final clearances >= 0.5 mm",
                        [(r["port"], r["seed"], r["method"], r["clearance_mm"])
                         for r in final_clear_bad[:5]]))

    # ---- summary recompute ----
    gl = {}
    for key, st in summary["groups"].items():
        port = key.split("|")[0]
        kv = {}
        for p in key.split("|")[1:]:
            if "=" in p:
                k, v = p.split("=")
                kv[k] = float(v)
        gl[(port, kv["kappa"], kv["delta"], key.split("|")[-1])] = st
    mism = []
    for (port, kappa, delta, method), st in gl.items():
        rr = [r for r in rows if (r["port"], r["kappa"], r["delta_deg"], r["method"]) == (port, kappa, delta, method)]
        if len(rr) != st["n"]:
            mism.append((port, method, "n", len(rr), st["n"]))
            continue
        for key in ("success_075", "success_085"):
            rate = float(np.mean([r[key] for r in rr]))
            if abs(rate - st[key]) > 5e-4:
                mism.append((port, method, key, rate, st[key]))
        vmean = float(np.mean([r["V"] for r in rr]))
        if abs(vmean - st["V"]["mean"]) > 5e-4:
            mism.append((port, method, "V", vmean, st["V"]["mean"]))
    checks.append(check(not mism, "summary groups recompute from raw rows", mism[:5]))
    checks.append(check(len(summary.get("tests", {})) == 20,
                        "20 paired Wilcoxon entries", len(summary.get("tests", {}))))
    bad_p = [k for k, v in summary.get("tests", {}).items()
             if v.get("V", {}).get("p") is not None and not (0.0 <= v["V"]["p"] <= 1.0)]
    checks.append(check(not bad_p, "Wilcoxon p-values in [0,1]", bad_p[:5]))

    # ---- ablations ----
    abl_path = os.path.join(RES, "sofa_ablations.json")
    abl = json.load(open(abl_path, "r", encoding="utf-8")) if os.path.exists(abl_path) else {}
    arows = abl.get("rows", [])
    acount = {}
    for r in arows:
        acount[r.get("experiment")] = acount.get(r.get("experiment"), 0) + 1
    checks.append(check(len(arows) == 105, "ablation trials == 105", len(arows)))
    checks.append(check(acount == {"pareto_w": 35, "grasp": 40, "scope": 30},
                        "ablation split 35/40/30", acount))
    checks.append(check(len(abl.get("groups", {})) == 21,
                        "21 ablation groups", len(abl.get("groups", {}))))

    # ---- gate ----
    gate = json.load(open(os.path.join(RES, "phase1_gate.json"), "r", encoding="utf-8"))
    checks.append(check(bool(gate.get("pass")), "phase1 gate passed", gate.get("pass")))

    # ---- figures ----
    figs = [
        "fig_sofa_methods_compare.png", "fig_sofa_pareto_frontier.png",
        "fig_sofa_ablations.png", "fig_sofa_timing_breakdown.png",
        "fig_sofa_scope_L_low.png", "fig_sofa_scope_U_mid.png",
    ]
    fig_detail = {}
    for fn in figs:
        p = os.path.join(FIG, fn)
        ok = os.path.exists(p) and os.path.getsize(p) > 10000
        dpi = None
        if os.path.exists(p):
            with Image.open(p) as im:
                dpi = im.info.get("dpi")
                ok = ok and im.size[0] > 800 and im.size[1] > 400
        fig_detail[fn] = {"exists": os.path.exists(p), "dpi": dpi,
                          "size": os.path.getsize(p) if os.path.exists(p) else 0}
        checks.append(check(ok, f"figure {fn} exists, non-trivial", fig_detail[fn]))
    checks.append(check(all(d["dpi"] and round(float(d["dpi"][0])) >= 299 for d in fig_detail.values()),
                        "all figures 300 DPI", {k: v["dpi"] for k, v in fig_detail.items()}))

    # ---- report ----
    rep_path = os.path.join(RES, "STAGE4_REPORT.md")
    rep = open(rep_path, "r", encoding="utf-8").read() if os.path.exists(rep_path) else ""
    checks.append(check(len(rep) > 5000, "report exists and substantial", len(rep)))
    for banned in ("曝光", "达标未达标", "达标达标", "TODO", "FIXME", "nan%"):
        checks.append(check(banned not in rep, f"report has no banned text {banned!r}", banned))
    # markdown table column consistency
    bad_tables = []
    block = []
    for line in rep.splitlines() + [""]:
        if line.strip().startswith("|"):
            block.append(line)
        else:
            if len(block) >= 2:
                widths = {ln.count("|") for ln in block}
                if len(widths) > 1:
                    bad_tables.append(block[0][:80])
            block = []
    checks.append(check(not bad_tables, "markdown tables column-consistent", bad_tables[:5]))
    # referenced sofa_sim paths exist
    refs = set(re.findall(r"`(sofa_sim/[^`]+)`", rep))
    missing_refs = [r for r in refs if not os.path.exists(os.path.join(ROOT, r))]
    checks.append(check(not missing_refs, "all report-referenced sofa_sim paths exist", missing_refs[:8]))

    # ---- workspace hygiene ----
    out = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT,
                         capture_output=True, text=True, check=False).stdout
    lines = [ln for ln in out.splitlines() if ln.strip()]
    outside = [ln for ln in lines if not ln.split(maxsplit=1)[-1].strip().startswith("sofa_sim")]
    checks.append(check(not outside, "no git-visible change outside sofa_sim/", outside[:10]))

    payload = {
        "checks": checks,
        "pass": all(c["ok"] for c in checks),
        "n_checks": len(checks),
        "n_failed": sum(1 for c in checks if not c["ok"]),
        "figures": fig_detail,
    }
    write_json(os.path.join(RES, "qa_stage4.json"), payload)
    for c in checks:
        print(f"[{'OK' if c['ok'] else 'FAIL'}] {c['msg']}" + (f" -> {c['detail']}" if not c["ok"] else ""))
    print(f"\nQA: {payload['n_checks']-payload['n_failed']}/{payload['n_checks']} passed; "
          f"overall {'PASS' if payload['pass'] else 'FAIL'}")
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())