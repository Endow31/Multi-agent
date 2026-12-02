"""图 11：曲面 / 随动 ROI 对约束交接判据的影响。"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np, json, os

for _f in [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"]:
    if os.path.exists(_f): font_manager.fontManager.addfont(_f)
plt.rcParams["font.family"] = "Microsoft YaHei"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["savefig.dpi"] = 220
plt.rcParams["axes.grid"] = True
plt.rcParams["grid.alpha"] = 0.25
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False
OUT = "figures"
C_BLUE, C_ORANGE, C_RED, C_GREEN, C_GREY = "#28618f", "#d97706", "#a83232", "#2e7d5b", "#6b7280"

d = json.load(open("sim/results/e21_curved_roi.json"))
rows, cur = d["rows"], d["curvature_rows"]
KAPPAS = ["0.0", "0.25", "0.5", "1.0"]

fig = plt.figure(figsize=(12.8, 4.3))
gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.0, 1.25], wspace=0.32)

# (a) dI/dL vs kappa
ax = fig.add_subplot(gs[0, 0])
mx = [max(r["dI_vs_L0"] for r in rows if str(r["kappa"]) == k) for k in KAPPAS]
mn = [np.mean([r["dI_vs_L0"] for r in rows if str(r["kappa"]) == k]) for k in KAPPAS]
x = np.arange(4); w = 0.36
ax.bar(x-w/2, mx, w, color=C_RED, alpha=0.85, label="最大 |ΔI|")
ax.bar(x+w/2, mn, w, color=C_GREY, alpha=0.85, label="平均 |ΔI|")
for xi, a, b in zip(x, mx, mn):
    ax.text(xi-w/2, a+0.02, f"{a:.2f}", ha="center", fontsize=7.6, color=C_RED)
    ax.text(xi+w/2, b+0.02, f"{b:.2f}", ha="center", fontsize=7.6, color="#374151")
ax.set_xticks(x); ax.set_xticklabels(["0\n（固定）", "0.25", "0.5", "1.0\n（完全随动）"], fontsize=7.8)
ax.set_ylim(0, 1.15); ax.set_xlabel("ROI 随组织运动的耦合系数 $\\kappa$")
ax.set_ylabel("$|I(L)-I(0)|$ 的最大/平均值")
ax.legend(fontsize=7.4, frameon=False, loc="upper left")
ax.set_title("(a) 曲率不破坏判据；随动才破坏", fontsize=9.4)

# (b) nesting gap vs curvature radius
ax2 = fig.add_subplot(gs[0, 1])
Rs = ["1000000.0", "60.0", "30.0", "12.0"]
lbl = ["$\\infty$", "60", "30", "12"]
gmax = [max(min(r["O"], r["I"]) - r["V"] for r in cur if str(r["R"]) == R) for R in Rs]
gmean = [np.mean([min(r["O"], r["I"]) - r["V"] for r in cur if str(r["R"]) == R]) for R in Rs]
ax2.plot(range(4), gmax, "-o", color=C_ORANGE, ms=5, lw=1.8, label="最大下间隙")
ax2.plot(range(4), gmean, "-s", color=C_BLUE, ms=4.5, lw=1.6, label="平均下间隙")
for i, v in enumerate(gmax):
    ax2.text(i, v+0.015, f"{v:.2f}", ha="center", fontsize=7.6, color=C_ORANGE)
ax2.set_xticks(range(4)); ax2.set_xticklabels(lbl, fontsize=8.0)
ax2.set_xlabel("ROI 曲率半径 $R$ (mm)")
ax2.set_ylabel("$\\min\\{O,I\\}-V$（嵌套间隙 $\\epsilon$）")
ax2.set_ylim(-0.02, 0.5); ax2.legend(fontsize=7.4, frameon=False, loc="upper right")
ax2.set_title("(b) 曲面使两个失效集合不再嵌套", fontsize=9.4)

# (c) V(L) for different kappa at dx = 0
ax3 = fig.add_subplot(gs[0, 2])
cols = {"0.0": C_GREEN, "0.25": C_BLUE, "0.5": C_ORANGE, "1.0": C_RED}
for k in KAPPAS:
    rs = sorted([r for r in rows if str(r["kappa"]) == k and r["dx"] == 0], key=lambda r: r["L"])
    Ls = [r["L"] for r in rs]; Vs = [r["V"] for r in rs]
    ax3.plot(Ls, Vs, "-o", color=cols[k], ms=4, lw=1.9, label=("平面参照" if k == "0.0" else f"$\\kappa$={k}"))
ax3.axhline(0.9, color="#111827", ls=":", lw=1.0)
ax3.text(1.0, 0.915, "可用阈值 0.9", fontsize=7.4)
ax3.set_xlabel("牵拉量 $L$ (mm)"); ax3.set_ylabel("可用率 $V$（$\\Delta x=0$）")
ax3.set_ylim(-0.03, 1.30); ax3.legend(fontsize=7.0, frameon=False, loc="upper left", ncol=2, columnspacing=1.0, handlelength=1.6)
ax3.set_title("(c) 过度牵拉会“转走”目标：$V$ 反而下降", fontsize=9.4)
ax3.annotate("", xy=(24, 0.03), xytext=(16, 0.35),
             arrowprops=dict(arrowstyle="->", color=C_RED, lw=1.2, ls="--"))
ax3.text(17.5, 0.60, "牵拉解除遮挡（$O\\uparrow$）\\n但目标被转斜（$I\\downarrow$）", fontsize=7.2,
         color="#7f1d1d", linespacing=1.45)

fig.suptitle("真实组织不是平面：曲率只影响判据的精度，ROI 是否随组织运动才决定判据是否成立",
             fontsize=10.4, y=1.02)
fig.savefig(os.path.join(OUT, "fig13_curved_roi.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)
print("wrote fig13")
