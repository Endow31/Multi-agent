"""Supplementary figure S1: how the pose parameters are defined.

Left : the ROI-centred sphere. el/az/r place the camera TIP, not the shaft.
Right: the shaft direction is DERIVED from the fixed port to the tip, so the
       shaft's own elevation (21.7 deg) differs from el (30 deg). This is the
       single most misread quantity in the report.
"""
import importlib.util, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
for _f in [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"]:
    if os.path.exists(_f): font_manager.fontManager.addfont(_f)
plt.rcParams["font.family"] = "Microsoft YaHei"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["savefig.dpi"] = 190

_src = open(os.path.join(HERE, "make_fig_pose.py"), encoding="utf-8").read()
_head = _src[:_src.index("MA = evaluate(")]
_ns = {"__file__": os.path.join(HERE, "make_fig_pose.py"), "__name__": "pose_lib"}
exec(compile(_head, "pose_lib", "exec"), _ns)
class _P: pass
fp = _P(); fp.__dict__.update(_ns)
m = fp.m; RED, NAVY, ORANGE, GREEN, GREY, INK = fp.RED, fp.NAVY, fp.ORANGE, fp.GREEN, fp.GREY, fp.INK
R0, C0, RB = fp.ROI0, fp.C_NOM, fp.RB

fig = plt.figure(figsize=(13.6, 6.3))

# ---------------------------------------------------------------- (a) sphere
ax = fig.add_subplot(1, 2, 1, projection="3d")
ax.cla()
r = 45.0
el0, az0 = 30.0, 0.0
hx, hy = r * np.cos(np.deg2rad(el0)), 0.0
hz = r * np.sin(np.deg2rad(el0))

# equator + one meridian only: a full wireframe hides the construction
t = np.linspace(0, 2 * np.pi, 120)
ax.plot(R0[0] + r * np.cos(t), R0[1] + r * np.sin(t), np.full_like(t, R0[2]),
        color="#94a3b8", lw=0.9, ls=(0, (5, 4)))
tt = np.linspace(0, np.pi / 2, 60)
ax.plot(R0[0] + r * np.cos(tt), np.zeros_like(tt), R0[2] + r * np.sin(tt),
        color="#94a3b8", lw=0.9, ls=(0, (5, 4)))
ax.plot(R0[0] - 22, R0[1], R0[2], marker="", color="none")
for _az in (30, 60, 90, 120, 150):
    _a = np.radians(_az)
    ax.plot([R0[0], R0[0] + r * np.cos(_a)], [R0[1], R0[1] + r * np.sin(_a)],
            [R0[2], R0[2]], color="#cbd5e1", lw=0.6, ls=":")

# floor reference and right triangle
ax.plot([R0[0] - 8, R0[0] + 62], [0, 0], [R0[2], R0[2]], color="#8d6e63", lw=1.6)
ax.scatter(*R0, color=RED, s=130, marker="*", depthshade=False, zorder=10)
ax.text(R0[0] - 5.0, R0[1] - 9.0, R0[2] - 3.5, "ROI 中心 O", fontsize=8.2, color=RED)

ax.plot([R0[0], R0[0] + hx], [R0[1], R0[1]], [R0[2], R0[2]], color=GREEN, lw=2.0)
ax.plot([R0[0] + hx, R0[0] + hx], [R0[1], R0[1]], [R0[2], R0[2] + hz],
        color=GREY, lw=1.2, ls=":")
ax.plot([R0[0], R0[0] + hx], [R0[1], R0[1]], [R0[2] + hz, R0[2] + hz],
        color=GREY, lw=1.2, ls=":")
ax.plot([R0[0], R0[0] + hx], [R0[1], R0[1]], [R0[2], R0[2] + hz], color=GREEN, lw=2.2)

ang = np.arange(0, np.deg2rad(el0) + 1e-6, np.deg2rad(1.0))
ax.plot(R0[0] + 17 * np.cos(ang), np.zeros_like(ang), R0[2] + 17 * np.sin(ang), color=INK, lw=1.6)
ax.text(R0[0] + 19.0, 0.0, R0[2] + 7.0, "el", fontsize=11.0, color=INK, fontweight="bold")
ax.text(R0[0] + 0.5 * hx + 2.0, 0.0, R0[2] - 4.2, "r cos el", fontsize=7.6, color=GREEN)
ax.text(R0[0] + hx - 2.0, 0.0, R0[2] + 0.5 * hz, "r sin el", fontsize=7.6, color=GREY, ha="left")
ax.text(R0[0] + 0.5 * hx - 3.0, 0.0, R0[2] + 0.38 * hz + 4.0, "r = 45", fontsize=8.6,
        color=GREEN, fontweight="bold")

a2 = np.arange(0, np.deg2rad(52) + 1e-6, np.deg2rad(1.0))
ax.plot(R0[0] + 27 * np.cos(a2), R0[1] + 27 * np.sin(a2), np.full_like(a2, R0[2] + 0.15),
        color=ORANGE, lw=1.8)
ax.plot([R0[0], R0[0] + 27], [R0[1], R0[1]], [R0[2], R0[2]], color=ORANGE, lw=0.8, ls=":")
ax.plot([R0[0], R0[0] + 27 * np.cos(a2[-1])], [R0[1], R0[1] + 27 * np.sin(a2[-1])],
        [R0[2], R0[2]], color=ORANGE, lw=0.8, ls=":")
ax.text(R0[0] + 32 * np.cos(np.radians(26)), R0[1] + 32 * np.sin(np.radians(26)), R0[2] + 3.5,
        "az", fontsize=11.0, color=ORANGE, fontweight="bold")
ax.text(R0[0] + 30, R0[1] - 4.0, R0[2] + 0.2, "az = 0°", fontsize=7.4, color=ORANGE)

ax.scatter(R0[0] + hx, R0[1], R0[2] + hz, color=INK, s=62, depthshade=False, zorder=11)
ax.text(R0[0] + hx + 1.5, R0[1] + 9.0, R0[2] + hz + 4.0, "镜尖 C", fontsize=8.6,
        color=INK, fontweight="bold")

fp.cyl(ax, m.CAM_PIVOT, C0, 2.2, NAVY, n=16)
ax.scatter(*m.CAM_PIVOT, color=NAVY, s=50, marker="s", depthshade=False, zorder=11)
ax.text(m.CAM_PIVOT[0] - 6, m.CAM_PIVOT[1] + 6, m.CAM_PIVOT[2] + 7, "固定端口", fontsize=7.6, color=NAVY)

ax.set_xlim(R0[0] - 14, R0[0] + 60); ax.set_ylim(R0[1] - 42, R0[1] + 44); ax.set_zlim(R0[2] - 5, R0[2] + 40)
ax.set_box_aspect((74, 86, 45))
ax.view_init(16, -68)
ax.set_xlabel("x (mm)", fontsize=8, labelpad=-6); ax.set_ylabel("y (mm)", fontsize=8, labelpad=-6)
ax.set_zlabel("z (mm)", fontsize=8, labelpad=-6)
ax.tick_params(labelsize=6.4, pad=-2)
ax.set_title("(a) (r, el, az) 是 ROI 上方的球坐标：它给的是镜尖位置", fontsize=9.2, pad=0)
ax.grid(alpha=0.06)

# ------------------------------------------------------- (b) shaft is derived
ax = fig.add_subplot(1, 2, 2)
ax.set_aspect("equal"); ax.set_facecolor("#fdfcfa")
prof = fp.P32.reshape(m.NX, m.NY, 3)[:, m.NY // 2, :]
ax.fill_between(prof[:, 0], prof[:, 2], -9.0, color="#f3ecdb", zorder=0)
ax.plot(prof[:, 0], prof[:, 2], color="#a98b2f", lw=1.8, zorder=2)
ax.plot([-10, 92], [-0.6, -0.6], color="#8d6e63", lw=2.0, zorder=1)

P = m.CAM_PIVOT; C = C0
ax.annotate("", xy=(P[0] - 14, P[2] + 10), xytext=(P[0], P[2]),
            arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=2.6))
ax.plot([P[0], C[0]], [P[2], C[2]], color=NAVY, lw=3.2, zorder=4)
ax.scatter(P[0], P[2], color=NAVY, s=60, marker="s", zorder=6)
ax.text(P[0] + 2, P[2] + 11, "固定端口 P_cam\n(92, −58, −2)", fontsize=8.2, color=NAVY)
ax.scatter(C[0], C[2], color=INK, s=50, zorder=7)
ax.text(C[0] + 3, C[2] + 5, "镜尖 C\n(77, 0, 21.9)", fontsize=8.2, color=INK)

sh = C - P; sh_dir = sh / np.linalg.norm(sh)
el_sh = float(np.degrees(np.arcsin(sh_dir[2])))
ax.plot([P[0], P[0] + 52], [P[2], P[2]], color=INK, lw=1.0, ls="-.")
ax.plot([P[0], P[0] + 34 * sh_dir[0]], [P[2], P[2] + 34 * sh_dir[2]], color=NAVY, lw=1.2, ls=":")
tt = np.linspace(0, np.radians(el_sh), 24)
ax.plot(P[0] + 30 * np.cos(tt), P[2] + 30 * np.sin(tt), color=NAVY, lw=1.5)
ax.text(P[0] + 32, P[2] + 7.5, "镜杆仰角 %.1f°" % el_sh, fontsize=9.0, color=NAVY, fontweight="bold")
ax.text(P[0] + 36, P[2] - 4.0, "(不是 el = 30°)", fontsize=8.2, color=RED)

ax.plot([P[0], C[0]], [P[2] + 13, C[2] + 13], color=GREY, lw=0.8, ls=":")
ax.text((P[0] + C[0]) / 2 - 6, (P[2] + C[2]) / 2 + 16, "杆长 64.5 mm", fontsize=7.8, color=GREY)

u = (C - R0) / np.linalg.norm(C - R0)
an = float(np.degrees(np.arctan2(u[2], u[0])))
ax.plot([R0[0], C[0]], [R0[2], C[2]], color=RED, lw=1.6, ls=":")
ax.add_patch(plt.matplotlib.patches.Wedge((R0[0], R0[2]), 15, 90.0, an, facecolor="#d8f2e2",
                                          ec=GREEN, lw=1.1, alpha=0.9, zorder=3))
ax.text(R0[0] + 17, R0[2] + 6.5, "θ = 60.0°", fontsize=9.4, color=GREEN, fontweight="bold")
ax.plot([R0[0], R0[0]], [R0[2], R0[2] + 26], color=INK, lw=1.2, ls="-.", zorder=3)
ax.text(R0[0] + 0.8, R0[2] + 23.5, "法向 n", fontsize=8.0, color=INK)
ax.scatter(R0[0], R0[2], color=RED, s=110, marker="*", zorder=8)

ax.set_xlim(-12, 106); ax.set_ylim(-9, 45)
ax.set_xlabel("x (mm)", fontsize=8.4); ax.set_ylabel("z (mm)", fontsize=8.4)
ax.tick_params(labelsize=7.4); ax.grid(alpha=0.12)
ax.set_title("(b) 镜杆方向由端口指向镜尖推出：杆的仰角 ≠ el", fontsize=9.4, pad=8)

fig.text(0.5, 0.965, "补充图 S1　位姿参数图解：el/az/r 定的是镜尖，镜杆朝向是推导量",
         ha="center", fontsize=11.4, fontweight="bold")
fig.text(0.5, 0.028,
         "常见误读：把 el 当成“镜杆绕端口抬起的角度”。实际上镜杆由固定端口与镜尖两点确定，"
         "本算例镜杆仰角只有 21.7°，与 el = 30° 相差 8.3°；入射角 θ 只由指向目标的视线决定，与镜杆朝向也不是一回事。",
         ha="center", fontsize=8.4, color="#374151")
fig.subplots_adjust(left=0.015, right=0.985, top=0.90, bottom=0.075, wspace=0.10)
fig.savefig(os.path.join(ROOT, "figures", "figS1_pose_params.png"), bbox_inches="tight", facecolor="white")
print("wrote figures/figS1_pose_params.png")
