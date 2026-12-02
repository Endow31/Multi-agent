# -*- coding: utf-8 -*-
"""V6 figure 1: geometry and pose definition, readable multi-view layout."""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.patches import Arc, Wedge, FancyArrowPatch

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import scene_v6 as s6
import figstyle_v4 as F

RES = os.path.join(HERE, "results")
g = json.load(open(os.path.join(RES, "e60_v6_grid.json"), encoding="utf-8"))
PORT_NAME, DELTA, KAPPA, PSI, RHO = "U_mid", 30.0, 1.0, 80.0, 16.0
row = next(r for r in g["rows"] if r["port"] == PORT_NAME and r["delta"] == DELTA
           and r["kappa"] == KAPPA and r["psi"] == PSI and r["rho"] == RHO)
PORT = np.array(g["ports"][PORT_NAME]["pos"], float)
TIP = np.array(row["tip"], float); ROLL = float(row["roll"])
U = np.array(row["shaft"], float); N = np.array(row["axis"], float)
pos, nrm, T, TN = s6.target_patch(PSI, RHO, lam=KAPPA)
CURVE_X, CURVE_Z = s6.curve(PSI, RHO, 481)[:2]
GP = s6.grasp_point(PSI, RHO); PR = s6.P_R.copy()
THETA, ALPHA, BETA = float(row["theta"]), float(row["alpha"]), float(row["beta"])
V = float(row["V"]); DEPTH = float(row["depth"])

fig = plt.figure(figsize=(16.4, 9.2))
gs = gridspec.GridSpec(2, 3, figure=fig, width_ratios=[1.42, 1.0, 1.0],
                       height_ratios=[1.0, 1.0], left=0.05, right=0.985,
                       top=0.865, bottom=0.105, wspace=0.26, hspace=0.34)
axs = fig.add_subplot(gs[0, 0])
axv = fig.add_subplot(gs[0, 1])
axf = fig.add_subplot(gs[0, 2])
axc = fig.add_subplot(gs[1, 0])
axd = fig.add_subplot(gs[1, 1])
axn = fig.add_subplot(gs[1, 2])

# ---------------------------------------------------------------- (a) side view x-z
XL, YL = (-8, 128), (-8, 78)
axs.fill_between([XL[0], 62], -3.0, 0.0, color="#eadfc4", alpha=0.55, zorder=0)
axs.plot([XL[0], 62], [0, 0], color="#8d6e63", lw=2.0, zorder=2)
axs.plot(CURVE_X, CURVE_Z, color="#c9971e", lw=3.0, zorder=7, label="翻片（ψ=%.0f°, ρ=%.0f mm）" % (PSI, RHO))
axs.fill_between(CURVE_X, 0, CURVE_Z, color="#f0cf7a", alpha=0.18, zorder=1)
axs.scatter(pos[:, 0], pos[:, 2], s=26, color=F.GREEN, edgecolors="white",
            linewidths=0.4, zorder=12, label="ROI patch")
axs.scatter([T[0]], [T[2]], marker="*", s=280, color=F.RED, edgecolors="white",
            linewidths=1.0, zorder=14)
axs.annotate("目标 O（n_O 朝镜口）", xy=(T[0], T[2]), xytext=(T[0] - 1, T[2] + 20),
             fontsize=8.0, fontproperties=F.FONT_B, color=F.RED,
             arrowprops=dict(arrowstyle="-", color=F.RED, lw=1.0))
axs.plot([T[0], T[0] + 24 * TN[0]], [T[2], T[2] + 24 * TN[2]], color=F.INK, lw=2.0, ls="-.", zorder=13)
axs.text(T[0] + 24 * TN[0] + 1.5, T[2] + 24 * TN[2], "n_O", fontsize=8.0,
         fontproperties=F.FONT_B, color=F.INK)
ang = np.degrees(np.arctan2(N[2], N[0]))
axs.add_patch(Wedge((TIP[0], TIP[2]), 60, ang - s6.FOV_HALF, ang + s6.FOV_HALF,
                    color=F.NAVY, alpha=0.09, zorder=1))
for sgn in (-1, 1):
    a = np.deg2rad(ang + sgn * s6.FOV_HALF)
    axs.plot([TIP[0], TIP[0] + 60 * np.cos(a)], [TIP[2], TIP[2] + 60 * np.sin(a)],
             color=F.NAVY, lw=0.9, ls=(0, (4, 3)), alpha=0.75, zorder=3)
axs.plot([TIP[0], TIP[0] + 44 * N[0]], [TIP[2], TIP[2] + 44 * N[2]],
         color=F.RED, lw=2.4, zorder=9, label="光轴 n")
axs.plot([TIP[0], T[0]], [TIP[2], T[2]], color=F.RED, lw=1.1, ls=":", zorder=8)
axs.plot([TIP[0], PORT[0]], [TIP[2], PORT[2]], color=F.NAVY, lw=3.2,
         solid_capstyle="round", zorder=8, label="镜杆 u")
axs.scatter([TIP[0]], [TIP[2]], color=F.INK, s=38, zorder=15)
axs.text(TIP[0] - 3.0, TIP[2] - 5.0, "C", fontsize=8.0, fontproperties=F.FONT_B, ha="right", va="top", bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.94), zorder=18)
axs.annotate("端口 P（RCM）", xy=(PORT[0], PORT[2]), xytext=(PORT[0] - 25, PORT[2] + 8),
             fontsize=7.8, fontproperties=F.FONT_B, color=F.TEAL,
             arrowprops=dict(arrowstyle="-|>", color=F.TEAL, lw=1.2))
axs.scatter([PORT[0]], [PORT[2]], marker="s", s=58, color=F.TEAL, zorder=16)
axs.plot([PORT[0] - 22.0, PORT[0]], [PORT[2], PORT[2]], color=F.TEAL, lw=1.0, ls="--", zorder=10)
axs.add_patch(Arc((PORT[0], PORT[2]), 34, 34, theta1=180, theta2=180 + BETA,
                  color=F.TEAL, lw=1.5, zorder=12))
axs.text(PORT[0] - 20.0, PORT[2] - 7.5, "β=%.1f°" % BETA, color=F.TEAL,
         fontsize=8.0, fontproperties=F.FONT_B, ha="right", va="top",
         bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.92), zorder=17)
axs.plot([PR[0], GP[0]], [PR[2], GP[2]], color=F.ORANGE, lw=2.4, zorder=17, label="牵拉杆 P_r→G")
axs.scatter([PR[0]], [PR[2]], marker="o", s=40, color=F.ORANGE, zorder=18)
axs.scatter([GP[0]], [GP[2]], marker="o", s=34, facecolor="white",
            edgecolor=F.ORANGE, linewidths=1.6, zorder=18)
axs.text(GP[0] + 1.8, GP[2] + 2.4, "G", fontsize=7.6, fontproperties=F.FONT_B, color=F.ORANGE)
# theta at O
v1 = np.array([TIP[0] - T[0], TIP[2] - T[2]], float)
v2 = np.array([TN[0], TN[2]], float)
a1 = np.degrees(np.arctan2(v1[1], v1[0])); a2 = np.degrees(np.arctan2(v2[1], v2[0]))
lo, hi = sorted([a1, a2])
axs.add_patch(Arc((T[0], T[2]), 20, 20, theta1=lo, theta2=hi, color=F.RED, lw=1.8, zorder=16))
mid = np.deg2rad((a1 + a2) / 2)
axs.text(T[0] + 16.5, T[2] + 16.0,
         "θ=%.1f°" % THETA, color=F.RED, fontsize=8.4, fontproperties=F.FONT_B,
         ha="center", va="center",
         bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.94), zorder=17)
# alpha at C: shaft axis vs camera-to-target
w1 = np.array([U[0], U[2]], float); w2 = np.array([T[0] - TIP[0], T[2] - TIP[2]], float)
b1 = np.degrees(np.arctan2(w1[1], w1[0])); b2 = np.degrees(np.arctan2(w2[1], w2[0]))
lo2, hi2 = sorted([b1, b2])
axs.add_patch(Arc((TIP[0], TIP[2]), 15, 15, theta1=lo2, theta2=hi2, color=F.NAVY, lw=1.4, zorder=16))
mid2 = np.deg2rad((b1 + b2) / 2)
axs.text(TIP[0] + 10.2 * np.cos(mid2), TIP[2] + 10.2 * np.sin(mid2) + 4.0,
         "α=%.1f°" % ALPHA, color=F.NAVY, fontsize=8.0, fontproperties=F.FONT_B,
         ha="center", va="center",
         bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.94), zorder=17)
# delta at C: shaft vs optical axis
c1 = np.degrees(np.arctan2(U[2], U[0])); c2 = np.degrees(np.arctan2(N[2], N[0]))
lo3, hi3 = sorted([c1, c2])
axs.add_patch(Arc((TIP[0], TIP[2]), 27, 27, theta1=lo3, theta2=hi3, color=F.RED, lw=1.4, ls="--", zorder=16))
mid3 = np.deg2rad((c1 + c2) / 2)
axs.text(TIP[0] + 19.5 * np.cos(mid3) - 3, TIP[2] + 19.5 * np.sin(mid3) - 2,
         "δ=%.0f°" % DELTA, color=F.RED, fontsize=8.0, fontproperties=F.FONT_B,
         ha="center", va="center",
         bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.94), zorder=17)
axs.set_xlim(*XL); axs.set_ylim(*YL); axs.set_aspect("equal")
axs.set_xlabel("x (mm)", fontsize=8, fontproperties=F.FONT)
axs.set_ylabel("z (mm)", fontsize=8, fontproperties=F.FONT)
axs.tick_params(labelsize=6.5); axs.grid(alpha=0.12)
axs.plot([], [], color=F.NAVY, lw=0.9, ls=(0, (4, 3)), label="视场锥边界（半角 37.5°）")
axs.legend(loc="lower right", fontsize=6.2, prop=F.FONT, framealpha=0.95)
axs.set_title("(a) 侧视：平进镜杆、30° 向下光轴、圆弧后翻", fontproperties=F.FONT_B, fontsize=10.2, pad=5)

# ---------------------------------------------------------------- (b) front view y-z
axv.scatter(pos[:, 1], pos[:, 2], s=22, color=F.GREEN, edgecolors="white", linewidths=0.35, zorder=8)
axv.scatter([T[1]], [T[2]], marker="*", s=260, color=F.RED, edgecolors="white", linewidths=0.9, zorder=10)
axv.plot([0, 0], [T[2], T[2] + 16 * TN[2]], color=F.INK, lw=1.8, ls="-.", zorder=9)
axv.annotate("", xy=(TIP[1], TIP[2]), xytext=(PORT[1], PORT[2]),
             arrowprops=dict(arrowstyle="-|>", color=F.NAVY, lw=2.6))
axv.scatter([PORT[1]], [PORT[2]], marker="s", s=48, color=F.TEAL, zorder=11)
axv.scatter([TIP[1]], [TIP[2]], s=34, color=F.INK, zorder=11)
axv.plot([PR[1], GP[1]], [PR[2], GP[2]], color=F.ORANGE, lw=2.4, zorder=10)
axv.scatter([PR[1]], [PR[2]], s=36, color=F.ORANGE, zorder=12)
axv.scatter([GP[1]], [GP[2]], s=32, facecolor="white", edgecolor=F.ORANGE, linewidths=1.5, zorder=12)
axv.text(PORT[1] + 5, PORT[2] + 2, "P", fontsize=7.6, fontproperties=F.FONT_B, color=F.TEAL)
axv.text(PR[1] + 4, PR[2] + 2, "P_r", fontsize=7.6, fontproperties=F.FONT_B, color=F.ORANGE)
axv.set_xlim(-75, 95); axv.set_ylim(-8, 128); axv.set_aspect("equal")
axv.set_xlabel("y (mm)", fontsize=8, fontproperties=F.FONT)
axv.set_ylabel("z (mm)", fontsize=8, fontproperties=F.FONT)
axv.tick_params(labelsize=6.4); axv.grid(alpha=0.12)
axv.set_title("(b) 正视：镜杆与牵拉杆的横向偏置", fontproperties=F.FONT_B, fontsize=10.0, pad=5)

# ---------------------------------------------------------------- (c) fold parameterization
axf.plot(np.linspace(0, 55, 200), -0.6 + 0.6 * (1 - np.linspace(0, 55, 200) / 55) ** 2,
         color=F.GREY, lw=1.4, ls="--", label="静息翻片")
for ps, col, alpha, lw in ((0.0, "#94a3b8", 0.45, 1.2), (40.0, "#d9a441", 0.55, 1.4),
                            (80.0, "#c9971e", 1.0, 2.8), (120.0, "#8a5a00", 0.60, 1.6),
                            (150.0, "#5b3b00", 0.55, 1.4)):
    xx, zz = s6.curve(ps, RHO, 361)[:2]
    axf.plot(xx, zz, color=col, lw=lw, alpha=alpha, label="ψ=%.0f°" % ps)
axf.scatter([0], [0], marker="s", s=28, color=F.INK, zorder=9)
axf.plot([0, RHO], [0, 0], color=F.TEAL, lw=1.1, ls=":")
axf.plot([RHO, RHO], [0, RHO * (1 - np.cos(np.deg2rad(PSI)))], color=F.TEAL, lw=1.1, ls=":")
axf.text(RHO * 0.52, -4.0, "ρ=%.0f mm" % RHO, fontsize=6.6, fontproperties=F.FONT_B, color=F.TEAL)
axf.add_patch(Arc((RHO, 0), 20, 20, theta1=0, theta2=PSI, color=F.RED, lw=1.5))
axf.text(RHO + 7.0, 6.4, "ψ=%.0f°" % PSI, fontsize=6.8, fontproperties=F.FONT_B, color=F.RED)
axf.scatter([GP[0]], [GP[2]], s=36, facecolor="white", edgecolor=F.ORANGE, linewidths=1.5, zorder=10)
axf.text(GP[0] + 1.2, GP[2] + 2.6, "G", fontsize=7.4, fontproperties=F.FONT_B, color=F.ORANGE)
axf.set_xlim(-8, 62); axf.set_ylim(-8, 44); axf.set_aspect("equal")
axf.set_xlabel("x (mm)", fontsize=8, fontproperties=F.FONT); axf.set_ylabel("z (mm)", fontsize=8, fontproperties=F.FONT)
axf.tick_params(labelsize=6.3); axf.grid(alpha=0.12)
axf.legend(loc="upper right", fontsize=5.9, prop=F.FONT, framealpha=0.95)
axf.set_title("(c) 翻片：绕固定根部的圆弧后翻 (ψ, ρ)", fontproperties=F.FONT_B, fontsize=10.0, pad=5)

# ---------------------------------------------------------------- (d) camera frame / roll
right, up = s6._frame(N)
sc = s6.s5.RigidScope(PORT, DELTA, fov_half=s6.FOV_HALF)
axis = sc.axis(TIP, ROLL)
right, up = s6._frame(axis)
proj_x = float(np.dot(T - TIP, right) / (DEPTH * np.tan(np.deg2rad(s6.FOV_HALF))))
proj_y = float(np.dot(T - TIP, up) / (DEPTH * np.tan(np.deg2rad(s6.FOV_HALF))))
axc.axis("off")
cx, cy = 0.50, 0.58
axc.set_xlim(0, 1); axc.set_ylim(0, 1)
axc.add_patch(plt.Rectangle((0.20, 0.26), 0.60, 0.60, fill=False, ec="#6b7280", lw=1.0))
for k in np.linspace(0.20, 0.80, 5):
    axc.plot([k, k], [0.26, 0.86], color="#e5e7eb", lw=0.6)
    axc.plot([0.20, 0.80], [k, k], color="#e5e7eb", lw=0.6)
star_x, star_y = cx + 0.30 * proj_x, cy + 0.30 * proj_y
axc.scatter([star_x], [star_y], marker="*", s=230, color=F.RED, zorder=5)
tilt = np.deg2rad(float(row["inplane_roll"]))
up_img = np.array([-np.sin(tilt), np.cos(tilt)])
right_img = np.array([np.cos(tilt), np.sin(tilt)])
axc.annotate("", xy=(cx + 0.22 * up_img[0], cy + 0.22 * up_img[1]),
             xytext=(cx, cy), arrowprops=dict(arrowstyle="-|>", color=F.INK, lw=1.8))
axc.text(cx + 0.22 * up_img[0] + 0.015, cy + 0.22 * up_img[1], "up", fontsize=7.6,
         fontproperties=F.FONT_B, color=F.INK)
axc.annotate("", xy=(cx + 0.20, cy), xytext=(cx, cy),
             arrowprops=dict(arrowstyle="-|>", color=F.GREY, lw=1.2, ls="--"))
axc.text(cx + 0.14, cy - 0.045, "horizon", fontsize=6.8, fontproperties=F.FONT, color=F.GREY)
axc.text(0.05, 0.93, "(d) 相机像面：居中与地平线", fontsize=9.6, fontproperties=F.FONT_B, va="top")
axc.text(0.05, 0.11,
         "目标归一化投影 (x_r, x_u) = (%.2f, %.2f)\n"
         "分母 z tan 37.5°；残余滚转 %.2f°（电子消旋后）；机械 roll = %.1f°"
         % (proj_x, proj_y, float(row["inplane_roll"]), ROLL),
         fontsize=7.2, fontproperties=F.FONT, color="#374151", va="bottom", linespacing=1.5)

# ---------------------------------------------------------------- (e) angle bars
vals = [("δ", DELTA, F.RED), ("α", ALPHA, F.NAVY),
        ("θ", THETA, "#7c3aed"), ("β", BETA, F.TEAL)]
y = np.arange(len(vals))
axd.barh(y, [v[1] for v in vals], color=[v[2] for v in vals], alpha=0.82, height=0.52)
for i, (k, v, c) in enumerate(vals):
    axd.text(v + 1.2, i, "%.1f°" % v, va="center", fontsize=7.8,
             fontproperties=F.FONT_B, color=c)
axd.axvline(65, color=F.ORANGE, lw=1.2, ls="--")
axd.text(65.8, 3.32, "θ 硬门限 65°", fontsize=6.8, fontproperties=F.FONT, color=F.ORANGE)
axd.set_yticks(y); axd.set_yticklabels([v[0] for v in vals], fontsize=10.0, fontproperties=F.FONT_B)
axd.text(0.98, 0.04, "δ: 光轴−镜杆\nα: 镜杆−视线\nθ: 视线−法向\nβ: 镜杆仰角",
         transform=axd.transAxes, fontsize=6.8, fontproperties=F.FONT, ha="right",
         va="bottom", linespacing=1.45, color="#4b5563")
axd.set_xlim(0, 80); axd.set_xlabel("角度（°）", fontsize=8, fontproperties=F.FONT)
axd.tick_params(labelsize=6.5); axd.grid(axis="x", alpha=0.12)
axd.set_title("(e) 四个角都是真实夹角（非补角）", fontproperties=F.FONT_B, fontsize=10.0, pad=5)

# ---------------------------------------------------------------- (f) numeric card
axn.axis("off")
axn.text(0.0, 0.98, "(f) 本帧读数（直接来自 e60 行）", fontsize=9.8,
         fontproperties=F.FONT_B, va="top")
lines = [
    ("端口", "%s  P=(%.0f, %.0f, %.0f) mm" % (PORT_NAME, *PORT)),
    ("镜尖", "C=(%.1f, %.1f, %.1f) mm" % tuple(TIP)),
    ("镜杆", "u=(%.3f, %.3f, %.3f)，β=%.1f°" % (U[0], U[1], U[2], BETA)),
    ("光轴", "n=(%.3f, %.3f, %.3f)" % tuple(N)),
    ("向下斜视", "δ=%.0f°，roll=%.1f°" % (DELTA, ROLL)),
    ("目标", "O=(%.1f, %.1f, %.1f) mm" % tuple(T)),
    ("目标法向", "n_O=(%.3f, %.3f, %.3f)" % tuple(TN)),
    ("翻片", "ψ=%.0f°，ρ=%.0f mm，G=(%.1f, %.1f, %.1f)" % (PSI, RHO, *GP)),
    ("净空", "杆-片 %.1f mm；视线-杆 %.1f mm" % (row["rod_clearance"], row["sight_rod_clearance"])),
    ("评分", "V=%.3f，d=%.1f mm，cover=%.2f" % (V, DEPTH, row["cover"])),
]
yy = 0.895
for k, v in lines:
    axn.text(0.02, yy, k, fontsize=7.4, fontproperties=F.FONT_B, color="#374151", va="top")
    axn.text(0.19, yy, v, fontsize=7.2, fontproperties=F.FONT, color=F.INK, va="top")
    yy -= 0.083
axn.text(0.02, 0.02,
         "读法：θ 是“视线 vs 组织法向”；α 是镜杆轴 vs 视线；δ 是光轴相对镜杆的固定下偏；β 是镜杆仰角。\n"
         "所有角度均为锐角/钝角定义下的实际夹角，图中没有补角标注。",
         fontsize=6.8, fontproperties=F.FONT, color="#4b5563", va="bottom", linespacing=1.5)
fig.suptitle("图 1  v6.1 场景定义：平进硬镜、30° 向下俯视、圆弧后翻与牵拉杆的真实位姿",
             fontproperties=F.FONT_B, fontsize=13.2, y=0.972)
fig.text(0.5, 0.024,
         "ψ：绕固定根部向后（−x）的翻折角；ρ：折半径；牵拉杆 P_r→G 横向偏置 70 mm；ROI 为 κ=1 的 7×7 patch。",
         ha="center", fontproperties=F.FONT, fontsize=6.8, color="#4b5563")
F.tag("figure", "fig24_v6_scene_definition"); F.tag("port", PORT_NAME)
F.tag("port_xyz", np.round(PORT, 3).tolist()); F.tag("tip", np.round(TIP, 3).tolist())
F.tag("shaft", np.round(U, 4).tolist()); F.tag("axis", np.round(N, 4).tolist())
F.tag("theta", round(THETA, 3)); F.tag("alpha", round(ALPHA, 3))
F.tag("beta", round(BETA, 3)); F.tag("delta", DELTA); F.tag("roll", round(ROLL, 3))
F.tag("psi", PSI); F.tag("rho", RHO); F.tag("kappa", KAPPA)
F.tag("target", np.round(T, 3).tolist()); F.tag("normal", np.round(TN, 4).tolist())
F.tag("grasp", np.round(GP, 3).tolist()); F.tag("pivot", np.round(PR, 3).tolist())
F.tag("V", round(V, 4)); F.tag("rod_clearance", round(float(row["rod_clearance"]), 3))
F.tag("sight_rod_clearance", round(float(row["sight_rod_clearance"]), 3))
F.tag("proj_x", round(proj_x, 4)); F.tag("proj_y", round(proj_y, 4))
F.tag("projection_denominator", "z*tan(37.5deg)")
F.emit("fig24_v6_scene_definition.png", fig)
print("wrote fig24_v6_scene_definition.png theta=%.1f alpha=%.1f beta=%.1f V=%.3f" %
      (THETA, ALPHA, BETA, V))
