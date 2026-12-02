# -*- coding: utf-8 -*-
"""V5 figure 5: along-shaft insertion vs incidence, working distance and V.

At a fixed shaft direction, re-aiming the 30/70 deg bevel can land on more than
one admissible roll for the same ds.  Those are separate solutions, not a
trajectory: plot them as scatter with a median line instead of joining them
with a zig-zag.
"""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import figstyle_v4 as F
RES=os.path.join(HERE,"results")
d=json.load(open(os.path.join(RES,"e52_v5_insertion.json"),encoding="utf-8"))
PO="U_mid"; K=1.0
fig,axes=plt.subplots(1,3,figsize=(15.4,4.8))
fig.subplots_adjust(left=0.055,right=0.985,top=0.845,bottom=0.20,wspace=0.26)
for de,col,lab in [(0.0,F.NAVY,"δ=0°"),(30.0,F.ORANGE,"δ=30°"),(70.0,F.RED,"δ=70°")]:
    s=[r for r in d["rows"] if r["port"]==PO and r["delta"]==de and r["kappa"]==K and r["plausible"]]
    if not s: continue
    ds=np.array([r["ds"] for r in s])
    for ax,key in ((axes[0],"theta"),(axes[1],"depth"),(axes[2],"V")):
        ax.scatter(ds,[r[key] for r in s],s=26,color=col,edgecolors="white",linewidths=0.5,
                   zorder=4,label=lab)
    # Do NOT join points across ds.  At a fixed L the shaft axis is fixed, but
    # different ds can land on different roll branches; a line would suggest a
    # continuous trajectory that was never simulated.  At ds=0, draw the actual
    # min-max range across roll solutions as a short horizontal bar.
    for Lval in sorted(set(r["L"] for r in s)):
        q = [r for r in s if r["L"] == Lval and r["ds"] == 0]
        if not q:
            continue
        for ax,key in ((axes[0],"theta"),(axes[1],"depth"),(axes[2],"V")):
            vals = [float(r[key]) for r in q]
            lo, hi = min(vals), max(vals)
            ax.plot([-2, 2], [0.5 * (lo + hi), 0.5 * (lo + hi)], color=col,
                    lw=2.0, alpha=0.55, solid_capstyle="butt", zorder=3)
axes[0].axhline(65,color=F.INK,ls="--",lw=1.0)
axes[0].text(-58,66.2,"θ_max=65°",fontsize=6.8,color=F.INK,fontproperties=F.FONT,va="bottom")
axes[0].set_ylabel("θ (°)",fontproperties=F.FONT)
axes[0].set_ylim(44,70)
axes[0].set_title("(a) 入射角 θ",fontproperties=F.FONT_B,fontsize=9.2)
axes[1].axhspan(55,130,color="#dbeafe",alpha=0.45)
axes[1].text(-58,123,"优选视距带 55-130 mm",fontsize=6.8,color=F.NAVY,fontproperties=F.FONT,va="bottom")
axes[1].set_ylabel("工作距离 depth (mm)",fontproperties=F.FONT)
axes[1].set_ylim(35,140)
axes[1].set_title("(b) 工作距离",fontproperties=F.FONT_B,fontsize=9.2)
axes[2].axhline(0.9,color=F.INK,ls="--",lw=1.0)
axes[2].text(-58,0.93,"V*=0.9",fontsize=6.8,color=F.INK,fontproperties=F.FONT,va="bottom")
axes[2].set_ylabel("V",fontproperties=F.FONT)
axes[2].set_ylim(-0.04,1.06)
axes[2].set_title("(c) 可用率 V",fontproperties=F.FONT_B,fontsize=9.2)
for ax in axes:
    ax.set_xlabel("沿杆轴进退 ds (mm；正=进镜)",fontproperties=F.FONT)
    ax.grid(alpha=0.18)
axes[2].legend(frameon=False,fontsize=7.4,prop=F.FONT,loc="upper right",ncol=1)
fig.text(0.055,0.012,
         "注：点为可行 roll 解，不连线（不同 ds 是离散查询，不是连续轨迹）；ds=0 处的短横线表示同一杆轴上的可行 roll 范围。每个 L 的杆轴取自 30° 镜，故本图比较同一杆轴上的镜型差异。",
         
         fontproperties=F.FONT,fontsize=7.0,color="#4b5563")
fig.suptitle("图 5  沿杆进退（同一 L 的同一杆轴，只改 ds）：30° 镜 θ 可降约 17°，但也把视距压到 40 mm",
             fontproperties=F.FONT_B,fontsize=9.8,y=0.965)
F.tag("figure","fig21_v5_insertion"); F.tag("port",PO); F.tag("kappa",K)
F.tag("rows",{("%.0f"%de):[dict(ds=r["ds"],V=round(r["V"],4),theta=round(r["theta"],3),
                                 alpha=round(r["alpha"],3),depth=round(r["depth"],2))
                            for r in sorted([q for q in d["rows"] if q["port"]==PO and q["delta"]==de
                                             and q["kappa"]==K and q["plausible"]],key=lambda q:q["ds"])]
               for de in [0.0,30.0,70.0]})
F.emit("fig21_v5_insertion.png",fig)
print("wrote fig21_v5_insertion.png")
