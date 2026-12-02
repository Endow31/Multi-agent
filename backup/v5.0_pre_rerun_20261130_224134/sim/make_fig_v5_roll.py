# -*- coding: utf-8 -*-
"""V5 figure 4: horizon roll cost of a bevelled scope under derotation choices."""
import json, os, sys
from matplotlib.lines import Line2D
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import figstyle_v4 as F
RES=os.path.join(HERE,"results")
d=json.load(open(os.path.join(RES,"e53_v5_roll.json"),encoding="utf-8"))
rows=d["rows"]
fig,axes=plt.subplots(1,3,figsize=(15.4,4.6),constrained_layout=True,
                      gridspec_kw={"width_ratios":[1.15,1.0,1.0]})
# (a) tilt distribution for aim/raw vs up/der
ax=axes[0]
for de,col in [(0.0,F.NAVY),(30.0,F.ORANGE),(70.0,F.RED)]:
    v=[abs(r["aim_raw"]["inplane"]) for r in rows if r["delta"]==de and r["aim_raw"]]
    ax.hist(v,bins=np.linspace(0,180,19),alpha=0.35,color=col,label="δ=%.0f°" % de)
ax.set_xlabel("机械瞄准后残留的地平线倾角 |φ| (°)",fontproperties=F.FONT)
ax.set_ylabel("状态数",fontproperties=F.FONT)
ax.set_title("(a) 无电子消旋：瞄准滚转直接把画面转斜",fontproperties=F.FONT_B,fontsize=9.0)
for de in [0.0,30.0,70.0]:
    v=[abs(r["aim_raw"]["inplane"]) for r in rows if r["delta"]==de and r["aim_raw"]]
    if v:
        ax.axvline(float(np.median(v)),color={0.0:F.NAVY,30.0:F.ORANGE,70.0:F.RED}[de],
                   lw=1.2,ls="--")
ax.grid(alpha=0.15); ax.legend(frameon=False,fontsize=7.5,prop=F.FONT)
# (b) mean V by strategy
ax=axes[1]
labels=[]; vals=[]; cols=[]
for de in [0.0,30.0,70.0]:
    for tag,lab in [("aim_der","瞄准+消旋"),("aim_raw","瞄准不消旋"),("up_der","摆正+消旋"),("up_raw","摆正不消旋")]:
        q=[r[tag]["V"] for r in rows if r["delta"]==de and r[tag]]
        if q:
            labels.append("δ=%.0f\n%s"%(de,lab)); vals.append(float(np.mean(q))); cols.append(F.GREEN if tag.endswith("der") else F.ORANGE)
x=np.arange(len(vals))
ax.bar(x,vals,color=cols,width=0.7)
ax.set_xticks(x); ax.set_xticklabels(labels,fontsize=6.4,fontproperties=F.FONT)
ax.set_ylim(0,1.05); ax.set_ylabel("平均可用率 V",fontproperties=F.FONT)
ax.axhline(d.get("Vstar",0.9),color=F.INK,ls="--",lw=1.0)
ax.text(0.02,0.94,"V*=0.90",transform=ax.transAxes,fontsize=6.8,color=F.INK,fontproperties=F.FONT)
ax.grid(axis="y",alpha=0.18)
ax.set_title("(b) 消旋与否：δ=30/70° 的收益只在消旋后成立",fontproperties=F.FONT_B,fontsize=8.8)
# (c) aim vs upright residual
ax=axes[2]
for de,col in [(0.0,F.NAVY),(30.0,F.ORANGE),(70.0,F.RED)]:
    a=[abs(r["aim_der"]["inplane"]) for r in rows if r["delta"]==de and r["aim_der"]]
    u=[abs(r["up_der"]["inplane"]) for r in rows if r["delta"]==de and r["up_der"]]
    ax.scatter(np.full(len(a),de-1.2)+np.random.RandomState(0).uniform(-0.5,0.5,len(a)),a,
               s=10,color=col,alpha=0.55)
    if u:
        ax.scatter(np.full(len(u),de+1.2)+np.random.RandomState(1).uniform(-0.5,0.5,len(u)),u,
                   s=10,color=col,alpha=0.55,marker="^")
ax.set_xticks([0,30,70]); ax.set_xticklabels(["δ=0°","δ=30°","δ=70°"],fontproperties=F.FONT)
ax.set_ylabel("残留地平线倾角 |φ| (°)",fontproperties=F.FONT)
ax.set_ylim(-5,190)
ax.set_title("(c) 消旋后：左=瞄准滚转；右=摆正滚转（三角）",fontproperties=F.FONT_B,fontsize=8.8)
ax.grid(alpha=0.15)
ax.legend(handles=[Line2D([0],[0],marker="o",ls="",color=F.INK,label="瞄准滚转 aim"),
                   Line2D([0],[0],marker="^",ls="",color=F.INK,label="摆正滚转 up")],
          frameon=False,fontsize=6.2,prop=F.FONT,loc="center right")
ax.text(0.02,0.04,"消旋后 aim/up 的残留倾角都在 0° 附近；\n未消旋时滚转直接进入画面（图 a）。",transform=ax.transAxes,
        fontsize=6.2,color="#4b5563",fontproperties=F.FONT,va="bottom")
fig.suptitle("图 6  30°/70° 镜的滚转代价：不消旋时画面倾角中位 127°/145°；电子消旋后瞄准滚转近似归零",
             fontproperties=F.FONT_B,fontsize=10.2)
F.tag("figure","fig20_v5_roll"); F.tag("Vstar",d.get("Vstar",0.9))
F.tag("modes",{("%.0f"%de):{tag:{"n":sum(1 for r in rows if r["delta"]==de and r[tag]),
                                "hard":sum(1 for r in rows if r["delta"]==de and r[tag] and r[tag]["hard"]),
                                "meanV":float(np.mean([r[tag]["V"] for r in rows if r["delta"]==de and r[tag]])) if any(r[tag] for r in rows if r["delta"]==de) else None,
                                "abs_inplane_p50":float(np.median([abs(r[tag]["inplane"]) for r in rows if r["delta"]==de and r[tag]])) if any(r[tag] for r in rows if r["delta"]==de) else None}
                            for tag in ["aim_der","aim_raw","up_der","up_raw"]}
               for de in [0.0,30.0,70.0]})
F.emit("fig20_v5_roll.png",fig)
print("wrote fig20_v5_roll.png")
