"""图 8：闭环任务 + 2×2 消融 + 三种镜头策略（e19）。

注意：旧的“替代前沿”图（fig07）已废弃，由 sim/make_fig07_regime.py 生成。
"""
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

def save(fig, name):
    fig.savefig(os.path.join(OUT, name), bbox_inches="tight", facecolor="white")
    plt.close(fig); print("wrote", name)

# ---------- fig08: closed loop / factorial ablation / N-O-A ----------
e12 = json.load(open("sim/results/e12_closed_loop.json"))
e13 = json.load(open("sim/results/e13_factorial.json"))
e19 = json.load(open("sim/results/e19_mechanism.json"))
t = np.array([r["t"] for r in e12], float)
b1 = np.array([r["b1"] for r in e12]); b2 = np.array([r["b2"] for r in e12])
cj = np.array([r["c_joint"] if r["c_joint"] is not None else np.nan for r in e12])
Lc = np.array([r["L"] if r["L"] is not None else np.nan for r in e12], float)

fig = plt.figure(figsize=(12.4, 7.4))
gs = fig.add_gridspec(2, 2, width_ratios=[1.22, 1.0], height_ratios=[1.0, 0.92],
                      wspace=0.30, hspace=0.42)

ax1 = fig.add_subplot(gs[0, 0])
ax1.plot(t, b1, "-", color=C_GREY, lw=1.8, label="B1 固定镜头（L = 16 mm）")
ax1.plot(t, b2, "-", color=C_BLUE, lw=1.8, label="B2 主动镜头（牵拉锁死 16 mm）")
ax1.plot(t, cj, "-", color=C_RED, lw=2.2, label="C 联合（最小充分牵拉）")
ax1.axhline(0.9, color="#111827", ls=":", lw=1.0)
ax1.text(0.4, 0.92, "可用阈值 0.9", fontsize=7.6)
ax1.set_ylim(-0.03, 1.18); ax1.set_xlabel("任务时刻 t（主刀器械方位带扫过）")
ax1.set_ylabel("可用可见率 V")
ax1.legend(fontsize=7.2, frameon=False, loc="lower right", ncol=1)
ax1.set_title("(a) 闭环：器械占位带扫过时的可用性", fontsize=9.6)

ax2 = fig.add_subplot(gs[0, 1])
ax2.step(t, Lc, where="post", color=C_RED, lw=2.0, label="C 的牵拉指令 L(t)")
ax2.set_ylim(0, 26); ax2.set_xlabel("任务时刻 t"); ax2.set_ylabel("提拉量 L (mm)", color=C_RED)
ax2.tick_params(axis="y", colors=C_RED)
ax2b = ax2.twinx()
ax2b.plot(t, 100*np.array([r["strain"] for r in e12]), "-o", ms=3, color=C_ORANGE, lw=1.4)
ax2b.set_ylabel("最大主应变 (%)", color=C_ORANGE); ax2b.tick_params(axis="y", colors=C_ORANGE)
ax2b.set_ylim(0, 1.4); ax2b.grid(False); ax2b.spines["right"].set_visible(True)
h1, l1 = ax2.get_legend_handles_labels(); h2, l2 = ax2b.get_legend_handles_labels()
ax2.legend(h1+h2, l1+l2, fontsize=7.2, frameon=True, framealpha=0.92, edgecolor="none", loc="lower left")
ax2.set_title("(b) 联合策略只在“必须”时增加牵拉", fontsize=9.6)

ax3 = fig.add_subplot(gs[1, 0])
labels = ["L=16\n固定", "L=16\n主动", "L=22\n固定", "L=22\n主动"]
vals = [np.mean([r["s16"] for r in e13]), np.mean([r["a16"] for r in e13]),
        np.mean([r["s22"] for r in e13]), np.mean([r["a22"] for r in e13])]
colors = [C_GREY, C_BLUE, C_GREY, C_BLUE]
ax3.bar(range(4), vals, color=colors, alpha=0.88, width=0.62)
for i, v in enumerate(vals):
    ax3.text(i, v+0.02, f"{v:.3f}", ha="center", fontsize=8.2)
ax3.set_xticks(range(4)); ax3.set_xticklabels(labels, fontsize=7.8)
ax3.set_ylim(0, 1.16); ax3.set_ylabel("平均可用可见率")
ax3.set_title("(c) 2×2 消融：主效应是牵拉（+0.173），镜头是次级杠杆（+0.022）", fontsize=9.2)
ax3.axhline(0.9, color="#111827", ls=":", lw=1.0)

ax4 = fig.add_subplot(gs[1, 1])
names = ["N\n标称固定", "O\n离线最优固定", "A\n主动"]
keys = ["N", "O", "A"]
means = [e19["summary"][k]["mean"] for k in keys]
succs = [100*e19["summary"][k]["succ"] for k in keys]
cols = [C_GREY, C_ORANGE, C_RED]
ax4.bar(range(3), means, color=cols, alpha=0.88, width=0.58)
for i, (m, sc) in enumerate(zip(means, succs)):
    ax4.text(i, m+0.018, f"{m:.3f}\n成功率 {sc:.1f}%", ha="center", fontsize=8.0, linespacing=1.3)
ax4.set_xticks(range(3)); ax4.set_xticklabels(names, fontsize=7.8)
ax4.set_ylim(0, 1.02); ax4.set_ylabel("42 状态平均可用率")
ax4.set_title("(d) 即使离线挑最优固定镜头，主动镜头仍 +9.5 个百分点", fontsize=9.2)
ax4.axhline(0.9, color="#111827", ls=":", lw=1.0)
ax4.set_xlim(-0.6, 2.6)
ax4.text(0.03, 0.965, f"主动 − 离线最优固定 = +{(means[2]-means[1]):.3f}（平均）；\n成功率 +{succs[2]-succs[1]:.1f} pp",
         transform=ax4.transAxes, fontsize=7.4, color="#374151", va="top",
         bbox=dict(fc="#f9fafb", ec="#d1d5db", lw=0.6, pad=2.5))


fig.suptitle("闭环与消融：联合策略的收益主要来自“按需增加牵拉”；但面对离线最优固定镜头，主动镜头仍有 9.5 个百分点的成功率优势",
             fontsize=10.4, y=0.995)
save(fig, "fig10_closed_loop.png")
print("done")
