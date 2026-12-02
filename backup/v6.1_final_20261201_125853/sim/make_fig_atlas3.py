# -*- coding: utf-8 -*-
"""S5: three ways to "raise the scope" and why they differ."""
import importlib.util, json, os, shutil
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Wedge

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIGD = os.path.join(ROOT, "figures")
TMPD = os.path.join(HERE, "_tmpfig"); os.makedirs(TMPD, exist_ok=True)
for _f in [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"]:
    if os.path.exists(_f): font_manager.fontManager.addfont(_f)
plt.rcParams["font.family"] = "Microsoft YaHei"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["savefig.dpi"] = 200

_src = open(os.path.join(HERE, "make_fig_pose.py"), encoding="utf-8").read()
_head = _src[:_src.index("MA = evaluate(")]
_ns = {"__file__": os.path.join(HERE, "make_fig_pose.py"), "__name__": "pose_lib"}
exec(compile(_head, "pose_lib", "exec"), _ns)
m = _ns["m"]; ROI0 = _ns["ROI0"]; P32 = _ns["P32"]; evaluate = _ns["evaluate"]
cyl = _ns["cyl"]; fov_pyramid = _ns["fov_pyramid"]

NAVY, ORANGE, RED, GREEN, GREY, INK = "#28618f", "#d97706", "#a83232", "#2e7d5b", "#6b7280", "#111827"
DX = -16.0
rc = ROI0 + np.array([DX, 0.0, 0.0])
roi = m.roi_patch(rc, 6.5, 7)

def run(C, tag):
    aim = (rc - C) / np.linalg.norm(rc - C)
    M = evaluate(P32, rc, C, aim, n=7)
    cv = m.camera_feasible(P32, C)
    return dict(tag=tag, C=[round(float(x), 2) for x in C], theta=round(M["theta"], 2),
                V=round(M["V"], 3), O=round(M["O"], 3), I=round(M["I"], 3),
                r=round(float(np.linalg.norm(C - rc)), 1),
                shaft_elev=round(float(np.degrees(np.arcsin((C - m.CAM_PIVOT)[2] /
                                                        np.linalg.norm(C - m.CAM_PIVOT)))), 1),
                shaft_len=round(cv["shaft_len"], 1), rcm=bool(cv["rcm_ok"]))

# A: fixed, no re-aim (the failure)
C_A = ROI0 + 45 * np.array([np.cos(np.deg2rad(30)), 0, np.sin(np.deg2rad(30))])
A = run(C_A, "A_fixed")
# B: raise about the ROI, el=40, r=45
C_B = ROI0 + 45 * np.array([np.cos(np.deg2rad(40)), 0, np.sin(np.deg2rad(40))])
B = run(C_B, "B_aboutROI40")
# C: raise about the TARGET (overshoot) at el=40, r=45
C_C = rc + 45 * np.array([np.cos(np.deg2rad(40)), 0, np.sin(np.deg2rad(40))])
C = run(C_C, "C_aboutTarget40")
print("A", A); print("B", B); print("C", C)

CASES = [(A, "(a) 不动：θ=67.7°，V=0", C_A), (B, "(b) 绕 ROI 抬到 40°：θ=60.2°，V=1", C_B),
         (C, "(c) 绕目标抬到 40°：θ=50.0°，V=1", C_C)]
fig = plt.figure(figsize=(16.4, 5.4))
for k, (G, cap, Ct) in enumerate(CASES):
    ax = fig.add_subplot(1, 3, k + 1)
    ax.set_aspect("equal"); ax.set_facecolor("#fdfcfa")
    prof = P32.reshape(m.NX, m.NY, 3)[:, m.NY // 2, :]
    ax.fill_between(prof[:, 0], prof[:, 2], -8.0, color="#f3ecdb", zorder=0)
    ax.plot(prof[:, 0], prof[:, 2], color="#a98b2f", lw=2.0, zorder=2)
    ax.plot([-10, 92], [-0.6, -0.6], color="#8d6e63", lw=2.0, zorder=1)
    ax.add_patch(Wedge((rc[0], rc[2]), 30, 25, 90, facecolor="#9ca3af", alpha=0.16, lw=0, zorder=0))
    ax.plot([rc[0], rc[0]], [rc[2], rc[2] + 27], color=INK, lw=1.2, ls="-.", zorder=3)
    ax.plot([rc[0], Ct[0]], [rc[2], Ct[2]], color=RED, lw=1.5, ls=":", zorder=4)
    u = (Ct - rc) / np.linalg.norm(Ct - rc)
    an = float(np.degrees(np.arctan2(u[2], u[0])))
    ax.add_patch(Wedge((rc[0], rc[2]), 18, an, 90, facecolor=("#d8f2e2" if G["V"] >= 0.9 else "#fde2e2"),
                       ec=(GREEN if G["V"] >= 0.9 else RED), lw=1.2, alpha=0.92, zorder=3))
    ax.text(rc[0] + 19, rc[2] + 6.5, "θ=%.1f°" % G["theta"], fontsize=9.4, fontweight="bold",
            color=(GREEN if G["V"] >= 0.9 else RED), zorder=9,
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9))
    # shafts
    gp = P32[m.GRASP]
    ax.plot([m.RET_PIVOT[0], gp[0]], [m.RET_PIVOT[2], gp[2]], color=ORANGE, lw=1.9,
            ls=(0, (7, 3)), zorder=2, clip_on=True)
    ax.plot([m.CAM_PIVOT[0], Ct[0]], [m.CAM_PIVOT[2], Ct[2]], color=NAVY, lw=1.9,
            ls=(0, (7, 3)), zorder=2, clip_on=True)
    ax.scatter(gp[0], gp[2], color=ORANGE, s=30, zorder=6)
    ax.scatter(Ct[0], Ct[2], color="#0b1220", s=36, zorder=7)
    ax.scatter(rc[0], rc[2], color=RED, s=95, marker="*", zorder=8)
    ax.set_xlim(rc[0] - 34, rc[0] + 50); ax.set_ylim(-6, 42)
    ax.set_xlabel("x (mm)", fontsize=8.0); ax.set_ylabel("z (mm)", fontsize=8.0)
    ax.tick_params(labelsize=7.0); ax.grid(alpha=0.12)
    ax.set_title(cap + "\n杆轴 %.1f° / %.0f mm   RCM %s" % (
        G["shaft_elev"], G["shaft_len"], "OK" if G["rcm"] else "FAIL"),
        fontsize=8.6, pad=5, color=(GREEN if (G["V"] >= 0.9 and G["rcm"]) else RED))

fig.text(0.5, 0.965, "补充图 S5　“抬高镜头”有三种做法：绕 ROI、绕目标、不动",
         ha="center", fontsize=11.4, fontweight="bold")
fig.text(0.5, 0.905,
         "同一目标（Δx=−16 mm，L=32 mm）。(r, el) 是“镜尖相对 ROI 中心”的球坐标。"
         "绕 ROI 抬：镜尖仍沿 ROI 方位升高，水平距离 50.5 mm，θ=60.2°；"
         "绕目标抬：镜尖先对准目标再升高，水平距离 34.5 mm，θ=50.0°。"
         "真正的差别在杆间净空：绕目标抬到 el≈43° 时与牵拉杆净空不足 8 mm（RCM FAIL），绕 ROI 抬到 70° 仍安全。",
         ha="center", fontsize=8.0, color="#374151")
fig.subplots_adjust(left=0.045, right=0.988, top=0.855, bottom=0.13, wspace=0.24)
fig.savefig(os.path.join(TMPD, "figS5_three_raises.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)
json.dump(dict(A=A, B=B, C=C, DX=DX, L=32),
          open(os.path.join(HERE, "results/e26_three_raises.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
try:
    os.replace(os.path.join(TMPD, "figS5_three_raises.png"),
               os.path.join(FIGD, "figS5_three_raises.png"))
except OSError:
    shutil.copyfile(os.path.join(TMPD, "figS5_three_raises.png"),
                    os.path.join(FIGD, "figS5_three_raises_v2.png"))
print("wrote figS5")
