# -*- coding: utf-8 -*-
"""v4 Fig 2: what the three angles mean, in one 2D plane."""
import importlib.util, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, Wedge

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
FIGD = os.path.join(ROOT, "figures")
plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["savefig.dpi"] = 210

def load(name,path):
    s=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
e33=load('e33',os.path.join(HERE,'exp_rigid_feasibility.py')); rs=e33.rs; fs=e33.fs
NAVY, RED, GREEN, GREY, INK, ORANGE = "#28618f", "#a83232", "#2e7d5b", "#6b7280", "#111827", "#d97706"

def scene(ax, P, port, delta, tag, L, dx):
    pos, nrm, t, n = e33.state_geometry(P, dx, 1.0)
    vhat = rs.unit(t - port); best = None
    for d in e33.dirs_within(vhat, half_deg=max(delta,1.0)):
        C = e33.tip_for_dir(port, t, d, delta)
        if not e33.valid_tip(port, C, P[fs.TRIS]): continue
        roll = e33.roll_for_axis(rs.unit(C-port), delta, rs.unit(t-C))
        v = rs.RigidScope(port, delta, roll).evaluate(C, pos, nrm, occluder=P[fs.TRIS])
        key = (v["usable"], v["fov"], -abs(v["theta"]-45))
        if best is None or key > best[0]: best=(key,C,v)
    C = best[1] if best else t + 40*n
    v = best[2] if best else dict(theta=120.0, usable=0.0, alpha=30.0)
    # x-z projection
    px, pz = port[0], port[2]; cx, cz = C[0], C[2]; tx, tz = t[0], t[2]
    ax.plot([0, 60], [0, 0], color="#8d6e63", lw=2.2, zorder=1)
    ax.scatter([tx], [tz], marker="*", s=190, color=RED, zorder=9)
    ax.plot([tx, tx + 30*n[0]], [tz, tz + 30*n[2]], color=INK, lw=1.5, ls="-.", zorder=4)
    ax.plot([px, cx], [pz, cz], color=NAVY, lw=3.4, solid_capstyle="round", zorder=5)
    ax.scatter([px], [pz], marker="s", s=60, color="#0f766e", zorder=10)
    ax.plot([cx, tx], [cz, tz], color=RED, lw=1.6, ls=":", zorder=6)
    # look direction from the tip
    look = rs.unit(t - C)
    ax.annotate("", xy=(cx + 24*look[0], cz + 24*look[2]), xytext=(cx, cz),
                arrowprops=dict(arrowstyle="->", color=RED, lw=1.4))
    # shaft direction (port->tip)
    shaft = rs.unit(C - port)
    ax.annotate("", xy=(cx + 20*shaft[0], cz + 20*shaft[2]), xytext=(cx, cz),
                arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.4))
    # alpha at the tip, between shaft (away from port) and look
    a0 = np.degrees(np.arctan2(-shaft[2], -shaft[0]))
    a1 = np.degrees(np.arctan2(look[2], look[0]))
    lo, hi = sorted([a0, a1])
    if hi - lo > 180: lo, hi = hi, lo + 360
    ax.add_patch(Arc((cx, cz), 26, 26, theta1=lo, theta2=hi, color=NAVY, lw=1.5))
    ax.text(cx + 8*np.cos(np.deg2rad((lo+hi)/2)), cz + 8*np.sin(np.deg2rad((lo+hi)/2)),
            "alpha=%.0f" % (hi-lo), color=NAVY, fontsize=7.2, ha="center")
    # delta at the tip, between shaft and optical axis: in the plane this is the
    # angle between the shaft and the dashed optical axis; draw as a second arc
    axis = rs.RigidScope(port, delta, 0 if best is None else 0).geometry(C)["axis"] if False else None
    # theta at the target: between -look (to camera) and the normal
    b0 = np.degrees(np.arctan2(-look[2], -look[0]))
    b1 = np.degrees(np.arctan2(n[2], n[0]))
    lo2, hi2 = sorted([b0, b1])
    if hi2 - lo2 > 180: lo2, hi2 = hi2, lo2 + 360
    col = GREEN if v["usable"] >= 0.9 else RED
    ax.add_patch(Arc((tx, tz), 26, 26, theta1=lo2, theta2=hi2, color=col, lw=1.9))
    ax.text(tx + 9*np.cos(np.deg2rad((lo2+hi2)/2)), tz + 9*np.sin(np.deg2rad((lo2+hi2)/2)),
            "theta=%.0f" % (hi2-lo2), color=col, fontsize=8.0, ha="center", fontweight="bold")
    ax.text(0.02, 0.96, "%s\nL=%d  dx=%d  V=%.0f%%" % (tag, L, dx, 100*v["usable"]),
            transform=ax.transAxes, fontsize=7.8, va="top", color=col, fontweight="bold")
    ax.set_xlim(0, 88); ax.set_ylim(-6, 96)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("x (mm)", fontsize=7.6); ax.set_ylabel("z (mm)", fontsize=7.6)
    ax.tick_params(labelsize=6.6); ax.grid(alpha=0.12)

def main():
    fig, axes = plt.subplots(1, 3, figsize=(14.4, 5.2))
    scene(axes[0], e33.mesh(24), np.array(e33.PORTS["P_high"]), 30.0,
          "(a) success: L=24", 24, 0)
    scene(axes[1], e33.mesh(40), np.array(e33.PORTS["P_high"]), 30.0,
          "(b) failure: L=40, dx=-16", 40, -16)
    ax = axes[2]
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    ax.text(0.02, 0.94, "How to read the angles", fontsize=11, fontweight="bold")
    rows = [
        ("theta (incidence)", "angle between the line of sight\nand the local surface normal", RED),
        ("alpha (shaft vs. sight)", "angle between the port-to-tip shaft\nand the tip-to-target sight line", NAVY),
        ("delta (bevel)", "fixed angle between the shaft\nand the optical axis of a rigid scope", ORANGE),
        ("beta (shaft elevation)", "shaft inclination above the\nhorizontal plane (not theta)", GREY),
    ]
    for i, (name, desc, col) in enumerate(rows):
        y = 0.80 - 0.19*i
        ax.plot([0.03, 0.10], [y, y], color=col, lw=3)
        ax.text(0.13, y+0.02, name, fontsize=9.2, fontweight="bold", color=col, va="center")
        ax.text(0.13, y-0.045, desc, fontsize=7.0, color="#374151", va="center")
    ax.text(0.02, 0.06, "A rigid scope does not choose theta directly:\n"
            "theta is a consequence of the port, the shaft swing,\nthe bevel delta and the moving ROI normal.",
            fontsize=7.4, color=INK)
    fig.suptitle("Figure 2  Three angles that are easy to confuse", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0.02, 1, 0.93])
    fig.savefig(os.path.join(FIGD, "fig18_angle_definition.png"), bbox_inches="tight", facecolor="white")
    print("wrote figures/fig18_angle_definition.png")

if __name__ == "__main__":
    main()
