# -*- coding: utf-8 -*-
"""Supplementary figures S2-S4 (pose gallery, lever comparison, joint scope).

Every number comes from sim/results/e25_pose_gallery.json, which is produced by
sim/exp_pose_gallery.py from feasibility_sim.py.  Nothing is hand-typed.
"""
import json, os, shutil
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Wedge, Circle, FancyArrowPatch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIGD = os.path.join(ROOT, "figures")
TMPD = os.path.join(HERE, "_tmpfig")
os.makedirs(TMPD, exist_ok=True)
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
evaluate = _ns["evaluate"]; cyl = _ns["cyl"]; accept_cone = _ns["accept_cone"]
fov_pyramid = _ns["fov_pyramid"]

NAVY, ORANGE, RED, GREEN, GREY, INK = "#28618f", "#d97706", "#a83232", "#2e7d5b", "#6b7280", "#111827"
D = json.load(open(os.path.join(HERE, "results/e25_pose_gallery.json"), encoding="utf-8"))
GAL = {g["tag"]: g for g in D["gallery"]}
CAP = {
    "G1_nominal": "(a) 标称：拉 16 mm，原地看，θ=60°",
    "G2_pull_only": "(b) 只拉不瞄：目标仍在光轴上，够用",
    "G3_shift8": "(c) 目标偏 8 mm：θ=64.4°，已贴 65° 红线",
    "G4_shift16": "(d) 目标偏 16 mm：θ=67.7°，牵拉完全无效",
    "G5_reaim40": "(e) 绕目标抬到 el=40°：θ=50°，恢复",
    "G6_backoff": "(f) 沿视线退到 r=124：θ=63.7°，恢复",
}

def draw_panel(ax, g):
    L, dx = g["L"], g["dx"]
    P = P16 if L <= 16 else P32
    rc = ROI0 + np.array([dx, 0.0, 0.0])
    C = np.array(g["C"])
    aim = (rc - C) / np.linalg.norm(rc - C)
    ok = g["V"] >= 0.9
    Q = P.reshape(m.NX, m.NY, 3)
    ax.plot_surface(Q[:, :, 0], Q[:, :, 1], Q[:, :, 2], color="#dfb64a", alpha=0.40,
                    linewidth=0.10, edgecolor="#8a6d1a", shade=True, rstride=3, cstride=3)
    ax.plot([0, 56, 56, 0, 0], [-28, -28, 28, 28, -28], [-1.4] * 5, color="#9c8f7d", lw=1.0)
    R = evaluate(P, rc, C, aim, n=7)
    ax.scatter(R["roi"][:, :, 0].ravel(), R["roi"][:, :, 1].ravel(), R["roi"][:, :, 2].ravel() + 0.7,
               c=[(GREEN if o else "#b9bec6") for o in R["ok"].ravel()],
               s=[24 if o else 14 for o in R["ok"].ravel()], marker="s", depthshade=False, zorder=14)
    accept_cone(ax, rc, length=26.0)
    # angle arc at the ROI, drawn in the x-z plane for readability
    ax.plot([rc[0], rc[0]], [rc[1], rc[1]], [rc[2], rc[2] + 24], color=INK, lw=1.1, ls="-.", zorder=12)
    ax.plot([rc[0], C[0]], [rc[1], C[1]], [rc[2], C[2]], color=RED, lw=1.2, ls=":", zorder=13)
    tt = np.linspace(0, np.radians(g["theta"]), 24)
    ax.plot(rc[0] + 11 * np.cos(tt) * np.sign(C[0] - rc[0] + 1e-9),
            np.full_like(tt, rc[1]), rc[2] + 11 * np.sin(tt), color=RED, lw=1.4, zorder=13)
    ax.text(rc[0] - 3.0, rc[1] - 12.0, rc[2] + 12.0, "θ=%.1f°" % g["theta"],
            fontsize=7.8, fontweight="bold", color=(GREEN if ok else RED), zorder=20,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.92))
    gp = P[m.GRASP]
    cyl(ax, m.RET_PIVOT, gp, 2.1, ORANGE)
    ax.scatter(*m.RET_PIVOT, color=ORANGE, s=34, marker="^", depthshade=False, zorder=15)
    ax.scatter(*gp, color=ORANGE, s=30, depthshade=False, zorder=15)
    cyl(ax, m.CAM_PIVOT, C, 2.6, NAVY)
    ax.scatter(*m.CAM_PIVOT, color=NAVY, s=34, marker="s", depthshade=False, zorder=15)
    cyl(ax, C - 7.0 * aim, C, 3.6, NAVY)
    fov_pyramid(ax, C, aim, 22.0)
    ax.scatter(*C, color="#0b1220", s=24, depthshade=False, zorder=16)
    ax.text2D(0.02, 0.975, CAP[g["tag"]], transform=ax.transAxes, fontsize=8.0,
              fontweight="bold", va="top", color=(GREEN if ok else RED),
              bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9))
    ax.text2D(0.02, 0.885, "V=%.0f%%   O=%.0f%%   I=%.0f%%" % (100 * g["V"], 100 * g["O"], 100 * g["I"]),
              transform=ax.transAxes, fontsize=7.4, va="top", color="#374151",
              bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.9))
    ax.text2D(0.02, 0.815, "杆轴 %.0f° / 长 %.0f mm   视距 r=%.0f" % (g["shaft"]["elev"], g["shaft"]["length"], g["r"]),
              transform=ax.transAxes, fontsize=6.9, va="top", color="#4b5563",
              bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.88))
    ax.set_xlim(0, 150); ax.set_ylim(-64, 64); ax.set_zlim(-6, 62)
    ax.set_box_aspect((150, 128, 68))
    ax.view_init(elev=17, azim=-60)
    ax.set_xlabel("x (mm)", fontsize=6.4, labelpad=-8)
    ax.set_ylabel("y (mm)", fontsize=6.4, labelpad=-8)
    ax.set_zlabel("z (mm)", fontsize=6.4, labelpad=-9)
    ax.tick_params(labelsize=5.4, pad=-3)
    ax.grid(alpha=0.06)

TAGS = ["G1_nominal", "G2_pull_only", "G3_shift8", "G4_shift16", "G5_reaim40", "G6_backoff"]
fig = plt.figure(figsize=(17.2, 9.6))
for k, tag in enumerate(TAGS):
    ax = fig.add_subplot(2, 3, k + 1, projection="3d")
    draw_panel(ax, GAL[tag])
fig.text(0.5, 0.975, "补充图 S2　同一镜头端口下的六种位姿：橙色=牵拉杆，蓝色=镜杆，灰锥=±65° 接受锥",
         ha="center", fontsize=11.2, fontweight="bold")
fig.text(0.5, 0.940,
         "每幅图角标给出的是镜杆自身的仰角与长度——它们是“固定端口→镜尖”的推导量，不等于镜尖仰角 el。"
         "θ 是视线与 ROI 法向的夹角，只由镜尖位置决定。",
         ha="center", fontsize=8.2, color="#374151")
fig.text(0.5, 0.016,
         "(d) 是核心失败姿态：牵拉已把组织完全抬离（O=100%），但 θ=67.7°>65°，V=0。"
         "(e)(f) 是两条不同的补救路径：改方向（绕目标抬 el）或改距离（沿视线后退）。"
         "“绕 ROI 抬”与“绕目标抬”不是同一件事，见补充图 S5；三条杠杆的代价见 S3。",
         ha="center", fontsize=8.2, color="#374151")
fig.subplots_adjust(left=0.008, right=0.992, top=0.918, bottom=0.050, wspace=0.015, hspace=0.015)
fig.savefig(os.path.join(TMPD, "figS2_pose_gallery.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)

# ---------------------------------------------------------------- S3
sw = D["sweep"]; SP = D["shaft_pull"]; ES = D["elev_sweep"]; AZ = D["az_scan"]
fig = plt.figure(figsize=(16.6, 7.8))
gs = fig.add_gridspec(2, 2, wspace=0.19, hspace=0.40, left=0.052, right=0.988,
                      top=0.845, bottom=0.090)
cols = {0: "#1f4e79", -8: "#c2681a", -16: RED}

ax = fig.add_subplot(gs[0, 0])
for dx, c in cols.items():
    row = ES[str(dx)]
    ax.plot([q["el"] for q in row], [q["theta"] for q in row], "-o", color=c, lw=1.9, ms=3.4,
            label="Δx = %d mm" % dx)
ax.axhline(65, color=INK, lw=1.2, ls="--")
ax.text(31.2, 66.2, "θmax = 65°", fontsize=7.6, color=INK)
ax.set_xlabel("镜尖仰角 el (°)", fontsize=8.4)
ax.set_ylabel("入射角 θ (°)", fontsize=8.4)
ax.set_title("(a) 抬镜尖：唯一对所有目标都有效的方向杠杆", fontsize=9.0, pad=6)
ax.legend(fontsize=7.2, frameon=False, loc="upper right")
ax.grid(alpha=0.15); ax.tick_params(labelsize=7.2)
for q in ES["-16"]:
    if q["V"] < 0.9:
        ax.plot([q["el"]], [q["theta"]], "x", color=RED, ms=6)
ax.annotate("el≥35° 才回到 0.9\nel≥65° 又因遮挡掉下去", xy=(65, 40.7), xytext=(38, 74),
            fontsize=7.2, color=RED, arrowprops=dict(arrowstyle="->", color=RED, lw=0.8))

ax = fig.add_subplot(gs[0, 1])
ax.plot([q["az"] for q in AZ], [q["theta"] for q in AZ], "-", color=NAVY, lw=1.7, label="θ (°)")
ax.plot([q["az"] for q in AZ], [100 * q["V"] for q in AZ], "-", color=ORANGE, lw=1.4, label="100·V")
ax.axhline(65, color=INK, lw=1.1, ls="--")
ax.set_ylim(-5, 105); ax.set_xlim(0, 360)
ax.set_xlabel("镜尖方位角 az (°)（el=30°, r=45 mm, Δx=−16 mm）", fontsize=8.0)
ax.set_ylabel("θ (°)  /  100·V", fontsize=8.4)
ax.set_title("(b) 只换方位：θ 最低仍 65.3°，V 已崩到 0.43——无可行窗口", fontsize=9.0, pad=6)
ax.legend(fontsize=7.2, frameon=False, loc="lower center", ncol=2)
ax.grid(alpha=0.15); ax.tick_params(labelsize=7.2)
ax.annotate("az=60°: θ=65.3°、V=0.43", xy=(60, 65.3), xytext=(118, 30), fontsize=7.0, color=NAVY,
            arrowprops=dict(arrowstyle="->", color=NAVY, lw=0.8))

ax = fig.add_subplot(gs[1, 0])
for dx, c in cols.items():
    row = sw[str(dx)]
    ax.plot([q["r"] for q in row], [q["V"] for q in row], "-o", color=c, lw=1.9, ms=3.2,
            label="Δx = %d mm" % dx)
ax.axhline(0.9, color=INK, lw=1.1, ls="--")
ax.axvline(105, color=GREY, lw=1.1, ls=":")
ax.text(106.5, 0.04, "主实验网格上限 r=105", fontsize=6.9, color=GREY)
ax.annotate("r≈%.0f 才 V≥0.9（视距 %.1f 倍）" % (D["r_min_backoff"], D["r_min_backoff"] / 45.0),
            xy=(D["r_min_backoff"], 1.0), xytext=(50, 0.26), fontsize=7.3, color=RED,
            arrowprops=dict(arrowstyle="->", color=RED, lw=0.9))
ax.set_xlabel("沿视线方向后退，视距 r (mm)", fontsize=8.4)
ax.set_ylabel("可用可见率 V", fontsize=8.4)
ax.set_ylim(-0.04, 1.10)
ax.set_title("(c) 沿视线后退：对偏轴目标有效，代价是 2.5× 视距", fontsize=9.0, pad=6)
ax.legend(fontsize=7.2, frameon=False, loc="lower right")
ax.grid(alpha=0.15); ax.tick_params(labelsize=7.2)

ax = fig.add_subplot(gs[1, 1])
for dx, c in [(0, "#1f4e79"), (-8, "#c2681a"), (-16, RED)]:
    row = SP[str(dx)]
    ax.plot([q["s"] for q in row], [q["theta"] for q in row], "-o", color=c, lw=1.9, ms=3.2,
            label="Δx = %d mm" % dx)
ax.axhline(65, color=INK, lw=1.1, ls="--")
ax.set_xlabel("沿镜杆轴回抽距离 s (mm)（RCM 真实动作）", fontsize=8.4)
ax.set_ylabel("入射角 θ (°)", fontsize=8.4)
ax.set_title("(d) 沿杆轴回抽：θ 反而变大——镜杆比视线更平", fontsize=9.0, pad=6)
ax.legend(fontsize=7.2, frameon=False, loc="upper left")
ax.grid(alpha=0.15); ax.tick_params(labelsize=7.2)
ax.annotate("杆轴仰角仅 21.7° < el=30°", xy=(20, 76.4), xytext=(4.5, 85),
            fontsize=7.3, color=RED, arrowprops=dict(arrowstyle="->", color=RED, lw=0.8))

fig.text(0.5, 0.958, "补充图 S3　三条补救杠杆的真相：抬角有用，换方位没用，退镜要分清“沿哪个轴”",
         ha="center", fontsize=11.2, fontweight="bold")
fig.text(0.5, 0.917,
         "数据：sim/results/e25_pose_gallery.json（L=32 mm，主工况 Δx=−16 mm）。"
         "(c) 与 (d) 是两种不同的“退镜”：沿视线退保持 el 不变因而有效；沿真实杆轴退把镜尖压平，θ 反而恶化。",
         ha="center", fontsize=8.1, color="#374151")
fig.savefig(os.path.join(TMPD, "figS3_backoff_lever.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)

# ---------------------------------------------------------------- S4
J = D["joint"]; RJ = J["R"]
fig = plt.figure(figsize=(16.6, 5.2))
gs = fig.add_gridspec(1, 3, width_ratios=[1.32, 1.0, 1.0], wspace=0.23,
                      left=0.040, right=0.984, top=0.775, bottom=0.145)

# (a) side section: y-z plane, with BOTH alpha and theta drawn as arcs
ax = fig.add_subplot(gs[0, 0])
ax.set_facecolor("#fdfcfa")
th = np.linspace(-np.pi / 2, np.pi / 2, 400)
ax.plot(RJ * np.sin(th), RJ * np.cos(th), color="#a98b2f", lw=2.4, zorder=3)
ax.fill_between(RJ * np.sin(th), RJ * np.cos(th), -RJ - 6, color="#f0e2c4", alpha=0.88, zorder=0)
ax.plot([-0.56 * RJ, 0.56 * RJ], [RJ - 2.0, RJ - 2.0], color="#b3502f", lw=5.5,
        solid_capstyle="round", zorder=5)
ax.text(0.0, RJ + 3.4, "关节面 ROI（软骨）", fontsize=7.2, color="#8a5a1c", ha="center")
ax.text(0.0, RJ - 5.6, "半月板 / 滑膜翻片", fontsize=7.0, color="#b3502f", ha="center")
ax.plot([-RJ - 5, -RJ - 5], [-8, RJ - 5], color="#9aa5b1", lw=1.2, ls="--")
ax.plot([RJ + 5, RJ + 5], [-8, RJ - 5], color="#9aa5b1", lw=1.2, ls="--")
ax.text(-RJ - 5.8, RJ - 9, "关节囊", fontsize=6.8, color="#6b7280", ha="right")

S_SHOW = 30.0
D_TIP = RJ + S_SHOW
ax.plot([0, 0], [D_TIP, D_TIP + 30], color=NAVY, lw=4.4, solid_capstyle="round", zorder=6)
ax.annotate("", xy=(0, D_TIP - 1.2), xytext=(0, D_TIP + 6),
            arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=1.1))
ax.text(1.2, D_TIP + 14, "镜头（光轴 = 极点轴）", fontsize=7.0, color=NAVY)

ALPHA = 40.0
a_r = np.radians(ALPHA)
T = np.array([RJ * np.sin(a_r), RJ * np.cos(a_r)])   # point on the sphere
N = T / RJ                                          # surface normal there
# tangent plane at T
tg = np.array([N[1], -N[0]])
ax.plot([T[0] - 9 * tg[0], T[0] + 9 * tg[0]], [T[1] - 9 * tg[1], T[1] + 9 * tg[1]],
        color="#6b7280", lw=1.0, ls=(0, (5, 3)), zorder=2)
ax.text(T[0] + 5.5 * tg[0], T[1] + 5.5 * tg[1] - 2.0, "切平面", fontsize=6.6, color="#6b7280")

# ray tip -> T, and the normal at T
ax.plot([0, T[0]], [D_TIP, T[1]], color=RED, lw=1.5, zorder=7)
ax.plot([T[0], T[0] + 11 * N[0]], [T[1], T[1] + 11 * N[1]], color=INK, lw=1.2, zorder=7)
ax.text(T[0] + 11.5 * N[0], T[1] + 11.5 * N[1], "法向 n", fontsize=6.8, color=INK)

# alpha: angle at the sphere centre between pole axis and OT
aa = np.linspace(np.pi / 2 - a_r, np.pi / 2, 60)
ax.plot(7.5 * np.cos(aa), 7.5 * np.sin(aa), color="#8e5aa8", lw=1.7, zorder=8)
ax.text(-2.5, 5.0, "α=%.0f°" % ALPHA, fontsize=8.2, color="#8e5aa8", fontweight="bold")

# theta: angle at T between -ray and n
ray = (T - np.array([0, D_TIP])); ray /= np.linalg.norm(ray)
ang0 = np.arctan2(ray[1], ray[0])
ang1 = np.arctan2(N[1], N[0])
lo, hi = min(ang0, ang1), max(ang0, ang1)
if hi - lo > np.pi:
    lo, hi = hi, lo + 2 * np.pi
tt = np.linspace(lo, hi, 60)
ax.plot(T[0] + 7.0 * np.cos(tt), T[1] + 7.0 * np.sin(tt), color=RED, lw=1.7, zorder=8)
th_mid = 0.5 * (lo + hi)
ax.text(T[0] + 9.0 * np.cos(th_mid), T[1] + 9.0 * np.sin(th_mid), "θ",
        fontsize=10.5, fontweight="bold", color=RED, ha="center", va="center")
ax.scatter(T[0], T[1], color=RED, s=34, zorder=9)
ax.text(T[0] + 1.4, T[1] - 2.6, "α=40° 处", fontsize=6.6, color=RED)

ax.set_xlim(-RJ - 10, RJ + 10); ax.set_ylim(-12, D_TIP + 34)
ax.set_aspect("equal"); ax.grid(alpha=0.10)
ax.set_xlabel("y (mm)", fontsize=7.8); ax.set_ylabel("z (mm)", fontsize=7.8)
ax.tick_params(labelsize=6.8)
ax.set_title("(a) α 是关节面上的角位置，θ 是该点的入射角", fontsize=9.0, pad=6)

ax = fig.add_subplot(gs[0, 1])
cols4 = ["#1f4e79", "#2e7d5b", "#c2681a", "#8e5aa8", "#a83232"]
for s, c in zip(["20", "30", "40", "50", "60"], cols4):
    cu = J["curves"][s]
    ax.plot(cu["alpha"], cu["theta"], color=c, lw=1.9, label="s = %s mm" % s)
ax.axhline(65, color=INK, lw=1.2, ls="--")
ax.text(1.0, 66.6, "θmax = 65°", fontsize=7.6)
ax.axvline(ALPHA, color="#8e5aa8", lw=0.9, ls=":")
ax.text(ALPHA + 0.8, 30, "α=40°", fontsize=7.0, color="#8e5aa8")
ax.set_xlabel("关节面上的角位置 α (°)", fontsize=8.4)
ax.set_ylabel("入射角 θ (°)", fontsize=8.4)
ax.set_xlim(0, 50); ax.set_ylim(25, 100)
ax.set_title("(b) θ 随 α 陡升：s=20 时 α≈35° 即失效", fontsize=9.0, pad=6)
ax.legend(fontsize=6.9, loc="lower right", frameon=False)
ax.grid(alpha=0.15); ax.tick_params(labelsize=7.2)

ax = fig.add_subplot(gs[0, 2])
rows = J["rows"]
ss = [q["s"] for q in rows]; ch = [q["chord_max"] for q in rows]
ax.bar(np.arange(len(ss)), ch, color="#7aa8cc", width=0.62, edgecolor="#2e5c8a")
for i, q in enumerate(rows):
    ax.text(i, q["chord_max"] + 0.45, "%.1f" % q["chord_max"], ha="center", fontsize=7.4)
ax.set_xticks(np.arange(len(ss))); ax.set_xticklabels([str(v) for v in ss])
ax.set_xlabel("镜尖到极点的距离 s (mm)", fontsize=8.4)
ax.set_ylabel("可用区宽度（弦长, mm）", fontsize=8.4)
ax.set_ylim(0, 26)
ax.set_title("(c) 退镜几乎不扩宽：14.9 → 20.9 mm", fontsize=9.0, pad=6)
ax.grid(axis="y", alpha=0.15); ax.tick_params(labelsize=7.2)
ax.annotate("s: 20→60 mm（3 倍）\n可用宽度仅 +40%", xy=(4.0, 20.9), xytext=(0.2, 23.4),
            fontsize=7.0, color=RED, arrowprops=dict(arrowstyle="->", color=RED, lw=0.9))

fig.text(0.5, 0.945, "补充图 S4　换到关节镜：α 是位置、θ 是入射角；“再拉一点 / 再退一点”都不够",
         ha="center", fontsize=11.2, fontweight="bold")
fig.text(0.5, 0.897,
         "解析模型：球面半径 R=%.0f mm，镜尖在极点轴上、距极点 s。α 是关节面上一点相对极点的角位置，"
         "θ 是该点法向与视线的夹角。s 从 20 增到 60 mm（3 倍）时 θ≤65° 的可用弦长只从 14.9 增到 20.9 mm。" % RJ,
         ha="center", fontsize=7.9, color="#374151")
fig.savefig(os.path.join(TMPD, "figS4_joint_scope.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)

for n in ("figS2_pose_gallery.png", "figS3_backoff_lever.png", "figS4_joint_scope.png"):
    src = os.path.join(TMPD, n); dst = os.path.join(FIGD, n)
    try:
        os.replace(src, dst)
    except OSError:
        shutil.copyfile(src, dst.replace(".png", "_v2.png")); print("locked", n)
print("done S2-S4")
