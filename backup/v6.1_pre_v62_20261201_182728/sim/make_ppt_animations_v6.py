# -*- coding: utf-8 -*-
"""v6.1 PPT animations: synchronized 3-D scene + true endoscopic view.

Read-only with respect to the sealed evidence chain.  The only inputs are

    sim/results/e63_v6_insertion_roll.json   (derotation exemplar)
    sim/results/e64_v6_closed_loop.json      (fair closed-loop, kappa=1)
    sim/results/e68_v6_nonconvex.json        (zero-gradient trap / rescue)

and the sealed model API in scene_v6 / scene_v5 / metrics_v5.  Nothing in the
model, the e60--e68 JSON, or the report is written by this script.

Outputs (figures/animations/)
-----------------------------
anim1_retraction_vs_active.{mp4,gif}, preview_anim1_retraction_vs_active.png
anim2_trap_rescue_e68.{mp4,gif},      preview_anim2_trap_rescue_e68.png
anim3_derotation_demo.{mp4,gif},      preview_anim3_derotation_demo.png

Key steps are interpolated smoothly in (psi, rho, beta, az, s, roll); every
displayed frame re-evaluates the sealed geometry at the interpolated state, so
the inset numbers, occlusion and success lamp are not decorative.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.patches import Circle, Rectangle, Wedge, FancyArrowPatch
from matplotlib.lines import Line2D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES = os.path.join(HERE, "results")
OUT = os.path.join(ROOT, "figures", "animations")
sys.path.insert(0, HERE)

import scene_v6 as s6
import scene_v5 as s5
import metrics_v5 as m
import flap_v6 as f6

FPS = 18
W_PX, H_PX = 1920, 1080
DPI = 120
W_IN, H_IN = W_PX / DPI, H_PX / DPI
NSUB = 6                # interpolated frames between published control steps

# ------------------------------------------------------------------ palette
INK = "#111827"
SUB = "#4b5563"
GREY = "#6b7280"
LINE = "#d1d5db"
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
FONT = fm.FontProperties(fname=_FONT) if os.path.exists(_FONT) else fm.FontProperties(family="DejaVu Sans")
FONT_B = fm.FontProperties(fname=_FONT_B) if os.path.exists(_FONT_B) else FONT

plt.rcParams.update({
    "axes.unicode_minus": False,
    "font.size": 10,
    "savefig.facecolor": "white",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def _fp(bold=False, size=10):
    return (FONT_B if bold else FONT)


def text(ax, x, y, s, size=10, color=INK, bold=False, ha="left", va="baseline", **kw):
    return ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va,
                   fontproperties=_fp(bold), **kw)


def text3(ax, x, y, z, s, size=8, color=INK, bold=False, **kw):
    return ax.text(x, y, z, s, fontsize=size, color=color,
                   fontproperties=_fp(bold), **kw)


def load(name):
    with open(os.path.join(RES, name), encoding="utf-8") as fh:
        return json.load(fh)


# ------------------------------------------------------------------ geometry
def unpack(x):
    beta, az, s, roll, psi, rho = [float(v) for v in x]
    u = np.array([np.cos(np.deg2rad(beta)) * np.cos(np.deg2rad(az)),
                  np.cos(np.deg2rad(beta)) * np.sin(np.deg2rad(az)),
                  -np.sin(np.deg2rad(beta))], float)
    return u, s, roll, psi, rho


def lerp_state(a, b, t):
    """Smooth (smoothstep) interpolation of the 6-DoF key states."""
    t = float(np.clip(t, 0.0, 1.0))
    t = t * t * (3.0 - 2.0 * t)
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    # az and roll are circular.  Use the short arc for BOTH; a plain lerp
    # from 185 deg to 180 deg is fine, but from 179 deg to -179 deg is not,
    # and roll flips sign near the bevel branch.  psi/rho/beta/s stay linear.
    d = (b - a).copy()
    for i in (1, 3):
        d[i] = (b[i] - a[i] + 180.0) % 360.0 - 180.0
    return a + t * d


def frame_eval(x, port, kappa):
    """Recompute the sealed metric at a (possibly interpolated) state."""
    u, s_ins, roll, psi, rho = unpack(x)
    port = np.asarray(port, float)
    C = port + s_ins * u
    pos, nrm, T, TN = s6.target_patch(psi, rho, lam=kappa)
    bevel_ok = bool(s5.is_downward_bevel(u, s6.DELTAS[1], roll))
    if not (0.0 <= C[2] <= 115.0) or not bevel_ok:
        return dict(C=C, u=u, axis=s5.roll_axis(u, s6.DELTAS[1], roll),
                    pos=pos, nrm=nrm, T=T, TN=TN, V=0.0, theta=None,
                    depth=float("nan"), geom_exposed=float("nan"),
                    exposed=float("nan"), hard=False, success=False,
                    clearance=float("nan"), sight_rod=float("nan"),
                    cover=0.0, ctr=0.0, valid=False, bevel_ok=bevel_ok,
                    inplane=float("nan"), camera_roll=float("nan"))
    e = s6.evaluate(C, port, s6.DELTAS[1], roll, pos, nrm, psi, rho,
                    kappa=kappa, derotate=True)
    geo = float(s6.separation(pos, psi, rho)[0].mean())
    cl = float(s6.clearance_along_shaft(C, port, psi, rho))
    sr = float(s6.sight_rod_clearance(C, T, psi, rho))
    valid = bool(cl > 0.0 and sr > 0.0 and bevel_ok)
    occl = s6.occluded_many(C, pos, psi, rho)
    # residual horizon tilt if this camera head were NOT derotated
    raw = float(np.degrees(m.inplane_roll(e["axis"], roll, camera_roll=roll)))
    return dict(C=C, u=u, axis=e["axis"], pos=pos, nrm=nrm, T=T, TN=TN,
                V=float(e["V"]), theta=e["theta"], depth=float(e["depth"]),
                geom_exposed=geo, exposed=float(e["cover"]),
                hard=bool(e["usable_hard"]), cover=float(e["cover"]),
                ctr=float(e["ctr"]), clearance=cl, sight_rod=sr,
                success=bool(geo >= 0.90 and e["usable_hard"] and valid),
                valid=valid, bevel_ok=bevel_ok,
                inplane=float(e["inplane_roll"]), camera_roll=float(e["camera_roll"]),
                mech_roll=float(roll), raw_roll=raw, occ=occl)


# ------------------------------------------------------------------ 3-D helpers
def add_flap_mesh(ax, psi, rho, n=8, m_=6):
    mesh = f6.mesh(psi, rho, nx=17, ny=15)
    xs = np.linspace(0, mesh.shape[0] - 1, n + 1).round().astype(int)
    ys = np.linspace(0, mesh.shape[1] - 1, m_ + 1).round().astype(int)
    polys = []
    for i in range(n):
        for j in range(m_):
            quad = [mesh[xs[i], ys[j]], mesh[xs[i + 1], ys[j]],
                    mesh[xs[i + 1], ys[j + 1]], mesh[xs[i], ys[j + 1]]]
            polys.append(quad)
    X = mesh[:, :, 0]; Y = mesh[:, :, 1]; Z = mesh[:, :, 2]
    pc = ax.plot_surface(X, Y, Z, color=TISSUE, edgecolor=TISSUE_EDGE,
                         linewidth=0.35, alpha=0.40, shade=True,
                         rstride=2, cstride=2, antialiased=True, zorder=4)
    # fixed root edge emphasised
    root = mesh[0, :, :]
    ax.plot(root[:, 0], root[:, 1], root[:, 2], color="#5b3b00", lw=3.0, zorder=6)
    # free edge
    edge = mesh[-1, :, :]
    ax.plot(edge[:, 0], edge[:, 1], edge[:, 2], color="#7a4a12", lw=1.6, zorder=6)
    return pc


def add_cone(ax, C, axis, dist, half_deg, color=NAVY, alpha=0.085, n=40):
    axis = np.asarray(axis, float); axis = axis / max(np.linalg.norm(axis), 1e-9)
    a = np.array([0.0, 1.0, 0.0]) if abs(axis[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    a = np.cross(axis, a); a /= np.linalg.norm(a); b = np.cross(axis, a)
    t = np.linspace(0, 2 * np.pi, n)
    S, T = np.meshgrid(np.linspace(0, 1, 2), t)
    R = dist * S * np.tan(np.deg2rad(half_deg))
    X = C[0] + (dist * S) * axis[0] + R * (np.cos(T) * a[0] + np.sin(T) * b[0])
    Y = C[1] + (dist * S) * axis[1] + R * (np.cos(T) * a[1] + np.sin(T) * b[1])
    Z = C[2] + (dist * S) * axis[2] + R * (np.cos(T) * a[2] + np.sin(T) * b[2])
    ax.plot_surface(X, Y, Z, color=color, alpha=alpha, linewidth=0, shade=False,
                    rcount=2, ccount=n)


def setup3d(ax):
    ax.set_xlim(-12, 242); ax.set_ylim(-38, 80); ax.set_zlim(-8, 122)
    ax.set_box_aspect((2.35, 0.95, 0.92))
    ax.view_init(elev=23, azim=-72)
    ax.set_xlabel("x (mm)", fontsize=7, labelpad=-6, fontproperties=FONT)
    ax.set_ylabel("y (mm)", fontsize=7, labelpad=-6, fontproperties=FONT)
    ax.set_zlabel("z (mm)", fontsize=7, labelpad=-8, fontproperties=FONT)
    ax.tick_params(labelsize=5.6, pad=-2)
    ax.grid(alpha=0.06)
    for pane in (ax.xaxis, ax.yaxis, ax.zaxis):
        pane.pane.set_facecolor("white")
        pane.pane.set_edgecolor("#e5e7eb")


def draw_scene3d(ax, ev, psi, rho, trail, title=None, angle_text=None):
    ax.clear(); setup3d(ax)
    # bed
    bx = np.array([-10, 62]); by = np.array([-32, 32])
    X, Y = np.meshgrid(bx, by)
    Z = np.full_like(X, -0.6)
    ax.plot_surface(X, Y, Z, color=BED, alpha=0.55, linewidth=0, shade=False)
    ax.plot([-10, 62], [-32, -32], [-0.6, -0.6], color="#8d6e63", lw=1.0)
    add_flap_mesh(ax, psi, rho, n=9, m_=6)
    # ROI points coloured by geometric exposure
    sep = s6.separation(ev["pos"], psi, rho)[0]
    P = ev["pos"]
    ax.scatter(P[sep, 0], P[sep, 1], P[sep, 2], s=12, color=GREEN,
               edgecolors="white", linewidths=0.25, zorder=8)
    ax.scatter(P[~sep, 0], P[~sep, 1], P[~sep, 2], s=10, color="#9ca3af",
               alpha=0.65, zorder=7)
    # O, normal, trail
    T = ev["T"]; TN = ev["TN"]
    if len(trail) >= 2:
        tr = np.asarray(trail)
        ax.plot(tr[:, 0], tr[:, 1], tr[:, 2], color=RED, lw=2.0, alpha=0.55, zorder=9)
        ax.scatter(tr[-1:, 0], tr[-1:, 1], tr[-1:, 2], s=8, color=RED, alpha=0.5)
    ax.scatter([T[0]], [T[1]], [T[2]], marker="*", s=180, color=RED,
               edgecolors="white", linewidths=0.8, zorder=12)
    ax.quiver(T[0], T[1], T[2], 17 * TN[0], 17 * TN[1], 17 * TN[2],
              color=INK, linewidth=1.6, arrow_length_ratio=0.28, zorder=10)
    # scope shaft, axis, cone
    C = ev["C"]; port = np.asarray(s6.PORTS["U_mid"][0], float)
    ax.plot([port[0], C[0]], [port[1], C[1]], [port[2], C[2]], color=NAVY,
            lw=4.0, solid_capstyle="round", zorder=10)
    ax.scatter([port[0]], [port[1]], [port[2]], marker="s", s=38, color=TEAL, zorder=12)
    ax.scatter([C[0]], [C[1]], [C[2]], s=24, color=INK, zorder=13)
    n = ev["axis"]
    ax.quiver(C[0], C[1], C[2], 34 * n[0], 34 * n[1], 34 * n[2],
              color=RED, linewidth=2.2, arrow_length_ratio=0.18, zorder=11)
    add_cone(ax, C, n, 56.0, s6.FOV_HALF)
    # retraction rod
    pr = s6.P_R.copy(); G = s6.grasp_point(psi, rho)
    ax.plot([pr[0], G[0]], [pr[1], G[1]], [pr[2], G[2]], color=ORANGE, lw=3.0, zorder=14)
    ax.scatter([pr[0]], [pr[1]], [pr[2]], s=34, color=ORANGE, zorder=15)
    ax.scatter([G[0]], [G[1]], [G[2]], s=28, facecolor="white",
               edgecolor=ORANGE, linewidths=1.2, zorder=15)
    text3(ax, port[0] + 2, port[1] + 2, port[2] + 3, "P", size=7, color=TEAL, bold=True)
    text3(ax, C[0] + 1, C[1], C[2] - 4, "C", size=7, color=INK, bold=True)
    text3(ax, T[0] - 2, T[1] + 2, T[2] + 5, "O", size=7, color=RED, bold=True)
    text3(ax, pr[0] + 2, pr[1] + 2, pr[2] + 3, "P$_r$", size=7, color=ORANGE, bold=True)
    text3(ax, G[0] + 2, G[1], G[2] + 3, "G", size=7, color=ORANGE, bold=True)
    if title:
        # Put the label BELOW the 3-D axes.  text2D near the top collided
        # with the projected P/z-axis labels in the previous render.
        # Keep it under the projected floor, not over the retraction-port
        # label near the front-left corner.
        ax.text2D(0.5, -0.135, title, transform=ax.transAxes, fontsize=10.5,
                  fontproperties=FONT_B, color=INK, ha="center", va="top")
    if angle_text:
        ax.text2D(0.5, -0.185, angle_text, transform=ax.transAxes, fontsize=8.0,
                  fontproperties=FONT, color=SUB, ha="center", va="top")


# ------------------------------------------------------------------ endoscope
def project_points(ev, roll_head="derotate"):
    axis = ev["axis"]
    if roll_head == "derotate":
        head = m.derotated_head(axis, ev["mech_roll"])
    else:
        head = float(roll_head)
    return m.camera_frame(axis, 0.0, camera_roll=head)


def endo_project(ev, P, head_deg):
    """Normalised image coords (u,v); v up positive. Returns u,v,axial depth."""
    axis = np.asarray(ev["axis"], float)
    right, up = m.camera_frame(axis, 0.0, camera_roll=head_deg)
    d = np.asarray(P, float) - ev["C"]
    z = d @ axis
    zs = np.maximum(z, 3.0)
    tanf = np.tan(np.deg2rad(s6.FOV_HALF))
    return (d @ right) / zs / tanf, (d @ up) / zs / tanf, z, right, up


def scene_surface_polys(psi, rho, n=16, m_=10):
    mesh = f6.mesh(psi, rho, nx=n + 1, ny=m_ + 1)
    polys = []
    for i in range(n):
        for j in range(m_):
            polys.append(np.array([mesh[i, j], mesh[i + 1, j],
                                   mesh[i + 1, j + 1], mesh[i, j + 1]]))
    return polys


def draw_endo(ax, ev, psi, rho, mode="derotate", title=None, show_instruments=True):
    ax.clear()
    ax.set_xlim(-1.12, 1.12); ax.set_ylim(-1.12, 1.12)
    ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(Circle((0, 0), 1.0, facecolor="#1f2933", edgecolor="#0b1117", lw=2.4, zorder=0))
    ax.add_patch(Circle((0, 0), 0.985, facecolor="#f6efe2", edgecolor="none", zorder=0.5))
    # image-space circular FOV; tissue first, then occluders by depth
    if mode == "derotate":
        head = m.derotated_head(ev["axis"], ev["mech_roll"])
    else:
        head = float(mode)  # mechanical head angle in deg
    # Bed plane seen through the scope: a warm tissue background clipped by
    # the circular rim.  Without it the ROI points float in a white disc and
    # the flap silhouette is hard to read.
    bg = plt.Circle((0, 0), 0.985, facecolor="#f2e6d2", edgecolor="none", zorder=0.6)
    ax.add_patch(bg)
    # Projected bed surface (a 2-D patch, shaded by depth under the flap).
    bx = np.linspace(-4, 62, 9); by = np.linspace(-30, 30, 9)
    BX, BY = np.meshgrid(bx, by)
    BZ = np.full_like(BX, -0.6)
    pts = np.stack([BX.ravel(), BY.ravel(), BZ.ravel()], axis=1)
    ub, vb, zb, _, _ = endo_project(ev, pts, head)
    for ib in range(len(bx) - 1):
        for jb in range(len(by) - 1):
            ids = [ib * len(by) + jb, (ib + 1) * len(by) + jb,
                   (ib + 1) * len(by) + jb + 1, ib * len(by) + jb + 1]
            ax.add_patch(plt.Polygon(np.c_[ub[ids], vb[ids]], closed=True,
                                     facecolor="#e7d3b3", edgecolor="#d8c09b",
                                     lw=0.2, alpha=0.65, zorder=1))
    # projected flap: build polygons, painter's algorithm on mean axial depth
    polys = scene_surface_polys(psi, rho, n=18, m_=8)
    items = []
    for poly in polys:
        u, v, z, right, up = endo_project(ev, poly, head)
        items.append((float(np.mean(z)), u, v))
    items.sort(key=lambda q: q[0], reverse=True)
    for zmean, u, v in items:
        if np.all(zmean < 2.0):
            continue
        ax.add_patch(plt.Polygon(np.c_[u, v], closed=True, facecolor=TISSUE,
                                 edgecolor=TISSUE_EDGE, lw=0.45, alpha=0.96, zorder=2))
    # ROI points
    sep = s6.separation(ev["pos"], psi, rho)[0]
    u, v, z, right, up = endo_project(ev, ev["pos"], head)
    P = ev["pos"]
    # occlusion by the sheet at the current pose
    occ = s6.occluded_many(ev["C"], P, psi, rho)
    inb = (u * u + v * v) <= 1.0
    good = sep & ~occ & inb
    hidden = inb & ~good
    ax.scatter(u[hidden], v[hidden], s=18, color="#6b7280", alpha=0.85,
               edgecolors="#4b5563", linewidths=0.4, zorder=4)
    ax.scatter(u[good], v[good], s=26, color=GREEN, edgecolors="white",
               linewidths=0.45, zorder=5)
    # target O / normal
    ut, vt, zt, _, _ = endo_project(ev, ev["T"], head)
    if zt > 2.0 and (ut * ut + vt * vt) <= 1.05:
        ax.scatter([ut], [vt], marker="*", s=150, color=RED, edgecolors="white",
                   linewidths=0.7, zorder=7)
    # instruments: shaft tip C is at image centre. Draw retraction rod if visible
    if show_instruments:
        pr = s6.P_R.copy(); G = s6.grasp_point(psi, rho)
        # sample the 3-D rod and clip by image circle + axial depth
        ss = np.linspace(0, 1, 60)
        pts = pr[None, :] + ss[:, None] * (G - pr)[None, :]
        ur, vr, zr, _, _ = endo_project(ev, pts, head)
        ok = (zr > 3.0) & ((ur * ur + vr * vr) <= 1.0)
        if ok.sum() >= 2:
            ax.plot(ur[ok], vr[ok], color=ORANGE, lw=3.0, alpha=0.9, zorder=8,
                    solid_capstyle="round")
        ug, vg, zg, _, _ = endo_project(ev, G, head)
        if zg > 3.0 and (ug * ug + vg * vg) <= 1.0:
            ax.scatter([ug], [vg], s=16, facecolor="white", edgecolor=ORANGE,
                       linewidths=1.0, zorder=9)
    # safety frame: 55% safe centring box inscribed in the circle
    half = m.MARGIN
    ax.add_patch(Rectangle((-half, -half), 2 * half, 2 * half, fill=False,
                           ec="#374151", lw=1.1, ls=(0, (5, 4)), alpha=0.75, zorder=10))
    ax.text(half - 0.02, half + 0.03, "55% 安全居中框", fontsize=7.6, color="#374151",
            ha="right", fontproperties=FONT, zorder=11)
    # crosshair and horizon/up indicator
    ax.plot([-0.10, 0.10], [0, 0], color="#4b5563", lw=0.8, zorder=11)
    ax.plot([0, 0], [-0.10, 0.10], color="#4b5563", lw=0.8, zorder=11)
    # up arrow: image up, plus a small tilted horizon marker (raw mode)
    ax.annotate("", xy=(0.0, 0.92), xytext=(0.0, 0.80),
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.6), zorder=12)
    ax.text(0.03, 0.86, "up", fontsize=7.6, color=INK, fontproperties=FONT, zorder=12)
    # World-horizontal reference in image coordinates.  This is what tilts
    # under a non-derotated head; it is drawn as a thin line near the rim so
    # it does not compete with the tissue.
    hz = np.deg2rad(m.inplane_roll(ev["axis"], ev["mech_roll"], camera_roll=head))
    ca, sa = np.cos(hz), np.sin(hz)
    ax.plot([-0.96 * ca, 0.96 * ca], [-0.96 * sa, 0.96 * sa],
            color="#374151", lw=1.2, ls=(0, (2, 3)), alpha=0.85, zorder=12)
    ax.text(0.92 * ca, 0.92 * sa, "地平线", fontsize=7.0, color="#374151",
            ha="center", va="center", fontproperties=FONT, zorder=12)
    # rim
    ax.add_patch(Circle((0, 0), 1.0, fill=False, ec="#111827", lw=2.2, zorder=15))
    ax.add_patch(Circle((0, 0), 1.015, fill=False, ec="#6b7280", lw=1.0, alpha=0.65, zorder=15))
    if title:
        ax.text(0, 1.05, title, fontsize=10.0, color=INK, ha="center",
                fontproperties=FONT_B, zorder=18)
    return ut, vt


# ------------------------------------------------------------------ plot scaffolds
def make_anim1_frame(k, arm_states, trails):
    pass


# ------------------------------------------------------------------ export
def _ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return shutil.which("ffmpeg")


def write_mp4(frames, path, fps=FPS):
    exe = _ffmpeg()
    if exe is None:
        raise RuntimeError("ffmpeg not available")
    with tempfile.TemporaryDirectory(prefix="v61_anim_") as td:
        for i, im in enumerate(frames):
            Image.fromarray(im).save(os.path.join(td, "%05d.png" % i))
        cmd = [exe, "-y", "-hide_banner", "-loglevel", "error",
               "-framerate", str(fps), "-i", os.path.join(td, "%05d.png"),
               "-c:v", "libx264", "-preset", "medium", "-crf", "18",
               "-pix_fmt", "yuv420p", "-movflags", "+faststart", path]
        subprocess.run(cmd, check=True)
    return path


def mp4_to_gif(mp4, path, max_w=960, fps=FPS):
    """Convert the H.264 master to an exactly frame-matched looping GIF.

    Encoding from the MP4 (rather than from a Pillow frame list) keeps every
    hold frame.  Pillow silently coalesces identical consecutive frames, which
    made the GIF shorter than the MP4; ffmpeg's palettegen/paletteuse does not.
    """
    exe = _ffmpeg()
    if exe is None:
        raise RuntimeError("ffmpeg not available")
    vf = ("fps=%d,scale=%d:-1:flags=lanczos,split[s0][s1];"
          "[s0]palettegen=max_colors=256:stats_mode=diff[p];"
          "[s1][p]paletteuse=dither=sierra2_4a" % (fps, max_w))
    cmd = [exe, "-y", "-hide_banner", "-loglevel", "error",
           "-i", mp4, "-vf", vf, "-loop", "0", path]
    subprocess.run(cmd, check=True)
    return path


def keyframes_preview(frames, path, labels):
    idx = [0, len(frames) // 2, len(frames) - 1]
    tiles = [Image.fromarray(frames[i]).resize((960, 540), Image.LANCZOS) for i in idx]
    W = 960; H = 540 + 34
    out = Image.new("RGB", (W, H * 3), "white")
    from PIL import ImageDraw, ImageFont
    dr = ImageDraw.Draw(out)
    # Pillow's default bitmap font has no CJK glyphs, which turned these
    # captions into "???" in the first delivery.  Reuse the same Microsoft
    # YaHei face as the matplotlib panels.
    try:
        label_font = ImageFont.truetype(_FONT_B, 19)
    except Exception:
        label_font = ImageFont.load_default()
    for r, (im, lab) in enumerate(zip(tiles, labels)):
        out.paste(im, (0, r * H + 34))
        dr.text((12, r * H + 8), lab, fill=INK, font=label_font)
    # Write then atomically replace: a viewer (PowerPoint/Explorer preview)
    # can transiently hold the old PNG and make a direct save fail with EINVAL.
    tmp = path + ".tmp.png"
    out.save(tmp, format="PNG")
    os.replace(tmp, path)
    return path


def canvas():
    fig = plt.figure(figsize=(W_IN, H_IN), dpi=DPI)
    fig.patch.set_facecolor("white")
    return fig


def fig_to_array(fig):
    fig.canvas.draw()
    w, h = fig.canvas.get_width_height()
    buf = np.asarray(fig.canvas.buffer_rgba()).reshape(h, w, 4)[..., :3]
    return buf.copy()


# ================================================================== animation 1
class Anim1:
    def __init__(self):
        g = load("e64_v6_closed_loop.json")
        self.g = g
        self.port = np.asarray(g["ports"]["U_mid"]["pos"] if "ports" in g else s6.PORTS["U_mid"][0], float)
        k = g["results"]["kappa1"]
        self.A = k["B0"]["rows"]
        self.B = k["C-local"]["rows"]
        self.psi_plan = g["psi_plan"]
        self.fig = canvas()
        gs = self.fig.add_gridspec(2, 4, height_ratios=[1.0, 0.11],
                                   left=0.035, right=0.985, top=0.90, bottom=0.075,
                                   wspace=0.035, hspace=0.30)
        self.ax_a3 = self.fig.add_subplot(gs[0, 0], projection="3d")
        self.ax_ae = self.fig.add_subplot(gs[0, 1])
        self.ax_b3 = self.fig.add_subplot(gs[0, 2], projection="3d")
        self.ax_be = self.fig.add_subplot(gs[0, 3])
        self.ax_curve = self.fig.add_subplot(gs[1, :])
        self.fig.text(0.5, 0.955, "动图 1  κ=1 公平闭环：固定硬镜 B0  vs  主动联合控制 C-local（U_mid, 30°）",
                      ha="center", fontproperties=FONT_B, fontsize=15, color=INK)
        self.fig.text(0.5, 0.918, "每帧由封版场景模型重算；ψ 为同一外生牵拉脚本，C-local 可动 4-DoF 镜与 ρ",
                      ha="center", fontproperties=FONT, fontsize=9.5, color=SUB)
        self.vA = [np.nan if r["V"] is None else float(r["V"]) for r in self.A]
        self.vB = [np.nan if r["V"] is None else float(r["V"]) for r in self.B]
        self._style_curve()

    def _style_curve(self):
        ax = self.ax_curve
        ax.set_xlim(-0.4, 19.4); ax.set_ylim(-0.02, 1.02)
        ax.set_xlabel("控制步", fontsize=8, fontproperties=FONT)
        ax.set_ylabel("V", fontsize=8, fontproperties=FONT)
        ax.tick_params(labelsize=6.5); ax.grid(alpha=0.16)
        ax.plot(np.arange(20), self.vA, color=GREY, lw=2.0, marker="o", ms=3.2, label="B0 固定硬镜")
        ax.plot(np.arange(20), self.vB, color=GREEN, lw=2.2, marker="o", ms=3.2, label="C-local 主动")
        ax.axhline(0.90, color=ORANGE, lw=1.0, ls="--")
        ax.text(19.2, 0.915, "V*=0.90", ha="right", fontsize=7, color=ORANGE, fontproperties=FONT)
        ax.legend(loc="lower right", fontsize=7, prop=FONT, frameon=False, ncol=2)
        self.dotA, = ax.plot([], [], "o", ms=7, color=GREY, zorder=5)
        self.dotB, = ax.plot([], [], "o", ms=7, color=GREEN, zorder=5)
        self.kline = ax.axvline(0, color="#94a3b8", lw=0.8, ls=(0, (2, 3)))

    def state_at(self, rows, fpos):
        k = int(np.floor(fpos))
        k = min(k, len(rows) - 1)
        t = fpos - k
        j = min(k + 1, len(rows) - 1)
        return lerp_state(rows[k]["x"], rows[j]["x"], t)

    def render(self, fpos):
        k = int(np.floor(fpos)); t = fpos - k
        xA = self.state_at(self.A, fpos); xB = self.state_at(self.B, fpos)
        eA = frame_eval(xA, self.port, 1.0); eB = frame_eval(xB, self.port, 1.0)
        tA = [self.port, eA["T"]]
        tB = [self.port, eB["T"]]
        # trail: target path up to current frame
        self._trail = getattr(self, "_trail", {"A": [], "B": []})
        uA = np.mean(eA["pos"], axis=0); uB = np.mean(eB["pos"], axis=0)
        if not self._trail["A"] or np.linalg.norm(self._trail["A"][-1] - uA) > 0.05:
            self._trail["A"].append(uA)
        if not self._trail["B"] or np.linalg.norm(self._trail["B"][-1] - uB) > 0.05:
            self._trail["B"].append(uB)
        A = self.A[min(k, 19)]; B = self.B[min(k, 19)]
        draw_scene3d(self.ax_a3, eA, xA[4], xA[5], self._trail["A"],
                     title="B0  固定硬镜", angle_text="ψ=%.1f°  ρ=%.0f mm" % (xA[4], xA[5]))
        draw_scene3d(self.ax_b3, eB, xB[4], xB[5], self._trail["B"],
                     title="C-local  主动追瞄", angle_text="ψ=%.1f°  ρ=%.0f mm" % (xB[4], xB[5]))
        draw_endo(self.ax_ae, eA, xA[4], xA[5], mode="derotate",
                  title="B0  内窥镜视野")
        draw_endo(self.ax_be, eB, xB[4], xB[5], mode="derotate",
                  title="C-local  内窥镜视野")
        self._hud(self.ax_ae, eA, "B0", A)
        self._hud(self.ax_be, eB, "C-local", B)
        self.dotA.set_data([min(k, 19)], [0.0 if np.isnan(self.vA[min(k, 19)]) else self.vA[min(k, 19)]])
        self.dotB.set_data([min(k, 19)], [0.0 if np.isnan(self.vB[min(k, 19)]) else self.vB[min(k, 19)]])
        self.kline.set_xdata([min(k, 19), min(k, 19)])
        return fig_to_array(self.fig)

    def _hud(self, ax, ev, name, row):
        hard = "达标" if ev["success"] else "未达标"
        col = GREEN if ev["success"] else RED
        ax.add_patch(Circle((0.86, -0.86), 0.055, transform=ax.transData,
                            facecolor=col, edgecolor="white", lw=1.0, zorder=20, clip_on=True))
        lines = "V=%.3f   θ=%s   d=%s mm\nψ=%.1f°   ρ=%.0f mm   %s" % (
            ev["V"], "—" if ev["theta"] is None else "%.1f°" % ev["theta"],
            "—" if not np.isfinite(ev["depth"]) else "%.1f" % ev["depth"],
            ev and 0, 0, hard)
        # place HUD outside the circular rim, bottom
        ax.text(0, -1.07, "V=%.3f   θ=%s   d=%s" % (
            ev["V"], "—" if ev["theta"] is None else "%.1f°" % ev["theta"],
            "—" if not np.isfinite(ev["depth"]) else "%.1f mm" % ev["depth"]),
            ha="center", va="top", fontsize=8.0, color=INK, fontproperties=FONT_B)
        ax.text(0, -1.115, "%s   曝光 %.0f%%   达标:%s" % (
            name, 100.0 * (ev["geom_exposed"] if np.isfinite(ev["geom_exposed"]) else 0.0), hard),
            ha="center", va="top", fontsize=7.2, color=col, fontproperties=FONT)


# ================================================================== animation 2
class Anim2:
    def __init__(self):
        g = load("e68_v6_nonconvex.json")
        self.g = g
        self.port = np.asarray(s6.PORTS["U_mid"][0], float)
        self.loc = g["arms"]["C-local"]["rows"]
        self.res = g["arms"]["B-reset"]["rows"]
        self.plan_x = g["slow_plan"]["x"]
        self.fig = canvas()
        gs = self.fig.add_gridspec(2, 4, height_ratios=[1.0, 0.13],
                                   left=0.030, right=0.965, top=0.895, bottom=0.075,
                                   wspace=0.04, hspace=0.28)
        self.ax_l3 = self.fig.add_subplot(gs[0, 0], projection="3d")
        self.ax_le = self.fig.add_subplot(gs[0, 1])
        self.ax_r3 = self.fig.add_subplot(gs[0, 2], projection="3d")
        self.ax_re = self.fig.add_subplot(gs[0, 3])
        self.ax_curve = self.fig.add_subplot(gs[1, :])
        self.fig.text(0.5, 0.958, "动图 2  e68 零梯度陷阱：C-local 卡在 V≈0.771 → 慢层重规划救援",
                      ha="center", fontproperties=FONT_B, fontsize=15, color=INK)
        self.fig.text(0.5, 0.921, "κ=1, U_mid, 30° 镜, ψ=70°, ρ=16 mm；慢层同时调整 ρ→10 mm 与硬镜位姿",
                      ha="center", fontproperties=FONT, fontsize=9.5, color=SUB)
        self.vL = [r["V"] for r in self.loc]
        self.vR = [r["V"] for r in self.res]
        ax = self.ax_curve
        ax.set_xlim(-0.4, 12.4); ax.set_ylim(0.65, 1.0)
        ax.plot(np.arange(12), self.vL, color=RED, lw=2.0, marker="o", ms=3.2, label="C-local（局部 QP）")
        ax.plot(np.arange(12), self.vR, color=GREEN, lw=2.2, marker="o", ms=3.2, label="B-reset（检测卡滞后重规划）")
        ax.axhline(0.90, color=ORANGE, lw=1.0, ls="--")
        ax.annotate("触发重规划", xy=(5, self.vR[5]), xytext=(7.0, 0.80),
                    fontsize=8, color=GREEN, fontproperties=FONT_B,
                    arrowprops=dict(arrowstyle="-|>", color=GREEN, lw=1.2))
        ax.set_xlabel("局部迭代步", fontsize=8, fontproperties=FONT)
        ax.set_ylabel("V", fontsize=8, fontproperties=FONT)
        ax.tick_params(labelsize=6.5); ax.grid(alpha=0.16)
        ax.legend(loc="lower right", fontsize=7, prop=FONT, frameon=False,
                  bbox_to_anchor=(0.995, 0.02))
        self.dotL, = ax.plot([], [], "o", ms=7, color=RED)
        self.dotR, = ax.plot([], [], "o", ms=7, color=GREEN)

    def render(self, fpos):
        k = int(np.floor(fpos)); t = fpos - k
        k = min(k, 11); j = min(k + 1, 11)
        xL = lerp_state(self.loc[k]["x"], self.loc[j]["x"], t)
        xR = lerp_state(self.res[k]["x"], self.res[j]["x"], t)
        eL = frame_eval(xL, self.port, 1.0); eR = frame_eval(xR, self.port, 1.0)
        trL = getattr(self, "_tl", []); trR = getattr(self, "_tr", [])
        pL = np.mean(eL["pos"], axis=0); pR = np.mean(eR["pos"], axis=0)
        if not trL or np.linalg.norm(trL[-1] - pL) > 0.05:
            trL.append(pL); self._tl = trL
        if not trR or np.linalg.norm(trR[-1] - pR) > 0.05:
            trR.append(pR); self._tr = trR
        draw_scene3d(self.ax_l3, eL, xL[4], xL[5], trL,
                     title="C-local  局部极小", angle_text="ψ=%.1f°  ρ=%.0f mm" % (xL[4], xL[5]))
        draw_scene3d(self.ax_r3, eR, xR[4], xR[5], trR,
                     title="B-reset  重规划后", angle_text="ψ=%.1f°  ρ=%.0f mm" % (xR[4], xR[5]))
        draw_endo(self.ax_le, eL, xL[4], xL[5], mode="derotate", title="C-local  内窥镜视野")
        draw_endo(self.ax_re, eR, xR[4], xR[5], mode="derotate", title="B-reset  内窥镜视野")
        self._hud(self.ax_le, eL, "C-local")
        self._hud(self.ax_re, eR, "B-reset")
        self.dotL.set_data([k], [self.vL[k]]); self.dotR.set_data([k], [self.vR[k]])
        return fig_to_array(self.fig)

    def _hud(self, ax, ev, name):
        col = GREEN if ev["success"] else RED
        ax.text(0, -1.07, "V=%.3f   θ=%s   d=%s" % (
            ev["V"], "—" if ev["theta"] is None else "%.1f°" % ev["theta"],
            "—" if not np.isfinite(ev["depth"]) else "%.1f mm" % ev["depth"]),
            ha="center", va="top", fontsize=8.0, color=INK, fontproperties=FONT_B)
        ax.text(0, -1.115, "%s   曝光 %.0f%%   达标:%s" % (
            name, 100.0 * (ev["geom_exposed"] if np.isfinite(ev["geom_exposed"]) else 0.0),
            "是" if ev["success"] else "否"),
            ha="center", va="top", fontsize=7.2, color=col, fontproperties=FONT)


# ================================================================== animation 3
class Anim3:
    def __init__(self):
        self.g63 = load("e63_v6_insertion_roll.json")
        self.port = np.asarray(s6.PORTS["U_mid"][0], float)
        rows = [r for r in self.g63["roll"] if r["delta"] == 30.0 and 72.0 <= r["psi"] <= 120.0]
        rows.sort(key=lambda r: r["psi"])
        self.rows = rows
        self.fig = canvas()
        gs = self.fig.add_gridspec(2, 3, height_ratios=[1.0, 0.14],
                                   left=0.03, right=0.98, top=0.90, bottom=0.075,
                                   wspace=0.05, hspace=0.28)
        self.ax3 = self.fig.add_subplot(gs[0, 0], projection="3d")
        self.ax_raw = self.fig.add_subplot(gs[0, 1])
        self.ax_der = self.fig.add_subplot(gs[0, 2])
        self.ax_c = self.fig.add_subplot(gs[1, :])
        self.fig.text(0.5, 0.958, "动图 3  30° 斜视镜的机械 roll 与电子消旋",
                      ha="center", fontproperties=FONT_B, fontsize=15, color=INK)
        self.fig.text(0.5, 0.921, "同一镜尖位姿与外参：左侧为相机头随镜杆滚转，右侧为电子消旋后",
                      ha="center", fontproperties=FONT, fontsize=9.5, color=SUB)
        vals = [r["aim_raw"]["inplane"] for r in rows]
        ax = self.ax_c
        ax.set_xlim(70, 122); ax.set_ylim(-50, 50)
        ax.plot([r["psi"] for r in rows], vals, "o-", color=RED, lw=2.0, ms=4, label="未消旋残余倾斜")
        ax.plot([r["psi"] for r in rows], [r["aim_der"]["inplane"] for r in rows], "o-", color=GREEN,
                lw=2.0, ms=4, label="电子消旋后")
        ax.axhline(0, color=GREY, lw=0.8)
        ax.set_xlabel("翻折角 ψ（°）", fontsize=8, fontproperties=FONT)
        ax.set_ylabel("面内滚转（°）", fontsize=8, fontproperties=FONT)
        ax.tick_params(labelsize=6.5); ax.grid(alpha=0.16)
        ax.legend(loc="lower right", fontsize=7, prop=FONT, frameon=False, ncol=2)
        self.dotr, = ax.plot([], [], "o", ms=8, color=RED)
        self.dotd, = ax.plot([], [], "o", ms=8, color=GREEN)

    def _state(self, r):
        u = np.asarray(r["shaft"], float)
        beta = float(np.degrees(np.arcsin(abs(u[2]))))
        az = float(np.degrees(np.arctan2(u[1], u[0])))
        return np.array([beta, az, float(r["s"]), float(r["roll_aim"]), float(r["psi"]), 16.0])

    def render(self, fpos):
        k = int(np.floor(fpos)); t = fpos - k
        k = min(k, len(self.rows) - 1); j = min(k + 1, len(self.rows) - 1)
        x = lerp_state(self._state(self.rows[k]), self._state(self.rows[j]), t)
        ev = frame_eval(x, self.port, 1.0)
        tr = getattr(self, "_t3", [])
        p = np.mean(ev["pos"], axis=0)
        if not tr or np.linalg.norm(tr[-1] - p) > 0.05:
            tr.append(p); self._t3 = tr
        draw_scene3d(self.ax3, ev, x[4], 16.0, tr,
                     title="30° 镜：真实位姿与视锥",
                     angle_text="ψ=%.1f°  roll=%.1f°" % (x[4], x[3]))
        # Same optical axis and tip in both panels: only the camera head roll
        # differs.  Rolling the whole world instead changed the target
        # direction and made the two panels incomparable.
        draw_endo(self.ax_raw, ev, x[4], 16.0, mode=float(ev["mech_roll"]),
                  title="未消旋：相机头随镜杆滚转")
        draw_endo(self.ax_der, ev, x[4], 16.0, mode="derotate",
                  title="电子消旋：地平线稳平")
        raw = float(ev["raw_roll"])
        der = float(ev["inplane"])
        self.ax_raw.text(0, -1.07, "面内倾斜 %+.1f°   V=%.3f" % (raw, ev["V"]),
                         ha="center", va="top", fontsize=8, color=RED, fontproperties=FONT_B)
        self.ax_der.text(0, -1.07, "面内倾斜 %+.1f°   V=%.3f" % (der, ev["V"]),
                         ha="center", va="top", fontsize=8, color=GREEN, fontproperties=FONT_B)
        self.dotr.set_data([x[4]], [raw]); self.dotd.set_data([x[4]], [der])
        return fig_to_array(self.fig)


# ================================================================== frame plans
def build_anim1():
    a = Anim1()
    frames = []
    for k in range(20):
        nsub = NSUB
        for s in range(nsub):
            frames.append(a.render(k + s / nsub))
        if k == 7:
            for _ in range(FPS // 2):
                frames.append(a.render(k + 1 - 1e-6))
    # hold the final exposed frame for ~1 s
    for _ in range(FPS):
        frames.append(a.render(19.999))
    return a.fig, frames, ["首帧：ψ=20°，ROI 仍被翻片完全遮挡",
                           "中帧：主动镜已追回居中，固定镜仍偏",
                           "尾帧：ψ=140°，C-local 达标而 B0 仍差"]


def build_anim2():
    a = Anim2()
    frames = []
    for k in range(12):
        nsub = NSUB
        for s in range(nsub):
            frames.append(a.render(k + s / nsub))
        # Brief holds at the plateau (k=2..4) and at the rescue (k=5).
        if k in (4, 5):
            for _ in range(FPS // 2):
                frames.append(a.render(k + 1 - 1e-6))
    for _ in range(FPS):
        frames.append(a.render(11.999))
    return a.fig, frames, ["首帧：ψ=70°，C-local 开始局部微调",
                           "中帧：卡在 V≈0.771，触发慢层重规划",
                           "尾帧：B-reset 将 V 救回 ≈0.968"]


def build_anim3():
    a = Anim3()
    frames = []
    # Only 4 published psi points in e63, so use denser interpolation here to
    # keep the clip in the requested 6--10 s range.
    nsub3 = 34
    for k in range(len(a.rows) - 1):
        for s in range(nsub3):
            frames.append(a.render(k + s / nsub3))
    for _ in range(FPS):
        frames.append(a.render(len(a.rows) - 1 - 1e-6))
    return a.fig, frames, ["首帧：ψ≈72°，机械 roll 使地平线倾斜",
                           "中帧：ψ≈80°，同一画面并排对比",
                           "尾帧：ψ≈120°，电子消旋后地平线稳平"]


def main():
    os.makedirs(OUT, exist_ok=True)
    only = set(sys.argv[1:]) or {"1", "2", "3"}
    manifest_path = os.path.join(OUT, "animations_manifest.json")
    # Running a subset (e.g. just "2") must not drop the other clips from the
    # manifest.  Keep prior entries and replace only the ones rebuilt now.
    previous = {}
    if os.path.exists(manifest_path):
        try:
            with open(manifest_path, encoding="utf-8") as fh:
                for item in json.load(fh).get("items", []):
                    previous[item.get("name")] = item
        except Exception:
            previous = {}
    jobs = []
    if "1" in only:
        jobs.append(("anim1_retraction_vs_active", build_anim1))
    if "2" in only:
        jobs.append(("anim2_trap_rescue_e68", build_anim2))
    if "3" in only:
        jobs.append(("anim3_derotation_demo", build_anim3))
    manifest = dict(previous)
    for name, builder in jobs:
        t0 = time.time()
        print("building", name, flush=True)
        fig, frames, labels = builder()
        mp4 = os.path.join(OUT, name + ".mp4")
        gif = os.path.join(OUT, name + ".gif")
        prev = os.path.join(OUT, "preview_" + name + ".png")
        write_mp4(frames, mp4)
        mp4_to_gif(mp4, gif)
        keyframes_preview(frames, prev, labels)
        plt.close(fig)
        dur = len(frames) / FPS
        manifest[name] = dict(name=name, mp4=mp4, gif=gif, preview=prev,
                              frames=len(frames), fps=FPS, seconds=round(dur, 3),
                              width=W_PX, height=H_PX,
                              mp4_bytes=os.path.getsize(mp4),
                              gif_bytes=os.path.getsize(gif),
                              preview_bytes=os.path.getsize(prev))
        print("  %s: %d frames, %.2fs, %.1fs wall" % (name, len(frames), dur, time.time() - t0), flush=True)
    order = ["anim1_retraction_vs_active", "anim2_trap_rescue_e68",
             "anim3_derotation_demo"]
    items = [manifest[k] for k in order if k in manifest]
    items += [v for k, v in manifest.items() if k not in order]
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(dict(version="v6.1", generated=time.strftime("%Y-%m-%d %H:%M:%S"),
                       fps=FPS, resolution=[W_PX, H_PX], items=items),
                  fh, ensure_ascii=False, indent=1)
    print("wrote", manifest_path)


if __name__ == "__main__":
    main()
