# -*- coding: utf-8 -*-
"""S8: camera-port feasibility map for a RIGID scope.

Two facts need to be visible at once:
  1. the port must lie roughly on the line of sight, otherwise alpha is huge;
  2. even when alpha is OK, the shaft must clear the tissue and the retraction
     rod, and the tip must stay inside the reachable depth.
Panel (a)-(c): alpha(x,z) maps for three port heights y = 0, -30, -58 mm.
Panel (d): the current port vs a line-of-sight port, drawn in x-z.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mplcompat  # noqa: F401
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIGD = os.path.join(ROOT, "figures")
for _f in [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"]:
    if os.path.exists(_f):
        font_manager.fontManager.addfont(_f)
plt.rcParams["font.family"] = "Microsoft YaHei"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["savefig.dpi"] = 200

D = json.load(open(os.path.join(HERE, "results/e29_port_map.json"), encoding="utf-8"))
xs = np.array(D["xs"]); zs = np.array(D["zs"])
NAVY, ORANGE, RED, GREEN, GREY, INK = "#28618f", "#d97706", "#a83232", "#2e7d5b", "#6b7280", "#111827"

fig = plt.figure(figsize=(16.6, 8.4))
gs = fig.add_gridspec(2, 3, height_ratios=[1.0, 1.0], left=0.048, right=0.985,
                      top=0.845, bottom=0.085, wspace=0.16, hspace=0.30)

titles = {"0.0": "(a) 端口在 y=0（与视线同一平面）", "-30.0": "(b) 端口偏 30 mm", "-58.0": "(c) 端口偏 58 mm（现状）"}
for k, y in enumerate(("0.0", "-30.0", "-58.0")):
    ax = fig.add_subplot(gs[0, k])
    rows = D["grid"][y]
    A = np.full((len(zs), len(xs)), np.nan)
    OK = np.zeros((len(zs), len(xs)), bool)
    xi = {v: i for i, v in enumerate(xs)}; zi = {v: i for i, v in enumerate(zs)}
    for x, z, an, af, ok in rows:
        A[zi[z], xi[x]] = max(an, af)
        OK[zi[z], xi[x]] = ok
    im = ax.imshow(A, origin="lower", extent=[xs[0], xs[-1], zs[0], zs[-1]],
                   aspect="auto", cmap="RdYlGn_r", vmin=0, vmax=140)
    cs = ax.contour(xs, zs, A, levels=[30, 45, 67.5, 90], colors=[INK, "#8e5aa8", NAVY, "#7f1d1d"],
                    linewidths=[0.8, 1.0, 1.0, 0.8], linestyles=["--", "-", "-", "--"])
    ax.clabel(cs, inline=True, fontsize=6.2, fmt="%.0f°")
    # mark the invalid region with hatching
    ax.contourf(xs, zs, OK.astype(float), levels=[-0.5, 0.5], colors="none",
                hatches=["////"], alpha=0)
    ax.scatter(D["current_port"][0], D["current_port"][2], marker="X", s=90, color=RED,
               edgecolor="white", lw=0.8, zorder=8)
    ax.text(D["current_port"][0] - 5, D["current_port"][2] + 4.0, "现状\n(92,−58,−2)",
            fontsize=6.6, color=RED, ha="right", va="bottom",
            bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.9))
    ax.set_xlabel("端口 x (mm)", fontsize=7.6); ax.set_ylabel("端口 z (mm)", fontsize=7.6)
    ax.tick_params(labelsize=6.8)
    ax.set_title(titles[y], fontsize=8.6, pad=5)
    if k == 2:
        cb = fig.colorbar(im, ax=ax, fraction=0.040, pad=0.015)
        cb.set_label("α = ∠(杆轴, 视线) (°)", fontsize=6.8)
        cb.ax.tick_params(labelsize=6.0)

# ---------------------------------------------------------------- (d) x-z
ax = fig.add_subplot(gs[1, :2])
ax.set_facecolor("#fdfcfa")
_src = open(os.path.join(HERE, "make_fig_pose.py"), encoding="utf-8").read()
_head = _src[:_src.index("MA = evaluate(")]
_ns = {"__file__": os.path.join(HERE, "make_fig_pose.py"), "__name__": "pose_lib"}
exec(compile(_head, "pose_lib", "exec"), _ns)
m = _ns["m"]; ROI0 = _ns["ROI0"]; P16 = _ns["P16"]; P32 = _ns["P32"]
prof = P32.reshape(m.NX, m.NY, 3)[:, m.NY // 2, :]
ax.fill_between(prof[:, 0], prof[:, 2], -8.0, color="#f3ecdb", zorder=0)
ax.plot(prof[:, 0], prof[:, 2], color="#a98b2f", lw=1.8, zorder=2)
ax.plot([-10, 200], [-0.6, -0.6], color="#8d6e63", lw=2.0, zorder=1)
C = np.array([76.971, 0.0, 21.9])
rc = ROI0.copy()
ax.scatter(C[0], C[2], color="#0b1220", s=40, zorder=9)
ax.text(C[0] + 2, C[2] + 2.0, "镜尖 C", fontsize=7.2, color="#0b1220")
ax.scatter(rc[0], rc[2], color=RED, marker="*", s=130, zorder=9)
ax.text(rc[0] - 2, rc[2] + 3.0, "ROI", fontsize=7.2, color=RED, ha="right")
ax.plot([C[0], rc[0]], [C[2], rc[2]], color=RED, lw=1.3, ls=":", zorder=4)
for s in (80.0, 120.0):
    dvec = (rc - C) / np.linalg.norm(rc - C)
    P = C - s * dvec
    ax.plot([P[0], C[0]], [P[2], C[2]], color=GREEN, lw=1.8, zorder=5)
    ax.scatter(P[0], P[2], color=GREEN, marker="s", s=34, zorder=6)
    ax.text(P[0] + 1.2, P[2] + 1.6, "端口 s=%d mm" % s, fontsize=6.7, color=GREEN)
Pc = np.array(m.CAM_PIVOT)
ax.plot([Pc[0], C[0]], [Pc[2], C[2]], color=NAVY, lw=2.0, zorder=5)
ax.scatter(Pc[0], Pc[2], color=NAVY, marker="s", s=40, zorder=6)
ax.text(Pc[0] - 2, Pc[2] + 1.6, "现状端口 (92, −58, −2)", fontsize=6.8, color=NAVY, ha="right")
ax.annotate("现状：端口在工作面下方 58 mm，\nα≈89° → 0°/30° 镜看不到",
            xy=(Pc[0], Pc[2]), xytext=(108, 6.0), fontsize=6.9, color=RED,
            arrowprops=dict(arrowstyle="->", color=RED, lw=0.8))
ax.annotate("视线延长线上的端口：α≈0–8°",
            xy=(146.25, 61.9), xytext=(96, 74), fontsize=6.9, color=GREEN,
            arrowprops=dict(arrowstyle="->", color=GREEN, lw=0.8))
ax.set_xlim(-4, 204); ax.set_ylim(-10, 96)
ax.set_xlabel("x (mm)", fontsize=7.8); ax.set_ylabel("z (mm)", fontsize=7.8)
ax.tick_params(labelsize=6.8); ax.grid(alpha=0.12)
ax.set_title("(d) 端口放在视线延长线上，硬镜的 α 立刻降到 0–8°", fontsize=8.6, pad=5)

# ---------------------------------------------------------------- (e) counts
ax = fig.add_subplot(gs[1, 2])
ax.set_facecolor("#fdfcfa")
labels = ["0°", "30°", "70°"]
for j, y in enumerate(("0.0", "-30.0", "-58.0")):
    rows = D["grid"][y]
    valid = [r for r in rows if r[4]]
    pcts = []
    for dl in (0, 30, 70):
        hit = sum(1 for x, z, an, af, ok in valid
                  if an <= dl + D["fov_half"] and af <= dl + D["fov_half"])
        pcts.append(100.0 * hit / len(valid))
    ax.bar(np.arange(3) + (j - 1) * 0.26, pcts, width=0.24,
           color=["#7aa8cc", "#c98a2e", "#28618f"][j], label="y=%s mm" % y)
    for i, v in enumerate(pcts):
        ax.text(i + (j - 1) * 0.26, v + 1.4, "%.0f%%" % v, ha="center", fontsize=6.0)
ax.set_xticks(np.arange(3)); ax.set_xticklabels(labels, fontsize=7.4)
ax.set_xlabel("镜型 δ", fontsize=7.6)
ax.set_ylabel("可行端口中能同时覆盖两姿态的比例 (%)", fontsize=7.0)
ax.set_ylim(0, 112)
ax.legend(fontsize=6.6, frameon=False)
ax.tick_params(labelsize=6.8); ax.grid(axis="y", alpha=0.12)
ax.set_title("(e) 换端口比换镜型更有效", fontsize=8.6, pad=5)
ax.text(0.02, 0.72, "网格 57×44\n含 40–300 mm 杆长\n3 mm 组织净空\n8 mm 杆间净空",
        transform=ax.transAxes, fontsize=6.1, color="#4b5563", va="top",
        bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#cbd5e1", lw=0.5, alpha=0.9))

fig.text(0.5, 0.955, "补充图 S8　硬镜能不能用，先取决于端口在哪——不是先取决于镜型",
         ha="center", fontsize=12.4, fontweight="bold")
fig.text(0.5, 0.905,
         "α 是镜杆轴与“端口→镜尖”视线的夹角。固定 δ 的硬镜要求 α≤δ+37.5°；"
         "现状端口 α≈89°，所以 0°/30° 镜的视场覆盖率为 0。"
         "把端口放到视线延长线（y=0, x≈146, z≈62）后 α≈0–8°，30° 镜即可用。"
         "斜线区域为不满足杆长/组织净空/杆间净空的端口（图中仅示意，密度取决于网格）。",
         ha="center", fontsize=7.9, color="#374151")
fig.savefig(os.path.join(FIGD, "figS8_port_map.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)
print("wrote figures/figS8_port_map.png")
