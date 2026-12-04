#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Phase 2: three dual-view 1920x1080 comparison videos for v7.0.

Video 1: L_low B_fixed vs C_adaptive_cbf
Video 2: L_low B_serial_fair vs C_adaptive_cbf (+ Fr(t)/V(t) strip)
Video 3: same pull trajectory, kappa=0 vs kappa=1 bidirectional fascia

Each video exports H.264/yuv420p MP4, looping GIF (half-res for size), and a
first/middle/last preview PNG.  All scopes are rendered through the real SOFA
30-deg camera; the 3D panel is Matplotlib 3D on the same SOFA node mesh.
"""
from __future__ import annotations

import gc
import os
import shutil
import subprocess
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

from flap_scene import FOV_HALF, PORTS, P_R_RETRACTION, scope_pose, unit
from gallbladder_scene import GB_TARGET_CENTER, SofaGallbladderScene
from gb_closed_loop import gb_case_from_seed, gb_compute_slow, gb_init_state, seed_policy_gb
from gb_controller import (
    GB_EPS_SAFE, GB_F_MAX_N, GB_LIFT_DIR, GB_PULL_DIR, GB_W,
    case_pose0, gb_fast_qp_step, make_gb_scene,
)
from v7_adaptive import run_adaptive
from exp_common import write_json

HERE = os.path.dirname(os.path.abspath(__file__))
ANIM = os.path.join(HERE, "animations")
TMP = os.path.join(HERE, "results", "renders", "_v7_frames")
W, H = 1920, 1080
FPS = 12
N_FRAMES = int(os.environ.get("V7_ANIM_FRAMES", "84"))   # 7 s at 12 fps
DWELL = min(12, max(1, N_FRAMES // 7))                     # 1 s head/tail
BG = "#0d1117"
C_GB = (0.42, 0.56, 0.36, 0.55)
C_LIVER = (0.45, 0.16, 0.18, 0.92)
C_DUCT = "#e8cf55"
C_ARTERY = "#e03030"
C_ROD = "#f39c12"
C_SCOPE = "#3498db"


# ---------------------------------------------------------------------------
# Trajectory recording
# ---------------------------------------------------------------------------
def _snap(sc, ev, pose, x, ms, tag):
    return {
        "tag": tag, "ms": float(ms),
        "gb": np.asarray(sc.gb_mo.position.value, dtype=float).copy(),
        "calot": np.asarray(sc.calot_mo.position.value, dtype=float).copy(),
        "grasper": np.asarray(sc.grasper_mo.position.value, dtype=float).copy(),
        "pose": {k: (np.asarray(v).copy() if isinstance(v, np.ndarray) else v) for k, v in pose.items()},
        "ev": {k: (np.asarray(v).copy() if isinstance(v, np.ndarray) else v) for k, v in ev.items()},
        "x": np.asarray(x, dtype=float).copy(),
    }


def _apply_seed(sc, case, x, slow):
    seed = np.asarray(slow["lift_seed"]["disp_mm"], dtype=float)
    if seed_policy_gb(slow):
        sc.settle_to(seed, max_steps=28, min_steps=8, f_tol=2e-3)
        x[:3] = seed
    else:
        sc.settle_to(np.zeros(3), max_steps=20, min_steps=8, f_tol=2e-3)
        x[:3] = 0.0
    return x, seed


def record_b_fixed(case, slow, pose0, max_steps=10):
    sc = make_gb_scene(case, slow["best"]["xy_mm"], presettle=True)
    x = gb_init_state(pose0)
    x, seed = _apply_seed(sc, case, x, slow)
    seed_amp = float(np.linalg.norm(seed))
    ev = sc.evaluate_scope(pose0, with_clearance=True)
    traj = [_snap(sc, ev, pose0, x, 0.0, "initial")]
    for k in range(1, max_steps + 1):
        x[:3] = (seed_amp + 4.0 * k) * GB_PULL_DIR
        sc.settle_to(x[:3], max_steps=26, min_steps=7, f_tol=2e-3)
        ev = sc.evaluate_scope(pose0, with_clearance=True)
        traj.append(_snap(sc, ev, pose0, x, 0.0, "pull"))
        if ev["cover"] >= 0.95 or ev["F_r"] >= 0.90 * GB_F_MAX_N or ev["eps_max"] >= 0.90 * GB_EPS_SAFE:
            break
    sc.close(); del sc; gc.collect()
    return traj


def record_b_serial(case, slow, pose0, max_steps=10, max_cam=12):
    sc = make_gb_scene(case, slow["best"]["xy_mm"], presettle=True)
    x = gb_init_state(pose0)
    x, seed = _apply_seed(sc, case, x, slow)
    seed_amp = float(np.linalg.norm(seed))
    ev = sc.evaluate_scope(pose0, with_clearance=True)
    traj = [_snap(sc, ev, pose0, x, 0.0, "initial")]
    pose = pose0
    for k in range(1, max_steps + 1):
        x[:3] = (seed_amp + 4.0 * k) * GB_PULL_DIR
        sc.settle_to(x[:3], max_steps=26, min_steps=7, f_tol=2e-3)
        ev = sc.evaluate_scope(pose0, with_clearance=True)
        traj.append(_snap(sc, ev, pose0, x, 0.0, "pull"))
        if ev["cover"] >= 0.95 or ev["F_r"] >= 0.90 * GB_F_MAX_N or ev["eps_max"] >= 0.90 * GB_EPS_SAFE:
            break
    cam_mask = np.array([False, False, False, True, True, True, True])
    for _ in range(max_cam):
        res = gb_fast_qp_step(sc, case["port"], x, active_mask=cam_mask, weights=GB_W, delta=case["delta"])
        x, ev, pose = res["x"], res["ev"], res["pose"]
        traj.append(_snap(sc, ev, pose, x, res["total_ms"], "track"))
        if (not res["accepted"]) or (ev["cover"] >= 0.99 and ev["V"] >= 0.60):
            break
    sc.close(); del sc; gc.collect()
    return traj


def record_kappa(case, slow, pose0, kappa, n_steps=12):
    case_k = dict(case); case_k["kappa"] = float(kappa)
    sc = make_gb_scene(case_k, slow["best"]["xy_mm"], presettle=True)
    x = gb_init_state(pose0)
    x, seed = _apply_seed(sc, case_k, x, slow)
    ev = sc.evaluate_scope(pose0, with_clearance=True)
    traj = [_snap(sc, ev, pose0, x, 0.0, "initial")]
    target = np.array([-10.0, 14.0, 22.0])
    for k in range(1, n_steps + 1):
        a = k / float(n_steps)
        disp = (1.0 - a) * seed + a * target
        sc.settle_to(disp, max_steps=26, min_steps=7, f_tol=2e-3)
        x[:3] = disp
        ev = sc.evaluate_scope(pose0, with_clearance=True)
        traj.append(_snap(sc, ev, pose0, x, 0.0, "pull"))
    sc.close(); del sc; gc.collect()
    return traj


# ---------------------------------------------------------------------------
# Interpolation
# ---------------------------------------------------------------------------
def sample(traj, f, port, delta):
    if f < DWELL:
        i, a = 0, 0.0
    elif f >= N_FRAMES - DWELL:
        i, a = len(traj) - 1, 0.0
    else:
        t = (f - DWELL) / float(N_FRAMES - 2 * DWELL - 1) * (len(traj) - 1)
        i = int(np.floor(t)); a = t - i
        if i >= len(traj) - 1:
            i, a = len(traj) - 1, 0.0
    s0, s1 = traj[i], traj[min(i + 1, len(traj) - 1)]
    gb = (1 - a) * s0["gb"] + a * s1["gb"]
    calot = (1 - a) * s0["calot"] + a * s1["calot"]
    g = (1 - a) * s0["grasper"] + a * s1["grasper"]
    x = (1 - a) * s0["x"] + a * s1["x"]
    ms = (1 - a) * s0["ms"] + a * s1["ms"]
    pose = scope_pose(port, float(x[3]), float(x[4]), float(x[5]), roll=float(x[6]), delta=delta)
    return gb, calot, g, pose, x, ms


def set_scene(sc, gb, calot, g):
    with sc.gb_mo.position.writeable() as p:
        p[:] = gb
    with sc.calot_mo.position.writeable() as p:
        p[:] = calot
    with sc.grasper_mo.position.writeable() as p:
        p[:] = g
    # IdentityMapping is not dirtied by direct DOF writes; push the GB visual
    # positions explicitly so the 30-deg scope matches the mechanical state.
    ogl = sc.root.CoupledAnatomy.GallbladderFEM.Visual.gb_ogl
    with ogl.position.writeable() as p:
        p[:] = gb
    sc._sync_visuals()


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------
def _trail_points(trail):
    if not trail:
        return np.zeros((0, 3))
    return np.asarray(trail, dtype=float)


def draw_3d(ax, sc, gb, calot, pose, trail, title, kappa_label="", ev=None):
    ax.clear()
    ax.set_facecolor(BG)
    ax.computed_zorder = False
    gb_mm = gb * 1000.0
    calot_mm = calot * 1000.0
    poly = Poly3DCollection(
        gb_mm[sc.surface_tris], facecolors=C_GB, edgecolors=(0.15, 0.25, 0.15, 0.22),
        linewidths=0.2, alpha=0.34,
    )
    poly.set_zorder(2)
    ax.add_collection3d(poly)
    liver = Poly3DCollection(
        sc.liver_verts_mm[sc.liver_tris], facecolors=C_LIVER, edgecolors="none", alpha=0.95
    )
    liver.set_zorder(1)
    ax.add_collection3d(liver)
    duct = calot_mm[sc.duct_idx]
    artery = calot_mm[sc.artery_idx]
    l_duct, = ax.plot(duct[:, 0], duct[:, 1], duct[:, 2], color=C_DUCT, lw=5.5, solid_capstyle="round")
    l_art, = ax.plot(artery[:, 0], artery[:, 1], artery[:, 2], color=C_ARTERY, lw=4.2, solid_capstyle="round")
    l_duct.set_zorder(5); l_art.set_zorder(5)
    ax.scatter(duct[:, 0], duct[:, 1], duct[:, 2], s=10, c=C_DUCT, depthshade=False)
    ax.scatter(artery[:, 0], artery[:, 1], artery[:, 2], s=8, c=C_ARTERY, depthshade=False)
    centre = calot_mm.mean(axis=0)
    ax.scatter([centre[0]], [centre[1]], [centre[2]], s=40, c="#ffef99", depthshade=False)
    tp = _trail_points(trail)
    if len(tp) > 1:
        ax.plot(tp[:, 0], tp[:, 1], tp[:, 2], color="#f1c40f", lw=1.6, alpha=0.9)
    G = gb_mm[sc.grasp_indices].mean(axis=0)
    rod_dir = unit(P_R_RETRACTION - G)
    rod_start = G + min(22.0, float(np.linalg.norm(P_R_RETRACTION - G))) * rod_dir
    ax.plot([rod_start[0], G[0]], [rod_start[1], G[1]],
            [rod_start[2], G[2]], color=C_ROD, lw=3.4)
    if ev is not None:
        Fvec = np.asarray(ev.get("F_vec", np.zeros(3)), dtype=float)
        fn = float(np.linalg.norm(Fvec))
        if fn > 1e-6:
            arrow_len = min(18.0, max(3.0, fn * 26.0))
            d = Fvec / fn
            ax.quiver(G[0], G[1], G[2], d[0], d[1], d[2], length=arrow_len,
                      color="#ff9f1c", linewidth=2.2, arrow_length_ratio=0.25)
    tip = pose["tip"]; port = pose["port"]; axis = pose["axis"]
    scope_start = tip - 16.0 * pose["shaft"]
    ax.plot([scope_start[0], tip[0]], [scope_start[1], tip[1]],
            [scope_start[2], tip[2]], color=C_SCOPE, lw=3.4)
    tanv = np.tan(np.deg2rad(FOV_HALF))
    L = 46.0
    for sr, su in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        q = tip + L * (axis + sr * tanv * pose["right"] + su * tanv * pose["up"])
        ax.plot([tip[0], q[0]], [tip[1], q[1]], [tip[2], q[2]], color=C_SCOPE, lw=0.8, alpha=0.35)
    ax.set_xlim(-2, 64); ax.set_ylim(-18, 18); ax.set_zlim(-10, 24)
    ax.set_box_aspect((66, 36, 34))
    ax.view_init(elev=22, azim=-58)
    try:
        ax.set_proj_type("persp", focal_length=0.35)
    except Exception:
        pass
    ax.set_axis_off()
    ax.set_title(title, color="white", fontsize=18, pad=2)
    if kappa_label:
        ax.text2D(0.02, 0.02, kappa_label, transform=ax.transAxes, color="#ffd166", fontsize=13)


def compose_frame(panels, suptitle, trail_curves=None):
    """panels: list of dicts with kind='3d'/'scope', scene, gb, calot, pose, label, trail."""
    fig = plt.figure(figsize=(19.2, 10.8), dpi=100, facecolor=BG)
    if trail_curves is None:
        gs = GridSpec(2, 2, figure=fig, height_ratios=[1.0, 1.0], hspace=0.13, wspace=0.04)
        axes3d = [fig.add_subplot(gs[0, 0], projection="3d"), fig.add_subplot(gs[0, 1], projection="3d")]
        axes_scope = [fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])]
        axes_curve = None
    else:
        gs = GridSpec(3, 2, figure=fig, height_ratios=[1.0, 1.0, 0.33],
                      hspace=0.15, wspace=0.04)
        axes3d = [fig.add_subplot(gs[0, 0], projection="3d"), fig.add_subplot(gs[0, 1], projection="3d")]
        axes_scope = [fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])]
        axes_curve = [fig.add_subplot(gs[2, 0]), fig.add_subplot(gs[2, 1])]
    for idx, p in enumerate(panels):
        ev = p["ev"]
        draw_3d(axes3d[idx], p["scene"], p["gb"], p["calot"], p["pose"], p["trail"],
                f"{p['label']}  |  V={ev['V']:.2f}  cov={ev['cover']:.2f}", p.get("kappa_label", ""), ev=ev)
        img = Image.open(p["scope_path"]).convert("RGB")
        axes_scope[idx].imshow(img)
        axes_scope[idx].axis("off")
        axes_scope[idx].set_title(
            f"30° scope | F={ev['F_r']:.2f} N  ε={ev['eps_max']:.2f}  "
            f"cover={ev['cover']:.2f}  roll={ev['roll_deg']:+.0f}°  {p['ms']:.0f} ms",
            color="white", fontsize=15, pad=4,
        )
    if axes_curve is not None:
        t = np.arange(len(trail_curves["t"])) / FPS
        for ax, key, ylabel in ((axes_curve[0], "F", "F_r (N)"), (axes_curve[1], "V", "V")):
            for label, color in (("B_serial_fair", "#e67e22"), ("C_adaptive_cbf", "#2563eb")):
                ax.plot(t, trail_curves[key][label], color=color, lw=2.2, label=label)
            ax.set_facecolor("#111820")
            ax.tick_params(colors="#cfd8e3", labelsize=9)
            for sp in ax.spines.values():
                sp.set_color("#44505e")
            ax.set_ylabel(ylabel, color="#cfd8e3", fontsize=10)
            ax.grid(alpha=0.2)
        axes_curve[0].legend(loc="upper right", fontsize=8, facecolor="#111820", labelcolor="white")
    fig.suptitle(suptitle, color="white", fontsize=20, y=0.975)
    fig.subplots_adjust(left=0.015, right=0.985, top=0.91, bottom=0.02)
    fig.canvas.draw()
    arr = np.asarray(fig.canvas.buffer_rgba())[:, :, :3].copy()
    plt.close(fig)
    return arr


# ---------------------------------------------------------------------------
# Video output
# ---------------------------------------------------------------------------
def write_outputs(name, frames, title):
    os.makedirs(ANIM, exist_ok=True)
    mp4 = os.path.join(ANIM, f"{name}.mp4")
    gif = os.path.join(ANIM, f"{name}.gif")
    prev = os.path.join(ANIM, f"preview_v7_{name.split('_')[1]}.png")
    gen = imageio_ffmpeg.write_frames(
        mp4, (W, H), fps=FPS, codec="libx264", pix_fmt_in="rgb24",
        pix_fmt_out="yuv420p", quality=7, macro_block_size=1,
        output_params=["-profile:v", "baseline", "-level", "4.0",
                       "-movflags", "+faststart", "-g", "15", "-bf", "0",
                       "-pix_fmt", "yuv420p"],
    )
    gen.send(None)
    for fr in frames:
        gen.send(np.ascontiguousarray(fr, dtype=np.uint8))
    gen.close()
    # Hard compatibility check: any decoder-level error in the MP4 is a failure.
    probe = subprocess.run(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", mp4, "-f", "null", "-"],
        capture_output=True, text=True,
    )
    if probe.returncode != 0 or probe.stderr.strip():
        raise RuntimeError(f"MP4 validation failed for {mp4}: {probe.stderr.strip()}")
    print(f"[mp4-check] {os.path.basename(mp4)} OK (baseline/level4.0/faststart/yuv420p)")
    # GIF at half resolution (keeps the deliverable practical; MP4 is full HD)
    small = [Image.fromarray(fr).resize((W // 2, H // 2), Image.LANCZOS) for fr in frames]
    small[0].save(gif, save_all=True, append_images=small[1:],
                  duration=int(1000 / FPS), loop=0, optimize=True)
    # preview: first / middle / last, 3x640x360 strip
    picks = [frames[0], frames[len(frames) // 2], frames[-1]]
    tiles = [Image.fromarray(p).resize((640, 360), Image.LANCZOS) for p in picks]
    canvas = Image.new("RGB", (1920, 400), (12, 16, 22))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 20)
    except Exception:
        font = ImageFont.load_default()
    draw.text((10, 6), title, fill=(240, 244, 250), font=font)
    for i, (im, lab) in enumerate(zip(tiles, ("first", "middle", "last"))):
        canvas.paste(im, (i * 640, 40))
        draw.text((i * 640 + 8, 42), lab, fill=(255, 225, 120), font=font)
    canvas.save(prev)
    print(f"[video] {mp4}  {gif}  {prev}")
    return mp4, gif, prev


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> int:
    os.makedirs(TMP, exist_ok=True)
    case = gb_case_from_seed("L_low", 1, kappa=1.0, delta=30.0, randomise=True)
    slow = gb_compute_slow(case)
    pose0 = case_pose0(case)
    print("[traj] recording B_fixed / B_serial / C_adaptive ...")
    traj_fixed = record_b_fixed(case, slow, pose0)
    traj_serial = record_b_serial(case, slow, pose0)
    r_ac = run_adaptive(case, slow, model="B2", use_cbf=True, record_trajectory=True)
    traj_ac = r_ac["trajectory"]
    print(f"[traj] fixed={len(traj_fixed)} serial={len(traj_serial)} adaptive={len(traj_ac)}")

    def render_panel(traj, panel_idx, label):
        f = 0
        gb, calot, g, pose, x, ms = sample(traj, f, case["port"], case["delta"])
        set_scene(sc, gb, calot, g)
        ev = sc.evaluate_scope(pose, with_clearance=True)
        path = os.path.join(TMP, f"panel_{panel_idx}.png")
        sc.render_scope_rgb(pose, path, size=760, draw_overlay=True, label_text=label)
        return gb, calot, pose, ev, ms, path

    def frames_for(traj_left, label_left, traj_right, label_right, suptitle, template, curves=False, extra_label=""):
        trails = [[], []]
        Vh = {label_left: [], label_right: []}
        Fh = {label_left: [], label_right: []}
        frames = []
        for f in range(N_FRAMES):
            panels = []
            for idx, (traj, label) in enumerate(((traj_left, label_left), (traj_right, label_right))):
                scn = make_gb_scene(case, slow["best"]["xy_mm"], presettle=True)
                gb, calot, g, pose, x, ms = sample(traj, f, case["port"], case["delta"])
                set_scene(scn, gb, calot, g)
                ev = scn.evaluate_scope(pose, with_clearance=True)
                trails[idx].append(calot.mean(axis=0) * 1000.0)
                if len(trails[idx]) > 36:
                    trails[idx] = trails[idx][-36:]
                path = os.path.join(TMP, f"panel_{idx}.png")
                scn.render_scope_rgb(pose, path, size=760, draw_overlay=True, label_text=f"{label}")
                panels.append({"scene": template, "gb": gb, "calot": calot, "pose": pose,
                               "ev": ev, "label": label, "trail": trails[idx],
                               "ms": ms, "scope_path": path, "kappa_label": extra_label})
                scn.close(); del scn
                Vh[label].append(float(ev["V"]))
                Fh[label].append(float(ev["F_r"]))
            curves_data = None
            if curves:
                curves_data = {"t": np.arange(f + 1), "V": Vh, "F": Fh}
            frames.append(compose_frame(panels, suptitle, trail_curves=curves_data))
            if (f + 1) % 12 == 0:
                print(f"  frame {f+1}/{N_FRAMES}")
        return frames, Vh, Fh

    # Video 1: one independent scene per panel (avoids stale IdentityMapping)
    title1 = "v7.0 | L_low | B_fixed vs C_adaptive_cbf | 3D global + 30° scope"
    tpl1 = make_gb_scene(case, slow["best"]["xy_mm"], presettle=True)
    frames1, V1, F1 = frames_for(traj_fixed, "B_fixed", traj_ac, "C_adaptive_cbf", title1,
                                  template=tpl1, curves=False)
    write_outputs("v7_anim1_gb_fixed_vs_adaptive_L_low", frames1, title1)
    tpl1.close(); del tpl1; gc.collect()

    # Video 2
    title2 = "v7.0 | L_low | B_serial_fair vs C_adaptive_cbf | dual view + Fr(t)/V(t)"
    tpl2 = make_gb_scene(case, slow["best"]["xy_mm"], presettle=True)
    frames2, V2, F2 = frames_for(traj_serial, "B_serial_fair", traj_ac, "C_adaptive_cbf", title2,
                                  template=tpl2, curves=True)
    write_outputs("v7_anim2_gb_serial_vs_adaptive_L_low", frames2, title2)
    tpl2.close(); del tpl2; gc.collect()

    # Video 3: kappa 0 vs 1, same pull trajectory
    traj0 = record_kappa(case, slow, pose0, 0.0)
    traj1 = record_kappa(case, slow, pose0, 1.0)
    case0 = dict(case); case0["kappa"] = 0.0
    case1 = dict(case); case1["kappa"] = 1.0
    tpl0 = make_gb_scene(case0, slow["best"]["xy_mm"], presettle=True)
    tpl1 = make_gb_scene(case1, slow["best"]["xy_mm"], presettle=True)
    title3 = "v7.0 | GB bidirectional fascia | kappa=0 vs kappa=1 | same pull trajectory"
    trails = [[], []]
    frames3 = []
    V3 = {"kappa=0 (no fascia)": [], "kappa=1 (coupled)": []}
    F3 = {"kappa=0 (no fascia)": [], "kappa=1 (coupled)": []}
    drag3 = {"kappa=0 (no fascia)": [], "kappa=1 (coupled)": []}
    for f in range(N_FRAMES):
        panels = []
        for idx, (traj, case_k, tpl, label, klab) in enumerate((
            (traj0, case0, tpl0, "kappa=0 (no fascia)", "left: ducts fixed"),
            (traj1, case1, tpl1, "kappa=1 (coupled)", "right: ducts dragged/rolled"),
        )):
            scn = make_gb_scene(case_k, slow["best"]["xy_mm"], presettle=True)
            gb, calot, g, pose, x, ms = sample(traj, f, case["port"], case["delta"])
            set_scene(scn, gb, calot, g)
            ev = scn.evaluate_scope(pose, with_clearance=True)
            V3[label].append(float(ev["V"]))
            F3[label].append(float(ev["F_r"]))
            drag3[label].append(float(ev["roi_drag_mm"]))
            trails[idx].append(calot.mean(axis=0) * 1000.0)
            if len(trails[idx]) > 40:
                trails[idx] = trails[idx][-40:]
            path = os.path.join(TMP, f"panel_k{idx}.png")
            scn.render_scope_rgb(pose, path, size=760, draw_overlay=True, label_text=label)
            panels.append({"scene": tpl, "gb": gb, "calot": calot, "pose": pose,
                           "ev": ev, "label": label, "trail": trails[idx],
                           "ms": ms, "scope_path": path, "kappa_label": klab})
            scn.close(); del scn
        frames3.append(compose_frame(panels, title3, trail_curves=None))
        if (f + 1) % 12 == 0:
            print(f"  kappa frame {f+1}/{N_FRAMES}")
    write_outputs("v7_anim3_gb_kappa0_vs_kappa1", frames3, title3)
    tpl0.close(); tpl1.close()
    write_json(os.path.join(HERE, "results", "v7_animation_series.json"), {
        "generated": __import__("time").strftime("%Y-%m-%d %H:%M:%S"),
        "fps": FPS, "frames": N_FRAMES,
        "anim1_V": V1, "anim1_F": F1,
        "anim2_V": V2, "anim2_F": F2,
        "anim3_V": V3, "anim3_F": F3, "anim3_drag": drag3,
    })
    shutil.rmtree(TMP, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
