# -*- coding: utf-8 -*-
"""V5.1 figure 2: why a fixed 0-deg scope fails once the bed follows the pull.

All four panels share ONE fixed 0-deg pose (the best-effort pose at L=20,
dx=0).  Panels (a)-(c) re-evaluate that same pose at L=20/32/44; panel (d)
shows the L=32 state with a 30-deg scope allowed to re-aim.

The x axis covers the tissue (x=0..55) AND the scope tip (x~80..145).  The
port itself is at x~223 and is off-panel; the shaft is drawn to the right edge
with an explicit "to port" arrow, so the reader never sees a floating ray.
"""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, FancyArrowPatch
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import scene_v5 as s5, metrics_v5 as m
import feasibility_sim as fs
import figstyle_v4 as F

RES = os.path.join(HERE, "results")
g = json.load(open(os.path.join(RES, "e50_v5_grid.json"), encoding="utf-8"))
K = 1.0
PORT_NAME = "U_mid"
PORT = np.array(s5.PORTS[PORT_NAME][0], float)


def row(delta, L):
    return next(r for r in g["rows"] if r["port"] == PORT_NAME and r["delta"] == delta
                and r["kappa"] == K and r["L"] == L)


# Reference pose: best-effort 0-deg scope at the first exposed state (L=20).
_P20 = s5.mesh(20.0)
_pos20, _nrm20, _t20, _ = s5.target_patch(0, 0, _P20, lam=K)
_b20 = s5.search_pose(_P20, PORT, 0.0, _pos20, _nrm20, _t20,
                      s5.access_dir(PORT_NAME), s_range=(60, 240),
                      polar_max=30.0, n_polar=6, n_az=16, n_s=22,
                      require_hard=False, kappa=K)
REF_C = np.array(_b20["tip"], float)
REF_ROLL = float(_b20["roll"])

CASES = [("(a) 固定 0° 镜，L=20", 0.0, 20.0, "fixed"),
         ("(b) 同一固定 0° 镜，L=32", 0.0, 32.0, "fixed"),
         ("(c) 同一固定 0° 镜，L=44", 0.0, 44.0, "fixed"),
         ("(d) 30° 镜重瞄，L=32", 30.0, 32.0, "reaim")]

XL = (-10.0, 152.0)
YL = (-5.0, 112.0)


def arc(ax, c, v1, v2, r, col, lw, label=None, loff=0.0, fsize=7.0, z=9):
    v1 = np.asarray(v1, float); v2 = np.asarray(v2, float)
    v1 = v1 / max(np.linalg.norm(v1), 1e-9); v2 = v2 / max(np.linalg.norm(v2), 1e-9)
    a0 = np.degrees(np.arctan2(v1[1], v1[0])); a1 = np.degrees(np.arctan2(v2[1], v2[0]))
    while a1 - a0 > 180: a1 -= 360
    while a0 - a1 > 180: a0 -= 360
    lo, hi = sorted([a0, a1])
    ax.add_patch(Arc(c, 2 * r, 2 * r, theta1=lo, theta2=hi, color=col, lw=lw, zorder=z))
    if label:
        mid = np.deg2rad((lo + hi) / 2)
        ax.text(c[0] + (r + loff) * np.cos(mid), c[1] + (r + loff) * np.sin(mid),
                label, color=col, fontsize=fsize, fontproperties=F.FONT_B,
                ha="center", va="center", zorder=z + 1,
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.85))


def draw(ax, tag, delta, L, mode):
    r0 = row(delta, L)
    P = s5.mesh(L)
    pos, nrm, t, n = s5.target_patch(0, 0, P, lam=K)
    if mode == "fixed":
        C = REF_C; roll = REF_ROLL
        e = m.evaluate(P, C, PORT, 0.0, roll, pos, nrm, kappa=K)
        r = dict(tip=C.tolist(), roll=roll, V=e["V"], theta=e["theta"], alpha=e["alpha"],
                 beta=e["beta"], depth=e["depth"], cover=e["cover"],
                 usable_hard=e["usable_hard"])
    else:
        r = dict(tip=r0["tip"], roll=r0["roll"], V=r0["V"], theta=r0["theta"],
                 alpha=r0["alpha"], beta=r0["beta"], depth=r0["depth"],
                 cover=r0["cover"], usable_hard=r0["usable_hard"])

    Q = P.reshape(s5.NX, s5.NY, 3); j = s5.NY // 2
    GP = np.asarray(P[fs.GRASP], float); PV = np.asarray(fs.RET_PIVOT, float)
    ax.fill_between([XL[0], 60], -2.2, 0.0, color="#e8d7b0", alpha=0.55, zorder=0)
    ax.plot([XL[0], 60], [0, 0], color="#8d6e63", lw=2.0, zorder=2)
    ax.plot(Q[:, j, 0], Q[:, j, 2], color="#c9971e", lw=2.4, alpha=0.95, zorder=6)
    ax.fill_between(Q[:, j, 0], 0, Q[:, j, 2], color="#f0cf7a", alpha=0.20, zorder=1)
    ax.scatter(pos[:, 0], pos[:, 2], s=22,
               c=(F.GREEN if (r["cover"] or 0) > 0 else "#9aa1aa"),
               edgecolors="white", linewidths=0.4, zorder=12)
    ax.scatter([t[0]], [t[2]], marker="*", s=200, color=F.RED, zorder=14)
    ax.plot([t[0], t[0] + 18 * n[0]], [t[2], t[2] + 18 * n[2]],
            color=F.INK, lw=1.2, ls="-.", zorder=8)

    C = np.array(r["tip"], float); roll = float(r["roll"])
    axis = s5.roll_axis(s5.unit(C - PORT), delta, roll)
    u = s5.unit(C - PORT)
    # shaft: from the tip towards the port, clipped exactly at the right edge
    denom = (PORT[0] - C[0])
    tt = (XL[1] - C[0]) / denom if abs(denom) > 1e-9 else 0.0
    edge = C + tt * (PORT - C)
    ax.plot([C[0], edge[0]], [C[2], edge[2]], color=F.NAVY, lw=3.4,
            solid_capstyle="round", zorder=7, clip_on=True)
    ax.annotate("", xy=(edge[0], edge[2]), xytext=(edge[0] - 14.0, edge[2] - 14.0 * (edge[2] - C[2]) / max(edge[0] - C[0], 1e-9)),
                arrowprops=dict(arrowstyle="-|>", color=F.NAVY, lw=1.6), zorder=8)
    ax.text(edge[0] - 2.0, edge[2] + 2.5, "端口在 x≈223 →", color=F.NAVY, fontsize=6.4,
            fontproperties=F.FONT, ha="right", va="bottom")
    ax.scatter([C[0]], [C[2]], color=F.INK, s=24, zorder=15)
    ax.plot([C[0], C[0] + 26 * axis[0]], [C[2], C[2] + 26 * axis[2]],
            color=F.RED, lw=1.8, zorder=8)
    ax.plot([C[0], t[0]], [C[2], t[2]], color=F.RED, lw=1.0, ls=":", zorder=8)

    arc(ax, (t[0], t[2]), np.array([C[0] - t[0], C[2] - t[2]]), n[:2], 9.0, F.RED, 1.7,
        "θ=%.1f°" % r["theta"], loff=4.5, fsize=6.8)
    vv = np.array([C[0] - PORT[0], C[2] - PORT[2]], float)
    ww = np.array([t[0] - C[0], t[2] - C[2]], float)
    arc(ax, (C[0], C[2]), vv, ww, 9.0, F.NAVY, 1.2, None)
    ax.text(C[0] + 3.0, C[2] - 15.0, "α=%.1f°" % r["alpha"], color=F.NAVY,
            fontsize=6.6, fontproperties=F.FONT_B, ha="left", va="center",
            zorder=12, bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.85))

    ax.plot([PV[0], GP[0]], [PV[2], GP[2]], color=F.ORANGE, lw=2.3,
            solid_capstyle="round", zorder=16)
    ax.scatter([PV[0], GP[0]], [PV[2], GP[2]], color=[F.ORANGE, "white"],
               edgecolors=[F.ORANGE, F.ORANGE], s=[28, 28], zorder=17)

    ax.set_xlim(*XL); ax.set_ylim(*YL)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("x (mm)", fontsize=7.2, fontproperties=F.FONT)
    ax.set_ylabel("z (mm)", fontsize=7.2, fontproperties=F.FONT)
    ax.tick_params(labelsize=6.0)
    ax.grid(alpha=0.12)
    ax.set_title(tag, fontproperties=F.FONT_B, fontsize=8.8, pad=5)
    txt = ("V=%.2f  %s\nθ=%.1f°  α=%.1f°\nβ=%.1f°  d=%.0f mm  cover=%.2f"
           % (r["V"], "硬达标" if r["usable_hard"] else "未达标",
              r["theta"], r["alpha"], r["beta"], r["depth"], r["cover"]))
    ax.text(0.985, 0.03, txt, transform=ax.transAxes, ha="right", va="bottom",
            fontsize=6.6, color="#111827", fontproperties=F.FONT, linespacing=1.35,
            bbox=dict(boxstyle="round,pad=0.26", fc="white", ec="#d1d5db", alpha=0.94),
            zorder=30)
    return r


fig, axes = plt.subplots(1, 4, figsize=(17.4, 6.6), constrained_layout=True)
cells = []
for ax, (tag, delta, L, mode) in zip(axes, CASES):
    r = draw(ax, tag, delta, L, mode)
    cells.append(dict(tag=tag, delta=delta, L=L, port=PORT_NAME, kappa=K,
                      V=r["V"], theta=r["theta"], alpha=r["alpha"],
                      hard=bool(r["usable_hard"]), tip=[float(v) for v in r["tip"]],
                      roll=float(r["roll"])))
fig.suptitle("图 2  同一固定 0° 镜：L=20 起床面随牵拉抬升并前移，固定姿态在 L=32/44 出画；30° 镜重瞄可达",
             fontproperties=F.FONT_B, fontsize=10.8)
fig.text(0.5, 0.012,
         "注：只画 x-z 剖面；蓝杆从镜尖指向端口，端口在 x≈223 出画，右下箭头表示其方向。红虚线为视线，红弧为 θ（视线 vs 目标法向），蓝弧为 α（杆轴 vs 视线）。标为 (3D) 的读数由三维模型重算。",
         ha="center", fontproperties=F.FONT, fontsize=6.9, color="#4b5563")
F.tag("figure", "fig18_v5_success_failure"); F.tag("kappa", K); F.tag("port", PORT_NAME)
F.tag("cells", cells)
F.emit("fig18_v5_success_failure.png", fig)
print("wrote fig18_v5_success_failure.png",
      [(c["L"], c["delta"], round(c["V"], 3), c["hard"]) for c in cells])