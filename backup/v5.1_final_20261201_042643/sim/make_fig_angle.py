# -*- coding: utf-8 -*-
"""Supplementary figure S6: the angle, and the two ports, without 3D clutter.

(a) x-z section: what theta is (sight vs surface normal), what h/d/r are,
    and where the 65-deg acceptance boundary sits.
(b) x-y top view: the two ports are 58 mm / 62 mm off the working plane, so the
    camera shaft leaves the tip almost sideways. This is a TRUE orthographic
    projection, unlike the x-z projection of the shaft.
(c) nominal pose.  (d) failure pose: same tip, target moved 16 mm.

Numbers: sim/results/e27_pose_atlas.json.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mplcompat  # noqa: F401
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Wedge, FancyArrowPatch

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
CASES = {g["tag"]: g for g in D["cases"]}
NOM, FAIL = CASES["P1_nominal"], CASES["P2_failure"]
NAVY, ORANGE, RED, GREEN, GREY, INK = "#28618f", "#d97706", "#a83232", "#2e7d5b", "#6b7280", "#111827"
FLOOR = -0.6
H = 22.5
BND = H * np.tan(np.deg2rad(65.0))   # 48.251 mm


def section(ax, G, P, tag, show_tissue=True, show_boundary=True):
    ax.set_facecolor("#fdfcfa")
    rc = np.array(G["rc"]); C = np.array(G["C"])
    if show_tissue:
        prof = P.reshape(m.NX, m.NY, 3)[:, m.NY // 2, :]
        ax.fill_between(prof[:, 0], prof[:, 2], -7.0, color="#f3ecdb", zorder=0)
        ax.plot(prof[:, 0], prof[:, 2], color="#a98b2f", lw=1.9, zorder=2)
    ax.plot([-6, 96], [FLOOR, FLOOR], color="#8d6e63", lw=2.0, zorder=1)
    ax.plot([rc[0], rc[0]], [rc[2], rc[2] + 33], color=INK, lw=1.1, ls="-.", zorder=3)
    ax.text(rc[0] - 0.8, rc[2] + 33.5, "法向 n", fontsize=8.0, color=INK, ha="right")
    # acceptance wedge: 65 deg from the normal
    ax.add_patch(Wedge((rc[0], rc[2]), 34, 25.0, 90.0, facecolor=GREEN, alpha=0.10, lw=0))
    ax.plot([rc[0], rc[0] + 34 * np.cos(np.deg2rad(25))],
            [rc[2], rc[2] + 34 * np.sin(np.deg2rad(25))], color=GREEN, lw=1.2, ls="--", zorder=3)
    if show_boundary:
        B = rc[0] + BND
        # The 65-deg locus is a cone, not a point: draw where it crosses z=h.
        ax.plot([rc[0], B], [rc[2] + H, rc[2] + H], color=RED, lw=0.9, ls=(0, (2, 2)), alpha=0.8)
        ax.scatter(B, rc[2] + H, marker="v", s=52, color=RED, zorder=9)
    ax.plot([C[0], rc[0]], [C[1] * 0 + C[2], rc[2]], color=RED, lw=1.9, ls=":", zorder=5)
    ax.scatter(C[0], C[2], color="#0b1220", s=48, zorder=8)
    ax.scatter(rc[0], rc[2], color=RED, s=150, marker="*", zorder=10)
    phi = np.degrees(np.arctan2(C[2] - rc[2], C[0] - rc[0]))
    th = 90.0 - phi
    ax.add_patch(Wedge((rc[0], rc[2]), 15.5, phi, 90.0,
                       facecolor=("#d8f2e2" if th <= 65 else "#fbe0e0"),
                       ec=(GREEN if th <= 65 else RED), lw=1.3, alpha=0.95, zorder=4))
    mid = np.deg2rad((phi + 90.0) / 2.0)
    ax.text(rc[0] + 19.5 * np.cos(mid), rc[2] + 19.5 * np.sin(mid), "θ=%.1f°" % th,
            fontsize=10.4, fontweight="bold", ha="center", va="center",
            color=(GREEN if th <= 65 else RED), zorder=12,
            bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.92))
    # h and d
    ax.plot([C[0], C[0]], [rc[2], C[2]], color=GREY, lw=0.9, ls=":")
    ax.plot([rc[0], C[0]], [rc[2], rc[2]], color=GREY, lw=0.9, ls=":")
    ax.annotate("", xy=(C[0], rc[2]), xytext=(C[0], C[2]),
                arrowprops=dict(arrowstyle="<->", color=GREY, lw=0.8))
    ax.annotate("", xy=(rc[0], rc[2] - 2.2), xytext=(C[0], rc[2] - 2.2),
                arrowprops=dict(arrowstyle="<->", color=GREY, lw=0.8))
    ax.text(C[0] + 1.6, (rc[2] + C[2]) / 2, "h=%.1f" % H, fontsize=7.2, color=GREY, va="center")
    ax.text((rc[0] + C[0]) / 2, rc[2] - 4.2, "d=%.1f" % abs(C[0] - rc[0]),
            fontsize=7.2, color=GREY, ha="center")
    ax.text(rc[0] - 1.0, rc[2] + 2.0, "目标 O", fontsize=7.8, color=RED, ha="right")
    ax.text(C[0] + 1.2, C[2] + 1.2, "镜尖 C", fontsize=7.8, color="#0b1220")
    ax.text(0.02, 0.965, tag, transform=ax.transAxes, fontsize=9.4, fontweight="bold",
              va="top", color=(GREEN if G["V"] >= 0.9 else RED),
              bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.92))
    ax.text(0.02, 0.862, "O %.0f%%   I %.0f%%   V %.0f%%" %
              (100 * G["O"], 100 * G["I"], 100 * G["V"]),
              transform=ax.transAxes, fontsize=8.8, fontweight="bold", va="top",
              color=(GREEN if G["V"] >= 0.9 else RED),
              bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.92))
    ax.text(0.02, 0.755, "θ∈[%.1f°, %.1f°]（ROI 内 49 点）" % (G["theta_min"], G["theta_max"]),
              transform=ax.transAxes, fontsize=7.2, color="#4b5563", va="top",
              bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.9))
    ax.set_xlim(6, 96); ax.set_ylim(-4, 37)
    ax.set_xlabel("x (mm)", fontsize=8.2); ax.set_ylabel("z (mm)", fontsize=8.2)
    ax.tick_params(labelsize=7.2); ax.grid(alpha=0.12)


fig = plt.figure(figsize=(16.4, 10.6))
gs = fig.add_gridspec(2, 2, left=0.055, right=0.985, top=0.875, bottom=0.075,
                      wspace=0.16, hspace=0.22)

# ---------------------------------------------------------------- (a) definition
ax = fig.add_subplot(gs[0, 0])
section(ax, CASES["P1_nominal"], P16, "(a) θ 的定义：视线 CO 与组织法向 n 的夹角", show_tissue=False)
ax.text(0.98, 0.03,
          "θ = arctan(d/h)\nθ≤65° 等价于 d ≤ h·tan65° = %.1f mm" % BND,
          transform=ax.transAxes, fontsize=7.8, color="#374151", ha="right", va="bottom",
          bbox=dict(boxstyle="round,pad=0.3", fc="#f8fafc", ec="#cbd5e1", lw=0.6))

# ---------------------------------------------------------------- (b) top view
ax = fig.add_subplot(gs[0, 1])
ax.set_facecolor("#fdfcfa")
ax.plot([0, 56, 56, 0, 0], [-28, -28, 28, 28, -28], color="#c9c1b3", lw=0.9, ls=":")
for G, col, lab, off in ((NOM, "#7fa8c9", "标称", 0), (FAIL, NAVY, "失败", 0)):
    C = np.array(G["C"]); Pc = np.array(G["cam_port"])
    ax.plot([Pc[0], C[0]], [Pc[1], C[1]], color=col, lw=2.2, alpha=0.95)
    ax.scatter(Pc[0], Pc[1], color=col, marker="s", s=44, zorder=6, edgecolor="white", lw=0.6)
    ax.scatter(C[0], C[1], color=col, s=34, zorder=7, edgecolor="white", lw=0.6)
    ax.text(C[0] + 1.5, C[1] + 3.0, "镜尖 %s" % lab, fontsize=6.9, color=col)
Pr = np.array(FAIL["ret_port"]); g = np.array(FAIL["grasp"])
ax.plot([Pr[0], g[0]], [Pr[1], g[1]], color=ORANGE, lw=2.2)
ax.scatter(Pr[0], Pr[1], color=ORANGE, marker="^", s=40, zorder=6, edgecolor="white", lw=0.6)
ax.scatter(g[0], g[1], color=ORANGE, s=26, zorder=6, edgecolor="white", lw=0.6)
ax.text(Pr[0] + 2.2, Pr[1] + 2.0, "牵拉端口\n(104, 62, 34)", fontsize=6.8, color=ORANGE, ha="left")
ax.text(g[0] - 2, g[1] - 6.0, "抓持点 g", fontsize=6.8, color=ORANGE, ha="right")
ax.scatter(ROI0[0], 0, color=RED, marker="*", s=130, zorder=9)
ax.scatter(FAIL["rc"][0], 0, color="#7f1d1d", marker="*", s=130, zorder=9)
ax.annotate("ROI 中心 O\n(38, 0, −0.6)", xy=(ROI0[0], 0), xytext=(ROI0[0] + 1, 14),
            fontsize=7.0, color=RED, arrowprops=dict(arrowstyle="-", color=RED, lw=0.6))
ax.annotate("失败工况目标\n(22, 0, −0.6)", xy=(FAIL["rc"][0], 0), xytext=(FAIL["rc"][0] - 4, -23),
            fontsize=7.0, color="#7f1d1d",
            arrowprops=dict(arrowstyle="->", color="#7f1d1d", lw=0.6))
ax.annotate("", xy=(92, -58), xytext=(92, 0), arrowprops=dict(arrowstyle="<->", color=GREY, lw=1.0))
ax.text(93.5, -30, "端口离工作面 58 mm", fontsize=7.0, color=GREY)
ax.annotate("", xy=(76.97, 0), xytext=(55, 0),
            arrowprops=dict(arrowstyle="->", color="#7f1d1d", lw=1.1, ls="--"))
ax.text(57, 3.5, "目标左移 16", fontsize=6.9, color="#7f1d1d")
ax.set_xlim(6, 116); ax.set_ylim(-68, 42)
ax.set_aspect("equal")
ax.set_xlabel("x (mm)", fontsize=8.2); ax.set_ylabel("y (mm)", fontsize=8.2)
ax.tick_params(labelsize=7.2); ax.grid(alpha=0.12)
ax.set_title("(b) 俯视（真实正交投影）：两根杆从两侧斜插进工作面", fontsize=9.0, pad=5)
ax.text(0.02, 0.965,
          "镜杆轴方位 104.5°，视线方位 180°。\n三维里杆轴与视线夹角 α≈89°，\n"
          "“镜杆指向哪”与“镜头看向哪”是两件事。",
          transform=ax.transAxes, fontsize=7.1, color="#374151", va="top",
          bbox=dict(boxstyle="round,pad=0.3", fc="#f8fafc", ec="#cbd5e1", lw=0.6))

# ---------------------------------------------------------------- (c)/(d)
ax = fig.add_subplot(gs[1, 0])
section(ax, NOM, P16, "(c) 标称：目标在光轴上，θ=60.0°，V=100%")
ax = fig.add_subplot(gs[1, 1])
section(ax, FAIL, P32, "(d) 失败：镜尖完全没动，目标左移 16 mm，θ=67.7°，V=0")
ax.annotate("", xy=(FAIL["rc"][0], -1.3), xytext=(FAIL["rc"][0] + 16, -1.3),
            arrowprops=dict(arrowstyle="->", color="#7f1d1d", lw=1.6))
ax.text(FAIL["rc"][0] + 8, -3.0, "目标左移 16 mm", fontsize=8.0, color="#7f1d1d", ha="center")
ax.annotate("镜尖没动\n(77, 0, 21.9)", xy=(FAIL["C"][0], FAIL["C"][2]), xytext=(FAIL["C"][0] - 17, FAIL["C"][2] - 8),
            fontsize=7.4, color="#0b1220",
            arrowprops=dict(arrowstyle="->", color="#0b1220", lw=0.7))
ax.annotate("目标左移后，接受锥整体左移；\n镜尖落在锥外 → I=0",
            xy=(FAIL["rc"][0] + BND, FAIL["rc"][2] + H),
            xytext=(FAIL["rc"][0] + 23, FAIL["rc"][2] + 6.0),
            fontsize=7.0, color=RED,
            arrowprops=dict(arrowstyle="->", color=RED, lw=0.8))

fig.text(0.5, 0.955, "补充图 S6　先把“角”说清楚：θ 是视线与组织法向的夹角，"
         "不是镜杆仰角，也不是镜尖仰角 el", ha="center", fontsize=12.4, fontweight="bold")
fig.text(0.5, 0.910,
         "同一镜尖、同一端口，目标从 x=38 移到 x=22，θ 就从 60.0° 变成 67.7°。"
         "这一变化与牵拉量无关：牵拉移动的是组织和目标，镜尖 C 一步没动。"
         "65° 接受边界 d=h·tan65°=48.3 mm 随目标移动。",
         ha="center", fontsize=8.1, color="#374151")
fig.savefig(os.path.join(FIGD, "figS6_pose_angle.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)
print("wrote figures/figS6_pose_angle.png")
