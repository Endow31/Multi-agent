# -*- coding: utf-8 -*-
"""v4 Fig 4: V(L) is non-monotone once the ROI follows the tissue."""
import importlib.util, json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
FIGD = os.path.join(ROOT, "figures"); RES = os.path.join(HERE, "results")
plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["savefig.dpi"] = 210

def load(name,path):
    s=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
e33=load('e33',os.path.join(HERE,'exp_rigid_feasibility.py')); rs=e33.rs; fs=e33.fs

PORT = np.array(e33.PORTS["P_high"]); DELTA = 30.0
LS = np.arange(0, 45.1, 2.0)
DXS = [0, -8, -16, -24]

def best_at(L, dx, kappa=1.0):
    P = e33.mesh(L); pos, nrm, t, n = e33.state_geometry(P, dx, kappa)
    vhat = rs.unit(t - PORT); best = None
    for d in e33.dirs_within(vhat, half_deg=DELTA):
        C = e33.tip_for_dir(PORT, t, d, DELTA)
        if not e33.valid_tip(PORT, C, P[fs.TRIS]): continue
        roll = e33.roll_for_axis(rs.unit(C-PORT), DELTA, rs.unit(t-C))
        v = rs.RigidScope(PORT, DELTA, roll).evaluate(C, pos, nrm, occluder=P[fs.TRIS])
        key = (v["usable"], v["fov"])
        if best is None or key > best[0]: best=(key,C,roll,v,t,n)
    if best is None: return 0.0, None, None
    return best[3]["usable"], best[1], best[3]

curves = {}
for dx in DXS:
    V = []
    for L in LS:
        u, C, v = best_at(L, dx, 1.0)
        V.append(u)
    curves[dx] = np.array(V)

fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.3), constrained_layout=True)
ax = axes[0]
cols = {0:"#2e7d5b", -8:"#b45309", -16:"#a83232", -24:"#6d28d9"}
for dx, V in curves.items():
    ax.plot(LS, V, color=cols[dx], lw=2.0, marker="o", ms=3.0, label="dx=%d mm" % dx)
    above = np.where(V >= 0.9)[0]
    if len(above):
        i0, i1 = above[0], above[-1]
        ax.plot([LS[i0], LS[i1]], [0.93, 0.93], color=cols[dx], lw=3.4, alpha=0.35)
ax.axhline(0.9, color="#111827", ls="--", lw=1.0)
ax.text(0.4, 0.915, "V*=0.9", fontsize=7.0)
ax.set_xlabel("retraction L (mm)"); ax.set_ylabel("usable fraction V")
ax.set_ylim(-0.03, 1.05); ax.grid(alpha=0.2); ax.legend(frameon=False, fontsize=7.4)
ax.set_title("(a) V(L): a window, not a monotone curve")
ax.annotate("over-retraction\nturns the ROI away", (40, 0.0), xytext=(18, 0.30),
            fontsize=7.2, color="#a83232",
            arrowprops=dict(arrowstyle="->", color="#a83232", lw=0.9))

ax = axes[1]
Ls = sorted({r["L"] for r in json.load(open(os.path.join(RES,"e35_kappa.json"),encoding="utf-8"))["rows"]})
for kap, col in ((0.0, "#94a3b8"), (0.5, "#60a5fa"), (1.0, "#a83232")):
    th = []
    for L in LS:
        P = e33.mesh(L)
        pos, nrm = rs.material_patch(P, fs.REST, fs.TRIS, e33.ROI0, half=6.5, n=7, kappa=kap)
        n = rs.unit(nrm.mean(0))
        th.append(np.degrees(np.arccos(np.clip(n @ np.array([0,0,1.0]), -1, 1))))
    ax.plot(LS, th, color=col, lw=2.0, marker="o", ms=3.0, label="kappa=%.2f" % kap)
ax.set_xlabel("retraction L (mm)"); ax.set_ylabel("ROI normal tilt from +z (deg)")
ax.grid(alpha=0.2); ax.legend(frameon=False, fontsize=7.6)
ax.set_title("(b) why: the ROI normal rotates with L")
fig.suptitle("Figure 4  Moving ROI: retraction has a usable window, and an upper bound",
             fontsize=11.4, fontweight="bold")
fig.savefig(os.path.join(FIGD, "fig20_nonmonotone.png"), bbox_inches="tight", facecolor="white")
json.dump({str(k): v.tolist() for k, v in curves.items()},
          open(os.path.join(RES, "e36_VL_curve.json"), "w"), indent=1)
print("wrote figures/fig20_nonmonotone.png")
