# -*- coding: utf-8 -*-
"""图 7（重制）：约束交接 —— 牵拉买遮挡，镜头买入射角。"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import ListedColormap, BoundaryNorm
import numpy as np, json, os

for _f in [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"]:
    if os.path.exists(_f): font_manager.fontManager.addfont(_f)
plt.rcParams["font.family"] = "Microsoft YaHei"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["savefig.dpi"] = 220
plt.rcParams["axes.grid"] = True
plt.rcParams["grid.alpha"] = 0.22
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False
C_BLUE, C_ORANGE, C_RED, C_GREEN, C_GREY = "#28618f", "#d97706", "#a83232", "#2e7d5b", "#6b7280"

d = json.load(open("sim/results/e20_regime.json", encoding="utf-8"))
cells = d["cells"]
dxs = sorted(set(c["dx"] for c in cells))
Ls = sorted(set(c["L"] for c in cells))

def get(L, dx, k):
    for c in cells:
        if c["L"] == L and c["dx"] == dx: return c[k]
    raise KeyError((L, dx, k))

fig = plt.figure(figsize=(13.6, 4.5))
gs = fig.add_gridspec(1, 3, width_ratios=[1.12, 1.25, 1.0], wspace=0.30)

# ---------- (a) V(L) 与入射角上限 I(dx) ----------
ax = fig.add_subplot(gs[0, 0])
sel = [-14, -10, -6, -2, 0, 6, 14]
cmap = plt.get_cmap("viridis")
for k, dx in enumerate(sel):
    col = cmap(0.08 + 0.86*k/(len(sel)-1))
    V = [get(L, dx, "usable") for L in Ls]
    I = get(0, dx, "inc_ok")
    ax.plot(Ls, V, "-", color=col, lw=1.9, label=f"Δx={dx:+d} mm")
    ax.plot([Ls[0], Ls[-1]], [I, I], ":", color=col, lw=1.2)
ax.axhline(0.9, color="#111827", ls="--", lw=1.0)
ax.text(0.6, 0.915, "可用阈值 V*=0.9", fontsize=7.6, color="#111827")
ax.set_xlabel("提拉量 L (mm)")
ax.set_ylabel("可用可见率 V")
ax.set_ylim(-0.04, 1.10); ax.set_xlim(0, 44)
ax.legend(fontsize=6.8, frameon=True, framealpha=0.9, edgecolor="none", loc="lower right", ncol=1)
ax.set_title("(a) 牵拉只能抬高遮挡上限；点线是入射角硬上限 I(Δx)", fontsize=9.4)
ax.annotate("Δx=−10：无论拉多少\n都停在 0.43", xy=(34, 0.43), xytext=(20, 0.16),
            fontsize=7.4, color=C_RED,
            arrowprops=dict(arrowstyle="->", color=C_RED, lw=0.9))

# ---------- (b) 机制分区图 ----------
axb = fig.add_subplot(gs[0, 1])
codes = {"INCIDENCE": 0, "OCCLUSION": 1, "FEASIBLE": 2}
M = np.full((len(dxs), len(Ls)), np.nan)
for i, dx in enumerate(dxs):
    for j, L in enumerate(Ls):
        M[i, j] = codes[get(L, dx, "klass")]
cmap2 = ListedColormap(["#e3b4b4", "#f6d9a8", "#bcdcc8"])
axb.imshow(M, aspect="auto", origin="lower", cmap=cmap2, norm=BoundaryNorm([-0.5, 0.5, 1.5, 2.5], 3),
           extent=[Ls[0]-1, Ls[-1]+1, dxs[0]-1, dxs[-1]+1], interpolation="nearest")
axb.set_xlabel("提拉量 L (mm)"); axb.set_ylabel("ROI 横向偏移 Δx (mm)")
axb.set_yticks([-16, -10, -4, 0, 6, 12, 18])
axb.grid(False)
from matplotlib.patches import Patch
axb.legend(handles=[Patch(color="#e3b4b4", label="入射角受限（牵拉无效）"),
                    Patch(color="#f6d9a8", label="遮挡受限（牵拉有效）"),
                    Patch(color="#bcdcc8", label="可用（V≥0.9）")],
           fontsize=7.0, loc="lower right", frameon=True, framealpha=0.92, edgecolor="none")
axb.set_title("(b) 机制分区：牵拉只能买“遮挡”，买不到“入射角”", fontsize=9.4)
axb.axhline(0, color="#111827", lw=0.6, alpha=0.4)

# ---------- (c) 最小充分牵拉 L*(Δx) ----------
axc = fig.add_subplot(gs[0, 2])
xs, ys = [], []
for dx in dxs:
    Ls_ok = [L for L in Ls if get(L, dx, "usable") >= 0.9]
    if Ls_ok:
        xs.append(dx); ys.append(min(Ls_ok))
axc.plot(xs, ys, "-o", color=C_GREEN, ms=4.2, lw=1.8)
axc.axvspan(dxs[0]-1, -3, color=C_RED, alpha=0.10)
axc.text(-10.5, 26, "无解区\n入射角不合格，\n任何牵拉都无效", ha="center", fontsize=7.4, color=C_RED)
axc.set_xlabel("ROI 横向偏移 Δx (mm)")
axc.set_ylabel("达到 V≥0.9 的最小牵拉 L* (mm)")
axc.set_xlim(dxs[0]-1, dxs[-1]+1); axc.set_ylim(0, 44)
axc.set_title("(c) 最小充分牵拉：越靠近抓持侧越省", fontsize=9.4)
axc.annotate(f"Δx=−2 mm\nL*={ys[0]:.0f} mm", xy=(xs[0], ys[0]), xytext=(4.5, 5.0),
             fontsize=7.4, color="#111827", ha="center",
             arrowprops=dict(arrowstyle="->", color="#111827", lw=0.8))

fig.suptitle("约束交接：牵拉解除遮挡，镜头修正入射角——两者不是普遍可互换的", fontsize=10.8, y=1.03)
os.makedirs("figures", exist_ok=True)
fig.savefig("figures/fig09_substitution.png", bbox_inches="tight", facecolor="white")
print("wrote fig07, cells", len(cells))
