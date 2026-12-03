#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase C: render the nominal L_low/U_mid 30-deg triptychs for Benchmark 2.

Only run after the numerical batch: this initialises pygame/OpenGL.  The three
panels are composed with Matplotlib (large titles) rather than PIL small text.
"""
from __future__ import annotations

import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

from gb_closed_loop import gb_case_from_seed, gb_compute_slow, run_method
from exp_common import ensure_dir, write_json

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures")
TMP = os.path.join(HERE, "results", "renders")
RES = os.path.join(HERE, "results")


def main() -> int:
    ensure_dir(FIG)
    ensure_dir(TMP)
    rows = []
    for port in ("L_low", "U_mid"):
        case = gb_case_from_seed(port, 0, kappa=1.0, delta=30.0, randomise=False)
        slow = gb_compute_slow(case)
        panels = []
        for method in ("B_fixed", "B_serial_fair", "C_pareto"):
            p = os.path.join(TMP, f"gb_{port}_{method}.png")
            row = run_method(case, method, slow, render_path=p)
            rows.append({"port": port, "method": method, "render_path": p,
                         "V": row["V"], "cover": row["cover"],
                         "F_final_N": row["F_final_N"], "eps_max": row["eps_max"],
                         "roi_drag_mm": row["roi_drag_mm"], "roll_deg": row["roll_deg"]})
            panels.append((method, p, row))
            print(f"[render] {port} {method}: V={row['V']:.3f} cover={row['cover']:.3f} -> {p}")

        fig, axes = plt.subplots(1, 3, figsize=(19.5, 7.0))
        for ax, (method, path, row) in zip(axes, panels):
            ax.imshow(Image.open(path).convert("RGB"))
            ax.axis("off")
            ax.set_title(
                f"{method}\nV={row['V']:.3f}  cover={row['cover']:.2f}  "
                f"F={row['F_final_N']:.2f} N  roll={row['roll_deg']:+.1f}°",
                fontsize=16, pad=10,
            )
        fig.suptitle(
            f"{port} | true 3D gallbladder + Calot double-tube | 30° rigid scope",
            fontsize=20,
        )
        fig.tight_layout(rect=(0, 0, 1, 0.94))
        out = os.path.join(FIG, f"fig_gb_scope_{port}.png")
        fig.savefig(out, dpi=300, bbox_inches="tight")
        plt.close(fig)
        print(f"[panel] {out}")

    write_json(os.path.join(RES, "render_gb_summary.json"), {
        "generated": __import__("time").strftime("%Y-%m-%d %H:%M:%S"),
        "rows": rows,
    })
    return 0


if __name__ == "__main__":
    sys.exit(main())
