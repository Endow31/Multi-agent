# -*- coding: utf-8 -*-
"""S7 (v2): three poses in a controlled oblique view, plus the two projections
that actually answer the reader's question:

  (d) x-y  : where the camera shaft and the retraction shaft are, from above
  (e) x-z  : the three poses overlaid, with the 65-deg acceptance wedge
  (f)      : rigid-scope coverage, delta = 0/30/70

Keeping the 3D but limiting it to ONE oblique frame; the other five panels are
orthographic so nothing is hidden behind the tissue.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mplcompat  # noqa: F401
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Wedge, Rectangle, Circle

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
cyl = _ns["cyl"]; fov_pyramid = _ns["fov_pyramid"]

D7 = json.load(open(os.path.join(HERE, "results/e27_pose_atlas.json"), encoding="utf-8"))
CASES = {g["tag"]: g for g in D7["cases"]}
NOM, FAIL, BROAD, RE = (CASES["P1_nominal"], CASES["P2_failure"],
                        CASES["P3_roi40"], CASES["P4_target40"])
D8 = json.load(open(os.path.join(HERE, "results/e28_closeup.json"), encoding="utf-8"))
NAVY, NAVY2, ORANGE, RED, GREEN, GREY, INK = ("#28618f", "#7fa8c9", "#d97706", "#a83232",
                                              "#2e7d5b", "#6b7280", "#111827")
FLOOR = -0.6


def scene(ax, G, P, title, tag):
    Q = P.reshape(m.NX, m.NY, 3)
    ax.plot_surface(Q[:, :, 0], Q[:, :, 1], Q[:, :, 2], color="#e2bd58", alpha=0.16,
                    linewidth=0.06, edgecolor="#8a6d1a", shade=True, rstride=4, cstride=4)
    ax.plot([0, 56, 56, 0, 0], [-28, -28, 28, 28, -28], [FLOOR - 0.8] * 5,
            color="#9c8f7d", lw=0.8)
    rc = np.array(G["rc"]); C = np.array(G["C"])
    roi = m.roi_patch(rc, half=6.5, n=7)
    d = roi - C; dist = np.linalg.norm(d, axis=1); dirs = d / dist[:, None]
    theta = np.degrees(np.arccos(np.clip(-dirs[:, 2], -1, 1)))
    ax.scatter(roi[:, 0], roi[:, 1], roi[:, 2] + 0.6,
               c=["#2e7d5b" if t <= 65 else "#a83232" for t in theta],
               s=42, marker="s", depthshade=False, zorder=14, edgecolors="none")
    tt = np.linspace(0, 2 * np.pi, 72)
    rr = 26.0 * np.tan(np.deg2rad(65))
    ax.plot(rc[0] + rr * np.cos(tt), rc[1] + rr * np.sin(tt), np.full_like(tt, rc[2] + 26.0),
            color="#8f9aa8", lw=0.8, ls=(0, (4, 3)))
    for k in range(8):
        a = 2 * np.pi * k / 8
        ax.plot([rc[0], rc[0] + rr * np.cos(a)], [rc[1], rc[1] + rr * np.sin(a)],
                [rc[2], rc[2] + 26.0], color="#b6c0cc", lw=0.45, alpha=0.75)
    ax.plot([rc[0], rc[0]], [rc[1], rc[1]], [rc[2], rc[2] + 30], color=INK, lw=1.0, ls="-.")
    ax.plot([C[0], rc[0]], [C[1], rc[1]], [C[2], rc[2]], color=RED, lw=1.8, ls=":")
    g = np.array(G["grasp"]); Pr = np.array(G["ret_port"])
    cyl(ax, Pr, g, 2.4, ORANGE, alpha=1.0, n=16)
    ax.plot([Pr[0], g[0]], [Pr[1], g[1]], [Pr[2], g[2]], color="white", lw=4.6,
            alpha=0.55, zorder=20)
    ax.plot([Pr[0], g[0]], [Pr[1], g[1]], [Pr[2], g[2]], color=ORANGE, lw=2.4, zorder=21)
    ax.scatter(*Pr, color=ORANGE, s=60, marker="^", depthshade=False, zorder=22,
               edgecolor="white", lw=0.8)
    ax.scatter(*g, color=ORANGE, s=54, depthshade=False, zorder=22, edgecolor="white", lw=0.8)
    Pc = np.array(G["cam_port"])
    cyl(ax, Pc, C, 2.9, NAVY, alpha=1.0, n=16)
    ax.plot([Pc[0], C[0]], [Pc[1], C[1]], [Pc[2], C[2]], color=NAVY, lw=0.7, alpha=0.5)
    ax.scatter(*Pc, color=NAVY, s=52, marker="s", depthshade=False, zorder=15)
    ax.scatter(*C, color="#0b1220", s=38, depthshade=False, zorder=17)
    aim = (rc - C) / np.linalg.norm(rc - C)
    fov_pyramid(ax, C, aim, 28.0, color=NAVY2)
    ax.set_xlim(6, 116); ax.set_ylim(-72, 72); ax.set_zlim(-2, 46)
    ax.set_box_aspect((110, 144, 48))
    ax.view_init(22, -58)
    ax.tick_params(labelsize=6.0, pad=-3)
    ax.set_xlabel("x", fontsize=6.8, labelpad=-9)
    ax.set_ylabel("y", fontsize=6.8, labelpad=-9)
    ax.set_zlabel("z (mm)", fontsize=6.8, labelpad=-7)
    ax.grid(alpha=0.04)
    ax.set_title(title, fontsize=8.4, pad=-6)
    ax.text2D(0.005, 0.995, tag, transform=ax.transAxes, fontsize=9.2, fontweight="bold",
              va="top", color=(GREEN if G["V"] >= 0.9 else RED),
              bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.95))
    ax.text2D(0.005, 0.885, "O%.0f / I%.0f / V%.0f%%" % (100 * G["O"], 100 * G["I"], 100 * G["V"]),
              transform=ax.transAxes, fontsize=7.1, va="top", color="#374151",
              bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.95))


fig = plt.figure(figsize=(17.4, 11.2))
gs = fig.add_gridspec(2, 3, height_ratios=[1.18, 0.92],
                      left=0.022, right=0.980, top=0.845, bottom=0.080,
                      wspace=0.10, hspace=0.20)

ax = fig.add_subplot(gs[0, 0], projection="3d")
scene(ax, NOM, P16, "(a) 标称：拉 16 mm，目标在光轴上", "θ=60.0°   V=100%")
ax = fig.add_subplot(gs[0, 1], projection="3d")
scene(ax, FAIL, P32, "(b) 失败：拉 32 mm，目标左移 16 mm", "θ=67.7°   V=0%")
ax = fig.add_subplot(gs[0, 2], projection="3d")
scene(ax, RE, P32, "(c) 修复：只把镜尖绕目标抬到 40°", "θ=50.0°   V=100%")

# ---------------------------------------------------------------- (d) top view
ax = fig.add_subplot(gs[1, 0])
ax.set_facecolor("#fdfcfa"); ax.set_aspect("equal")
ax.plot([0, 56, 56, 0, 0], [-28, -28, 28, 28, -28], color="#c9c1b3", lw=0.9, ls=":")
for G, col, lab in ((NOM, NAVY2, "标称"), (FAIL, NAVY, "失败"), (RE, "#0f6b5c", "修复")):
    C = np.array(G["C"]); Pc = np.array(G["cam_port"])
    ax.plot([Pc[0], C[0]], [Pc[1], C[1]], color=col, lw=2.2)
    ax.scatter(Pc[0], Pc[1], color=col, marker="s", s=44, zorder=6, edgecolor="white", lw=0.7)
    ax.scatter(C[0], C[1], color=col, s=32, zorder=7, edgecolor="white", lw=0.7)
Pr = np.array(FAIL["ret_port"]); g = np.array(FAIL["grasp"])
ax.plot([Pr[0], g[0]], [Pr[1], g[1]], color=ORANGE, lw=2.2)
ax.scatter(Pr[0], Pr[1], color=ORANGE, marker="^", s=46, zorder=6, edgecolor="white", lw=0.7)
ax.scatter(g[0], g[1], color=ORANGE, s=28, zorder=6, edgecolor="white", lw=0.7)
ax.text(Pr[0] + 2.5, Pr[1] + 3.0, "牵拉端口\n(104, 62, 34)", fontsize=6.6, color=ORANGE)
ax.text(g[0] + 1.0, g[1] - 6.5, "抓持点 g", fontsize=6.6, color=ORANGE)
ax.scatter(ROI0[0], 0, color=RED, marker="*", s=120, zorder=9)
ax.scatter(FAIL["rc"][0], 0, color="#7f1d1d", marker="*", s=120, zorder=9)
ax.text(ROI0[0] + 1.5, 10, "ROI O", fontsize=6.8, color=RED)
ax.text(FAIL["rc"][0] - 1.0, -20, "失败目标", fontsize=6.8, color="#7f1d1d", ha="right")
ax.annotate("", xy=(92, -58), xytext=(92, 0), arrowprops=dict(arrowstyle="<->", color=GREY, lw=0.9))
ax.text(93.5, -28, "58 mm", fontsize=6.6, color=GREY)
ax.set_xlim(0, 118); ax.set_ylim(-66, 70)
ax.set_xlabel("x (mm)", fontsize=7.6); ax.set_ylabel("y (mm)", fontsize=7.6)
ax.tick_params(labelsize=6.8); ax.grid(alpha=0.12)
ax.set_title("(d) 俯视：两根杆从两侧斜插，镜杆方位 104.5°", fontsize=8.4, pad=5)

# ---------------------------------------------------------------- (e) x-z
ax = fig.add_subplot(gs[1, 1])
ax.set_facecolor("#fdfcfa")
prof = P32.reshape(m.NX, m.NY, 3)[:, m.NY // 2, :]
ax.fill_between(prof[:, 0], prof[:, 2], -7.0, color="#f3ecdb", zorder=0)
ax.plot(prof[:, 0], prof[:, 2], color="#a98b2f", lw=1.8, zorder=2)
ax.plot([-6, 96], [FLOOR, FLOOR], color="#8d6e63", lw=2.0, zorder=1)
rc = np.array(FAIL["rc"])
ax.add_patch(Wedge((rc[0], rc[2]), 36, 25.0, 90.0, facecolor=GREEN, alpha=0.10, lw=0))
ax.plot([rc[0], rc[0] + 36 * np.cos(np.deg2rad(25))],
        [rc[2], rc[2] + 36 * np.sin(np.deg2rad(25))], color=GREEN, lw=1.1, ls="--")
ax.plot([rc[0], rc[0]], [rc[2], rc[2] + 36], color=INK, lw=1.0, ls="-.")
for G, col, lab, ls in ((NOM, NAVY2, "标称", "--"), (FAIL, NAVY, "失败", "-"),
                        (RE, "#0f6b5c", "修复", "-")):
    C = np.array(G["C"]); Pc = np.array(G["cam_port"])
    ax.plot([Pc[0], C[0]], [Pc[2], C[2]], color=col, lw=2.0, ls=ls, zorder=4)
    ax.plot([C[0], G["rc"][0]], [C[2], -0.6], color=col, lw=1.1, ls=":", zorder=4)
    ax.scatter(C[0], C[2], color=col, s=34, zorder=7)
ax.annotate("镜尖不动\n(77.0, 0, 21.9)", xy=(FAIL["C"][0], FAIL["C"][2]),
            xytext=(FAIL["C"][0] - 14, FAIL["C"][2] - 9.5), fontsize=6.9, color=INK,
            arrowprops=dict(arrowstyle="->", color=INK, lw=0.7))
ax.annotate("", xy=(22, -1.6), xytext=(38, -1.6),
            arrowprops=dict(arrowstyle="->", color="#7f1d1d", lw=1.5))
ax.text(30, -4.2, "-16 mm", fontsize=6.9, color="#7f1d1d", ha="center")
ax.set_xlim(6, 98); ax.set_ylim(-5, 38)
ax.set_xlabel("x (mm)", fontsize=7.6); ax.set_ylabel("z (mm)", fontsize=7.6)
ax.tick_params(labelsize=6.8); ax.grid(alpha=0.12)
ax.legend(handles=[plt.Line2D([], [], color=NAVY2, ls="--", lw=1.8, label="标称"),
                   plt.Line2D([], [], color=NAVY, ls="-", lw=1.8, label="失败"),
                   plt.Line2D([], [], color="#0f6b5c", ls="-", lw=1.8, label="修复")],
          fontsize=6.6, frameon=True, facecolor="white", edgecolor="none", framealpha=0.9, loc="upper right")
ax.set_title("(e) 侧视：三种姿态叠在一起，θ 是视线与法向的夹角", fontsize=8.4, pad=5)

# ------------------------------------------------------- (f) rigid coverage
ax = fig.add_subplot(gs[1, 2])
ax.set_facecolor("#fdfcfa")
labels = ["标称", "失败", "绕 ROI\n40°", "绕目标\n40°"]
order = [NOM, FAIL, BROAD, RE]
w = 0.25
cols = ["#94a3b8", "#c98a2e", "#28618f"]
for k, dl in enumerate((0, 30, 70)):
    vals = [g["rigid"][k]["V"] for g in order]
    F = [g["rigid"][k]["F"] for g in order]
    ax.bar(np.arange(4) + (k - 1) * w, vals, width=w, color=cols[k], label="δ=%d°" % dl,
           edgecolor="white", lw=0.7)
    for i, (v, f) in enumerate(zip(vals, F)):
        ax.text(i + (k - 1) * w, v + 0.02, "%.2f" % v, ha="center", fontsize=6.2, color=INK)
        if f < 0.5:
            ax.text(i + (k - 1) * w, 0.05, "F=0", ha="center", fontsize=5.6, color="white", rotation=90)
ax.axhline(0.9, color=INK, ls="--", lw=1.0)
ax.text(3.45, 0.915, "V=0.9", fontsize=6.4, color=INK, ha="right")
ax.set_xticks(np.arange(4)); ax.set_xticklabels(labels, fontsize=6.9)
ax.set_ylabel("硬镜可用可见率 V", fontsize=7.6)
ax.set_ylim(0, 1.16)
ax.legend(fontsize=6.7, frameon=False, ncol=3, loc="upper center",
          title="光轴—杆轴夹角 δ", title_fontsize=6.5)
ax.tick_params(labelsize=7); ax.grid(axis="y", alpha=0.12)
ax.set_title("(f) 硬镜约束：δ 固定后还剩多少", fontsize=8.4, pad=5)
ax.text(0.02, 0.02, "α（杆轴—视线）：%.0f° / %.0f° / %.0f° / %.0f°" %
        (NOM["alpha"], FAIL["alpha"], BROAD["alpha"], RE["alpha"]),
        transform=ax.transAxes, fontsize=6.1, color="#4b5563", va="bottom")

fig.text(0.5, 0.955, "补充图 S7　同一场景、两根杆、三个时刻：失败的姿态究竟长什么样",
         ha="center", fontsize=12.6, fontweight="bold")
fig.text(0.5, 0.908,
         "橙色＝牵拉杆（端口→抓持点），蓝色＝镜杆（端口→镜尖），紫点＝ROI 采样（绿 θ≤65°，红 θ>65°）。"
         "失败帧的组织已完全抬离（O=100%），但镜尖没动、目标横移 16 mm，θ=67.7°；修复帧只动镜尖，θ=50.0°。",
         ha="center", fontsize=7.9, color="#374151")
fig.text(0.5, 0.046,
         "面板 (f) 是必须写进论文的保留：现有仿真的杆轴与视线夹角 α≈84–89°，等价于可弯镜头；"
         "固定 δ 的硬镜在标称姿态就看不全（δ=0/30° 的 F=0 是视场外，不是遮挡）。",
         ha="center", fontsize=7.7, color=RED)
fig.savefig(os.path.join(FIGD, "figS7_pose_scene3d.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)
print("wrote figures/figS7_pose_scene3d.png")
