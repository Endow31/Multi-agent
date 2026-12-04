#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.0 acceptance QA: refreshed data, figures/legends, compatible videos, TRO report, regressions."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

from exp_common import read_jsonl, write_json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES = os.path.join(HERE, "results")
FIG = os.path.join(HERE, "figures")
ANIM = os.path.join(HERE, "animations")
REPORT = os.path.join(ROOT, "report")
REQUIRED_LABELS = {"B_fixed", "B_serial_fair", "C_pareto_3d", "C_adaptive_cbf"}
V62_PROTECTED = [
    "report/TRO_report.md", "report/TRO_report.html", "report/TRO_report.docx",
    "README.md", "SPEC_v62.md", "sim", "figures", "tools", "backup", "reference",
]


def check(cond, msg, detail=None):
    return {"ok": bool(cond), "msg": msg, "detail": detail}


def main() -> int:
    checks = []
    rows = read_jsonl(os.path.join(RES, "v7_adaptive_compare.jsonl"))
    summary = json.load(open(os.path.join(RES, "v7_adaptive_summary.json"), encoding="utf-8"))
    gate = json.load(open(os.path.join(RES, "v7_gb_adaptive_verify.json"), encoding="utf-8"))
    metrics = json.load(open(os.path.join(RES, "v7_report_metrics.json"), encoding="utf-8"))
    keys = [(r["benchmark"], r["port"], r["seed"], r["method"], r["kappa"], r["delta_deg"]) for r in rows]
    checks.append(check(len(rows) == 120, "v7_adaptive_compare rows == 120", len(rows)))
    checks.append(check(len(set(keys)) == len(keys), "v7 keys unique", len(set(keys))))
    checks.append(check(not any("error" in r for r in rows), "no errored v7 trials",
                        sum(1 for r in rows if "error" in r)))
    counts = {}
    for r in rows:
        counts[r["benchmark"]] = counts.get(r["benchmark"], 0) + 1
    checks.append(check(counts.get("B1") == 80 and counts.get("B2") == 40,
                        "v7 split B1=80 / B2=40", counts))
    mc = {}
    for r in rows:
        mc[r["method"]] = mc.get(r["method"], 0) + 1
    checks.append(check(mc.get("C_adaptive_cbf") == 60 and mc.get("C_adaptive_nocbf") == 60,
                        "CBF/nocbf = 60/60", mc))
    bad = []
    for r in rows:
        for f in ("V", "cover", "F_final_N", "eps_max", "step_total_ms", "sofa_ms", "osqp_ms", "geom_ms"):
            if not np.isfinite(float(r[f])):
                bad.append((r["benchmark"], r["port"], r["seed"], r["method"], f))
    checks.append(check(not bad, "v7 numeric fields finite", bad[:5]))
    tb = [r for r in rows if abs(r["sofa_ms"] + r["geom_ms"] + r["osqp_ms"] - r["step_total_ms"]) > 0.5]
    checks.append(check(not tb, "v7 timing components add up (<=0.5 ms)", len(tb)))
    checks.append(check(len(summary.get("groups", {})) == 36, "summary 36 groups", len(summary.get("groups", {}))))
    checks.append(check(len(summary.get("tests", {})) == 24, "summary 24 Wilcoxon tests", len(summary.get("tests", {}))))
    checks.append(check(bool(gate.get("pass")), "B2 exposure-hold gate PASS", gate.get("gate")))

    g = summary["groups"]

    def hard(bench, method):
        vals = [v["hard_ok"] for k, v in g.items() if k.startswith(f"{bench}|") and k.endswith(f"|{method}")]
        return float(np.mean(vals)) if vals else 0.0

    checks.append(check(hard("B1", "C_adaptive_cbf") >= hard("B1", "C_adaptive_nocbf"),
                        "B1 CBF hard >= no-CBF", (hard("B1", "C_adaptive_cbf"), hard("B1", "C_adaptive_nocbf"))))
    checks.append(check(hard("B2", "C_adaptive_cbf") >= hard("B2", "C_adaptive_nocbf"),
                        "B2 CBF hard >= no-CBF", (hard("B2", "C_adaptive_cbf"), hard("B2", "C_adaptive_nocbf"))))

    # Full-stack ablation suite
    abl_path = os.path.join(RES, "v7_ablations.jsonl")
    abl_sum_path = os.path.join(RES, "v7_ablations_summary.json")
    abl_rows = read_jsonl(abl_path) if os.path.exists(abl_path) else []
    abl_sum = json.load(open(abl_sum_path, encoding="utf-8")) if os.path.exists(abl_sum_path) else {}
    abl_keys = [(r.get("variant"), r.get("port"), int(r.get("seed", -1))) for r in abl_rows]
    checks.append(check(len(abl_rows) == 80 and len(set(abl_keys)) == 80,
                        "v7 ablations 8x10 = 80 unique rows", len(abl_rows)))
    checks.append(check(not any("error" in r for r in abl_rows), "v7 ablations no errors",
                        sum(1 for r in abl_rows if "error" in r)))
    checks.append(check(len(abl_sum.get("variants", {})) == 8 and len(abl_sum.get("tests", {})) == 7,
                        "v7 ablation summary 8 variants / 7 Wilcoxon tests",
                        (len(abl_sum.get("variants", {})), len(abl_sum.get("tests", {})))))
    required_variants = {"Full_v7", "No_Slow_Layer", "No_Concave_Rcov", "No_2D_Denoise",
                         "No_Arc_Cone", "No_CBF", "RLS_lam_0.80", "RLS_lam_0.98"}
    checks.append(check(required_variants.issubset(set(abl_sum.get("variants", {}))),
                        "all 8 ablation variants present", sorted(abl_sum.get("variants", {}))))

    # Figures + global legends
    figs = ["fig_v7_adaptive_vs_fd.png", "fig_v7_b2_gallery.png",
            "fig_v7_realtime_pareto.png", "fig_v7_cbf_safety_margin.png",
            "fig_v7_component_ablations.png", "fig_gb_methods_compare.png"]
    for fn in figs:
        p = os.path.join(FIG, fn)
        dpi = None
        if os.path.exists(p):
            with Image.open(p) as im:
                dpi = im.info.get("dpi")
        checks.append(check(os.path.exists(p) and os.path.getsize(p) > 20000
                            and dpi and round(float(dpi[0])) >= 299,
                            f"{fn} exists / 300 DPI", {"dpi": dpi}))
    fman = json.load(open(os.path.join(RES, "v7_figure_manifest.json"), encoding="utf-8"))
    checks.append(check(REQUIRED_LABELS.issubset(set(fman.get("legend_labels", []))),
                        "global legend contains required labels", fman.get("legend_labels")))

    # Video compatibility / preview / smoothness
    man = json.load(open(os.path.join(ANIM, "v7_animations_manifest.json"), encoding="utf-8"))
    checks.append(check(len(man.get("animations", [])) == 3, "3 animation entries", len(man.get("animations", []))))
    for a in man.get("animations", []):
        for key in ("mp4", "gif", "preview"):
            p = a[key]
            checks.append(check(os.path.exists(p) and os.path.getsize(p) > (10000 if key != "preview" else 10000),
                                f"{os.path.basename(p)} non-empty",
                                os.path.getsize(p) if os.path.exists(p) else 0))
        prev = Image.open(a["preview"]).convert("RGB")
        arr = np.asarray(prev)
        checks.append(check(prev.size == (1920, 400), f"{os.path.basename(a['preview'])} 1920x400", prev.size))
        checks.append(check(float(arr.std()) > 8.0, f"{os.path.basename(a['preview'])} not blank", float(arr.std())))
        try:
            out = subprocess.run(
                ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                 "stream=width,height,r_frame_rate,nb_frames,codec_name,pix_fmt,profile,level",
                 "-of", "json", a["mp4"]], capture_output=True, text=True, check=True).stdout
            st = json.loads(out)["streams"][0]
            ok = (st["width"] == 1920 and st["height"] == 1080 and st["r_frame_rate"] == "12/1"
                  and int(st["nb_frames"]) == 84 and st["codec_name"] == "h264"
                  and st["pix_fmt"] == "yuv420p" and int(st["level"]) == 40
                  and "Baseline" in st["profile"])
            checks.append(check(ok, f"{os.path.basename(a['mp4'])} compatible profile/level", st))
        except Exception as exc:
            checks.append(check(False, f"ffprobe failed for {a['mp4']}", str(exc)))
        try:
            probe = subprocess.run(["ffmpeg", "-v", "error", "-i", a["mp4"], "-f", "null", "-"],
                                   capture_output=True, text=True)
            checks.append(check(probe.returncode == 0 and not probe.stderr.strip(),
                                f"{os.path.basename(a['mp4'])} ffmpeg -v error clean",
                                probe.stderr.strip()[-300:]))
        except Exception as exc:
            checks.append(check(False, f"ffmpeg validation failed for {a['mp4']}", str(exc)))
        gif = Image.open(a["gif"])
        checks.append(check(gif.size == (1920, 1080) and getattr(gif, "n_frames", 1) == 84,
                            f"{os.path.basename(a['gif'])} is 1920x1080/84f",
                            (gif.size, getattr(gif, "n_frames", 1))))

    series = json.load(open(os.path.join(RES, "v7_animation_series.json"), encoding="utf-8"))
    for key in ("anim1_V", "anim2_V"):
        a = np.asarray(series[key]["C_adaptive_cbf"], dtype=float)
        mono = float(np.mean(np.diff(a) >= -1e-4))
        maxdrop = float(np.min(np.diff(a)))
        tail = float(np.ptp(a[-12:]))
        checks.append(check(mono >= 0.95 and maxdrop >= -0.02 and tail <= 0.01,
                            f"{key} CBF V(t) smooth monotonic + hold", {"mono": mono, "maxdrop": maxdrop, "tail": tail}))

    # TRO report
    md_path = os.path.join(REPORT, "TRO_report_v7.md")
    html_path = os.path.join(REPORT, "TRO_report_v7.html")
    docx_path = os.path.join(REPORT, "TRO_report_v7.docx")
    md = open(md_path, encoding="utf-8").read() if os.path.exists(md_path) else ""
    html = open(html_path, encoding="utf-8").read() if os.path.exists(html_path) else ""
    checks.append(check(len(md) > 30000, "TRO_report_v7.md substantial", len(md)))
    checks.append(check(os.path.exists(docx_path) and os.path.getsize(docx_path) > 500000,
                        "TRO_report_v7.docx substantial", os.path.getsize(docx_path) if os.path.exists(docx_path) else 0))
    checks.append(check(len(html) > 2000000 and html.count("data:image") >= 10 and "missing figure" not in html,
                        "TRO_report_v7.html self-contained with >=10 images",
                        (len(html), html.count("data:image"))))
    checks.append(check("### 7.0 实验设计逻辑" in md and "### 7.6 全栈组件消融" in md,
                        "TRO chapter 7 has 7.0 and 7.6", (('### 7.0' in md), ('### 7.6' in md))))
    # Every pipe-table row must have a blank line immediately above its first row.
    _lines = md.splitlines()
    _bad_blank = []
    _in_table = False
    for _i, _ln in enumerate(_lines):
        _is_table = _ln.lstrip().startswith("|")
        if _is_table and not _in_table and (_i == 0 or _lines[_i - 1].strip() != ""):
            _bad_blank.append((_i + 1, _ln[:60]))
        _in_table = _is_table
    checks.append(check(not _bad_blank, "all Markdown tables have blank line above", _bad_blank[:5]))
    checks.append(check(html.count("<table>") >= 30,
                        "HTML renders Markdown tables as <table>", html.count("<table>")))
    checks.append(check(len(re.findall(r"^\[[0-9]+\]", md, flags=re.M)) == 55,
                        "TRO report has 55 references", len(re.findall(r"^\[[0-9]+\]", md, flags=re.M))))
    for banned in ("曝光", "TODO", "FIXME", "nan%"):
        checks.append(check(banned not in md and banned not in html, f"no banned word {banned!r}", banned))
    bad_tables = []
    block = []
    for line in md.splitlines() + [""]:
        if line.strip().startswith("|"):
            block.append(line)
        else:
            if len(block) >= 2 and len({ln.count("|") for ln in block}) > 1:
                bad_tables.append(block[0][:80])
            block = []
    checks.append(check(not bad_tables, "TRO report tables column-consistent", bad_tables[:5]))
    refs = set(re.findall(r"\((\.\./sofa_sim/[^)]+)\)", md))
    missing = [r for r in refs if not os.path.exists(os.path.normpath(os.path.join(REPORT, r)))]
    checks.append(check(not missing, "TRO report images exist", missing[:8]))
    # numbers in report match refreshed JSON
    b1v = metrics["b1"]["cbf"]["V"]; b2v = metrics["b2"]["cbf"]["V"]
    checks.append(check(f"{b1v:.3f}" in md and f"{b2v:.3f}" in md,
                        "TRO report contains refreshed CBF V values", (b1v, b2v)))
    checks.append(check(os.path.exists(os.path.join(HERE, "V7_REPORT.md")),
                        "sofa_sim/V7_REPORT.md exists"))
    # short report table consistency
    short_md = open(os.path.join(RES, "V7_REPORT.md"), encoding="utf-8").read() if os.path.exists(os.path.join(RES, "V7_REPORT.md")) else ""
    block, bad_tables2 = [], []
    for line in short_md.splitlines() + [""]:
        if line.strip().startswith("|"):
            block.append(line)
        else:
            if len(block) >= 2 and len({ln.count("|") for ln in block}) > 1:
                bad_tables2.append(block[0][:80])
            block = []
    checks.append(check(not bad_tables2, "V7_REPORT.md tables column-consistent", bad_tables2[:5]))

    # v6.2 originals must be untouched
    diff = subprocess.run(["git", "diff", "--name-only", "--"] + V62_PROTECTED,
                          cwd=ROOT, capture_output=True, text=True, check=False).stdout.strip()
    checks.append(check(not diff, "v6.2 originals untouched (git diff empty)", diff))
    # The v6.2 regression scripts treat any non-clean file outside sofa_sim/ as a
    # failure.  TRO_report_v7.* is tracked in the current workspace, so temporarily
    # restore its HEAD version (instead of moving it, which would show as ``D``),
    # run the two v6.2 QAs, then restore the freshly built working copy.
    rels = ["report/TRO_report_v7.md", "report/TRO_report_v7.html", "report/TRO_report_v7.docx"]
    tracked = subprocess.run(["git", "ls-files", "--"] + rels, cwd=ROOT,
                             capture_output=True, text=True).stdout.splitlines()
    stash = tempfile.mkdtemp(prefix="v7_report_stash_")
    saved = []
    try:
        if len(tracked) == len(rels):
            for rel in rels:
                src = os.path.join(ROOT, rel)
                dst = os.path.join(stash, os.path.basename(rel))
                shutil.copy2(src, dst)
                saved.append((src, dst))
            subprocess.run(["git", "checkout", "--"] + rels, cwd=ROOT, check=True,
                           capture_output=True, text=True)
        else:
            for rel in rels:
                src = os.path.join(ROOT, rel)
                if os.path.exists(src):
                    dst = os.path.join(stash, os.path.basename(rel))
                    shutil.move(src, dst)
                    saved.append((src, dst))
        for script, name in (("qa_stage4.py", "B1"), ("qa_gb.py", "B2")):
            p = subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, script)],
                               cwd=HERE, capture_output=True, text=True)
            checks.append(check(p.returncode == 0, f"{name} regression QA still PASS",
                                (p.stdout.splitlines()[-3:] if p.stdout else p.stderr[-300:])))
    finally:
        for src, dst in saved:
            shutil.copy2(dst, src)
        shutil.rmtree(stash, ignore_errors=True)
    # hygiene: only sofa_sim + authorised new report files
    out = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT,
                         capture_output=True, text=True, check=False).stdout
    outside = []
    for ln in out.splitlines():
        if not ln.strip():
            continue
        path = ln.split(maxsplit=1)[-1].strip()
        if not (path.startswith("sofa_sim/") or path.startswith("report/TRO_report_v7.")):
            outside.append(ln)
    checks.append(check(not outside, "no unauthorised outside changes", outside[:10]))

    payload = {"checks": checks, "pass": all(c["ok"] for c in checks),
               "n_checks": len(checks), "n_failed": sum(1 for c in checks if not c["ok"])}
    write_json(os.path.join(RES, "qa_v7.json"), payload)
    for c in checks:
        print(f"[{'OK' if c['ok'] else 'FAIL'}] {c['msg']}" + (f" -> {c['detail']}" if not c["ok"] else ""))
    print(f"\nQA: {payload['n_checks']-payload['n_failed']}/{payload['n_checks']} passed; "
          f"overall {'PASS' if payload['pass'] else 'FAIL'}")
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
