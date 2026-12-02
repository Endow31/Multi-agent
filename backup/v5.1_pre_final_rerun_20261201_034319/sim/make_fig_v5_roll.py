# -*- coding: utf-8 -*-
"""V5 figure 6: horizon roll cost of a bevelled scope under derotation choices."""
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

fig=plt.figure(figsize=(15.4,7.4))
gs=fig.add_gridspec(2,2,height_ratios=[1.0,0.86],width_ratios=[1.15,1.0],
                    left=0.065,right=0.985,top=0.875,bottom=0.10,hspace=0.40,wspace=0.24)

# (a) tilt distribution
ax=fig.add_subplot(gs[0,0])
for de,col in [(0.0,F.NAVY),(30.0,F.ORANGE),(70.0,F.RED)]:
    v=[abs(r["aim_raw"]["inplane"]) for r in rows if r["delta"]==de and r["aim_raw"]]
    ax.hist(np.clip(v, 0.6, None), bins=np.linspace(0.6, 100, 26),
            alpha=0.42, color=col, label="δ=%.0f°" % de)
    if v:
        ax.axvline(max(float(np.median(v)), 0.7), color=col, lw=1.2, ls="--")
ax.set_xlabel("机械瞄准后残留的地平线倾角 |φ| (°)",fontproperties=F.FONT)
ax.set_ylabel("状态数",fontproperties=F.FONT)
ax.set_title("(a) 无电子消旋：瞄准滚转直接把画面转斜",fontproperties=F.FONT_B,fontsize=9.4,pad=7)
ax.grid(alpha=0.15)
ax.legend(frameon=False,fontsize=7.4,prop=F.FONT,loc="upper center",ncol=3)
ax.text(0.985,0.93,"0° 镜恒为 0°（画在 0.6° 处）；30°/70° 中位 60.3°/62.1°",
        transform=ax.transAxes,ha="right",va="top",fontsize=7.0,color="#4b5563",
        fontproperties=F.FONT)

# (b) mean V by strategy, horizontal bars so the labels never collide
ax=fig.add_subplot(gs[0,1])
names=[]; vals=[]; cols=[]
for de in [0.0,30.0,70.0]:
    for tag,lab in [("aim_der","瞄准+消旋"),("aim_raw","瞄准不消旋"),
                    ("up_der","摆正+消旋"),("up_raw","摆正不消旋")]:
        q=[r[tag]["V"] for r in rows if r["delta"]==de and r[tag]]
        if q:
            names.append("δ=%.0f° %s"%(de,lab)); vals.append(float(np.mean(q)))
            cols.append(F.GREEN if tag.endswith("der") else F.ORANGE)
y=np.arange(len(vals))
ax.barh(y,vals,color=cols,height=0.66)
ax.set_yticks(y); ax.set_yticklabels(names,fontsize=6.9,fontproperties=F.FONT)
ax.invert_yaxis()
ax.set_xlim(0,1.10); ax.set_xlabel("平均可用率 V",fontproperties=F.FONT)
ax.axvline(d.get("Vstar",0.9),color=F.INK,ls="--",lw=1.0)
for yy,v in zip(y,vals):
    ax.text(v+0.02,yy,"%.2f"%v,va="center",fontsize=6.9,fontproperties=F.FONT_B,color=F.INK)
ax.grid(axis="x",alpha=0.18)
ax.set_title("(b) 平均 V：消旋与不消旋的配对比较",fontproperties=F.FONT_B,fontsize=9.0,pad=7)
ax.legend(handles=[plt.Rectangle((0,0),1,1,color=F.GREEN,label="电子消旋"),
                   plt.Rectangle((0,0),1,1,color=F.ORANGE,label="不消旋")],
          frameon=False,fontsize=7.2,prop=F.FONT,loc="lower right",
          bbox_to_anchor=(1.0,-0.185),ncol=2)

# (c) aim vs upright residual
ax=fig.add_subplot(gs[1,:])
for de,col,dxoff in [(0.0,F.NAVY,-1.1),(30.0,F.ORANGE,0.0),(70.0,F.RED,1.1)]:
    a=[abs(r["aim_der"]["inplane"]) for r in rows if r["delta"]==de and r["aim_der"]]
    u=[abs(r["up_der"]["inplane"]) for r in rows if r["delta"]==de and r["up_der"]]
    ax.scatter(np.full(len(a),dxoff)+np.random.RandomState(0).uniform(-0.28,0.28,len(a)),
               np.clip(a,0.3,None),s=16,color=col,alpha=0.6,label="δ=%.0f° aim" % de)
    if u:
        ax.scatter(np.full(len(u),dxoff)+np.random.RandomState(1).uniform(-0.28,0.28,len(u)),
                   np.clip(u,0.3,None),s=18,color=col,alpha=0.8,marker="^")
ax.set_xticks([-1.1,0.0,1.1])
ax.set_xticklabels(["δ=0°","δ=30°","δ=70°"],fontproperties=F.FONT)
ax.set_ylabel("残留地平线倾角 |φ| (°)",fontproperties=F.FONT)
ax.set_ylim(-3,100)
ax.set_title("(c) 消旋后的残余倾角：圆=瞄准滚转，三角=摆正滚转（两者消旋后均为 0°，仅硬达标数不同）",
             fontproperties=F.FONT_B,fontsize=9.0,pad=7)
ax.grid(alpha=0.15)
ax.legend(frameon=False,fontsize=7.0,prop=F.FONT,loc="upper right",ncol=3)
fig.text(0.065,0.018,
         "注：三角在 0° 附近是电子消旋后的预期结果，不代表机械滚转为零；未消旋时滚转直接进入画面（a）。摆正滚转虽能扶正地平线，却常把光轴转离目标：30° 为 0/41、70° 为 0/25 硬达标。",
         fontproperties=F.FONT,fontsize=7.0,color="#4b5563")
fig.suptitle("图 6  30°/70° 镜的滚转代价：不消旋时画面倾角中位 60°/62°；电子消旋后瞄准滚转归零",
             fontproperties=F.FONT_B,fontsize=10.2,y=0.972)
F.tag("figure","fig20_v5_roll"); F.tag("Vstar",d.get("Vstar",0.9))
F.tag("modes",{("%.0f"%de):{tag:{"n":sum(1 for r in rows if r["delta"]==de and r[tag]),
                                "hard":sum(1 for r in rows if r["delta"]==de and r[tag] and r[tag]["hard"]),
                                "meanV":float(np.mean([r[tag]["V"] for r in rows if r["delta"]==de and r[tag]])) if any(r[tag] for r in rows if r["delta"]==de) else None,
                                "abs_inplane_p50":float(np.median([abs(r[tag]["inplane"]) for r in rows if r["delta"]==de and r[tag]])) if any(r[tag] for r in rows if r["delta"]==de) else None}
                            for tag in ["aim_der","aim_raw","up_der","up_raw"]}
               for de in [0.0,30.0,70.0]})
F.emit("fig20_v5_roll.png",fig)
print("wrote fig20_v5_roll.png")
