#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Benchmark-2 QA: data consistency, Phase-A gate, figures, report, hygiene."""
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
    rows = read_jsonl(os.path.join(RES, "gb_compare.jsonl"))
    summary = json.load(open(os.path.join(RES, "gb_compare_summary.json"), "r", encoding="utf-8"))
    phys = json.load(open(os.path.join(RES, "gb_physics_verify.json"), "r", encoding="utf-8"))
    keys = [(r["port"], r["seed"], r["method"], r["kappa"], r["delta_deg"]) for r in rows]
    checks.append(check(len(rows) == 160, "gb_compare rows == 160", len(rows)))
    checks.append(check(len(set(keys)) == len(keys), "gb_compare keys unique", len(set(keys))))
    checks.append(check(not any("error" in r for r in rows), "no errored GB trials",
                        sum(1 for r in rows if "error" in r)))
    counts = {(p, k): sum(1 for r in rows if r["port"] == p and r["kappa"] == k)
              for p in ("L_low", "U_mid") for k in (0.0, 1.0)}
    counts_json = {f"{p}|kappa={k}": v for (p, k), v in counts.items()}
    checks.append(check(all(v == 40 for v in counts.values()), "40 trials per port/kappa", counts_json))
    mcounts = {m: sum(1 for r in rows if r["method"] == m) for m in
               ("B_fixed", "B_serial_fair", "C_pareto", "C_pareto_3d")}
    checks.append(check(all(v == 40 for v in mcounts.values()), "40 trials per method", mcounts))

    gl = {}
    for key, st in summary["groups"].items():
        parts = key.split("|")
        port = parts[0]
        kv = {}
        for p in parts[1:]:
            if "=" in p:
                k, v = p.split("=")
                kv[k] = float(v)
        gl[(port, kv["kappa"], kv["delta"], parts[-1])] = st
    mism = []
    for (port, kappa, delta, method), st in gl.items():
        rr = [r for r in rows if (r["port"], r["kappa"], r["delta_deg"], r["method"]) == (port, kappa, delta, method)]
        if len(rr) != st["n"]:
            mism.append((port, method, "n", len(rr), st["n"]))
            continue
        for key in ("success_060", "success_075", "success_085", "hard_ok"):
            rate = float(np.mean([bool(r.get(key, False)) for r in rr]))
            if abs(rate - st[key]) > 5e-4:
                mism.append((port, method, key, rate, st[key]))
        for metric in ("V", "F_final_N", "roi_drag_mm"):
            m = float(np.mean([r[metric] for r in rr]))
            if abs(m - st[metric]["mean"]) > 5e-4:
                mism.append((port, method, metric, m, st[metric]["mean"]))
    checks.append(check(not mism, "GB summary recomputes from raw rows", mism[:5]))
    checks.append(check(len(summary.get("tests", {})) == 16, "16 paired Wilcoxon entries",
                        len(summary.get("tests", {}))))
    time_bad = [r for r in rows
                if abs(r["sofa_ms"] + r["osqp_ms"] + r["geom_raycast_ms"] + r["other_ms"]
                       - r["step_total_ms"]) > 0.15]
    checks.append(check(not time_bad, "GB timing components add up", len(time_bad)))
    final_clear_bad = [r for r in rows
                       if r.get("success_060") and r.get("clearance_mm")
                       and min(r["clearance_mm"].values()) < 0.5]
    checks.append(check(not final_clear_bad, "all successful GB trials clearances >=0.5 mm",
                        len(final_clear_bad)))

    # Phase A
    checks.append(check(bool(phys.get("pass")), "Phase-A physics+visual gate passed", phys.get("pass")))
    checks.append(check(bool(phys.get("mesh", {}).get("all_positive")), "all GB tets positive",
                        phys.get("mesh", {}).get("min_volume_mm3")))
    checks.append(check(float(phys.get("speed", {}).get("hz", 0)) >= 100.0,
                        "GB CPU speed >=100 Hz", phys.get("speed", {}).get("hz")))
    checks.append(check(float(phys.get("rest", {}).get("cover_cvs", 1)) <= 0.10,
                        "rest CVS occlusion <=0.10", phys.get("rest", {}).get("cover_cvs")))
    checks.append(check(bool(phys.get("coupling", {}).get("pass")),
                        "bidirectional coupling check passed", phys.get("coupling", {}).get("checks")))

    # figures
    dpi_figs = ["fig_gb_methods_compare.png", "fig_gb_scope_L_low.png", "fig_gb_scope_U_mid.png"]
    view_figs = ["fig_gb_view_rest.png", "fig_gb_view_exposed.png", "fig_gb_view_overretract.png"]
    fig_detail = {}
    for fn in dpi_figs:
        p = os.path.join(FIG, fn)
        dpi = None
        if os.path.exists(p):
            with Image.open(p) as im:
                dpi = im.info.get("dpi")
        fig_detail[fn] = {"exists": os.path.exists(p), "dpi": dpi,
                          "size": os.path.getsize(p) if os.path.exists(p) else 0}
        checks.append(check(os.path.exists(p) and os.path.getsize(p) > 10000
                            and dpi and round(float(dpi[0])) >= 299,
                            f"figure {fn} exists / 300 DPI", fig_detail[fn]))
    for fn in view_figs:
        p = os.path.join(FIG, fn)
        fig_detail[fn] = {"exists": os.path.exists(p),
                          "size": os.path.getsize(p) if os.path.exists(p) else 0}
        checks.append(check(os.path.exists(p) and os.path.getsize(p) > 10000,
                            f"view render {fn} exists", fig_detail[fn]))

    # report
    rep_path = os.path.join(RES, "BENCHMARK2_REPORT.md")
    rep = open(rep_path, "r", encoding="utf-8").read() if os.path.exists(rep_path) else ""
    checks.append(check(len(rep) > 5000, "BENCHMARK2_REPORT exists/substantial", len(rep)))
    for banned in ("曝光", "达标未达标", "假优势", "TODO", "FIXME", "nan%"):
        checks.append(check(banned not in rep, f"report has no {banned!r}", banned))
    bad_tables = []
    block = []
    for line in rep.splitlines() + [""]:
        if line.strip().startswith("|"):
            block.append(line)
        else:
            if len(block) >= 2:
                if len({ln.count("|") for ln in block}) > 1:
                    bad_tables.append(block[0][:80])
            block = []
    checks.append(check(not bad_tables, "report tables column-consistent", bad_tables[:5]))
    refs = set(re.findall(r"`(sofa_sim/[^`]+)`", rep))
    missing = [r for r in refs if not os.path.exists(os.path.join(ROOT, r))]
    checks.append(check(not missing, "report-referenced files exist", missing[:8]))

    # B1 intact
    b1rows = read_jsonl(os.path.join(RES, "sofa_compare.jsonl"))
    checks.append(check(len(b1rows) == 300, "Benchmark-1 compare rows intact (300)", len(b1rows)))
    checks.append(check(os.path.exists(os.path.join(RES, "STAGE4_REPORT.md")),
                        "Benchmark-1 STAGE4_REPORT intact"))
    b1qa = json.load(open(os.path.join(RES, "qa_stage4.json"), "r", encoding="utf-8"))
    checks.append(check(bool(b1qa.get("pass")), "Benchmark-1 QA record still PASS", b1qa.get("pass")))

    out = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT,
                         capture_output=True, text=True, check=False).stdout
    outside = [ln for ln in out.splitlines()
               if ln.strip() and not ln.split(maxsplit=1)[-1].strip().startswith("sofa_sim")]
    checks.append(check(not outside, "no git-visible change outside sofa_sim/", outside[:10]))

    payload = {"checks": checks, "pass": all(c["ok"] for c in checks),
               "n_checks": len(checks), "n_failed": sum(1 for c in checks if not c["ok"]),
               "figures": fig_detail}
    write_json(os.path.join(RES, "qa_gb.json"), payload)
    for c in checks:
        print(f"[{'OK' if c['ok'] else 'FAIL'}] {c['msg']}" + (f" -> {c['detail']}" if not c["ok"] else ""))
    print(f"\nQA: {payload['n_checks']-payload['n_failed']}/{payload['n_checks']} passed; "
          f"overall {'PASS' if payload['pass'] else 'FAIL'}")
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
