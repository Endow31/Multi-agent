"""Figure 16: closed-loop QP safety filter and what the gate is actually for.

Panel (a): success rate per controller, three scenarios.
Panel (b): why a naive "remove the occlusion" objective fails -- it drives O to 1
           but leaves I at 0.75, and V = min(O,I) never reaches 0.9.
Panel (c): what the controller ends up doing -- retraction and incidence along the
           lateral sweep, averaged over seeds.
"""
import json, numpy as np, os, shutil
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

for f in [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"]:
    if os.path.exists(f): font_manager.fontManager.addfont(f)
plt.rcParams["font.family"] = "Microsoft YaHei"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["savefig.dpi"] = 210
plt.rcParams["axes.grid"] = True
plt.rcParams["grid.alpha"] = 0.22
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False

D = json.load(open("sim/results/e22_qp.json", encoding="utf-8"))
RUNS = D["runs"]
BLUE, ORANGE, RED, GREEN, PURPLE, GREY = "#28618f", "#d97706", "#a83232", "#2e7d5b", "#6b21a8", "#6b7280"
STYLE = {
    "B1":       (GREY,   "o", "B1 固定镜头（标称）"),
    "B2":       ("#9ca3af", "s", "B2 主动镜头（牵拉锁死）"),
    "C":        (BLUE,   "D", "C 联合 QP（含门控）"),
    "C-gate":   (BLUE,   "^", "C-gate 结构门控"),
    "C-occl":   (RED,    "v", "C-occl 只追遮挡（朴素）"),
    "C-oracle": (PURPLE, "x", "C-oracle 真梯度（上界）"),
}
ORDER = ["B1", "B2", "C", "C-gate", "C-occl", "C-oracle"]
SCEN = ["S1 lateral sweep", "S2 band sweeps", "S3 depth shift"]
SHORT = {"S1 lateral sweep": "S1 横向平移", "S2 band sweeps": "S2 器械占位带", "S3 depth shift": "S3 深度变化"}

TMPD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_tmpfig")
os.makedirs(TMPD, exist_ok=True)
FIGD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "figures")

fig = plt.figure(figsize=(14.6, 4.6))
gs = fig.add_gridspec(1, 3, width_ratios=[1.28, 0.92, 1.0], wspace=0.30,
                      left=0.055, right=0.99, top=0.79, bottom=0.155)

# ---------------------------------------------------------------- (a)
ax = fig.add_subplot(gs[0, 0])
w = 0.13
x = np.arange(len(SCEN))
for k, ctrl in enumerate(ORDER):
    col, mk, lab = STYLE[ctrl]
    ys = []
    for sc in SCEN:
        rs = [r["succ"] for r in RUNS if r["scenario"] == sc and r["ctrl"] == ctrl]
        ys.append(np.mean(rs) if rs else np.nan)
    ax.bar(x + (k - 2.5) * w, ys, w, color=col, alpha=0.88 if ctrl != "C-gate" else 1.0,
           edgecolor="white", lw=0.6, label=lab, zorder=3)
ax.set_xticks(x); ax.set_xticklabels([SHORT[s] for s in SCEN], fontsize=8.4)
ax.set_ylabel("成功率（V ≥ 0.9 的时间占比 ≥ 0.9）", fontsize=8.4)
ax.set_ylim(0, 1.12); ax.set_yticks(np.arange(0, 1.01, 0.25))
ax.tick_params(labelsize=7.8)
ax.legend(fontsize=6.8, frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(0.5, 1.20),
          columnspacing=1.1, handlelength=1.1, handletextpad=0.5)
ax.set_title("(a) 闭环成功率", fontsize=9.2, loc="left", pad=34)

for k, ctrl in enumerate(ORDER):
    if ctrl not in ("C", "C-occl"): continue
    for j, sc in enumerate(SCEN):
        rs = [r["succ"] for r in RUNS if r["scenario"] == sc and r["ctrl"] == ctrl]
        if not rs: continue
        v = np.mean(rs)
        ax.text(x[j] + (k - 2.5) * w, v + 0.02, "%.0f" % (100 * v), ha="center", fontsize=6.6,
                color="#111827")

# ---------------------------------------------------------------- (b)
ax2 = fig.add_subplot(gs[0, 1])
for j, (ctrl, col, mk) in enumerate([("C-occl", RED, "v"), ("C", BLUE, "D")]):
    pts = []
    for r in RUNS:
        if r["ctrl"] != ctrl: continue
        for s in r["rows"]:
            pts.append((s["O"], s["I"], s["V"]))
    pts = np.array(pts)
    ax2.scatter(pts[:, 0], pts[:, 1], s=9, color=col, alpha=0.35, marker=mk, lw=0)
ax2.axhline(0.9, color="#111827", ls="--", lw=1.1)
ax2.axvline(0.9, color="#111827", ls="--", lw=1.1)
ax2.fill_between([0.9, 1.03], 0.9, 1.03, color="#bbf7d0", alpha=0.5, zorder=0)
ax2.text(0.955, 0.955, "V ≥ 0.9\n可行", fontsize=7.6, color="#15803d", ha="center", va="center")
ax2.set_xlim(0.42, 1.03); ax2.set_ylim(0.42, 1.03)
ax2.set_xlabel("无遮挡率 O", fontsize=8.4); ax2.set_ylabel("入射角合格率 I", fontsize=8.4)
ax2.tick_params(labelsize=7.6)
ax2.annotate("O → 1 但 I 卡在 0.75\n多拉只是白拉", xy=(1.0, 0.75), xytext=(0.60, 0.55),
             fontsize=7.4, color="#7f1d1d",
             arrowprops=dict(arrowstyle="->", color=RED, lw=1.0))
ax2.set_title("(b) O 上去了，I 没上去", fontsize=9.2, loc="left", pad=34)

# ---------------------------------------------------------------- (c)
ax3 = fig.add_subplot(gs[0, 2])
r0 = next(r for r in RUNS if r["ctrl"] == "C-gate" and r["scenario"] == SCEN[0])
t = np.arange(len(r0["rows"]))
ax3.plot(t, [s["V"] for s in r0["rows"]], "-", color=BLUE, lw=2.4, label="可用率 V")
ax3.plot(t, [s["I"] for s in r0["rows"]], "-s", color=GREEN, ms=3.2, lw=1.4, label="入射角合格率 I")
ax3.plot(t, [s["O"] for s in r0["rows"]], ":", color=GREY, lw=1.5, label="无遮挡率 O")
ax3.axhline(0.9, color="#111827", ls="--", lw=0.9)
ax3.text(0.2, 0.925, "0.9 阈值", fontsize=7.2)
ax3.set_ylim(0, 1.06); ax3.set_xlim(-0.4, len(t) - 0.6)
ax3.set_xlabel("控制步（S1 横向平移）", fontsize=8.4)
ax3.set_ylabel("比率", fontsize=8.4)
ax3.tick_params(labelsize=7.6)
ax3.legend(fontsize=6.9, frameon=False, loc="lower right", ncol=2, columnspacing=1.0)

ax3b = ax3.twinx()
ax3b.plot(t, [s["x"][0] for s in r0["rows"]], "-o", color=ORANGE, ms=3.2, lw=1.8, label="牵拉量 L")
ax3b.set_ylabel("牵拉量 L (mm)", fontsize=8.2, color=ORANGE)
ax3b.tick_params(axis="y", labelsize=7.4, colors=ORANGE)
ax3b.set_ylim(0, 34)
ax3b.grid(False)
ax3b.legend(fontsize=6.9, frameon=False, loc="center right")
ax3.set_title("(c) 先拉，V 到 1 就停", fontsize=9.2, loc="left", pad=34)

fig.suptitle("闭环 QP 安全滤波：为什么“把遮挡消掉”是错的目标函数", fontsize=10.6, y=0.965)
fig.savefig(os.path.join(TMPD, "fig14_qp_loop.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)

dst = os.path.join(FIGD, "fig14_qp_loop.png")
try:
    os.replace(os.path.join(TMPD, "fig14_qp_loop.png"), dst); print("wrote", dst)
except OSError:
    shutil.copyfile(os.path.join(TMPD, "fig14_qp_loop.png"), dst.replace(".png", "_v2.png"))
    print("locked -> _v2")
