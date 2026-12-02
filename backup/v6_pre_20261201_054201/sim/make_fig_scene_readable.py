# -*- coding: utf-8 -*-
"""S10: a deliberately low-clutter pose chart.

One question per panel:
  (a) 3D overview: the port, the two rods, the tip, the target, and beta.
  (b)-(d) x-z sections: theta (sight vs surface normal) and, at nominal, el.
  (e) top view: why the camera shaft and the line of sight are nearly orthogonal.
  (f) V vs L: retraction saturates; it cannot repair an incidence failure.
  (g) four repairs, compared by theta.

All numbers are read from sim/results/e27_pose_atlas.json, produced by
sim/exp_pose_atlas.py from the same ray caster as the rest of the report.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mplcompat  # noqa: F401
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Wedge

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIGD = os.path.join(ROOT, "figures")
for _f in [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"]:
    if os.path.exists(_f):
        font_manager.fontManager.addfont(_f)
plt.rcParams["font.family"] = "Microsoft YaHei"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["savefig.dpi"] = 200

_src = open(os.path.join(HERE, "make_fig_pose.py"), encoding="utf-8").read()
_head = _src[:_src.index("MA = evaluate(")]
_ns = {"__file__": os.path.join(HERE, "make_fig_pose.py"), "__name__": "pose_lib"}
exec(compile(_head, "pose_lib", "exec"), _ns)
m = _ns["m"]; ROI0 = _ns["ROI0"]; P16 = _ns["P16"]; P32 = _ns["P32"]

D = json.load(open(os.path.join(HERE, "results/e27_pose_atlas.json"), encoding="utf-8"))
CASE = {g["tag"]: g for g in D["cases"]}
NOM, FAIL, ROI40, RE40, RE30 = (CASE["P1_nominal"], CASE["P2_failure"], CASE["P3_roi40"],
                               CASE["P4_target40"], CASE["P5_reaim30"])
GAL = json.load(open(os.path.join(HERE, "results/_fig15_data.json"), encoding="utf-8"))

NAVY, ORANGE, RED, GREEN, GREY, INK = ("#28618f", "#d97706", "#a83232", "#2e7d5b",
                                         "#6b7280", "#111827")
LBLUE, LRED, LGREEN = "#7fa8c9", "#c0504d", "#4b9b7a"
FLOOR = -0.6


def section(ax, G, P, title, show_tissue=True, show_el=False):
    ax.set_facecolor("#fdfcfa")
    rc = np.array(G["rc"]); C = np.array(G["C"])
    if show_tissue:
        prof = P.reshape(m.NX, m.NY, 3)[:, m.NY // 2, :]
        ax.fill_between(prof[:, 0], prof[:, 2], -6.5, color="#f3ecdb", zorder=0)
        ax.plot(prof[:, 0], prof[:, 2], color="#a98b2f", lw=1.6, zorder=2)
    ax.plot([-6, 98], [FLOOR, FLOOR], color="#8d6e63", lw=1.8, zorder=1)
    ax.add_patch(Wedge((rc[0], rc[2]), 31.0, 25.0, 90.0, facecolor=GREEN, alpha=0.10, lw=0))
    ax.plot([rc[0], rc[0] + 31.0 * np.cos(np.deg2rad(25))],
            [rc[2], rc[2] + 31.0 * np.sin(np.deg2rad(25))], color=GREEN, lw=1.0, ls="--", zorder=3)
    ax.plot([rc[0], rc[0]], [rc[2], rc[2] + 31.0], color=INK, lw=0.9, ls="-.", zorder=3)
    ax.text(rc[0] - 0.7, rc[2] + 31.0, "法向 n", fontsize=7.2, color=INK, ha="right")
    ax.plot([C[0], rc[0]], [C[2], rc[2]], color=RED, lw=1.6, ls=":", zorder=5)
    phi = np.degrees(np.arctan2(C[2] - rc[2], C[0] - rc[0]))
    th = 90.0 - phi
    col = GREEN if th <= 65 else RED
    # draw the arc on the far side of the normal from the sight line, so the
    # label never sits on the shaft or on the C-O segment
    if C[0] < rc[0]:
        a0, a1, mid_deg = phi, 180.0, 0.5 * (phi + 180.0)
    else:
        a0, a1, mid_deg = 0.0, phi, 0.5 * phi
    ax.add_patch(Wedge((rc[0], rc[2]), 11.0, a0, a1,
                       facecolor=("#d8f2e2" if th <= 65 else "#fbe0e0"),
                       ec=col, lw=1.2, alpha=0.95, zorder=4))
    mid = np.deg2rad(mid_deg)
    ax.text(rc[0] + 14.6 * np.cos(mid), rc[2] + 14.6 * np.sin(mid), "θ=%.1f°" % th,
            fontsize=9.0, fontweight="bold", ha="center", va="center", color=col, zorder=12,
            bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.92))
    if show_el:
        el = np.degrees(np.arctan2(C[2] - rc[2], np.hypot(C[0] - rc[0], C[1] - rc[1])))
        ax.add_patch(Wedge((rc[0], rc[2]), 7.5, 0.0, el, facecolor="#e8eef7", ec=NAVY, lw=1.0, zorder=6))
        am = np.deg2rad(el / 2.0)
        ax.text(rc[0] + 9.4 * np.cos(am), rc[2] + 9.4 * np.sin(am), "el=%.1f°" % el,
                fontsize=7.4, color=NAVY, ha="left", va="center", zorder=13)
    Pc = np.array(G["cam_port"])
    ax.plot([Pc[0], C[0]], [Pc[2], C[2]], color=NAVY, lw=2.0, zorder=3)
    ax.scatter(Pc[0], Pc[2], color=NAVY, marker="s", s=30, zorder=6, edgecolor="white", lw=0.5)
    Pr = np.array(G["ret_port"]); g = np.array(G["grasp"])
    ax.plot([Pr[0], g[0]], [Pr[2], g[2]], color=ORANGE, lw=1.7, ls=(0, (5, 2)), zorder=3)
    ax.scatter(g[0], g[2], color=ORANGE, s=22, zorder=6, edgecolor="white", lw=0.4)
    ax.scatter(C[0], C[2], color="#0b1220", s=36, zorder=8)
    ax.scatter(rc[0], rc[2], color=RED, s=110, marker="*", zorder=9)
    ax.text(C[0] + 1.1, C[2] + 1.0, "镜尖 C", fontsize=7.2, color="#0b1220")
    ax.text(rc[0] - 1.4, rc[2] - 3.4, "目标", fontsize=7.2, color=RED, ha="right")
    ax.text(0.02, 0.05, "O %.0f%%   I %.0f%%   V %.0f%%" % (100 * G["O"], 100 * G["I"], 100 * G["V"]),
            transform=ax.transAxes, fontsize=7.6, fontweight="bold", va="bottom",
            color=(GREEN if G["V"] >= 0.9 else RED),
            bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.92))
    ax.set_xlim(6, 98); ax.set_ylim(-4, 42)
    ax.set_xlabel("x (mm)", fontsize=7.4); ax.set_ylabel("z (mm)", fontsize=7.4)
    ax.tick_params(labelsize=6.8); ax.grid(alpha=0.10)
    ax.set_title(title, fontsize=8.0, pad=4)


fig = plt.figure(figsize=(17.6, 11.2))
gs = fig.add_gridspec(2, 4, left=0.035, right=0.988, top=0.845, bottom=0.075,
                      wspace=0.17, hspace=0.30, height_ratios=[1.0, 0.94])

ax = fig.add_subplot(gs[0, 0], projection="3d")
Q = P32.reshape(m.NX, m.NY, 3)
ax.plot_surface(Q[:, :, 0], Q[:, :, 1], Q[:, :, 2], color="#e2bd58", alpha=0.10,
                linewidth=0.03, edgecolor="#8a6d1a", shade=True, rstride=7, cstride=7)
ax.plot([0, 56, 56, 0, 0], [-28, -28, 28, 28, -28], [FLOOR - 0.8] * 5,
        color="#9c8f7d", lw=0.8)
Pc = np.array(NOM["cam_port"])
for G, col, ls in ((FAIL, RED, "-"), (RE40, "#0f6b5c", "--")):
    C = np.array(G["C"])
    ax.plot([Pc[0], C[0]], [Pc[1], C[1]], [Pc[2], C[2]], color=col, lw=2.0, ls=ls, zorder=6)
    ax.scatter(*C, color=col, s=40, depthshade=False, zorder=9)
ax.scatter(*Pc, color=NAVY, marker="s", s=34, depthshade=False, zorder=7)
ax.text(Pc[0], Pc[1], Pc[2] + 5.0, "镜端口", fontsize=6.2, color=NAVY)
Cf = np.array(FAIL["C"])
Hp = np.array([Cf[0], Cf[1], Pc[2]])
ax.plot([Pc[0], Hp[0]], [Pc[1], Hp[1]], [Pc[2], Hp[2]], color=GREY, lw=0.9, ls=":")
ax.plot([Hp[0], Cf[0]], [Hp[1], Cf[1]], [Hp[2], Cf[2]], color=GREY, lw=0.9, ls=":")
ax.text(0.5 * (Pc[0] + Hp[0]), 0.5 * (Pc[1] + Hp[1]), Pc[2] - 4.5,
        "水平投影", fontsize=5.8, color=GREY)
ax.text(Hp[0] + 1.0, Hp[1], 0.5 * (Pc[2] + Cf[2]), "β=21.7°", fontsize=6.4, color=NAVY)
g = np.array(FAIL["grasp"]); Pr = np.array(FAIL["ret_port"])
ax.plot([Pr[0], g[0]], [Pr[1], g[1]], [Pr[2], g[2]], color=ORANGE, lw=2.0, zorder=5)
ax.scatter(*Pr, color=ORANGE, marker="^", s=38, depthshade=False, zorder=6)
ax.scatter(*g, color=ORANGE, s=30, depthshade=False, zorder=6)
ax.scatter(ROI0[0], 0, -0.6, color=RED, marker="*", s=110, depthshade=False, zorder=9)
ax.scatter(FAIL["rc"][0], 0, -0.6, color="#7f1d1d", marker="*", s=90, depthshade=False, zorder=9)
ax.text(ROI0[0], 0, 4.0, "O", fontsize=7.4, color=RED, ha="center")
ax.text(FAIL["rc"][0], 0, 4.0, "O'", fontsize=7.4, color="#7f1d1d", ha="center")
ax.set_xlim(8, 112); ax.set_ylim(-66, 68); ax.set_zlim(-2, 42)
ax.set_box_aspect((104, 134, 44))
ax.view_init(22, -62)
ax.tick_params(labelsize=5.8, pad=-3)
ax.set_xlabel("x", fontsize=6.4, labelpad=-8)
ax.set_ylabel("y", fontsize=6.4, labelpad=-8)
ax.set_zlabel("z (mm)", fontsize=6.4, labelpad=-7)
ax.grid(alpha=0.04)
ax.set_title("(a) 三维：镜杆、牵拉杆、两种镜尖", fontsize=8.0, pad=-2)
ax.text2D(0.01, 0.02, "红实线=失败姿态的镜杆\n绿虚线=修复后的镜杆\n橙=牵拉杆", transform=ax.transAxes,
          fontsize=6.0, color="#374151")

ax = fig.add_subplot(gs[0, 1])
section(ax, NOM, P16, "(b) 标称（L=16）：θ=60.0°", show_el=True)
ax = fig.add_subplot(gs[0, 2])
section(ax, FAIL, P32, "(c) 失败（L=32）：θ=67.7°")
ax = fig.add_subplot(gs[0, 3])
section(ax, RE40, P32, "(d) 只动镜头：θ=50.0°")

ax = fig.add_subplot(gs[1, 0])
ax.set_facecolor("#fdfcfa"); ax.set_aspect("equal")
ax.plot([0, 56, 56, 0, 0], [-28, -28, 28, 28, -28], color="#c9c1b3", lw=0.8, ls=":")
for G, col, lab, ls in ((NOM, LBLUE, "标称", "-"), (FAIL, NAVY, "失败", "-"), (RE40, "#0f6b5c", "修复", "--")):
    C = np.array(G["C"]); Pp = np.array(G["cam_port"])
    ax.plot([Pp[0], C[0]], [Pp[1], C[1]], color=col, lw=2.0, ls=ls)
    ax.scatter(Pp[0], Pp[1], color=col, marker="s", s=26, zorder=6, edgecolor="white", lw=0.5)
    ax.scatter(C[0], C[1], color=col, s=24, zorder=7, edgecolor="white", lw=0.5)
g = np.array(FAIL["grasp"]); Pr = np.array(FAIL["ret_port"])
ax.plot([Pr[0], g[0]], [Pr[1], g[1]], color=ORANGE, lw=1.8)
ax.scatter(Pr[0], Pr[1], color=ORANGE, marker="^", s=34, zorder=6)
ax.scatter(g[0], g[1], color=ORANGE, s=22, zorder=6)
ax.scatter(ROI0[0], 0, color=RED, marker="*", s=95, zorder=9)
ax.scatter(FAIL["rc"][0], 0, color="#7f1d1d", marker="*", s=80, zorder=9)
ax.annotate("", xy=(FAIL["rc"][0], 0), xytext=(ROI0[0], 0),
            arrowprops=dict(arrowstyle="->", color="#7f1d1d", lw=1.2, ls="--"))
ax.text(30, 4.0, "目标左移 16 mm", fontsize=6.6, color="#7f1d1d", ha="center")
ax.set_xlim(8, 112); ax.set_ylim(-66, 40)
ax.set_xlabel("x (mm)", fontsize=7.2); ax.set_ylabel("y (mm)", fontsize=7.2)
ax.tick_params(labelsize=6.6); ax.grid(alpha=0.10)
ax.set_title("(e) 俯视：镜杆方位 104.5°，视线在 x–z 面内", fontsize=8.0, pad=4)
ax.text(0.02, 0.96, "两根杆从两侧斜插。\n镜杆不在 y=0 剖面里；\n三维仰角 β 只有 21.7°。",
        transform=ax.transAxes, fontsize=6.4, color="#374151", va="top",
        bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="#cbd5e1", lw=0.5, alpha=0.9))

ax = fig.add_subplot(gs[1, 1:3])
ax.set_facecolor("#fdfcfa")
cols = {"0": "#2e7d5b", "-8": "#b45309", "-16": "#a83232", "-24": "#6b21a8"}
for k in ("0", "-8", "-16", "-24"):
    c = GAL["curves"][k]
    ax.plot(c["L"], c["V"], color=cols[k], lw=1.8, marker="o", ms=3.0,
            label="Δx = %s mm，固定 θ = %.1f°" % (k, c["theta"]))
ax.axhline(0.9, color=INK, ls="--", lw=1.0)
ax.text(1.0, 0.915, "V=0.9", fontsize=6.6, color=INK)
ax.annotate("拉满 44 mm 仍是 0", xy=(44, 0.0), xytext=(20, 0.20), fontsize=7.0, color=RED,
            arrowprops=dict(arrowstyle="->", color=RED, lw=0.8))
ax.set_xlabel("牵拉量 L (mm)", fontsize=7.6)
ax.set_ylabel("可用可见率 V", fontsize=7.6)
ax.set_xlim(-1, 46); ax.set_ylim(-0.03, 1.08)
ax.legend(fontsize=6.2, frameon=False, loc="upper right")
ax.tick_params(labelsize=6.8); ax.grid(alpha=0.12)
ax.set_title("(f) 再拉没有用：V 在入射角受限时与 L 无关", fontsize=8.2, pad=4)

ax = fig.add_subplot(gs[1, 3])
ax.set_facecolor("#fdfcfa")
names = ["固定\n(el 30)", "同高度\n重瞄", "绕 ROI\nel 40", "绕目标\nel 40"]
vals = [FAIL["theta"], RE30["theta"], ROI40["theta"], RE40["theta"]]
cols2 = [RED, "#b45309", "#1f4e79", GREEN]
bars = ax.bar(np.arange(4), vals, color=cols2, width=0.62, edgecolor="white", lw=0.8)
for b, v in zip(bars, vals):
    ax.text(b.get_x() + b.get_width() / 2, v + 1.2, "%.1f°" % v, ha="center", fontsize=7.0,
            color=INK, fontweight="bold")
ax.axhline(65, color=INK, ls="--", lw=1.0)
ax.text(3.42, 66.2, "65° 上限", fontsize=6.4, color=INK, ha="right")
ax.set_xticks(np.arange(4)); ax.set_xticklabels(names, fontsize=6.2)
ax.set_ylabel("实际入射角 θ (°)", fontsize=7.4)
ax.set_ylim(40, 76)
ax.tick_params(labelsize=6.8); ax.grid(axis="y", alpha=0.12)
ax.set_title("(g) 四种修复的 θ", fontsize=8.0, pad=4)

fig.text(0.5, 0.955, "补充图 S10　把姿态摊开看：镜尖、镜杆、牵拉杆、视线各在哪，各是多少度",
         ha="center", fontsize=12.2, fontweight="bold")
fig.text(0.5, 0.908,
         "θ = 视线与组织法向的夹角；β = 镜杆自身仰角（21.7°）；el = 镜尖相对 ROI 的仰角（30°）。"
         "三者不是同一个量。失败帧里 O=100%，但镜尖 C 一步没动、目标左移 16 mm，"
         "θ 从 60.0° 升到 67.7°，于是 V=min(O,I)=0。",
         ha="center", fontsize=7.6, color="#374151")
fig.text(0.5, 0.040,
         "修复不需要“把镜头抬得很高”：保持 el=30°、把镜尖随目标横移 16 mm 到 (61.0, 0, 21.9)，"
         "θ 就回到 60.0°；抬高到 el=40° 则 θ=50.0°。真正必须动的是镜尖的位置/朝向，而不是牵拉量。",
         ha="center", fontsize=7.4, color="#0f6b5c")
fig.savefig(os.path.join(FIGD, "figS10_scene_readable.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)
print("wrote figures/figS10_scene_readable.png")