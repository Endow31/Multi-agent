# -*- coding: utf-8 -*-
"""S11: three pose cards.

Each column is one moment of the same scene:
  (a) nominal, (b) retraction only, (c) camera-tip re-aim only.

Top row: 3D stick scene with the camera shaft, retraction shaft, tissue,
target, surface normal, sight line, and the +/-65 deg acceptance cone.
Bottom row: the same scene in the x-z section, where theta is unambiguous.

All numbers come from sim/results/e27_pose_atlas.json and the same mesh cache
used by feasibility_sim.py.
"""
import importlib.util, json, os, sys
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

spec = importlib.util.spec_from_file_location("fs", os.path.join(HERE, "feasibility_sim.py"))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
_z = np.load(os.path.join(HERE, "results/_mesh_L_cache.npz")); CL, CP = _z["L"], _z["P"]
def mesh(L): return CP[int(np.argmin(np.abs(CL - float(L))))]
P16, P32 = mesh(16), mesh(32)
ROI0 = np.array([38.0, 0.0, -0.6])

D = json.load(open(os.path.join(HERE, "results/e27_pose_atlas.json"), encoding="utf-8"))
G = {g["tag"]: g for g in D["cases"]}
NOM, FAIL, RE30 = G["P1_nominal"], G["P2_failure"], G["P5_reaim30"]

NAVY, ORANGE, RED, GREEN, GREY, INK = ("#28618f", "#d97706", "#a83232", "#2e7d5b",
                                         "#6b7280", "#111827")
FLOOR = -0.6
FOV_HALF = 37.5
INC = 65.0


def fmt3(p):
    return "(%.1f, %.1f, %.1f)" % (p[0], p[1], p[2])


def cone3d(ax, rc, length=34.0, half=INC):
    t = np.linspace(0, 2 * np.pi, 49)
    rr = length * np.tan(np.deg2rad(half))
    S, T = np.meshgrid(np.linspace(0, 1, 2), t)
    R = length * S * np.tan(np.deg2rad(half))
    ax.plot_surface(rc[0] + R * np.cos(T), rc[1] + R * np.sin(T), rc[2] + length * S,
                    color="#9ca3af", alpha=0.055, linewidth=0, shade=False)
    ax.plot(rc[0] + rr * np.cos(t), rc[1] + rr * np.sin(t), np.full_like(t, rc[2] + length),
            color="#5b6673", lw=1.1, ls=(0, (4, 3)), alpha=0.9)
    for a in np.linspace(0, 2 * np.pi, 8, endpoint=False):
        ax.plot([rc[0], rc[0] + rr * np.cos(a)], [rc[1], rc[1] + rr * np.sin(a)],
                [rc[2], rc[2] + length], color="#9ca3af", lw=0.55, alpha=0.55)


def scene3d(ax, P, gcase, title, show_c0=False, show_o0=False, legend=False):
    rc = np.array(gcase["rc"]); C = np.array(gcase["C"])
    Pc = np.array(gcase["cam_port"]); Pr = np.array(gcase["ret_port"])
    g = np.array(gcase["grasp"])
    Q = P.reshape(m.NX, m.NY, 3)
    ax.plot_surface(Q[:, :, 0], Q[:, :, 1], Q[:, :, 2], color="#e2bd58", alpha=0.13,
                    linewidth=0.04, edgecolor="#8a6d1a", shade=True, rstride=7, cstride=7)
    ax.plot([0, 56, 56, 0, 0], [-28, -28, 28, 28, -28], [FLOOR - 0.8] * 5,
            color="#9c8f7d", lw=0.8)

    cone3d(ax, rc)
    aim = (rc - C) / np.linalg.norm(rc - C)
    ax.plot([Pc[0], C[0]], [Pc[1], C[1]], [Pc[2], C[2]], color=NAVY, lw=4.0,
            solid_capstyle="round", zorder=8)
    ax.plot([C[0] - 7.0 * aim[0], C[0]], [C[1] - 7.0 * aim[1], C[1]],
            [C[2] - 7.0 * aim[2], C[2]], color=NAVY, lw=6.0, solid_capstyle="round", zorder=9)
    ax.scatter(*Pc, color=NAVY, marker="s", s=55, depthshade=False, zorder=10)
    ax.scatter(*C, color="#0b1220", s=55, depthshade=False, zorder=11)

    ax.plot([Pr[0], g[0]], [Pr[1], g[1]], [Pr[2], g[2]], color=ORANGE, lw=3.6,
            solid_capstyle="round", zorder=8)
    ax.scatter(*Pr, color=ORANGE, marker="^", s=55, depthshade=False, zorder=10)
    ax.scatter(*g, color=ORANGE, s=45, depthshade=False, zorder=11)

    ax.plot([C[0], rc[0]], [C[1], rc[1]], [C[2], rc[2]], color=RED, lw=1.8,
            ls=":", zorder=12)
    ax.quiver(rc[0], rc[1], rc[2], 0, 0, 26, color=INK, arrow_length_ratio=0.16,
              lw=1.3, zorder=13)
    ax.scatter(*rc, color=RED, marker="*", s=160, depthshade=False, zorder=14)

    if show_o0:
        o0 = ROI0
        ax.scatter(*o0, color="#9ca3af", marker="*", s=110, depthshade=False, zorder=13)
        ax.plot([o0[0], rc[0]], [o0[1], rc[1]], [o0[2] + 0.2, rc[2] + 0.2],
                color="#7f1d1d", lw=1.4, ls=(0, (3, 2)), zorder=12)
    if show_c0:
        c0 = np.array(NOM["C"])
        ax.scatter(*c0, color="#9ca3af", s=38, depthshade=False, zorder=12)
        ax.plot([c0[0], C[0]], [c0[1], C[1]], [c0[2], C[2]], color=GREY, lw=1.2,
                ls=(0, (3, 2)), zorder=12)

    ax.text(Pc[0], Pc[1] - 9.0, Pc[2] + 3.0, "镜端口", fontsize=6.6, color=NAVY)
    ax.text(Pr[0], Pr[1] + 9.0, Pr[2] + 3.0, "牵拉端口", fontsize=6.6, color=ORANGE)
    ax.text(C[0] + 1.5, C[1], C[2] + 3.5, "镜尖 C", fontsize=6.6, color="#0b1220")
    ax.text(g[0], g[1], g[2] - 4.2, "抓持点 g", fontsize=6.6, color=ORANGE)
    ax.text(rc[0], rc[1], rc[2] + 28.0, "n", fontsize=7.4, color=INK)
    ax.text(rc[0] - 1.0, rc[1], rc[2] - 4.2, "目标 O", fontsize=6.6, color=RED, ha="right")
    if show_o0:
        ax.text(ROI0[0], 0, 5.0, "O0", fontsize=6.4, color="#6b7280", ha="center")
    if show_c0:
        ax.text(NOM["C"][0] + 1.0, 0, NOM["C"][2] - 4.0, "C0", fontsize=6.4, color="#6b7280")

    ax.set_xlim(0, 112); ax.set_ylim(-66, 68); ax.set_zlim(-4, 42)
    ax.set_box_aspect((112, 134, 46))
    ax.view_init(23, -63)
    ax.tick_params(labelsize=5.8, pad=-3)
    ax.set_xlabel("x (mm)", fontsize=6.2, labelpad=-8)
    ax.set_ylabel("y (mm)", fontsize=6.2, labelpad=-8)
    ax.set_zlabel("z (mm)", fontsize=6.2, labelpad=-8)
    ax.grid(alpha=0.05)
    ax.set_title(title, fontsize=8.4, pad=-2, fontweight="bold")

    ok = gcase["V"] >= 0.9
    col = GREEN if ok else RED
    ax.text2D(0.015, 0.975, "O %d%%   I %d%%   V %d%%" %
              (100 * gcase["O"], 100 * gcase["I"], 100 * gcase["V"]),
              transform=ax.transAxes, fontsize=7.3, fontweight="bold", va="top",
              color=col, bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.92))
    ax.text2D(0.015, 0.895,
              "镜体: C=%s mm, r=%.1f\n镜杆: β=%.1f°, az=%.1f°\n"
              "器械: g=%s mm, L=%d mm" %
              (fmt3(C), gcase["r"], gcase["cam_shaft"]["elev"], gcase["cam_shaft"]["azim"],
               fmt3(g), gcase["L"]),
              transform=ax.transAxes, fontsize=5.8, va="top", color="#374151",
              bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.85))
    if legend:
        ax.text2D(0.015, 0.58, "蓝粗线 镜杆\n橙粗线 牵拉杆\n红点线 视线\n黑箭头 法向 n\n灰锥 ±65 deg",
                  transform=ax.transAxes, fontsize=5.7, va="top", color="#374151",
                  bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="#cbd5e1", lw=0.4, alpha=0.88))


def section(ax, P, gcase, title, show_c0=False, show_o0=False, note=""):
    rc = np.array(gcase["rc"]); C = np.array(gcase["C"])
    prof = P.reshape(m.NX, m.NY, 3)[:, m.NY // 2, :]
    ax.set_facecolor("#fdfcfa")
    ax.fill_between(prof[:, 0], prof[:, 2], -7.0, color="#f3ecdb", zorder=0)
    ax.plot(prof[:, 0], prof[:, 2], color="#a98b2f", lw=1.9, zorder=2)
    ax.plot([0, 112], [FLOOR, FLOOR], color="#8d6e63", lw=1.8, zorder=1)

    # Draw the true 65 deg boundary out to the camera height, so the reader
    # can see whether C is inside or outside the acceptance cone.  At height
    # dz the allowed horizontal offset is dz*tan(65 deg) = 2.14*dz.
    z_top = 32.0
    dz = z_top - rc[2]
    dx = dz * np.tan(np.deg2rad(INC))
    ax.fill_between([rc[0] - dx, rc[0], rc[0] + dx], [z_top, rc[2], z_top],
                    [rc[2], rc[2], rc[2]],
                    color=("#dbe7ee" if gcase["I"] >= 0.9 else "#fbe0e0"),
                    alpha=0.22, lw=0, zorder=0)
    for sgn in (-1, 1):
        ax.plot([rc[0], rc[0] + sgn * dx], [rc[2], z_top],
                color="#5b6673", lw=1.2, ls=(0, (5, 3)), zorder=1)
    ax.plot([rc[0] - dx, rc[0] + dx], [z_top, z_top], color="#5b6673",
            lw=0.8, ls=(0, (2, 3)), alpha=0.65, zorder=1)
    ax.text(rc[0] - dx + 1.0, z_top + 0.6, "±65° 接受锥",
            fontsize=6.2, color="#5b6673", ha="left", va="bottom")

    ax.annotate("", xy=(rc[0], rc[2] + 28.0), xytext=(rc[0], rc[2]),
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.4), zorder=4)
    ax.text(rc[0] + 1.0, rc[2] + 27.2, "法向 n", fontsize=7.0, color=INK)

    ax.plot([C[0], rc[0]], [C[2], rc[2]], color=RED, lw=1.9, ls=":", zorder=5)
    u = (C - rc) / np.linalg.norm(C - rc)
    ax.plot([C[0] - 8.0 * u[0], C[0]], [C[2] - 8.0 * u[2], C[2]],
            color=NAVY, lw=5.5, solid_capstyle="round", zorder=6)
    ax.scatter(C[0], C[2], color="#0b1220", s=42, zorder=8)
    ax.text(C[0] + 1.5, C[2] + 1.3, "镜尖 C", fontsize=6.6, color="#0b1220")

    phi = float(np.degrees(np.arctan2(C[2] - rc[2], C[0] - rc[0])))
    th = abs(90.0 - phi)
    lo, hi = min(90.0, phi), max(90.0, phi)
    col = GREEN if th <= INC else RED
    ax.add_patch(Wedge((rc[0], rc[2]), 13.0, lo, hi, facecolor=("#d8f2e2" if th <= INC else "#fbe0e0"),
                       ec=col, lw=1.2, alpha=0.95, zorder=5))
    mid = np.deg2rad(0.5 * (lo + hi))
    ax.text(rc[0] + 16.5 * np.cos(mid), rc[2] + 16.5 * np.sin(mid), "\u03b8=%.1f\u00b0" % th,
            fontsize=8.0, fontweight="bold", ha="center", va="center", color=col, zorder=12,
            bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.93))

    Pr = np.array(gcase["ret_port"]); g = np.array(gcase["grasp"])
    ax.plot([Pr[0], g[0]], [Pr[2], g[2]], color=ORANGE, lw=1.5, ls=(0, (5, 2)),
            alpha=0.60, zorder=3, clip_on=True)
    ax.scatter(g[0], g[2], color=ORANGE, s=30, zorder=7)
    ax.text(g[0] + 1.0, g[2] + 1.2, "g (投影)", fontsize=6.0, color=ORANGE)
    ax.scatter(rc[0], rc[2], color=RED, marker="*", s=130, zorder=9)

    if show_o0:
        ax.scatter(ROI0[0], ROI0[2], color="#9ca3af", marker="*", s=90, zorder=8)
        ax.annotate("", xy=(rc[0], rc[2]), xytext=(ROI0[0], ROI0[2]),
                    arrowprops=dict(arrowstyle="->", color="#7f1d1d", lw=1.2, ls="--"), zorder=8)
        ax.text(0.5 * (ROI0[0] + rc[0]), rc[2] - 3.3, "目标左移 16 mm", fontsize=6.2,
                color="#7f1d1d", ha="center")
    if show_c0:
        c0 = np.array(NOM["C"])
        ax.scatter(c0[0], c0[2], color="#9ca3af", s=36, zorder=7)
        ax.annotate("", xy=(C[0], C[2]), xytext=(c0[0], c0[2]),
                    arrowprops=dict(arrowstyle="->", color=GREY, lw=1.2, ls="--"), zorder=7)
        ax.annotate("镜尖横移 16 mm，不抬高",
                    xy=(0.5 * (c0[0] + C[0]), C[2] + 0.4),
                    xytext=(c0[0] + 21.0, C[2] + 15.5),
                    fontsize=6.0, color=GREY, ha="center",
                    arrowprops=dict(arrowstyle="->", color=GREY, lw=0.9, ls="--"),
                    bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.9))

    ax.text(0.02, 0.04, "O %d%%   I %d%%   V %d%%" %
            (100 * gcase["O"], 100 * gcase["I"], 100 * gcase["V"]),
            transform=ax.transAxes, fontsize=7.4, fontweight="bold", va="bottom",
            color=(GREEN if gcase["V"] >= 0.9 else RED),
            bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.93))
    if note:
        ax.text(0.02, 0.93, note, transform=ax.transAxes, fontsize=6.2, va="top",
                color="#374151", bbox=dict(boxstyle="round,pad=0.18", fc="white",
                                            ec="#cbd5e1", lw=0.4, alpha=0.88))
    ax.set_xlim(0, 108); ax.set_ylim(-5, 42)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("x (mm)", fontsize=6.8); ax.set_ylabel("z (mm)", fontsize=6.8)
    ax.tick_params(labelsize=6.0); ax.grid(alpha=0.10)
    ax.set_title(title, fontsize=7.6, pad=3)


fig = plt.figure(figsize=(16.4, 10.2))
gs = fig.add_gridspec(2, 3, left=0.035, right=0.985, top=0.855, bottom=0.06,
                      wspace=0.12, hspace=0.18, height_ratios=[1.18, 1.0])

ax = fig.add_subplot(gs[0, 0], projection="3d")
scene3d(ax, P16, NOM, "(a) 标称：C 不动，目标在光轴上", legend=True)
ax = fig.add_subplot(gs[0, 1], projection="3d")
scene3d(ax, P32, FAIL, "(b) 只牵拉：镜尖 C 完全不动，目标左移", show_o0=True)
ax = fig.add_subplot(gs[0, 2], projection="3d")
scene3d(ax, P32, RE30, "(c) 只重瞄：目标不动，镜尖横移", show_c0=True, show_o0=True)

ax = fig.add_subplot(gs[1, 0])
section(ax, P16, NOM, "(d) 剖面：θ=60.0°，在 65° 锥内",
        note="光轴始终对准目标；\n失败不是目标跑出图像，\n而是表面被斜视。")
ax = fig.add_subplot(gs[1, 1])
section(ax, P32, FAIL, "(e) 剖面：θ=67.7°，已出锥", show_o0=True,
        note="O=100%: 翻片已抬开。\nI=0: 视线太斜。\n再拉只改 O，不改 I。")
ax = fig.add_subplot(gs[1, 2])
section(ax, P32, RE30, "(f) 剖面：θ=60.0°，恢复", show_c0=True, show_o0=True,
        note="C 只横移 16 mm，\n高度仍是 21.9 mm；\n不需要把镜头抬高。")

fig.text(0.5, 0.955, "补充图 S11  三张姿态卡片：固定镜头只靠牵拉，为什么目标会“在画面里但看不清”",
         ha="center", fontsize=12.6, fontweight="bold")
fig.text(0.5, 0.908,
         "镜体位姿 = 镜端口 Pc、镜尖 C、视距 r、镜杆仰角 beta 与方位 az；器械位姿 = 牵拉端口 Pr、抓持点 g、牵拉量 L。 "
         "theta 是视线 C->O 与组织法向 n 的夹角，不是镜杆仰角 beta，也不是镜尖仰角 el。",
         ha="center", fontsize=7.8, color="#374151")
fig.text(0.5, 0.035,
         "(b)(e) 是本报告要解释的失败姿态：L=32 mm、O=100%、镜尖与标称完全相同，目标随翻片左移 16 mm，"
         "视线从 60.0 deg 变为 67.7 deg，越过 65 deg 接受锥，I=V=0。"
         "(c)(f) 给出最省修复：保持高度，只把镜尖横移到 (61.0, 0, 21.9)。",
         ha="center", fontsize=7.5, color="#0f6b5c")
fig.savefig(os.path.join(FIGD, "figS11_pose_cards.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)
print("wrote figures/figS11_pose_cards.png")