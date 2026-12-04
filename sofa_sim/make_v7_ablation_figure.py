#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""300-DPI summary figure for v7 full-stack component ablations."""
from __future__ import annotations

import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
FIG = os.path.join(HERE, "figures")
SUMMARY = os.path.join(RES, "v7_ablations_summary.json")
OUT = os.path.join(FIG, "fig_v7_component_ablations.png")

VARIANTS = ["Full_v7", "No_Slow_Layer", "No_Concave_Rcov", "No_2D_Denoise",
            "No_Arc_Cone", "No_CBF", "RLS_lam_0.80", "RLS_lam_0.98"]
LABELS = ["Full\nv7", "No\nSlow", "No concave\nr_cov", "No 2D\ndenoise",
          "No arc\ncone", "No CBF", "RLS\nλ=0.80", "RLS\nλ=0.98"]
COLORS = ["#2563eb", "#e67e22", "#8e44ad", "#16a085", "#2c7a4b", "#e74c3c", "#7f8c8d", "#f39c12"]
LAYER = {"Full_v7": "full", "No_Slow_Layer": "slow", "No_Concave_Rcov": "fast",
         "No_2D_Denoise": "fast", "No_Arc_Cone": "safety", "No_CBF": "safety",
         "RLS_lam_0.80": "hyper", "RLS_lam_0.98": "hyper"}

plt.rcParams.update({"font.size": 9.5, "axes.titlesize": 11, "axes.labelsize": 9.5,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "figure.dpi": 300, "savefig.dpi": 300, "legend.frameon": False,
                     "font.family": "DejaVu Sans"})


def get(summary, name, metric):
    v = summary["variants"].get(name, {})
    if metric == "hard":
        return float(v.get("hard_ok_rate_pct", np.nan))
    m = v.get(metric, {})
    return float(m.get("mean", np.nan)) if isinstance(m, dict) else float("nan")


def main():
    if not os.path.exists(SUMMARY):
        raise SystemExit(f"missing {SUMMARY}")
    s = json.load(open(SUMMARY, encoding="utf-8"))
    x = np.arange(len(VARIANTS))
    fig, axes = plt.subplots(2, 2, figsize=(17.5, 10.2))

    # A: V & cover
    ax = axes[0, 0]
    v = [get(s, n, "V") for n in VARIANTS]
    c = [get(s, n, "cover") for n in VARIANTS]
    ax.bar(x - 0.18, v, 0.36, color=[COLORS[i] for i in range(len(x))], alpha=0.95, label="Visibility V")
    ax.bar(x + 0.18, c, 0.36, color=[COLORS[i] for i in range(len(x))], alpha=0.45, hatch="//", label="CVS cover")
    ax.set_xticks(x); ax.set_xticklabels(LABELS, fontsize=8)
    ax.set_ylim(0, 1.08); ax.set_ylabel("score (0–1)")
    ax.set_title("A. Visibility V (solid) and CVS coverage (hatched), mean of 10 seeds")

    # B: hard pass + F_peak
    ax = axes[0, 1]
    h = [get(s, n, "hard") for n in VARIANTS]
    f = [get(s, n, "F_peak_N") for n in VARIANTS]
    bars = ax.bar(x, h, 0.62, color=[COLORS[i] for i in range(len(x))], alpha=0.9, label="Hard pass (%)")
    ax.set_ylim(0, 112); ax.set_ylabel("hard-constraint pass rate (%)")
    ax.set_xticks(x); ax.set_xticklabels(LABELS, fontsize=8)
    ax.set_title("B. Hard-constraint pass rate and peak force")
    for xi, hi in zip(x, h):
        ax.text(xi, hi + 2, f"{hi:.0f}%", ha="center", fontsize=7.5)
    ax2 = ax.twinx()
    ax2.plot(x, f, "o--", color="#c0392b", lw=1.8, ms=5, label="F_peak (N)")
    ax2.set_ylabel("peak force F_peak (N)", color="#c0392b")
    ax2.tick_params(axis="y", colors="#c0392b")
    ax2.spines["top"].set_visible(False)
    # Left bar axis = hard pass; right axis = F_peak line; no in-panel legend to avoid bar overlap.

    # C: camera path
    ax = axes[1, 0]
    cp = [get(s, n, "cam_path_deg") for n in VARIANTS]
    ax.bar(x, cp, 0.62, color=[COLORS[i] for i in range(len(x))], alpha=0.9)
    ax.set_yscale("log")
    ax.set_ylabel("camera path travel Σ|Δβ|+|Δaz|+|Δroll| (deg, log)")
    ax.set_xticks(x); ax.set_xticklabels(LABELS, fontsize=8)
    ax.set_title("C. Camera path travel: 2D denoise suppresses jitter")
    for xi, yi in zip(x, cp):
        ax.text(xi, yi * 1.12, f"{yi:.1f}", ha="center", fontsize=7.5)
    ax.set_ylim(1, max(cp) * 2.6)

    # D: lambda sensitivity
    ax = axes[1, 1]
    lam_names = ["Full_v7", "RLS_lam_0.80", "RLS_lam_0.98"]
    lam_labels = ["λ=0.90\n(Full)", "λ=0.80", "λ=0.98"]
    xx = np.arange(len(lam_names))
    vv = [get(s, n, "V") for n in lam_names]
    hh = [get(s, n, "hard") for n in lam_names]
    ax.bar(xx, vv, 0.5, color="#2563eb", alpha=0.85, label="Visibility V")
    ax.set_ylim(0, 1.12); ax.set_ylabel("Visibility V")
    ax.set_xticks(xx); ax.set_xticklabels(lam_labels)
    ax.set_title("D. RLS forgetting-factor sensitivity")
    ax3 = ax.twinx()
    ax3.plot(xx, hh, "o-", color="#e67e22", lw=2, ms=6, label="Hard pass (%)")
    ax3.set_ylim(0, 112); ax3.set_ylabel("hard pass (%)", color="#e67e22")
    ax3.tick_params(axis="y", colors="#e67e22"); ax3.spines["top"].set_visible(False)
    # D: axes labels are self-explanatory; global variant legend is at figure bottom.

    handles = [Patch(facecolor=COLORS[i], label=f"{VARIANTS[i]} ({LAYER[VARIANTS[i]]})")
               for i in range(len(VARIANTS))]
    fig.legend(handles=handles, loc="lower center", ncol=4, bbox_to_anchor=(0.5, 0.005),
               frameon=True, edgecolor="#9aa5b1", fontsize=8, title="Ablation variant (layer)")
    fig.suptitle("v7.0 full-stack component ablation (B2 L_low, κ=1, 10 seeds): "
                 "slow / fast / safety / RLS-λ", fontsize=13)
    fig.tight_layout(rect=(0, 0.095, 1, 0.945))
    fig.savefig(OUT, dpi=300, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    print(OUT)


if __name__ == "__main__":
    sys.exit(main())
