# -*- coding: utf-8 -*-
"""v6.2 PPT animations: synchronized 3-D scene + true endoscopic projection.

Inputs are the recorded trajectories (sim/results/e62_v62_trajectory.json)
and the live v6.2 model.  Every frame re-evaluates the true 3-D fold, the
ray/triangle occlusion and the metric at the interpolated state, so numbers,
occlusion and the status lamp are not decorative.

Outputs (figures/animations/)
------------------------------
anim1_fixed_vs_pareto.{mp4,gif}   + preview_anim1_fixed_vs_pareto.png
anim2_serial_vs_pareto.{mp4,gif}  + preview_anim2_serial_vs_pareto.png
anim3_grasp_and_roll.{mp4,gif}    + preview_anim3_grasp_and_roll.png

Run:  python -X utf8 sim/make_ppt_animations_v62.py
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

# 32 render workers, one BLAS thread each: without this OpenBLAS tries to
# spawn 32 x 32 threads and the container runs out of address space.
for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
           "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.patches import Circle, Rectangle, FancyArrowPatch
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES = os.path.join(HERE, "results")
OUT = os.path.join(ROOT, "figures", "animations")
sys.path.insert(0, HERE)

import scene_v62 as s62
import metrics_v5 as m
import tissue_3d_v62 as tis
import controller_v62 as ctrl

FPS = 15
W_PX, H_PX = 1280, 720
DPI = 100
W_IN, H_IN = W_PX / DPI, H_PX / DPI
NSUB = 16                # interpolated frames between recorded control steps
HOLD = 0.45              # seconds of dwell on the final frame

INK = "#111827"
SUB = "#4b5563"
GREY = "#6b7280"
NAVY = "#24547f"
RED = "#b23a3a"
GREEN = "#2f7d57"
ORANGE = "#c96a15"
TEAL = "#0f766e"
TISSUE = "#d9a15b"
TISSUE_EDGE = "#9a6428"
BED = "#eadfc4"

_FONT = r"C:\Windows\Fonts\msyh.ttc"
_FONT_B = r"C:\Windows\Fonts\msyhbd.ttc"
FONT = (fm.FontProperties(fname=_FONT) if os.path.exists(_FONT)
        else fm.FontProperties(family="DejaVu Sans"))
FONT_B = (fm.FontProperties(fname=_FONT_B) if os.path.exists(_FONT_B) else FONT)

plt.rcParams.update({"axes.unicode_minus": False, "font.size": 10,
                     "savefig.facecolor": "white", "figure.facecolor": "white",
                     "axes.facecolor": "white"})


def fp(bold=False):
    return FONT_B if bold else FONT


def text(ax, x, y, s, size=10, color=INK, bold=False, ha="left",
         va="baseline", **kw):
    return ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va,
                   fontproperties=fp(bold), **kw)


def load(name):
    with open(os.path.join(RES, name), encoding="utf-8") as fh:
        return json.load(fh)


# --------------------------------------------------------------- state eval
def evaluate_state(port, gidx, x):
    x = ctrl.project(np.asarray(x, float))
    e = ctrl.evaluate(port, gidx, x)
    return x, e


def lerp_x(a, b, t):
    """Smoothstep interpolation; psi/rho/lat/yaw/beta/az/s/roll all linear."""
    t = float(np.clip(t, 0.0, 1.0))
    t = t * t * (3.0 - 2.0 * t)
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    return a + t * (b - a)


STEP_SEC = 0.48          # wall-clock time per control step (all policies)
DISPLAY_STEPS = 13       # common 13-step / 6-deg window for both clips


def clock_states(rows, n_frames, step_sec=STEP_SEC, fps=FPS):
    """Map a recorded policy onto the shared presentation clock.

    The clip always shows exactly DISPLAY_STEPS control periods, so a policy
    that reaches its final state earlier is held there while the other arm
    keeps pulling.  Interpolating the recorded states keeps the motion smooth;
    no extra physics is introduced, and every printed metric is re-evaluated
    on the true v6.2 model.
    """
    xs = [np.asarray(r["x"], float) for r in rows]
    if len(xs) == 1:
        return [xs[0]] * n_frames, [0.0] * n_frames
    last = len(xs) - 1
    out, steps = [], []
    for f in range(n_frames):
        sf = min(f / max(step_sec * fps, 1e-9), float(last))
        j = min(int(np.floor(sf)), last - 1)
        out.append(lerp_x(xs[j], xs[j + 1], sf - j))
        steps.append(sf)
    return out, steps


def densify(rows, n_frames):
    """Resample two recorded trajectories onto a COMMON frame count.

    B_serial has 28 control steps while C_pareto finishes in 4.  Concatenating
    both at a fixed frames-per-step would either make the clip 23 s long or
    rush the short one.  Resampling in arclength along each recorded sequence
    puts both policies on the same presentation clock, which is what a
    side-by-side comparison needs; the underlying states are still the
    recorded ones and every frame is re-evaluated on the true model.
    """
    xs = [np.asarray(r["x"], float) for r in rows]
    if len(xs) == 1:
        return [xs[0]] * n_frames
    seg_len = [np.linalg.norm(xs[i + 1] - xs[i]) for i in range(len(xs) - 1)]
    total = float(np.sum(seg_len))
    if total < 1e-12:
        return [xs[0]] * n_frames
    cum = np.concatenate([[0.0], np.cumsum(seg_len)]) / total
    targets = np.linspace(0.0, 1.0, n_frames)
    out = []
    for t in targets:
        j = int(np.clip(np.searchsorted(cum, t) - 1, 0, len(xs) - 2))
        span = max(cum[j + 1] - cum[j], 1e-12)
        local = (t - cum[j]) / span
        out.append(lerp_x(xs[j], xs[j + 1], local))
    return out


# ---------------------------------------------------------------- 3-D panel
def setup3d(ax):
    ax.set_xlim(-8, 232)
    ax.set_ylim(-42, 68)
    ax.set_zlim(-14, 132)
    ax.set_box_aspect((2.00, 0.95, 0.95))
    ax.view_init(elev=18, azim=-78)
    ax.set_xlabel("x", fontsize=7.0, labelpad=-8, fontproperties=FONT)
    ax.set_ylabel("y", fontsize=7.0, labelpad=-8, fontproperties=FONT)
    ax.set_zlabel("z", fontsize=7.0, labelpad=-10, fontproperties=FONT)
    ax.tick_params(labelsize=6.2, pad=-2)
    ax.grid(alpha=0.06)
    for pane in (ax.xaxis, ax.yaxis, ax.zaxis):
        pane.pane.set_facecolor("white")
        pane.pane.set_edgecolor("#e5e7eb")


def cone3d(ax, C, axis, dist, half_deg, color=NAVY, alpha=0.09, n=36):
    axis = np.asarray(axis, float)
    axis = axis / max(np.linalg.norm(axis), 1e-9)
    a = (np.array([0.0, 1.0, 0.0]) if abs(axis[1]) < 0.9
         else np.array([1.0, 0.0, 0.0]))
    a = np.cross(axis, a)
    a /= np.linalg.norm(a)
    b = np.cross(axis, a)
    t = np.linspace(0.0, 2.0 * np.pi, n)
    S, T = np.meshgrid(np.linspace(0.0, 1.0, 2), t)
    R = dist * S * np.tan(np.deg2rad(half_deg))
    X = C[0] + dist * S * axis[0] + R * (np.cos(T) * a[0] + np.sin(T) * b[0])
    Y = C[1] + dist * S * axis[1] + R * (np.cos(T) * a[1] + np.sin(T) * b[1])
    Z = C[2] + dist * S * axis[2] + R * (np.cos(T) * a[2] + np.sin(T) * b[2])
    ax.plot_surface(X, Y, Z, color=color, alpha=alpha, linewidth=0,
                    shade=False, rcount=2, ccount=n)


def draw_3d(ax, x, e, trail, title, subtitle, port):
    ax.clear()
    setup3d(ax)
    st = e["strain"]
    f = tis.model()
    P3 = st.P.reshape(f.nx, f.ny, 3)
    # bed
    bx = np.linspace(-6.0, 64.0, 9)
    by = np.linspace(-32.0, 32.0, 9)
    BX, BY = np.meshgrid(bx, by)
    BZ = np.full_like(BX, -8.0)
    ax.plot_surface(BX, BY, BZ, color=BED, alpha=0.45, linewidth=0.3,
                    edgecolor="#cbb894", rstride=1, cstride=1, shade=False)
    # flap
    ax.plot_surface(P3[:, :, 0], P3[:, :, 1], P3[:, :, 2], color=TISSUE,
                    alpha=0.42, edgecolor=TISSUE_EDGE, linewidth=0.3,
                    rstride=2, cstride=2, shade=True)
    ax.plot(P3[0, :, 0], P3[0, :, 1], P3[0, :, 2], color="#5b3b00", lw=3.0)
    ax.plot(P3[-1, :, 0], P3[-1, :, 1], P3[-1, :, 2], color="#7a4a12", lw=1.4)
    # ROI samples: visible vs hidden
    pos = np.asarray(e["bed"]["P"], float)
    occ = s62.occluded(e["tip"], pos, st.P, tri=st.P[f.tris])
    ax.scatter(pos[occ, 0], pos[occ, 1], pos[occ, 2], s=7, color="#9ca3af",
               alpha=0.75, depthshade=False)
    ax.scatter(pos[~occ, 0], pos[~occ, 1], pos[~occ, 2], s=13, color=GREEN,
               edgecolors="white", linewidths=0.25, depthshade=False)
    if len(trail) > 1:
        tr = np.asarray(trail, float)
        ax.plot(tr[:, 0], tr[:, 1], tr[:, 2], color=RED, lw=1.5, alpha=0.75,
                ls="-")
    T = np.asarray(e["target"], float)
    nO = np.asarray(e["normal"], float)
    ax.scatter([T[0]], [T[1]], [T[2]], marker="*", s=210, color=RED,
               edgecolors="white", linewidths=0.6, depthshade=False)
    ax.quiver(T[0], T[1], T[2], 20 * nO[0], 20 * nO[1], 20 * nO[2],
              color=INK, lw=1.4, arrow_length_ratio=0.28)
    ax.text(T[0], T[1], T[2] + 15, "O", fontsize=9, color=RED,
            fontproperties=FONT_B)
    # scope
    C = np.asarray(e["tip"], float)
    u = np.asarray(e["shaft"], float)
    n = np.asarray(e["axis"], float)
    ax.plot([port[0], C[0]], [port[1], C[1]], [port[2], C[2]], color=NAVY,
            lw=3.4, solid_capstyle="round")
    ax.quiver(C[0], C[1], C[2], 38 * n[0], 38 * n[1], 38 * n[2], color=RED,
              lw=1.9, arrow_length_ratio=0.24)
    cone3d(ax, C, n, 70, s62.FOV_HALF)
    ax.scatter([port[0]], [port[1]], [port[2]], marker="s", s=44, color=TEAL,
               depthshade=False)
    # retraction rod
    G = np.asarray(st.P[int(e["gidx"])], float)
    PR = np.asarray(s62.P_R, float)
    ax.plot([PR[0], G[0]], [PR[1], G[1]], [PR[2], G[2]], color=ORANGE, lw=2.2)
    ax.scatter([G[0]], [G[1]], [G[2]], marker="o", s=26, facecolor="white",
               edgecolor=ORANGE, linewidths=1.3, depthshade=False)
    # grasp force vector
    fv = np.clip(e["F_r"] / max(tis.F_MAX_N, 1e-9), 0.0, 1.4)
    if e["F_r"] > 0.02:
        d = (G - PR)
        d = d / max(np.linalg.norm(d), 1e-9)
        ax.quiver(G[0], G[1], G[2], 34 * fv * d[0], 34 * fv * d[1],
                  34 * fv * d[2], color=ORANGE, lw=2.0,
                  arrow_length_ratio=0.3)
    ax.text2D(0.015, 0.925, title, transform=ax.transAxes,
              fontproperties=FONT_B, fontsize=9.4, color=INK,
              ha="left", va="top")
    ax.text2D(0.015, 0.010, subtitle.replace(" | ", "\n"),
              transform=ax.transAxes, fontsize=7.2, color=SUB,
              fontproperties=FONT, va="bottom", linespacing=1.25)


# ------------------------------------------------------------ endoscope panel
def image_frame(e, derotate=True):
    n = np.asarray(e["axis"], float)
    if derotate:
        head = m.derotated_head(n, e["mech_roll"])
    else:
        head = float(e["mech_roll"])
    right, up = m.camera_frame(n, e["mech_roll"], camera_roll=head)
    return right, up, head


def project(e, P, right, up):
    n = np.asarray(e["axis"], float)
    d = np.asarray(P, float) - np.asarray(e["tip"], float)
    z = d @ n
    zs = np.maximum(z, 3.0)
    tanf = np.tan(np.deg2rad(s62.FOV_HALF))
    return (d @ right) / zs / tanf, (d @ up) / zs / tanf, z


def raster_endoscope(e, size=560):
    """Z-buffered first-person render of the flap over the fascia bed.

    Overlaying translucent polygons cannot express occlusion: the flap and the
    bed are both semi-transparent patches, so the result reads as a flat card.
    Here every flap triangle is rasterised into an image-space depth buffer
    with the nearest triangle winning, which is exactly what the laparoscope
    sees.  Cost is ~10 ms at 560 px because the test is vectorised per
    triangle's bounding box.
    """
    right, up, head = image_frame(e, True)
    n = np.asarray(e["axis"], float)
    C = np.asarray(e["tip"], float)
    tanf = np.tan(np.deg2rad(s62.FOV_HALF))
    st = e["strain"]
    f = tis.model()
    P3 = st.P.reshape(f.nx, f.ny, 3)

    def to_px(P):
        d = np.asarray(P, float) - C
        z = d @ n
        zs = np.maximum(z, 1e-6)
        u = (d @ right) / zs / tanf
        v = (d @ up) / zs / tanf
        px = (u + 1.0) * 0.5 * size
        py = (1.0 - v) * 0.5 * size
        return px, py, z

    img = np.zeros((size, size, 3), float)
    yy, xx = np.mgrid[0:size, 0:size]
    rr = np.hypot((xx - size / 2) / (size / 2), (yy - size / 2) / (size / 2))
    img[..., 0] = 0.16 + 0.10 * (1.0 - np.clip(rr, 0.0, 1.0))
    img[..., 1] = 0.14 + 0.08 * (1.0 - np.clip(rr, 0.0, 1.0))
    img[..., 2] = 0.12 + 0.08 * (1.0 - np.clip(rr, 0.0, 1.0))
    zbuf = np.full((size, size), np.inf)

    def paint(tris, col_fn):
        px, py, pz = to_px(tris)
        v0 = tris[:, 1] - tris[:, 0]
        v1 = tris[:, 2] - tris[:, 0]
        nrm = np.cross(v0, v1)
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-9)[:, None]
        cols = col_fn(nrm)
        for k in range(len(tris)):
            x0, y0, z0 = px[k], py[k], pz[k]
            if (z0 <= 1.0).any():
                continue
            xmin = max(int(np.floor(x0.min())), 0)
            xmax = min(int(np.ceil(x0.max())) + 1, size)
            ymin = max(int(np.floor(y0.min())), 0)
            ymax = min(int(np.ceil(y0.max())) + 1, size)
            if xmax <= xmin or ymax <= ymin:
                continue
            xs = np.arange(xmin, xmax) + 0.5
            ys = np.arange(ymin, ymax) + 0.5
            X, Y = np.meshgrid(xs, ys)
            det = ((y0[1] - y0[2]) * (x0[0] - x0[2])
                   + (x0[2] - x0[1]) * (y0[0] - y0[2]))
            if abs(det) < 1e-9:
                continue
            w0 = ((y0[1] - y0[2]) * (X - x0[2])
                  + (x0[2] - x0[1]) * (Y - y0[2])) / det
            w1 = ((y0[2] - y0[0]) * (X - x0[2])
                  + (x0[0] - x0[2]) * (Y - y0[2])) / det
            w2 = 1.0 - w0 - w1
            inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not inside.any():
                continue
            zz = w0 * z0[0] + w1 * z0[1] + w2 * z0[2]
            sub = zbuf[ymin:ymax, xmin:xmax]
            better = inside & (zz < sub)
            if not better.any():
                continue
            sub[better] = zz[better]
            img[ymin:ymax, xmin:xmax][better] = cols[k]

    # bed first (deep), then the flap wins wherever it is in front
    bed = np.asarray(e["bed"]["P"], float)
    nb = int(round(np.sqrt(len(bed))))
    if nb >= 3:
        BQ = bed.reshape(nb, nb, 3)
        bv0 = BQ[:-1, :-1].reshape(-1, 3)
        bv1 = BQ[1:, :-1].reshape(-1, 3)
        bv2 = BQ[1:, 1:].reshape(-1, 3)
        bv3 = BQ[:-1, 1:].reshape(-1, 3)
        bt = np.concatenate([np.stack([bv0, bv1, bv2], 1),
                             np.stack([bv0, bv2, bv3], 1)], 0)
        paint(bt, lambda nrm: (0.88 + 0.12 * np.abs(nrm[:, 2]))[:, None]
              * np.array([[0.99, 0.93, 0.82]]))
    ft = P3.reshape(-1, 3)[f.tris]
    paint(ft, lambda nrm: (0.62 + 0.38 * np.abs(nrm[:, 2]))[:, None]
          * np.array([[0.93, 0.73, 0.46]]))
    return img, (right, up)


def draw_endo(ax, e, title, derotate=True, zoom=1.0):
    ax.clear()
    ax.set_xlim(-1.15, 1.15)
    ax.set_ylim(-1.46, 1.40)
    ax.set_aspect("equal")
    ax.axis("off")
    img, _ = raster_endoscope(e, size=640)
    # Mesh grid on the flap so the fold curvature is visible in the inset.
    _grid = tis.model()
    _P3 = e["strain"].P.reshape(_grid.nx, _grid.ny, 3)
    _r, _u, _h = image_frame(e, derotate)
    for _i in range(0, _grid.nx, 4):
        _gu, _gv, _gz = project(e, _P3[_i, :, :], _r, _u)
        _ln, = ax.plot(_gu, _gv, color="#8a5a1c", lw=0.55, alpha=0.55,
                       zorder=3)
        _ln.set_clip_path(Circle((0, 0), 0.985, transform=ax.transData))
    for _j in range(0, _grid.ny, 4):
        _gu, _gv, _gz = project(e, _P3[:, _j, :], _r, _u)
        _ln, = ax.plot(_gu, _gv, color="#8a5a1c", lw=0.55, alpha=0.55,
                       zorder=3)
        _ln.set_clip_path(Circle((0, 0), 0.985, transform=ax.transData))
    # Keep the panel bright and medical rather than a dark tunnel: compress
    # the range upward while preserving shading contrast.
    img = np.clip(img * 0.42 + 0.62, 0.0, 1.0)
    ax.imshow(img, extent=(-1.0, 1.0, -1.0, 1.0), interpolation="bilinear",
              zorder=0.4, origin="upper")
    right, up, head = image_frame(e, derotate)
    st = e["strain"]
    f = tis.model()
    P3 = st.P.reshape(f.nx, f.ny, 3)
    clip = Circle((0, 0), 0.985, transform=ax.transData)
    # free edge outline so the fold direction reads at a glance
    ue, ve, ze = project(e, P3[-1, :, :], right, up)
    line, = ax.plot(ue * zoom, ve * zoom, color="#6b3f10", lw=1.4, zorder=3)
    line.set_clip_path(clip)
    # ROI
    pos = np.asarray(e["bed"]["P"], float)
    u, v, z = project(e, pos, right, up)
    occ = s62.occluded(e["tip"], pos, st.P, tri=st.P[f.tris])
    # "usable" is not the same as "unoccluded": a ray can be clear and still
    # hit the surface too obliquely (theta > 65 deg).  Show the three states
    # separately so the failure mode is readable instead of hidden.
    dirs = pos - np.asarray(e["tip"], float)
    dirs /= np.maximum(np.linalg.norm(dirs, axis=1), 1e-9)[:, None]
    nrm = np.tile(np.asarray(e["normal"], float), (len(pos), 1))
    theta = np.degrees(np.arccos(np.clip((-dirs * nrm).sum(1), -1, 1)))
    inc_bad = theta > s62.THETA_MAX
    inb = (u * u + v * v) <= 1.0
    good = inb & ~occ & (z > 2.0)
    h1 = ax.scatter(u[inb & ~good] * zoom, v[inb & ~good] * zoom, s=15,
                    color="#6b7280", alpha=0.85, edgecolors="#4b5563",
                    linewidths=0.3, zorder=4)
    h1.set_clip_path(clip)
    bad_inc = good & inc_bad
    h3 = ax.scatter(u[bad_inc] * zoom, v[bad_inc] * zoom, s=24,
                    color=ORANGE, edgecolors="white", linewidths=0.4,
                    zorder=5)
    h3.set_clip_path(clip)
    h2 = ax.scatter(u[good & ~inc_bad] * zoom, v[good & ~inc_bad] * zoom, s=22, color=GREEN,
                    edgecolors="white", linewidths=0.35, zorder=5)
    h2.set_clip_path(clip)
    # target star + axis line (roll indicator)
    T = np.asarray(e["target"], float)
    ut, vt, zt = project(e, T[None, :], right, up)
    ut, vt = float(ut[0]) * zoom, float(vt[0]) * zoom
    ax.scatter([ut], [vt], marker="*", s=170, color=RED, edgecolors="white",
               linewidths=0.7, zorder=7)
    ax.add_patch(Circle((ut, vt), 0.075, fill=False, edgecolor="white",
                        lw=2.0, zorder=7))
    tan = np.asarray(e["tangent"], float)
    ua, va, _ = project(e, (T + 9.0 * tan)[None, :], right, up)
    ua, va = float(ua[0]) * zoom, float(va[0]) * zoom
    ax.plot([ut, ua], [vt, va], color=RED, lw=1.7, zorder=6)
    # 55 % safe box
    ax.add_patch(Rectangle((-0.55, -0.55), 1.1, 1.1, fill=False,
                           edgecolor="#ffffff", lw=1.4, ls="--", alpha=0.95,
                           zorder=8))
    # horizon line
    ax.plot([-0.86, 0.86], [0.0, 0.0], color="#0ea5e9", lw=1.0, ls=":",
            alpha=0.85, zorder=8)
    ax.annotate("", xy=(0.86, 0.10), xytext=(0.86, 0.0),
                arrowprops=dict(arrowstyle="-|>", color="#0ea5e9", lw=1.1),
                zorder=8)
    ax.add_patch(Circle((0, 0), 1.0, fill=False, edgecolor="#0b1117",
                        lw=2.2, zorder=12))
    # Title and read-out live on their own line above the circle; the legend
    # and the status badge live on their own line below it.  Nothing overlaps
    # the optical disk or the panel heading.
    ax.text(0.0, 1.175, title, fontsize=9.0, color=INK,
            fontproperties=FONT_B, ha="center", va="bottom", zorder=10)
    theta_txt = ("θ %.1f°" % e["theta"]) if e["theta"] is not None else "θ n/a"
    readout = ("%s  |  视距 %.1f mm  |  暴露 %.2f"
               % (theta_txt, e["depth"], e["cover"]))
    ax.text(0.0, 1.020, readout, fontsize=7.5,
            color=SUB if e["usable_hard"] else RED,
            fontproperties=FONT, ha="center", va="bottom", zorder=10)
    # Legend on its own line just under the disk; the status badge on a
    # second, centred line below it.  They can never cover each other, and the
    # legend is short enough that "灰=遮挡" is never clipped at the right edge.
    ax.text(0.0, -1.105,
            "● 绿=有效可见   ● 橙=入射角>65°   ● 灰=遮挡",
            fontsize=6.8, color="#374151", fontproperties=FONT,
            ha="center", va="top", zorder=10)
    ok = bool(e["usable_hard"])
    lamp = GREEN if ok else RED
    ax.text(0.0, -1.315, "已达标" if ok else "未达标", fontsize=8.2,
            color="white", fontproperties=FONT_B, ha="center", va="center",
            zorder=11,
            bbox=dict(boxstyle="round,pad=0.22", fc=lamp, ec="none"))


def draw_gauges(ax, ea, eb, label_a, label_b):
    """Paired red/green bars with a dedicated left-hand label column.

    The legend sits outside, directly above the axes (the axes-title slot).
    Each metric name lives in its own left gutter and is right-aligned, so no
    text ever sits on a bar.  The red and green bars of one metric are split
    far enough vertically that their numeric values cannot touch, and the four
    metric groups keep a wide inter-group gap.
    """
    ax.clear()
    ax.axis("off")
    rows = [
        ("组织拉力 F_r", ea["F_r"], eb["F_r"], tis.F_MAX_N, "%.3f N"),
        ("戳卡负荷 L_trocar", ea["L_trocar"], eb["L_trocar"], 30.0, "%.1f"),
        ("居中误差 1-ctr", 1.0 - ea["ctr"], 1.0 - eb["ctr"], 1.0, "%.3f"),
        ("暴露率 cover", ea["cover"], eb["cover"], 1.0, "%.3f"),
    ]
    label_x = 0.300          # right edge of the dedicated name column
    bar_x, bar_w = 0.330, 0.380
    value_x = 0.725
    # Legend: outside the axes, above the bar area (axes-title position).
    ax.text(0.0, 1.045, "红 = " + label_a + "     绿 = " + label_b,
            fontsize=8.6, color=SUB, fontproperties=FONT,
            va="bottom", ha="left", transform=ax.transAxes, clip_on=False)

    centers = (0.865, 0.635, 0.405, 0.175)
    half_gap = 0.068         # red above, green below the group centre
    bar_h = 0.030
    for (name, va, vb, vmax, fmt), cy in zip(rows, centers):
        ax.text(label_x, cy, name, fontsize=8.4, color=SUB,
                fontproperties=FONT, va="center", ha="right",
                transform=ax.transAxes)
        for off, v, col in ((half_gap, va, RED), (-half_gap, vb, GREEN)):
            frac = float(np.clip(v / max(vmax, 1e-9), 0.0, 1.0))
            ax.add_patch(Rectangle((bar_x, cy + off - bar_h / 2.0), bar_w,
                                   bar_h, transform=ax.transAxes,
                                   facecolor="#e8eaed", edgecolor="none"))
            ax.add_patch(Rectangle((bar_x, cy + off - bar_h / 2.0),
                                   bar_w * frac, bar_h,
                                   transform=ax.transAxes, facecolor=col,
                                   edgecolor="none"))
            ax.text(value_x, cy + off, fmt % v, fontsize=7.6, color=col,
                    fontproperties=FONT_B, va="center", ha="left",
                    transform=ax.transAxes)


# ------------------------------------------------------------------- layout
def make_figure(header, sub):
    fig = plt.figure(figsize=(W_IN, H_IN), dpi=DPI)
    fig.patch.set_facecolor("white")
    # 16:9 storyboard: 3-D pose | live endoscope disk | facing 3-D pose |
    # live endoscope disk, with the paired gauges and the shared-clock curve
    # in a clean bottom strip.  Explicit rectangles avoid the grid-spec
    # rounding that used to shrink the 3-D axes.
    ax3a = fig.add_axes([0.002, 0.300, 0.276, 0.585], projection="3d")
    axea = fig.add_axes([0.318, 0.276, 0.182, 0.460])
    ax3b = fig.add_axes([0.478, 0.300, 0.276, 0.585], projection="3d")
    axeb = fig.add_axes([0.784, 0.276, 0.182, 0.460])
    axg = fig.add_axes([0.018, 0.010, 0.470, 0.222])
    axc = fig.add_axes([0.535, 0.060, 0.440, 0.175])
    fig.text(0.5, 0.986, header, ha="center", va="top", fontsize=15.0,
             color=INK, fontproperties=FONT_B)
    import textwrap
    sub_wrapped = "\n".join(textwrap.wrap(sub, width=96))
    fig.text(0.5, 0.936, sub_wrapped, ha="center", va="top", fontsize=8.4,
             color=SUB, fontproperties=FONT, linespacing=1.30)
    return fig, ax3a, axea, ax3b, axeb, axg, axc


def draw_curve(ax, a_vals, b_vals, step_a, step_b, la, lb, ylab):
    ax.clear()
    n = max(len(a_vals), len(b_vals))
    # The x-axis is the shared control clock: one control step lasts
    # STEP_SEC*FPS rendered frames for every policy.
    xa = np.arange(len(a_vals)) / max(STEP_SEC * FPS, 1e-9)
    xb = np.arange(len(b_vals)) / max(STEP_SEC * FPS, 1e-9)
    ax.plot(xa, a_vals, color=RED, lw=2.2, marker="o", ms=3.4, label=la)
    ax.plot(xb, b_vals, color=GREEN, lw=2.4, marker="s", ms=3.4, label=lb)
    ax.axhline(0.90, color=NAVY, ls="--", lw=1.1)
    ax.axvline(step_a, color=RED, lw=1.0, ls=":", alpha=0.8)
    ax.axvline(step_b, color=GREEN, lw=1.0, ls=":", alpha=0.8)
    xmax = max(4.0, max(xa[-1] if len(xa) else 0, xb[-1] if len(xb) else 0))
    ax.set_xlim(0, xmax)
    ax.set_ylim(-0.02, 1.06)
    ax.set_xlabel("shared control clock (step)", fontproperties=FONT, fontsize=8.2)
    ax.set_ylabel(ylab, fontproperties=FONT, fontsize=8.6)
    ax.grid(alpha=0.2)
    ax.legend(prop=FONT, fontsize=8.4, loc="lower right", ncol=2, frameon=True)
    ax.tick_params(labelsize=7.6)
    ax.set_title("V(step)：两策略共用 0.48 s/步 时钟，虚线为 0.90 达标线",
                 fontproperties=FONT, fontsize=8.8, color=SUB, pad=3)


# ------------------------------------------------------------------- export
def ffmpeg_exe():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return shutil.which("ffmpeg")


def write_mp4(frames, path, fps=FPS):
    exe = ffmpeg_exe()
    if exe is None:
        raise RuntimeError("ffmpeg not available")
    with tempfile.TemporaryDirectory(prefix="v62_anim_") as td:
        for i, im in enumerate(frames):
            Image.fromarray(im).save(os.path.join(td, "%05d.png" % i))
        cmd = [exe, "-y", "-hide_banner", "-loglevel", "error",
               "-framerate", str(fps), "-i", os.path.join(td, "%05d.png"),
               "-c:v", "libx264", "-preset", "medium", "-crf", "18",
               "-pix_fmt", "yuv420p", "-movflags", "+faststart", path]
        subprocess.run(cmd, check=True)
    return path


def mp4_to_gif(mp4, path, max_w=960, fps=FPS):
    exe = ffmpeg_exe()
    vf = ("fps=%d,scale=%d:-1:flags=lanczos,split[s0][s1];"
          "[s0]palettegen=max_colors=256:stats_mode=diff[p];"
          "[s1][p]paletteuse=dither=sierra2_4a" % (fps, max_w))
    subprocess.run([exe, "-y", "-hide_banner", "-loglevel", "error",
                    "-i", mp4, "-vf", vf, "-loop", "0", path], check=True)
    return path


def preview(frames, path, labels):
    idx = [0, len(frames) // 2, len(frames) - 1]
    tiles = [Image.fromarray(frames[i]).resize((960, 540), Image.LANCZOS)
             for i in idx]
    H = 540 + 36
    out = Image.new("RGB", (960, H * 3), "white")
    dr = ImageDraw.Draw(out)
    try:
        lf = ImageFont.truetype(_FONT_B, 20)
    except Exception:
        lf = ImageFont.load_default()
    for r, (im, lab) in enumerate(zip(tiles, labels)):
        out.paste(im, (0, r * H + 36))
        dr.text((12, r * H + 8), lab, fill=INK, font=lf)
    tmp = path + ".tmp.png"
    out.save(tmp, format="PNG")
    os.replace(tmp, path)
    return path


def fig_array(fig):
    fig.canvas.draw()
    w, h = fig.canvas.get_width_height()
    return np.asarray(fig.canvas.buffer_rgba()).reshape(h, w, 4)[..., :3].copy()


def _row_gidx(rows, fallback):
    for r in rows:
        if "gidx" in r:
            return int(r["gidx"])
    return int(fallback)


_RK = {}


def _draw_frame(i):
    """Draw one frame from the pre-evaluated state tuple (worker process)."""
    xa, ea, xb, eb, ntrail, sa_step, sb_step = _RK["states"][i]
    fig, ax3a, axea, ax3b, axeb, axg, axc = make_figure(
        _RK["header"], _RK["sub"])
    ta = _RK["trail_a"][:ntrail]
    tb = _RK["trail_b"][:ntrail]
    sa = ("step %.1f | psi %.1f | F %.3f N | theta %s"
          % (sa_step, ea["psi"], ea["F_r"],
             "%.1f" % ea["theta"] if ea["theta"] is not None else "n/a"))
    sb = ("step %.1f | psi %.1f | F %.3f N | theta %s"
          % (sb_step, eb["psi"], eb["F_r"],
             "%.1f" % eb["theta"] if eb["theta"] is not None else "n/a"))
    draw_3d(ax3a, xa, ea, ta, "(a) " + _RK["label_a"], sa, _RK["port"])
    draw_endo(axea, ea, "内窥镜视野 · " + _RK["label_a"], derotate=_RK["endo_derot"])
    draw_3d(ax3b, xb, eb, tb, "(b) " + _RK["label_b"], sb, _RK["port"])
    draw_endo(axeb, eb, "内窥镜视野 · " + _RK["label_b"],
              derotate=_RK["endo_derot"])
    draw_gauges(axg, ea, eb, _RK["label_a"], _RK["label_b"])
    draw_curve(axc, _RK["v_a"][:i + 1], _RK["v_b"][:i + 1], sa_step,
               sb_step, _RK["label_a"], _RK["label_b"], "V")
    arr = fig_array(fig)
    plt.close(fig)
    return arr


def _init_render(payload):
    _RK.clear()
    _RK.update(payload)


def _build_payload(header, sub, port_name, gidx_a, gidx_b, label_a, label_b,
                   endo_derot, rows_a, rows_b, n_body):
    port = np.asarray(s62.PORTS[port_name][0], float)
    xs_a, st_a = clock_states(rows_a, n_body)
    xs_b, st_b = clock_states(rows_b, n_body)
    states, trail_a, trail_b, v_a, v_b = [], [], [], [], []
    for i in range(n_body):
        xa, ea = evaluate_state(port, gidx_a, xs_a[i])
        xb, eb = evaluate_state(port, gidx_b, xs_b[i])
        ea["gidx"] = gidx_a
        eb["gidx"] = gidx_b
        v_a.append(float(ea["V"]))
        v_b.append(float(eb["V"]))
        trail_a.append(np.asarray(ea["target"], float))
        trail_b.append(np.asarray(eb["target"], float))
        states.append((xa, ea, xb, eb, i + 1, st_a[i], st_b[i]))
    return dict(header=header, sub=sub, port=port, gidx_a=gidx_a,
                gidx_b=gidx_b, label_a=label_a, label_b=label_b,
                endo_derot=endo_derot, states=states, trail_a=trail_a,
                trail_b=trail_b, v_a=v_a, v_b=v_b, n_body=n_body)


def render_pair(name, header, sub, port_name, rows_a, rows_b, label_a,
                label_b, gidx_a, gidx_b, endo_derot=True, hold=HOLD,
                curve_ylabel="V"):
    """Render one side-by-side animation in parallel; export MP4 + preview."""
    n_steps = DISPLAY_STEPS
    duration = n_steps * STEP_SEC + hold
    n_body = max(24, int(round(duration * FPS)))
    payload = _build_payload(header, sub, port_name, gidx_a, gidx_b,
                             label_a, label_b, endo_derot,
                             rows_a, rows_b, n_body)
    v_a, v_b = payload["v_a"], payload["v_b"]
    n_workers = min(24, os.cpu_count() or 1, n_body)
    with ProcessPoolExecutor(max_workers=n_workers, initializer=_init_render,
                             initargs=(payload,)) as ex:
        frames = list(ex.map(_draw_frame, range(n_body), chunksize=2))

    frames += [frames[-1]] * int(round(hold * FPS))
    mp4 = os.path.join(OUT, name + ".mp4")
    gif = os.path.join(OUT, name + ".gif")
    pre = os.path.join(OUT, "preview_" + name + ".png")
    write_mp4(frames, mp4)
    mp4_to_gif(mp4, gif)
    preview(frames, pre, ["起始：ROI 被翻片完全遮挡",
                          "中段：%s 与 %s 分岔" % (label_a, label_b),
                          "收尾：%s V=%.3f / %s V=%.3f"
                          % (label_a, v_a[-1], label_b, v_b[-1])])
    plt.close("all")
    return dict(name=name, mp4=mp4, gif=gif, preview=pre,
                frames=len(frames), seconds=len(frames) / float(FPS),
                width=W_PX, height=H_PX, fps=FPS,
                step_sec=STEP_SEC, n_steps=n_steps,
                V_end={label_a: v_a[-1], label_b: v_b[-1]})


def main(only=("anim1_fixed_vs_pareto", "anim2_serial_vs_pareto",
               "anim3_grasp_and_roll")):
    """Render the requested clips, reusing recorded data only (no simulation).

    `only` lets a layout-only fix re-render one clip without rewriting the
    others; the manifest keeps the entries it already had for the rest.
    """
    only = set(only)
    os.makedirs(OUT, exist_ok=True)
    d = load("e62_v62_trajectory.json")
    port = d["port"]
    g_nom = int(d["g_nom"])
    g_slow = int(d["g_slow"])
    runs = d["runs"]
    ab = d["grasp_ablation"]
    man_path = os.path.join(OUT, "animations_manifest.json")
    prev = {}
    if os.path.exists(man_path):
        with open(man_path, encoding="utf-8") as fh:
            prev = json.load(fh)
    out = dict(version="v6.2", fps=FPS, width=W_PX, height=H_PX,
               source="e62_v62_trajectory.json", animations=[],
               clock_sec_per_step=STEP_SEC,
               note="all policies share one 0.48 s/control-step clock and a "
                    "13-step window; recorded states only, no extra physics")
    if "roll_finding" in prev:
        out["roll_finding"] = prev["roll_finding"]
    kept = {a["name"]: a for a in prev.get("animations", [])
            if a.get("name") not in only}

    def joint_showcase():
        """The recorded joint run, complete with its initial occluded frame.

        Dropping row 0 made the very first displayed frame already sit at
        psi=6 deg, i.e. the active arm appeared to teleport.  Keep the exact
        recorded rows 0..2 so panel C starts from the same occluded state as
        the baselines and reaches its 12-deg exposure at the same knot.
        """
        rows = runs["C_pareto"]
        if [round(float(r["x"][0]), 1) for r in rows] != [0.0, 6.0, 12.0, 12.2]:
            raise RuntimeError("showcase expects 0/6/12/12.2-deg C rows")
        # rows 0-2 are the pull; row 3 is the recorded hard-feasible state
        # (V=0.9057, usable_hard=True) reached by the joint QP.
        return rows

    if "anim1_fixed_vs_pareto" in only:
        out["animations"].append(render_pair(
        "anim1_fixed_vs_pareto",
        "动图 1  固定硬镜猛拉 B_fixed  vs  双臂 Pareto 联合控制 C_pareto"
        "（L_low 端口，30° 镜，κ=1）",
        "同一起始遮挡态、同一 0.48 s/控制步时钟：固定镜到 step 9.0"
        "（ψ=54°）后保持；联合控制到 step 3.0（ψ≈12°）达标即停拉。"
        "底部曲线与仪表逐帧由 v6.2 真模型重算。",
        port, runs["B_fixed"], joint_showcase(),
        "B_fixed", "C_pareto", g_nom, g_slow))

    if "anim2_serial_vs_pareto" in only:
        out["animations"].append(render_pair(
        "anim2_serial_vs_pareto",
        "动图 2  串行先拉后追 B_serial  vs  双臂 Pareto 联合控制 C_pareto"
        "（L_low 端口，30° 镜，κ=1）",
        "串行策略按同一时钟拉到 step 13.0（ψ=75°）后再让镜头追；联合控制"
        "到 step 3.0（ψ≈12°）达标即停拉。底部曲线与仪表逐帧由 v6.2 真模型重算。",
        port, runs["B_serial"], joint_showcase(),
        "B_serial", "C_pareto", g_nom, g_slow))

    # SPEC asks for a roll-optimisation demo.  In the v6.2 data the target's
    # in-plane roll stays within ~0.3 deg at this operating point, so a
    # "violently twisted picture rescued by roll" animation would be fiction.
    # The honest, data-backed demo is the grasp lever, with the roll finding
    # stated in the subtitle and in the report's red lines.
    r_near = ab["near_frozen_roll"][-1]
    r_slow = ab["slow"][-1]
    out["roll_finding"] = dict(
        near_roll_deg=float(r_near["roll"]), slow_roll_deg=float(r_slow["roll"]),
        near_F=float(r_near["F"]), slow_F=float(r_slow["F"]),
        note="in-plane roll stays inside the 12 deg dead zone; the roll term "
             "is inactive at this operating point")
    if "anim3_grasp_and_roll" in only:
        out["animations"].append(render_pair(
        "anim3_grasp_and_roll",
        "动图 3  近端抓点 vs 慢层优选抓点（L_low 端口，30° 镜，κ=1）",
        "同一初态与同一镜头搜索，差别只在抓点。慢层抓点把峰值拉力从 "
        "%.3f N 降到 %.3f N。本工况目标面内 roll 仅 %.1f°（死区内），"
        "roll 项未被激活，故如实标注而不虚构扭转。"
        % (r_near["F"], r_slow["F"], r_slow["roll"]),
        port, ab["near_frozen_roll"], ab["slow"],
        "近端抓点", "慢层优选", g_nom, g_slow))

    order = ["anim1_fixed_vs_pareto", "anim2_serial_vs_pareto",
             "anim3_grasp_and_roll"]
    merged = {a["name"]: a for a in out["animations"]}
    merged.update(kept)
    out["animations"] = [merged[n] for n in order if n in merged]
    with open(man_path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    for a in out["animations"]:
        print("%s  %dx%d  %.1f s  %d frames"
              % (a["name"], a["width"], a["height"], a["seconds"], a["frames"]))


if __name__ == "__main__":
    main()
