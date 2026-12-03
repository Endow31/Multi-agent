#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase 4: representative 30-deg laparoscope end-state renders.

Runs the nominal L_low and U_mid cases in three strategies, renders each final
view through the true SOFA OpenGL scope camera (render_scope_rgb), then stitches
one panel per port into sofa_sim/figures/.

Only run this AFTER all numerical batches finish: it initialises pygame/OpenGL,
which is deliberately never touched by the batch scripts.
"""
from __future__ import annotations

import os
import sys

from PIL import Image, ImageDraw, ImageFont

from closed_loop_methods import case_from_seed, case_pose0, compute_slow
from closed_loop_methods import run_b_fixed, run_b_serial_fair, run_c_pareto
from exp_common import ensure_dir, write_json

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures")
TMP = os.path.join(HERE, "results", "renders")


def stitch(images: list[str], out_path: str, title: str, pad: int = 14, title_h: int = 34) -> str:
    imgs = [Image.open(p).convert("RGB") for p in images]
    w, h = imgs[0].size
    canvas = Image.new(
        "RGB",
        (len(imgs) * w + (len(imgs) + 1) * pad, h + 2 * pad + title_h),
        (16, 18, 22),
    )
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 22)
    except Exception:
        font = ImageFont.load_default()
    draw.text((pad, 8), title, fill=(238, 242, 248), font=font)
    for i, im in enumerate(imgs):
        canvas.paste(im, (pad + i * (w + pad), pad + title_h))
    canvas.save(out_path, dpi=(300, 300))
    return out_path


def main() -> int:
    ensure_dir(FIG)
    ensure_dir(TMP)
    summary_rows = []
    for port in ("L_low", "U_mid"):
        case = case_from_seed(port, 0, kappa=1.0, delta=30.0, randomise=False)
        slow = compute_slow(case)
        pose0 = case_pose0(case)
        paths = []
        for method, runner in (
            ("B_fixed", run_b_fixed),
            ("B_serial_fair", run_b_serial_fair),
            ("C_pareto", run_c_pareto),
        ):
            p = os.path.join(TMP, f"scope_{port}_{method}.png")
            kwargs = {"pose0": pose0, "render_path": p}
            if method == "C_pareto":
                row = runner(case, slow, allow_lateral=False, **kwargs)
            else:
                row = runner(case, slow, **kwargs)
            print(f"[render] {port} {method}: V={row['V']:.3f} cover={row['cover']:.3f} -> {p}")
            summary_rows.append({
                "port": port, "method": method, "render_path": p,
                "V": row["V"], "cover": row["cover"], "F_final_N": row["F_final_N"],
                "theta_deg": row["theta_deg"], "res_center": row["res_center"],
            })
            paths.append(p)
        out = os.path.join(FIG, f"fig_sofa_scope_{port}.png")
        stitch(paths, out, f"{port} | true SOFA 3D FEM + 30-deg rigid scope | final triptych")
        print(f"[panel] {out}")
    write_json(os.path.join(HERE, "results", "render_stage4_summary.json"),
               {"generated": __import__("time").strftime("%Y-%m-%d %H:%M:%S"),
                "rows": summary_rows})
    return 0


if __name__ == "__main__":
    sys.exit(main())