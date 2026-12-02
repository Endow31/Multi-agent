# -*- coding: utf-8 -*-
"""v4 Fig 3: where a fixed rigid scope works, vs kappa and retraction."""
import importlib.util, json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
FIGD = os.path.join(ROOT, "figures"); RES = os.path.join(HERE, "results")
plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["savefig.dpi"] = 210

d = json.load(open(os.path.join(RES, "e35_kappa.json"), encoding="utf-8"))
Ls = sorted({r["L"] for r in d["rows"]}); DXs = sorted({r["dx"] for r in d["rows"]})
KAPPAS = d["kappas"]

fig, axes = plt.subplots(1, 3, figsize=(13.8, 4.2), constrained_layout=True)
for ax, delta in zip(axes[:2], (30.0, 70.0)):
    M = np.zeros((len(Ls), len(DXs)))
    for i, L in enumerate(Ls):
        for j, dx in enumerate(DXs):
            r = [q for q in d["rows"] if q["kappa"] == 1.0 and q["delta"] == delta
                 and q["L"] == L and q["dx"] == dx]
            M[i, j] = r[0]["usable"] if r else 0.0
    im = ax.imshow(M, origin="lower", cmap="RdYlGn", vmin=0, vmax=1, aspect="auto",
                   extent=[min(DXs)-4, max(DXs)+4, min(Ls)-2, max(Ls)+2])
    ax.set_xticks(DXs); ax.set_yticks(Ls)
    ax.set_xlabel("target shift dx (mm)"); ax.set_ylabel("retraction L (mm)")
    ax.set_title("delta = %.0f deg, kappa = 1" % delta)
    ax.contour(DXs, Ls, M, levels=[0.9], colors=["#111827"], linewidths=1.2)
    for i in range(len(Ls)):
        for j in range(len(DXs)):
            ax.text(DXs[j], Ls[i], "%.1f" % M[i, j], ha="center", va="center", fontsize=6.4,
                    color=("#111827" if M[i, j] > 0.55 else "white"))
fig.colorbar(im, ax=axes[:2], shrink=0.9, label="usable fraction V")

ax = axes[2]
for delta, mk in ((30.0, "o"), (70.0, "s")):
    ns = []
    for kap in KAPPAS:
        rr = [r for r in d["rows"] if r["kappa"] == kap and r["delta"] == delta]
        ns.append(100.0 * sum(r["usable"] >= 0.9 for r in rr) / len(rr))
    ax.plot(KAPPAS, ns, marker=mk, lw=2.0, label="delta=%.0f" % delta)
    for x, y in zip(KAPPAS, ns):
        ax.annotate("%.0f%%" % y, (x, y), textcoords="offset points", xytext=(0, 7),
                    ha="center", fontsize=7.2)
ax.set_xlabel("material coupling kappa"); ax.set_ylabel("states with V >= 0.9 (%)")
ax.set_ylim(55, 105); ax.set_xticks(KAPPAS); ax.grid(alpha=0.25); ax.legend(frameon=False)
ax.set_title("the same scope degrades as the ROI follows the tissue")
fig.suptitle("Figure 3  A fixed rigid scope under a moving ROI (fixed port P_high, 28 states each)",
             fontsize=11.6, fontweight="bold")
fig.savefig(os.path.join(FIGD, "fig19_kappa_phase.png"), bbox_inches="tight", facecolor="white")
print("wrote figures/fig19_kappa_phase.png")
