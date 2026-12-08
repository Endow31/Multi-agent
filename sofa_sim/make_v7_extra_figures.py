#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extra v7 figures: B2 gallery, real-time Pareto, CBF safety margin (300 DPI)."""
from __future__ import annotations

import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
FIG = os.path.join(HERE, "figures")

plt.rcParams.update({"font.size": 9.5, "axes.titlesize": 10.5, "axes.labelsize": 9.5,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "figure.dpi": 300, "savefig.dpi": 300, "legend.frameon": False,
                     "font.family": "serif", "font.serif": ["Times New Roman", "Nimbus Roman", "DejaVu Serif"],
                     "mathtext.fontset": "stix", "pdf.fonttype": 42, "ps.fonttype": 42})
METHODS = ("B_fixed", "B_serial_fair", "C_pareto", "C_pareto_3d", "C_adaptive_cbf", "C_adaptive_nocbf")
COLORS = {"B_fixed": "#7f8c8d", "B_serial_fair": "#e67e22", "C_pareto": "#8e44ad",
          "C_pareto_3d": "#2c7a4b", "C_adaptive_cbf": "#2563eb", "C_adaptive_nocbf": "#16a085"}
PORTS_B1 = ("L_low", "U_mid", "U_left", "U_right")
PORTS_B2 = ("L_low", "U_mid")


def load(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def gl(summary):
    out = {}
    for key, st in summary.get("groups", {}).items():
        parts = key.split("|")
        bench, port = parts[0], parts[1]
        out[(bench, port, parts[-1])] = st
    return out


def mv(st, metric):
    try:
        return float(st[metric]["mean"])
    except Exception:
        return float("nan")


def gallery():
    specs = [
        ("fig_gb_view_rest.png", "B2 rest: gallbladder occludes Calot", None),
        ("../results/renders/gb_U_mid_ours_v7.png", "B2 exposed: capped duct + artery (Ours)", None),
        ("../results/renders/gb_over_ours_v7.png", "B2 over-retraction: dragged/rolled (Ours)", None),
        ("../results/renders/gb_L_low_ours_v7.png", "Capped tube mouths (close-up, Ours)", (230, 230, 540, 480)),
        ("../results/renders/gb_L_low_ours_v7.png", "L_low: Ours (Full) 30-deg view", None),
        ("../results/renders/gb_U_mid_ours_v7.png", "U_mid: Ours (Full) 30-deg view", None),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(16.0, 10.4))
    for ax, (fn, title, crop) in zip(axes.ravel(), specs):
        p = os.path.join(FIG, fn)
        if os.path.exists(p):
            im = Image.open(p).convert("RGB")
            if crop:
                im = im.crop(crop).resize((560, 560), Image.LANCZOS)
            ax.imshow(im)
            ax.set_title(title, fontsize=12, pad=6)
        else:
            ax.text(0.5, 0.5, f"missing {fn}", ha="center", va="center")
            ax.set_title(title)
        ax.axis("off")
    fig.suptitle("Benchmark 2 anatomical gallery: pear-shaped gallbladder, curved liver bed, "
                 "capped cystic duct/artery, 30-deg rigid scope", fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    out = os.path.join(FIG, "fig_v7_b2_gallery.png")
    fig.savefig(out, dpi=300, bbox_inches="tight")
    fig.savefig(os.path.join(FIG, "fig_v7_b2_gallery.pdf"), bbox_inches="tight")
    plt.close(fig)
    return out


def realtime_pareto(g):
    fig, axes = plt.subplots(1, 2, figsize=(13.0, 5.4))
    for ax, bench, ports in ((axes[0], "B1", PORTS_B1), (axes[1], "B2", PORTS_B2)):
        for m in METHODS:
            xs, ys, xerr, yerr = [], [], [], []
            for p in ports:
                st = g.get((bench, p, m))
                if st:
                    xs.append(mv(st, "step_total_ms"))
                    ys.append(mv(st, "V"))
                    xerr.append(float(st["step_total_ms"].get("std", 0.0)))
                    yerr.append(float(st["V"].get("std", 0.0)))
            if xs:
                ax.errorbar(xs, ys, xerr=xerr, yerr=yerr, fmt="o", ms=7, capsize=2.5,
                            color=COLORS[m], label=m)
        ax.set_xlabel("Per-step wall time (ms)")
        ax.set_ylabel("Visibility V")
        ax.set_title(f"{bench}: V vs per-step time (mean over {len(ports)} ports)")
        ax.grid(alpha=0.22)
        ax.set_ylim(0, 1.05)
    handles = [Patch(facecolor=COLORS[m], label=m) for m in METHODS]
    fig.legend(handles=handles, loc="lower center", ncol=6, bbox_to_anchor=(0.5, 0.0),
               frameon=True, edgecolor="#9aa5b1", fontsize=8.5, title="Global strategy colors")
    fig.tight_layout(rect=(0, 0.10, 1, 0.95))
    out = os.path.join(FIG, "fig_v7_realtime_pareto.png")
    fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return out


def cbf_safety(g):
    ports = [("B1", p) for p in PORTS_B1] + [("B2", p) for p in PORTS_B2]
    labels = [f"{b}\n{p}" for b, p in ports]
    panels = [("hard_ok", "Hard-constraint pass rate (%)", 100.0),
              ("F_final_N", "Final force $F_{final}$ (N)", 1.0),
              ("eps_max", "Max principal strain $\\varepsilon_{max}$", 1.0),
              ("min_clear_mm", "Final min clearance (mm)", 1.0)]
    fig, axes = plt.subplots(2, 2, figsize=(14.0, 8.2))
    x = np.arange(len(ports)); w = 0.36
    for ax, (metric, title, scale) in zip(axes.ravel(), panels):
        vc, vn = [], []
        for b, p in ports:
            sc = g.get((b, p, "C_adaptive_cbf"))
            sn = g.get((b, p, "C_adaptive_nocbf"))
            vc.append((float(sc["hard_ok"]) * 100 if metric == "hard_ok" else mv(sc, metric)) if sc else np.nan)
            vn.append((float(sn["hard_ok"]) * 100 if metric == "hard_ok" else mv(sn, metric)) if sn else np.nan)
        ax.bar(x - w / 2, vc, w, color=COLORS["C_adaptive_cbf"], label="C_adaptive_cbf")
        ax.bar(x + w / 2, vn, w, color=COLORS["C_adaptive_nocbf"], label="C_adaptive_nocbf")
        ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=7.5)
        ax.set_title(title)
        if metric == "hard_ok":
            ax.set_ylim(0, 110); ax.set_ylabel("%")
        elif metric in ("F_final_N", "eps_max"):
            ax.set_ylim(bottom=0)
    handles = [Patch(facecolor=COLORS["C_adaptive_cbf"], label="C_adaptive_cbf"),
               Patch(facecolor=COLORS["C_adaptive_nocbf"], label="C_adaptive_nocbf")]
    fig.legend(handles=handles, loc="lower center", ncol=2, bbox_to_anchor=(0.5, 0.005),
               frameon=True, edgecolor="#9aa5b1", fontsize=10)
    fig.suptitle("CBF ablation: safety margin and hard-constraint pass rate (10 seeds, kappa=1)", fontsize=12)
    fig.tight_layout(rect=(0, 0.07, 1, 0.94))
    out = os.path.join(FIG, "fig_v7_cbf_safety_margin.png")
    fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return out


def main():
    summary = load(os.path.join(RES, "v7_adaptive_summary.json"), {})
    g = gl(summary)
    outs = [gallery(), realtime_pareto(g), cbf_safety(g)]
    print("\n".join(outs))
    with open(os.path.join(RES, "v7_figure_manifest.json"), "w", encoding="utf-8") as f:
        json.dump({
            "generated": __import__("time").strftime("%Y-%m-%d %H:%M:%S"),
            "dpi": 300,
            "legend_labels": list(METHODS),
            "figures": outs + [os.path.join(FIG, "fig_v7_adaptive_vs_fd.png")],
        }, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    sys.exit(main())
