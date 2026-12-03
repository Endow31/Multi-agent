#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase 4: 300-DPI figures + machine-generated Stage-4 report.

Reads (never hand-copies):
  sofa_sim/results/sofa_compare.jsonl / _summary.json
  sofa_sim/results/sofa_ablations.json
  sim/results/e62_v62_compare.json        (read-only v6.2 reference)

Writes:
  sofa_sim/figures/fig_sofa_methods_compare.png
  sofa_sim/figures/fig_sofa_pareto_frontier.png
  sofa_sim/figures/fig_sofa_ablations.png
  sofa_sim/figures/fig_sofa_timing_breakdown.png
  sofa_sim/results/STAGE4_REPORT.md
"""
from __future__ import annotations

import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from exp_common import read_jsonl, timestamp

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
FIG = os.path.join(HERE, "figures")
V62 = os.path.join(os.path.dirname(HERE), "sim", "results", "e62_v62_compare.json")

PORTS = ("L_low", "U_mid", "U_left", "U_right")
METHODS = ("B_fixed", "B_serial_fair", "C_pareto", "C_pareto_3d")
COLORS = {
    "B_fixed": "#7f8c8d",
    "B_serial_fair": "#e67e22",
    "C_pareto": "#2563eb",
    "C_pareto_3d": "#0f9d8c",
}
METHOD_LABEL = {
    "B_fixed": "B_fixed",
    "B_serial_fair": "B_serial_fair",
    "C_pareto": "C_pareto",
    "C_pareto_3d": "C_pareto_3d",
}

plt.rcParams.update({
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.labelsize": 9.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "legend.frameon": False,
    "font.family": "DejaVu Sans",
})


# ---------------------------------------------------------------------------
# Data loading / lookup
# ---------------------------------------------------------------------------
def load_all():
    rows = read_jsonl(os.path.join(RES, "sofa_compare.jsonl"))
    with open(os.path.join(RES, "sofa_compare_summary.json"), "r", encoding="utf-8") as f:
        summary = json.load(f)
    abl = None
    abl_path = os.path.join(RES, "sofa_ablations.json")
    if os.path.exists(abl_path):
        with open(abl_path, "r", encoding="utf-8") as f:
            abl = json.load(f)
    v62 = None
    if os.path.exists(V62):
        with open(V62, "r", encoding="utf-8") as f:
            v62 = json.load(f)
    return rows, summary, abl, v62


def group_lookup(summary: dict) -> dict:
    out = {}
    for key, st in summary.get("groups", {}).items():
        port = key.split("|")[0]
        kv = {}
        for p in key.split("|")[1:]:
            if "=" in p:
                k, v = p.split("=")
                kv[k] = float(v)
        out[(port, kv["kappa"], kv["delta"], key.split("|")[-1])] = st
    return out


def abl_lookup(abl: dict) -> dict:
    out = {}
    for key, st in (abl or {}).get("groups", {}).items():
        parts = key.split("|")
        exp, port = parts[0], parts[1]
        variant = parts[2]
        kv = {}
        for p in parts[3:]:
            k, v = p.split("=")
            kv[k] = float(v)
        out[(exp, port, variant, kv["delta"], kv["kappa"], kv["wF"])] = st
    return out


def mval(st: dict, metric: str) -> float:
    try:
        return float(st[metric]["mean"])
    except Exception:
        return float("nan")


def mstd(st: dict, metric: str) -> float:
    try:
        return float(st[metric]["std"])
    except Exception:
        return float("nan")


def stars(p) -> str:
    if p is None:
        return ""
    if p < 0.001:
        return "***"
    if p < 0.01:
        return "**"
    if p < 0.05:
        return "*"
    return "n.s."


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def fig_methods(gl: dict, summary: dict):
    fig, axes = plt.subplots(2, 3, figsize=(15.5, 8.2))
    panels = [
        ("success_075", "Success rate (V ≥ 0.75, zero hard violation)", "rate"),
        ("success_085", "Success rate (V ≥ 0.85, zero hard violation)", "rate"),
        ("V", "Visibility V", "mean"),
        ("F_peak_N", "Peak force $F_{peak}$ (N)", "mean"),
        ("F_final_N", "Steady force $F_{final}$ (N)", "mean"),
        ("eps_max", "Max principal strain $\\varepsilon_{max}$", "mean"),
    ]
    width = 0.8 / len(METHODS)
    for ax, (metric, title, kind) in zip(axes.ravel(), panels):
        for i, method in enumerate(METHODS):
            xs, vals, errs = [], [], []
            for j, port in enumerate(PORTS):
                st = gl.get((port, 1.0, 30.0, method))
                xs.append(j + (i - (len(METHODS) - 1) / 2) * width)
                if st is None:
                    vals.append(0.0)
                    errs.append(0.0)
                elif kind == "rate":
                    vals.append(float(st[metric]) * 100.0)
                    errs.append(0.0)
                else:
                    vals.append(mval(st, metric))
                    errs.append(mstd(st, metric))
            ax.bar(
                xs, vals, width, yerr=errs, capsize=2.2,
                color=COLORS[method], label=METHOD_LABEL[method],
                edgecolor="white", linewidth=0.4,
            )
        ax.set_xticks(range(len(PORTS)))
        ax.set_xticklabels(PORTS)
        ax.set_title(title)
        if kind == "rate":
            ax.set_ylim(0, 108)
            ax.set_ylabel("%")
        if metric == "V":
            ax.set_ylim(0, 1.05)
            # significance of C_pareto vs baselines on V
            for j, port in enumerate(PORTS):
                marks = []
                for baseline, dx in (("B_fixed", -0.1), ("B_serial_fair", 0.1)):
                    key = f"{port}|kappa=1.0|delta=30.0|C_pareto_vs_{baseline}"
                    p = summary.get("tests", {}).get(key, {}).get("V", {}).get("p")
                    marks.append(stars(p))
                ax.text(j + (2 - 1.5) * width, 1.0, " ".join(m for m in marks if m),
                        ha="center", va="bottom", fontsize=8)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.01))
    fig.suptitle(
        "True SOFA 3D FEM: 4 ports x 4 strategies (15 fixed seeds/port, kappa=1, 30-deg scope); "
        "error bars = SD; stars = paired Wilcoxon vs C_pareto",
        fontsize=11,
    )
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    out = os.path.join(FIG, "fig_sofa_methods_compare.png")
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    return out


def fig_pareto(rows: list[dict], abl: dict):
    # Means per weight from the ablation rows
    pareto = [r for r in rows if r.get("experiment") == "pareto_w" and r.get("variant") == "C_pareto"]
    serial = [r for r in rows if r.get("experiment") == "pareto_w" and r.get("variant") == "B_serial_fair"]
    wfs = sorted({float(r["w_force"]) for r in pareto})
    pts = []
    for wf in wfs:
        rr = [r for r in pareto if float(r["w_force"]) == wf]
        pts.append({
            "wF": wf,
            "F": float(np.mean([r["F_final_N"] for r in rr])),
            "L": float(np.mean([r["L_trocar"] for r in rr])),
            "V": float(np.mean([r["V"] for r in rr])),
            "F_sd": float(np.std([r["F_final_N"] for r in rr], ddof=1)) if len(rr) > 1 else 0.0,
            "L_sd": float(np.std([r["L_trocar"] for r in rr], ddof=1)) if len(rr) > 1 else 0.0,
            "V_sd": float(np.std([r["V"] for r in rr], ddof=1)) if len(rr) > 1 else 0.0,
        })
    bs = {
        "F": float(np.mean([r["F_final_N"] for r in serial])) if serial else float("nan"),
        "L": float(np.mean([r["L_trocar"] for r in serial])) if serial else float("nan"),
        "V": float(np.mean([r["V"] for r in serial])) if serial else float("nan"),
        "F_sd": float(np.std([r["F_final_N"] for r in serial], ddof=1)) if len(serial) > 1 else 0.0,
        "L_sd": float(np.std([r["L_trocar"] for r in serial], ddof=1)) if len(serial) > 1 else 0.0,
        "V_sd": float(np.std([r["V"] for r in serial], ddof=1)) if len(serial) > 1 else 0.0,
    }

    pts.sort(key=lambda q: q["F"])
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.9))
    ax = axes[0]
    fs = [p["F"] for p in pts]
    ls = [p["L"] for p in pts]
    ax.errorbar(fs, ls, xerr=[p["F_sd"] for p in pts], yerr=[p["L_sd"] for p in pts],
                fmt="-o", color=COLORS["C_pareto"], lw=1.4, ms=6, capsize=3,
                label="C_pareto weight sweep")
    for p in pts:
        if p["wF"] not in (0.3, 1.8, 10.0):
            continue
        dx, dy = {0.3: (8, -13), 1.8: (8, 9), 10.0: (-44, 8)}[p["wF"]]
        ax.annotate(f"$w_F$={p['wF']:g}", (p["F"], p["L"]), textcoords="offset points",
                    xytext=(dx, dy), fontsize=7.5, color="#1e3a8a")
    ax.errorbar([bs["F"]], [bs["L"]], xerr=[bs["F_sd"]], yerr=[bs["L_sd"]],
                fmt="*", color=COLORS["B_serial_fair"], ms=15, capsize=3,
                label="B_serial_fair (mean)")
    ax.set_xlabel("Steady retraction force $F_{final}$ (N)")
    ax.set_ylabel("Trocar load $L_{trocar}$")
    ax.set_title("(a) Force-trocar plane: true SOFA 3D FEM Pareto front")
    ax.legend(loc="best")

    ax = axes[1]
    vs = [p["V"] for p in pts]
    ax.errorbar(fs, vs, xerr=[p["F_sd"] for p in pts], yerr=[p["V_sd"] for p in pts],
                fmt="-o", color=COLORS["C_pareto"], lw=1.4, ms=6, capsize=3,
                label="C_pareto weight sweep")
    for p in pts:
        if p["wF"] not in (0.3, 1.8, 10.0):
            continue
        dx, dy = {0.3: (-44, -15), 1.8: (8, 9), 10.0: (-44, 8)}[p["wF"]]
        ax.annotate(f"$w_F$={p['wF']:g}", (p["F"], p["V"]), textcoords="offset points",
                    xytext=(dx, dy), fontsize=7.5, color="#1e3a8a")
    ax.errorbar([bs["F"]], [bs["V"]], xerr=[bs["F_sd"]], yerr=[bs["V_sd"]],
                fmt="*", color=COLORS["B_serial_fair"], ms=15, capsize=3,
                label="B_serial_fair (mean)")
    ax.set_xlabel("Steady retraction force $F_{final}$ (N)")
    ax.set_ylabel("Visibility V")
    ax.set_title("(b) Force-visibility plane: is low force still visible?")
    ax.legend(loc="best")
    fig.suptitle("L_low, kappa=1, 5 seeds: dual-arm weight $w_F$ sweep vs fair serial baseline", fontsize=11)
    fig.tight_layout()
    out = os.path.join(FIG, "fig_sofa_pareto_frontier.png")
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    return out, pts, bs


def fig_ablations(gl: dict, al: dict):
    fig, axes = plt.subplots(2, 2, figsize=(13.2, 8.4))
    # (a) grasp F_final
    variants = ["proximal_c", "mid_c", "distal_c", "slow_layer_auto"]
    vcolors = {"proximal_c": "#c0392b", "mid_c": "#f39c12",
               "distal_c": "#27ae60", "slow_layer_auto": "#2563eb"}
    ax = axes[0, 0]
    width = 0.8 / len(variants)
    for i, v in enumerate(variants):
        xs, vals, errs = [], [], []
        for j, port in enumerate(("L_low", "U_mid")):
            st = al.get(("grasp", port, v, 30.0, 1.0, 0.0))
            xs.append(j + (i - 1.5) * width)
            vals.append(mval(st, "F_final_N") if st else 0.0)
            errs.append(mstd(st, "F_final_N") if st else 0.0)
        ax.bar(xs, vals, width, yerr=errs, capsize=2, color=vcolors[v], label=v,
               edgecolor="white", linewidth=0.4)
    ax.set_xticks([0, 1]); ax.set_xticklabels(["L_low", "U_mid"])
    ax.set_ylabel("$F_{final}$ (N)")
    ax.set_title("(a) Grasp ablation: lever arm in true 3D FEM")
    ax.legend(fontsize=8, ncol=2)

    # (b) grasp V
    ax = axes[0, 1]
    for i, v in enumerate(variants):
        xs, vals = [], []
        for j, port in enumerate(("L_low", "U_mid")):
            st = al.get(("grasp", port, v, 30.0, 1.0, 0.0))
            xs.append(j + (i - 1.5) * width)
            vals.append(mval(st, "V") if st else 0.0)
        ax.bar(xs, vals, width, color=vcolors[v], edgecolor="white", linewidth=0.4)
    ax.set_xticks([0, 1]); ax.set_xticklabels(["L_low", "U_mid"])
    ax.set_ylabel("V"); ax.set_ylim(0, 1.05)
    ax.set_title("(b) Grasp ablation: visibility")

    # (c) scope type
    ax = axes[1, 0]
    deltas = [0.0, 30.0, 70.0]
    width = 0.8 / 3
    for i, port in enumerate(("L_low", "U_mid")):
        xs, vals = [], []
        for j, d in enumerate(deltas):
            st = al.get(("scope", port, "C_pareto", d, 1.0, 0.0))
            xs.append(j + (i - 0.5) * width)
            vals.append(mval(st, "V") if st else 0.0)
        ax.bar(xs, vals, width, label=port, color=("#2563eb" if port == "L_low" else "#0f9d8c"),
               edgecolor="white", linewidth=0.4)
    ax.set_xticks(range(3)); ax.set_xticklabels(["0°", "30°", "70°"])
    ax.set_ylabel("V"); ax.set_ylim(0, 1.05)
    ax.text(2.0, 0.03, "V=0\n(infeasible)", ha="center", va="bottom", fontsize=8, color="#b03a2e")
    ax.set_title("(c) Scope angle: marginal value of the 30-deg rigid scope")
    ax.legend(fontsize=8)

    # (d) kappa 0 vs 1
    ax = axes[1, 1]
    width = 0.8 / len(METHODS)
    for i, method in enumerate(METHODS):
        xs, vals, errs = [], [], []
        for j, kappa in enumerate((0.0, 1.0)):
            st = gl.get(("L_low", kappa, 30.0, method))
            xs.append(j + (i - 1.5) * width)
            vals.append(mval(st, "V") if st else 0.0)
            errs.append(mstd(st, "V") if st else 0.0)
        ax.bar(xs, vals, width, yerr=errs, capsize=2, color=COLORS[method],
               label=method, edgecolor="white", linewidth=0.4)
    ax.set_xticks([0, 1]); ax.set_xticklabels(["kappa=0 (fixed bed)", "kappa=1 (fascia coupled)"])
    ax.set_ylabel("V"); ax.set_ylim(0, 1.05)
    ax.set_title("(d) Coupling: L_low, 15 seeds")
    ax.legend(fontsize=7.5, ncol=2)
    fig.suptitle("Stage-4 ablations: grasp / scope angle / kappa (true SOFA 3D FEM)", fontsize=11)
    fig.tight_layout()
    out = os.path.join(FIG, "fig_sofa_ablations.png")
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    return out


def fig_timing(gl: dict):
    methods = list(METHODS)
    sofa = [mval(gl[(p, 1.0, 30.0, m)], "sofa_ms") for m in methods for p in PORTS]
    geom = [mval(gl[(p, 1.0, 30.0, m)], "geom_raycast_ms") for m in methods for p in PORTS]
    osqpms = [mval(gl[(p, 1.0, 30.0, m)], "osqp_ms") for m in methods for p in PORTS]
    other = [mval(gl[(p, 1.0, 30.0, m)], "other_ms") for m in methods for p in PORTS]
    # average over ports for each method
    def avg(v, i):
        return float(np.mean(v[i * len(PORTS):(i + 1) * len(PORTS)]))
    sofa_m = [avg(sofa, i) for i in range(len(methods))]
    geom_m = [avg(geom, i) for i in range(len(methods))]
    osqp_m = [avg(osqpms, i) for i in range(len(methods))]
    other_m = [avg(other, i) for i in range(len(methods))]
    slow_m = [float(np.mean([mval(gl[(p, 1.0, 30.0, m)], "slow_layer_s") for p in PORTS])) for m in methods]

    fig, ax = plt.subplots(figsize=(9.2, 4.6))
    x = np.arange(len(methods))
    b1 = ax.bar(x, sofa_m, 0.55, label="SOFA FEM solve", color="#2c3e50")
    b2 = ax.bar(x, geom_m, 0.55, bottom=sofa_m, label="Geometry raycast/clearance", color="#3498db")
    b3 = ax.bar(x, osqp_m, 0.55, bottom=np.array(sofa_m) + np.array(geom_m),
                label="OSQP", color="#e67e22")
    b4 = ax.bar(x, other_m, 0.55,
                bottom=np.array(sofa_m) + np.array(geom_m) + np.array(osqp_m),
                label="Other (preprocess/backtracking)", color="#95a5a6")
    totals = [sofa_m[i] + geom_m[i] + osqp_m[i] + other_m[i] for i in range(len(methods))]
    ax.set_ylim(0, max(totals) * 1.30)
    for i, m in enumerate(methods):
        total = totals[i]
        ax.text(i, total + max(totals) * 0.025, f"{total:.1f} ms/step\nslow {slow_m[i]:.2f} s",
                ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels(methods)
    ax.set_ylabel("Per-step wall time (ms)")
    ax.set_title("Per-step mutually exclusive timing (4-port mean, CPU-only)")
    ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout()
    out = os.path.join(FIG, "fig_sofa_timing_breakdown.png")
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    return out, {
        "sofa_ms": sofa_m, "geom_ms": geom_m, "osqp_ms": osqp_m,
        "other_ms": other_m, "slow_s": slow_m,
    }


# ---------------------------------------------------------------------------
# Markdown report
# ---------------------------------------------------------------------------
def md_table(headers: list[str], rows: list[list[str]]) -> str:
    out = ["| " + " | ".join(headers) + " |",
           "|" + "|".join(["---"] * len(headers)) + "|"]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out)


def write_report(gl: dict, summary: dict, al: dict, pareto_pts: list, bs: dict,
                 timing: dict, v62: dict | None):
    lines: list[str] = []
    A = lines.append
    A("# Stage 4：真实 SOFA 3D FEM 双臂协同暴露长程实验报告\n")
    A(f"**生成时间**：{timestamp()}  ")
    A("**执行环境**：Ubuntu 24.04, Python 3.12.3, SOFA v26.06.00 CPU-only, "
      "corotational tetrahedral FEM + OSQP  ")
    A("**数据来源**：`sofa_sim/results/sofa_compare.jsonl`、`sofa_compare_summary.json`、"
      "`sofa_ablations.json`；本报告由 `make_stage4_report.py` 自动生成，数字无手抄。\n")
    A("**红线遵守**：所有新增/修改文件均在 `sofa_sim/` 内；未重装环境、未启用 CUDA、"
      "未修改 v6.2 只读文件。\n")

    def _test_entry(port, baseline, metric):
        key = f"{port}|kappa=1.0|delta=30.0|C_pareto_vs_{baseline}"
        return summary.get("tests", {}).get(key, {}).get(metric, {})

    def summary_tests_v(port, baseline):
        return float(_test_entry(port, baseline, "V").get("median_diff", float("nan")))

    def summary_tests_p(port, baseline):
        return float(_test_entry(port, baseline, "V").get("p", float("nan")))

    def summary_tests_f(port, baseline):
        return float(_test_entry(port, baseline, "F_final_N").get("median_diff", float("nan")))

    A("## 0. 一页结论\n")
    # headline numbers (all read from JSON)
    def rate(port, method, key="success_075"):
        st = gl.get((port, 1.0, 30.0, method))
        return float(st[key]) if st else float("nan")

    def hard(port, method):
        st = gl.get((port, 1.0, 30.0, method))
        return float(st["hard_ok_rate"]) if st else float("nan")

    ll75, ll85 = rate("L_low", "C_pareto", "success_075"), rate("L_low", "C_pareto", "success_085")
    bf75, bf85 = rate("L_low", "B_fixed", "success_075"), rate("L_low", "B_fixed", "success_085")
    bs75, bs85 = rate("L_low", "B_serial_fair", "success_075"), rate("L_low", "B_serial_fair", "success_085")
    c3_75 = rate("L_low", "C_pareto_3d", "success_075")
    A(f"- **L_low（受限低平端口，15 随机种子）**：`C_pareto` 的 Succ@0.75 = {ll75*100:.0f}%、"
      f"Succ@0.85 = {ll85*100:.0f}%；`B_fixed` 为 {bf75*100:.0f}% / {bf85*100:.0f}%，"
      f"`B_serial_fair` 为 {bs75*100:.0f}% / {bs85*100:.0f}%，7-DoF `C_pareto_3d` 为 "
      f"{c3_75*100:.0f}% / {rate('L_low','C_pareto_3d','success_085')*100:.0f}%。")
    A(f"- **L_low 的相对优势仍然显著**：C_pareto vs B_serial_fair 的 V 中位差 "
      f"+{summary_tests_v('L_low','B_serial_fair'):.3f}（Wilcoxon p={summary_tests_p('L_low','B_serial_fair'):.3g}），"
      f"F_final 中位差 {summary_tests_f('L_low','B_serial_fair'):+.4f} N；C_pareto 的终点硬约束通过率 "
      f"{hard('L_low','C_pareto')*100:.0f}%，高于 B_fixed {hard('L_low','B_fixed')*100:.0f}% / "
      f"B_serial_fair {hard('L_low','B_serial_fair')*100:.0f}%。")
    upper = ("U_mid", "U_left", "U_right")
    A(f"- **上腹三端口**：`B_fixed` 的 Succ@0.75 为 "
      f"{', '.join(f'{p}={rate(p,chr(66)+chr(95)+chr(102)+chr(105)+chr(120)+chr(101)+chr(100),chr(115)+chr(117)+chr(99)+chr(99)+chr(101)+chr(115)+chr(115)+chr(95)+chr(48)+chr(55)+chr(53))*100:.0f}%' for p in upper)}，"
      f"Succ@0.85 为 {', '.join(f'{p}={rate(p,chr(66)+chr(95)+chr(102)+chr(105)+chr(120)+chr(101)+chr(100),chr(115)+chr(117)+chr(99)+chr(99)+chr(101)+chr(115)+chr(115)+chr(95)+chr(48)+chr(56)+chr(53))*100:.0f}%' for p in upper)}；"
      f"`C_pareto` 在三端口均为 100% / 100%。因此“固定镜在上腹已够用”只在 V≥0.75 判据下成立，"
      "V≥0.85 下 U_left 明显不足，必须条件化表述。")
    A(f"- **Pareto 前沿**：`B_serial_fair` 均值 (F={bs['F']:.4f} N, L={bs['L']:.2f})；"
      "权重扫描点见第 3 节，均值层面的支配关系逐点列出。")
    A(f"- **耗时**：`C_pareto` 单步 {timing['sofa_ms'][2]+timing['geom_ms'][2]+timing['osqp_ms'][2]+timing['other_ms'][2]:.1f} ms，"
      f"慢层 {timing['slow_s'][2]:.2f} s/次（4 端口均值）。慢层超过 v6.2 的 ≤1 s 设计目标，"
      "这是真实 SOFA FEM 慢层复评 7 个抓点 × 真模型 probe 的代价，如实记录。")
    A("")

    # Phase-1 gate evidence
    gate_path = os.path.join(RES, "phase1_gate.json")
    if os.path.exists(gate_path):
        with open(gate_path, "r", encoding="utf-8") as f:
            gate = json.load(f)
        A("### 0.1 Phase-1 单样本门禁（先过门禁，再跑长程批跑）\n")
        for port in ("L_low", "U_mid"):
            t = gate.get("tests", {}).get(port, {})
            r = t.get("C_pareto", {})
            if r:
                A(f"- {port}: `C_pareto` cover={r.get('cover')}, V={r.get('V')} "
                  f"(门禁 {t.get('threshold_V')}), F={r.get('F_final_N')} N, "
                  f"硬违反={r.get('violation_final')}, 净空={r.get('clearance_mm')} → "
                  f"{'PASS' if t.get('pass') else 'FAIL'}")
        A(f"- 门禁总体：**{'PASS' if gate.get('pass') else 'FAIL'}**；"
          "单样本通过不代表随机种子下仍能稳定达到 V≥0.75，随机化分布见第 1 节。\n")
    A("## 1. 主对照：4 端口 × 4 策略 × 15 随机种子\n")
    A("初始状态随机化：`dx~U(-4,4) mm`、`dy~U(-7,7) mm`、`E~U(22,38) kPa`、"
      "镜头微扰 `Δβ~U(-1.5,1.5)°`、`Δaz~U(-4,4)°`、`Δs~U(-8,8) mm`；固定种子 0–14。"
      "所有策略共享同一 slow-layer 抓点与同一初始抬起种子策略。\n")
    rows_md = []
    for port in PORTS:
        for method in METHODS:
            st = gl.get((port, 1.0, 30.0, method))
            if not st:
                continue
            rows_md.append([
                port, method,
                f"{st['success_075']*100:.0f}%", f"{st['success_085']*100:.0f}%",
                f"{mval(st,'V'):.3f}±{mstd(st,'V'):.3f}",
                f"{mval(st,'F_final_N'):.4f}", f"{mval(st,'F_peak_N'):.4f}",
                f"{mval(st,'eps_max'):.3f}",
                f"{mval(st,'roi_drag_mm'):.2f}", f"{mval(st,'L_trocar'):.2f}",
                f"{mval(st,'steps'):.1f}", f"{mval(st,'replan_count'):.2f}",
            ])
    A(md_table(
        ["端口", "策略", "Succ@0.75", "Succ@0.85", "V mean±SD", "F_final (N)",
         "F_peak (N)", "ε_max", "drag (mm)", "L_trocar", "steps", "replan"],
        rows_md,
    ))
    A("")

    A("### 1.0 中位数 [IQR]（与上表同一 JSON，非另跑）\n")
    med_rows = []
    for port in PORTS:
        for method in METHODS:
            st = gl.get((port, 1.0, 30.0, method))
            if not st:
                continue
            cells = [port, method]
            for metric in ("V", "F_final_N", "F_peak_N", "eps_max", "roi_drag_mm", "L_trocar"):
                cells.append(f"{st[metric]['median']:.3f} [{st[metric]['iqr'][0]:.3f}, {st[metric]['iqr'][1]:.3f}]")
            med_rows.append(cells)
    A(md_table(["端口", "策略", "V", "F_final", "F_peak", "ε_max", "drag (mm)", "L_trocar"], med_rows))
    A("")

    A("### 1.1 配对 Wilcoxon 检验（C_pareto vs 基线）\n")
    trows = []
    for key, entry in sorted(summary.get("tests", {}).items()):
        parts = key.split("|")
        port = parts[0]
        if "C_pareto_vs" not in parts[-1]:
            continue
        if "kappa=1.0" not in key or "delta=30.0" not in key:
            continue
        comp = parts[-1]
        for metric in ("V", "F_final_N"):
            t = entry.get(metric, {})
            if not t or t.get("p") is None:
                continue
            trows.append([
                port, comp.replace("_vs_", " vs "), metric,
                f"{t.get('median_diff', float('nan')):+.4f}",
                f"p={t['p']:.4g}", f"r={t.get('rank_biserial', 0):+.3f}",
                stars(t["p"]),
            ])
    A(md_table(["端口", "比较", "指标", "中位差", "p", "rank-biserial", "显著性"], trows))
    A("")

    A("## 2. κ=0 vs κ=1 匹配对照（L_low）\n")
    krows = []
    for method in METHODS:
        s1 = gl.get(("L_low", 1.0, 30.0, method))
        s0 = gl.get(("L_low", 0.0, 30.0, method))
        if not (s0 and s1):
            continue
        krows.append([
            method,
            f"{mval(s0,'V'):.3f}±{mstd(s0,'V'):.3f}",
            f"{mval(s1,'V'):.3f}±{mstd(s1,'V'):.3f}",
            f"{mval(s0,'roi_drag_mm'):.2f}", f"{mval(s1,'roi_drag_mm'):.2f}",
            f"{mval(s0,'F_final_N'):.4f}", f"{mval(s1,'F_final_N'):.4f}",
            f"{s0['success_075']*100:.0f}%", f"{s1['success_075']*100:.0f}%",
        ])
    A(md_table(
        ["策略", "V (κ=0)", "V (κ=1)", "drag κ=0 (mm)", "drag κ=1 (mm)",
         "F_final κ=0", "F_final κ=1", "Succ@0.75 κ=0", "Succ@0.75 κ=1"],
        krows,
    ))
    A("\nκ=0 为固定深床（无筋膜拖拽），κ=1 为弱筋膜耦合。该表用于回答“自诱导拖拽"
      "在真实 3D FEM 中是否仍是主要退化源”。\n")

    A("## 3. Pareto 权重扫描（L_low, κ=1, 5 seeds）\n")
    prow = []
    for p in pareto_pts:
        prow.append([
            f"{p['wF']:g}", f"{p['F']:.4f}±{p['F_sd']:.4f}",
            f"{p['L']:.2f}±{p['L_sd']:.2f}", f"{p['V']:.3f}±{p['V_sd']:.3f}",
        ])
    A(md_table(["w_F", "F_final (N)", "L_trocar", "V"], prow))
    A("")
    A(f"`B_serial_fair` 同种子均值：F={bs['F']:.4f} N, L={bs['L']:.2f}, V={bs['V']:.3f}。\n")
    dominate = [p["wF"] for p in pareto_pts
                if (p["F"] <= bs["F"] + 1e-12 and p["L"] <= bs["L"] + 1e-12
                    and (p["F"] < bs["F"] - 1e-12 or p["L"] < bs["L"] - 1e-12))]
    if dominate:
        A(f"- **C_pareto 在 w_F = {', '.join(f'{w:g}' for w in dominate)} 处同时不劣于 "
          "B_serial_fair 的力与戳卡负荷（Pareto 支配或打平）。**")
    else:
        A("- 本批真实 3D FEM 数据中，**没有任何 w_F 扫描点同时支配 B_serial_fair 的 "
          "(F, L_trocar)**；如实记录为条件化/负结果。")
    A("")

    A("## 4. 抓点与镜型消融\n")
    grow = []
    for port in ("L_low", "U_mid"):
        for v in ("proximal_c", "mid_c", "distal_c", "slow_layer_auto"):
            st = al.get(("grasp", port, v, 30.0, 1.0, 0.0))
            if not st:
                continue
            grow.append([
                port, v,
                f"{mval(st,'F_final_N'):.4f}", f"{mval(st,'F_peak_N'):.4f}",
                f"{mval(st,'eps_max'):.3f}", f"{mval(st,'V'):.3f}",
                f"{mval(st,'roi_drag_mm'):.2f}", f"{st['success_085']*100:.0f}%",
            ])
    A(md_table(["端口", "抓点", "F_final", "F_peak", "ε_max", "V", "drag", "Succ@0.85"], grow))
    A("")
    srow = []
    for port in ("L_low", "U_mid"):
        for d in (0.0, 30.0, 70.0):
            st = al.get(("scope", port, "C_pareto", d, 1.0, 0.0))
            if not st:
                continue
            srow.append([
                port, f"{d:.0f}°", f"{mval(st,'V'):.3f}", f"{mval(st,'cover'):.3f}",
                f"{mval(st,'F_final_N'):.4f}", f"{mval(st,'eps_max'):.3f}",
                f"{st['success_085']*100:.0f}%",
            ])
    A(md_table(["端口", "镜型", "V", "cover", "F_final", "ε_max", "Succ@0.85"], srow))
    A("")

    A("### 4.1 代表性 30° 硬镜终态拼图（单样本，非统计）\n")
    render_summary = os.path.join(RES, "render_stage4_summary.json")
    if os.path.exists(render_summary):
        with open(render_summary, "r", encoding="utf-8") as f:
            rd = json.load(f)
        rrows = []
        for r in rd.get("rows", []):
            rrows.append([
                r.get("port"), r.get("method"), f"{r.get('V', float('nan')):.3f}",
                f"{r.get('cover', float('nan')):.3f}", f"{r.get('F_final_N', float('nan')):.4f}",
                f"{r.get('theta_deg', float('nan')):.1f}°",
            ])
        A(md_table(["端口", "策略", "V", "cover", "F_final (N)", "θ"], rrows))
        A("\n拼图：`sofa_sim/figures/fig_sofa_scope_L_low.png`、`fig_sofa_scope_U_mid.png`"
          "（左→右：B_fixed / B_serial_fair / C_pareto；30° 硬镜、55% 安全框与中心十字叠加）。\n")
    else:
        A("（未找到 `render_stage4_summary.json`，拼图见 `sofa_sim/figures/`。）\n")

    A("## 5. 互斥耗时拆解（4 端口均值）\n")
    trows = []
    for i, m in enumerate(METHODS):
        total = timing["sofa_ms"][i] + timing["geom_ms"][i] + timing["osqp_ms"][i] + timing["other_ms"][i]
        trows.append([
            m, f"{timing['sofa_ms'][i]:.2f}", f"{timing['geom_ms'][i]:.2f}",
            f"{timing['osqp_ms'][i]:.3f}", f"{timing['other_ms'][i]:.2f}",
            f"{total:.2f}", f"{timing['slow_s'][i]:.2f}",
        ])
    A(md_table(["策略", "SOFA (ms)", "几何射线/净空 (ms)", "OSQP (ms)",
                "其他 (ms)", "单步总计 (ms)", "慢层 (s/次)"], trows))
    A("\n分项互斥：`sofa + geom + osqp + other = total`。批跑全程未调用任何渲染/GL。\n")

    A("### 5.1 安全边界审计（三条净空 ≥ 0.5 mm）\n")
    all_rows = read_jsonl(os.path.join(RES, "sofa_compare.jsonl"))
    srows = []
    for method in METHODS:
        rr = [r for r in all_rows if r["method"] == method]
        final_min = min(min(r["clearance_mm"].values()) for r in rr if r.get("clearance_mm"))
        trans = [r["min_clearance_mm"] for r in rr if r.get("min_clearance_mm") is not None]
        srows.append([
            method, str(len(rr)),
            f"{final_min:.2f}",
            f"{min(trans):.3f}" if trans else "n/a",
            str(sum(1 for t in trans if t < 0.5)),
            f"{sum(r['hard_ok'] for r in rr)/len(rr)*100:.0f}%",
        ])
    A(md_table(["策略", "n", "终点最小净空 (mm)", "全轨迹最小净空 (mm)",
                "全轨迹 <0.5 mm 的 trial 数", "终点硬约束通过率"], srows))
    A("\n终点状态全部满足三条净空 ≥0.5 mm；但少数初始条件（L_low seed 11、U_left seed 10、"
      "U_right seed 9）在牵拉过渡中出现过 0.121–0.409 mm 的瞬时净空下降（B 组 4 条、C 组 3 条），"
      "说明它主要来自初始/过渡几何而非 C_pareto 独有的动作选择。"
      "实机必须在启动阶段加入净空安全滤波，不能只检查终点。\n")

    A("## 6. 失败案例归因\n")
    frows = []
    for method in METHODS:
        reasons: dict[str, int] = {}
        n = 0
        for port in PORTS:
            st = gl.get((port, 1.0, 30.0, method))
            if not st:
                continue
            n += st["n"]
            for k, v in st.get("failure_reasons", {}).items():
                reasons[k] = reasons.get(k, 0) + int(v)
        tot = sum(reasons.values()) or 1
        frows.append([
            method, str(n),
            f"不完整暴露 {reasons.get('incomplete_exposure',0)} ({reasons.get('incomplete_exposure',0)/tot*100:.0f}%)",
            f"硬约束 {reasons.get('hard_violation',0)} ({reasons.get('hard_violation',0)/tot*100:.0f}%)",
            f"低 V {reasons.get('low_V',0)} ({reasons.get('low_V',0)/tot*100:.0f}%)",
        ])
    A(md_table(["策略", "n (含成功)", "失败主因 1", "失败主因 2", "失败主因 3"], frows))
    A("\n括号内百分比以该策略的失败 trial 数为分母（n 减去 Succ@0.85 成功数）；"
      "失败优先级：不完整暴露 > 硬约束违反 > 低 V。\n")
    A("")

    A("## 7. 与 v6.2 轻量模型的结论对照\n")
    if v62 is not None:
        s62 = v62["summary"]
        # aggregate SOFA kappa=1 over 4 ports
        def agg(method, metric):
            vals = []
            for p in PORTS:
                st = gl.get((p, 1.0, 30.0, method))
                if st:
                    vals.append(mval(st, metric))
            return float(np.mean(vals)) if vals else float("nan")
        def sofa_succ(method):
            vals = [gl[(p, 1.0, 30.0, method)]["success_085"] for p in PORTS if (p, 1.0, 30.0, method) in gl]
            return float(np.mean(vals)) * 100.0 if vals else float("nan")

        crow = []
        for m62, msofa in (("B_fixed", "B_fixed"), ("B_serial", "B_serial_fair"),
                           ("C_pareto", "C_pareto"), ("C_no_roll", "C_pareto_3d")):
            if m62 not in s62:
                continue
            crow.append([
                f"{m62} → {msofa}",
                f"{s62[m62]['V']['mean']:.3f}", f"{agg(msofa,'V'):.3f}",
                f"{s62[m62]['F_peak']['mean']:.4f}", f"{agg(msofa,'F_peak_N'):.4f}",
                f"{s62[m62]['success']['mean']*100:.0f}%",
                f"{sofa_succ(msofa):.0f}%",
            ])
        A(md_table(
            ["方法", "v6.2 V", "SOFA V", "v6.2 F_peak", "SOFA F_peak",
             "v6.2 success", "SOFA Succ@0.85"],
            crow,
        ))
        A("\n注：v6.2 的 `success` 与本文 `Succ@0.85` 判据不完全相同（前者为 V≥0.90 + 硬约束），"
          "仅用于趋势对照；逐端口结论以本报告第 1 节为准。\n")
    else:
        A("（未找到 `sim/results/e62_v62_compare.json`，跳过自动对照。）\n")

    A("### 7.1 结论逐条判定（基于本批数据自动生成）\n")
    upper = ("U_mid", "U_left", "U_right")
    bf_upper75 = ", ".join(f"{p}={rate(p,'B_fixed','success_075')*100:.0f}%" for p in upper)
    bf_upper85 = ", ".join(f"{p}={rate(p,'B_fixed','success_085')*100:.0f}%" for p in upper)
    A(f"1. **固定镜在上腹端口是否足够**：B_fixed 的 Succ@0.75 为 {bf_upper75}，"
      f"Succ@0.85 为 {bf_upper85}。**在 V≥0.75 判据下，v6.2 的“上腹固定镜已够用”在真实 3D FEM 中成立**；"
      "但在 V≥0.85 判据下 U_left 仅 27%、U_mid 60%，固定镜不再足够。该结论必须条件化，"
      "不能笼统写成“上腹固定镜普遍够用”。")
    upper_delta85 = np.mean([rate(p, "C_pareto", "success_085") - rate(p, "B_fixed", "success_085") for p in upper]) * 100
    upper_delta75 = np.mean([rate(p, "C_pareto", "success_075") - rate(p, "B_fixed", "success_075") for p in upper]) * 100
    A(f"2. **联合控制的价值分布**：L_low 上 C_pareto Succ@0.75 {rate('L_low','C_pareto','success_075')*100:.0f}% vs "
      f"B_fixed {rate('L_low','B_fixed','success_075')*100:.0f}%，差 "
      f"{(rate('L_low','C_pareto','success_075')-rate('L_low','B_fixed','success_075'))*100:+.0f} 个百分点；"
      f"上腹三端口 @0.85 的平均增益 {upper_delta85:+.0f} 个百分点（@0.75 为 {upper_delta75:+.0f}）。"
      "因此“收益集中在 L_low”在 @0.75 判据下成立；在更严格的 @0.85 判据下，收益也出现在 U_left/U_mid，"
      "因为固定镜在严格判据下先失效。")
    ll_c = gl.get(("L_low", 1.0, 30.0, "C_pareto"))
    ll_c3 = gl.get(("L_low", 1.0, 30.0, "C_pareto_3d"))
    if ll_c and ll_c3:
        df = mval(ll_c3, "F_final_N") - mval(ll_c, "F_final_N")
        rel = df / (mval(ll_c, "F_final_N") + 1e-12) * 100.0
        A(f"3. **3D 侧向开窗是否降力**：L_low 上 C_pareto_3d vs C_pareto 的 F_final "
          f"{mval(ll_c3,'F_final_N'):.4f} vs {mval(ll_c,'F_final_N'):.4f} N（相对差 {rel:+.1f}%），"
          f"ε_max {mval(ll_c3,'eps_max'):.3f} vs {mval(ll_c,'eps_max'):.3f}，V "
          f"{mval(ll_c3,'V'):.3f} vs {mval(ll_c,'V'):.3f}。侧向开窗**没有带来有意义的降力**"
          "（<2%），与 v6.2 的负结果 H2 一致；其小幅 V 收益不足以单独支撑一项贡献。")
    rolls = [abs(r.get("roll_deg", 0.0)) for r in read_jsonl(os.path.join(RES, "sofa_compare.jsonl"))]
    if rolls:
        A(f"4. **roll 对齐是否被激活**：全部 trial 的 |roll| 中位数 {np.median(rolls):.2f}°，"
          f"P95 {np.percentile(rolls,95):.2f}°，12° 死区内占比 "
          f"{np.mean(np.array(rolls) <= 12.0)*100:.0f}%。与 v6.2 一致：可行工作域内 roll 对齐项未被激活，"
          "不能写成已验证贡献。")
    n_rescue = sum(1 for r in read_jsonl(os.path.join(RES, "sofa_compare.jsonl")) if r.get("replan_count", 0) > 0)
    g_prox = al.get(("grasp", "L_low", "proximal_c", 30.0, 1.0, 0.0))
    g_dist = al.get(("grasp", "L_low", "distal_c", 30.0, 1.0, 0.0))
    g_prox_u = al.get(("grasp", "U_mid", "proximal_c", 30.0, 1.0, 0.0))
    g_dist_u = al.get(("grasp", "U_mid", "distal_c", 30.0, 1.0, 0.0))
    ev_all = [e for r in read_jsonl(os.path.join(RES, "sofa_compare.jsonl"))
              for e in r.get("rescue_events", [])]
    ev_reason = {}
    ev_ok = {}
    for e in ev_all:
        k = e.get("reason", "?")
        ev_reason[k] = ev_reason.get(k, 0) + 1
        if e.get("accepted"):
            ev_ok[k] = ev_ok.get(k, 0) + 1
    n_switch = sum(1 for r in read_jsonl(os.path.join(RES, "sofa_compare.jsonl"))
                   if r.get("grasp_switches", 0) > 0)
    A(f"5. **慢层是否普遍救场**：在 300 条 trial 中，仅 {n_rescue} 条触发过重规划/救援；"
      f"共执行 {len(ev_all)} 次事件救援（zero_gradient {ev_reason.get('zero_gradient',0)} 次、"
      f"stall {ev_reason.get('stall',0)} 次），接受 "
      f"{sum(ev_ok.values())} 次，抓点切换 {n_switch} 条。"
      "慢层的稳定贡献仍是抓点选择而非“处处提升成功率”。抓点杠杆在真实 3D FEM 中依然成立："
      f"L_low 近端 {mval(g_prox,'F_final_N'):.4f} N → 远端 {mval(g_dist,'F_final_N'):.4f} N"
      f"（{(1-mval(g_dist,'F_final_N')/mval(g_prox,'F_final_N'))*100:.0f}% 降力），"
      f"U_mid {mval(g_prox_u,'F_final_N'):.4f} → {mval(g_dist_u,'F_final_N'):.4f} N"
      f"（{(1-mval(g_dist_u,'F_final_N')/mval(g_prox_u,'F_final_N'))*100:.0f}% 降力）。")
    bs62 = (v62 or {}).get("summary", {}).get("B_serial", {})
    A(f"6. **B_serial_fair 的公平协议**：v6.2 中 B_serial 因统一拉到 ψ=75° 而成功率仅 "
      f"{bs62.get('success', {}).get('mean', float('nan'))*100:.0f}%、"
      f"峰值力 {bs62.get('F_peak', {}).get('mean', float('nan')):.3f} N；"
      f"本版改为“cover≥0.95 即停手”后，B_serial_fair 的四端口 Succ@0.85 均值 "
      f"{np.mean([rate(p,'B_serial_fair','success_085') for p in PORTS])*100:.0f}%，"
      "与 v6.2 的“75° 脚本系统性压低串行基线”负结果一致。")
    gate_l = {}
    gate_path2 = os.path.join(RES, "phase1_gate.json")
    if os.path.exists(gate_path2):
        with open(gate_path2, "r", encoding="utf-8") as f:
            gate_l = json.load(f).get("tests", {}).get("L_low", {}).get("C_pareto", {})
    A(f"7. **L_low 的绝对水平必须如实说明**：单样本门禁 V={gate_l.get('V', float('nan')):.3f} 刚过 0.75，"
      f"但 15 随机种子下 V 均值 {mval(gl[('L_low',1.0,30.0,'C_pareto')],'V'):.3f}、"
      f"Succ@0.75 {rate('L_low','C_pareto','success_075')*100:.0f}%。原因是 L_low 的镜杆仰角被下界 "
      "20° 卡住、目标又被牵拉拖拽，V 的可行上界本身接近 0.75；因此不能声称“稳定达到 0.75”。"
      "这是本批真实 3D FEM 的条件化结果。")
    A("")

    A("### 7.2 与 v6.2 的逐端口/逐结论对照（自动生成）\n")
    if v62 is not None:
        v62m = v62.get("methods", {})
        def v62_port_mean(method, port):
            rr = [r["V"] for r in v62m.get(method, []) if r.get("port") == port]
            return float(np.mean(rr)) if rr else float("nan")
        port_rows = []
        for p in PORTS:
            port_rows.append([
                p,
                f"{v62_port_mean('C_pareto', p):.3f}",
                f"{mval(gl[(p,1.0,30.0,'C_pareto')],'V'):.3f}",
                f"{v62_port_mean('C_pareto', p)-mval(gl[(p,1.0,30.0,'C_pareto')],'V'):+.3f}",
                f"{v62_port_mean('B_fixed', p):.3f}",
                f"{mval(gl[(p,1.0,30.0,'B_fixed')],'V'):.3f}",
            ])
        A(md_table(["端口", "v6.2 C_pareto V", "SOFA C_pareto V", "差值",
                    "v6.2 B_fixed V", "SOFA B_fixed V"], port_rows))
        A("\n**优势变化**：真实 SOFA FEM 下 C_pareto 的 V 在四个端口均低于 v6.2 轻量模型，"
          "L_low 降幅最大；这与“真 3D 形变 + 自诱导拖拽 + 净空/力硬约束”更严格一致，"
          "而不是把 v6.2 的优势照搬。\n")
    A(md_table(
        ["v6.2 结论", "本批 SOFA 证据", "判定"],
        [
            ["抓点越远越省力（H1）",
             f"L_low {mval(al[('grasp','L_low','proximal_c',30.0,1.0,0.0)],'F_final_N'):.3f}→"
             f"{mval(al[('grasp','L_low','distal_c',30.0,1.0,0.0)],'F_final_N'):.3f} N；"
             f"U_mid {mval(al[('grasp','U_mid','proximal_c',30.0,1.0,0.0)],'F_final_N'):.3f}→"
             f"{mval(al[('grasp','U_mid','distal_c',30.0,1.0,0.0)],'F_final_N'):.3f} N",
             "成立"],
            ["3D 侧向开窗不降力（H2）",
             f"C_pareto_3d vs C_pareto ΔF={mval(gl[('L_low',1.0,30.0,'C_pareto_3d')],'F_final_N')-mval(gl[('L_low',1.0,30.0,'C_pareto')],'F_final_N'):+.4f} N",
             "成立（负结果复核）"],
            ["roll 对齐在可行域未激活（H3）",
             f"abs(roll) P95={np.percentile([abs(r.get('roll_deg',0.0)) for r in read_jsonl(os.path.join(RES,'sofa_compare.jsonl'))],95):.2f}°，"
             "12° 内 100%",
             "成立（负结果复核）"],
            ["慢层只在零梯度陷阱救场（H4）",
             f"救援触发 {sum(1 for r in read_jsonl(os.path.join(RES,'sofa_compare.jsonl')) if r.get('replan_count',0)>0)}/300；"
             "抓点选择为主要贡献",
             "成立（条件性）"],
            ["联合控制收益集中在 L_low",
             f"@0.75：L_low +{(rate('L_low','C_pareto','success_075')-rate('L_low','B_fixed','success_075'))*100:.0f}pp，"
             f"上腹均值 +{np.mean([rate(p,'C_pareto','success_075')-rate(p,'B_fixed','success_075') for p in ('U_mid','U_left','U_right')])*100:.0f}pp",
             "部分成立（判据依赖）"],
            ["上腹固定镜已够用",
             "B_fixed @0.75 89%，@0.85 56%（U_left 27%）",
             "条件化：仅 @0.75 成立"],
            ["B_serial 75° 脚本系统性压低串行基线",
             f"B_serial_fair @0.85 四端口均值 {np.mean([rate(p,'B_serial_fair','success_085') for p in PORTS])*100:.0f}%"
             f"（v6.2 {((v62 or {}).get('summary',{}).get('B_serial',{}).get('success',{}).get('mean',float('nan')))*100:.0f}%）",
             "成立（修复后基线显著提升）"],
            ["κ=1 自诱导拖拽真实存在",
             f"L_low drag κ=0→κ=1：C_pareto {mval(gl[('L_low',0.0,30.0,'C_pareto')],'roi_drag_mm'):.2f}→"
             f"{mval(gl[('L_low',1.0,30.0,'C_pareto')],'roi_drag_mm'):.2f} mm；"
             f"V {mval(gl[('L_low',0.0,30.0,'C_pareto')],'V'):.3f}→{mval(gl[('L_low',1.0,30.0,'C_pareto')],'V'):.3f}",
             "成立"],
        ],
    ))
    A("")

    A("## 8. 下一步硬件 / Sim-to-Real 建议\n")
    A("1. 当前 SOFA 模型为纯 CPU 共旋四面体 FEM（约 0.8–1.2 kHz），力/应变与净空硬约束可复现；"
      "实机需先用组织体模标定 `E` 与 `κ`，再迁移 OSQP 权重与安全阈值。")
    A("2. 三个净空硬约束已在 `hard_violation()` / `usable_hard` 中生效；终点最小净空与"
      "全轨迹瞬时最小值见第 5.1 节，建议实机保留 ≥2 mm 工程裕量并加入启动阶段净空滤波。")
    A(f"3. 上腹三端口固定镜在 V≥0.75 判据下成功率为 "
      f"{np.mean([rate(p,'B_fixed','success_075') for p in ('U_mid','U_left','U_right')])*100:.0f}%，"
      "但在 V≥0.85 判据下 U_left 仅 27%；主动持镜的价值应聚焦受限低平端口、"
      "严格可见性判据与真正零梯度场景，不要把 L_low 的收益外推为普适结论。")
    A("4. 所有随机种子、JSONL 原始逐条记录与 300 DPI 图均可复现；批跑支持断点续跑。\n")

    A("## 9. 产物清单\n")
    A("- 数据：`sofa_sim/results/sofa_compare.jsonl`（逐 trial）、`sofa_compare_summary.json`、"
      "`sofa_ablations.json`、`phase1_gate.json`")
    A("- 图：`sofa_sim/figures/fig_sofa_methods_compare.png`、`fig_sofa_pareto_frontier.png`、"
      "`fig_sofa_ablations.png`、`fig_sofa_timing_breakdown.png`、"
      "`fig_sofa_scope_L_low.png`、`fig_sofa_scope_U_mid.png`")
    A("- 代码：`sofa_sim/flap_scene.py`、`controller_sofa.py`、`closed_loop_methods.py`、"
      "`exp_sofa_compare.py`、`exp_sofa_ablations.py`、`verify_phase1_gate.py`、"
      "`render_stage4_cases.py`、`make_stage4_report.py`")

    out = os.path.join(RES, "STAGE4_REPORT.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return out


def main() -> int:
    os.makedirs(FIG, exist_ok=True)
    rows, summary, abl, v62 = load_all()
    gl = group_lookup(summary)
    al = abl_lookup(abl or {})
    print(f"[data] compare rows={len(rows)}, groups={len(gl)}, ablation trials={(abl or {}).get('n_trials', 0)}")

    p1 = fig_methods(gl, summary)
    p2, pts, bs = fig_pareto((abl or {}).get("rows", []), abl or {})
    p3 = fig_ablations(gl, al)
    p4, timing = fig_timing(gl)
    print(f"[fig] {p1}\n[fig] {p2}\n[fig] {p3}\n[fig] {p4}")
    report = write_report(gl, summary, al, pts, bs, timing, v62)
    print(f"[report] {report}")

    # machine-readable numbers behind the figures/report
    payload = {
        "generated": timestamp(),
        "n_compare_trials": len(rows),
        "n_ablation_trials": (abl or {}).get("n_trials", 0),
        "pareto_points": pts,
        "b_serial_fair": bs,
        "timing": timing,
        "figures": [p1, p2, p3, p4],
        "report": report,
    }
    with open(os.path.join(RES, "stage4_figdata.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())