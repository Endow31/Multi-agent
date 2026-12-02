# -*- coding: utf-8 -*-
"""v4 figure 6: kappa sweep and usable windows."""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figstyle_v4 as F
HERE=os.path.dirname(os.path.abspath(__file__)); RES=os.path.join(HERE,"results")
g44=json.load(open(os.path.join(RES,"e44_kappa.json"),encoding="utf-8"))
g47=json.load(open(os.path.join(RES,"e47_window.json"),encoding="utf-8"))

fig,axes=plt.subplots(1,2,figsize=(13.0,4.5),constrained_layout=True)
ax=axes[0]
ks=g44["kappas"]; n=[g44["results"][str(k)]["n_ok"] for k in ks]; mv=[g44["results"][str(k)]["meanV"] for k in ks]
ax.bar(np.arange(len(ks)),n,color=["#9ca3af","#93b8d8","#5b8fc4",F.NAVY],width=0.55)
for i,v in enumerate(n):
    F.txt(ax,i-0.02,v+0.2,"%d/28"%v,size=8.0,color=F.INK,weight="bold")
ax.set_xticks(np.arange(len(ks))); ax.set_xticklabels(["κ=0","κ=0.25","κ=0.5","κ=1"],fontproperties=F.FONT)
ax.set_ylabel("V≥0.9 的状态数 (共 28)",fontproperties=F.FONT)
ax.set_ylim(0,16); ax.grid(axis="y",alpha=0.18)
ax.set_title("(a) 材料耦合 κ：主要限制不是目标随动",fontproperties=F.FONT_B,fontsize=9.6)
ax2=axes[1]
rows=[r for r in g47["rows"] if r["key"]=="P_high_d30"]
labels=["dx=%d"%r["dx"] for r in rows]
y=np.arange(len(rows))
for i,r in enumerate(rows):
    vis=r["visual_windows"]; joint=r["joint_windows"]
    for a,b in vis:
        ax2.plot([a,b],[y[i]]*2,color="#bfd7ea",lw=9,solid_capstyle="butt",zorder=1)
    for a,b in joint:
        ax2.plot([a,b],[y[i]]*2,color=F.GREEN,lw=9,solid_capstyle="butt",zorder=2)
    if not vis:
        ax2.text(4,y[i],"空窗口",fontsize=8.0,color=F.RED,fontproperties=F.FONT_B,va="center")
    elif not joint:
        ax2.plot([40,44],[y[i]]*2,color=F.NAVY,lw=9,solid_capstyle="butt",zorder=1)
        ax2.plot([40,44],[y[i]]*2,color="#fca5a5",lw=4,solid_capstyle="butt",zorder=4)
        ax2.annotate("视觉窗口 [40,44]\n但联合为空",
                     xy=(42,y[i]),xytext=(20,y[i]+0.42),
                     fontsize=6.8,color=F.RED,fontproperties=F.FONT_B,
                     arrowprops=dict(arrowstyle="-|>",color=F.RED,lw=1.0))
        ax2.plot([0,38],[y[i]]*2,color=F.GREEN,lw=2.5,alpha=0.55,zorder=0)
    # mark the mechanical cap so "why empty" is visible
ax2.axvline(38,color=F.RED,lw=1.4,ls="--",zorder=3)
ax2.axvspan(38,44,color="#fca5a5",alpha=0.16,zorder=0)
F.txt(ax2,38.3,y[0]+0.55,"力学上限 38 mm",size=7.2,color=F.RED)
ax2.set_yticks(y); ax2.set_yticklabels(labels,fontproperties=F.FONT)
ax2.set_xlabel("牵拉量 L (mm)",fontproperties=F.FONT)
ax2.set_xlim(0,45); ax2.set_ylim(-0.6,len(rows)-0.4)
ax2.grid(axis="x",alpha=0.18)
F.txt(ax2,0.03,0.95,"(b) P_high + 30°：视觉窗口(蓝)与联合窗口(绿)",size=9.6,weight="bold",transform=ax2.transAxes)
fig.suptitle("图 6  目标随动只让成功率小幅下降；侧向目标的空间-力学联合窗口才是硬约束",
             fontproperties=F.FONT_B,fontsize=12.0)
F.tag("figure","fig22_v4_kappa_window")
F.tag("kappa",{str(_k):{"n_ok":g44["results"][str(_k)]["n_ok"],
                        "meanV":round(g44["results"][str(_k)]["meanV"],4)} for _k in ks})
F.tag("mechanical_window",g47["mechanical_window"])
F.tag("windows",{"dx=%s"%_r["dx"]:{"visual":_r["visual_windows"],"joint":_r["joint_windows"]}
                 for _r in rows})
F.emit("fig22_v4_kappa_window.png",fig)
print("wrote fig22_v4_kappa_window.png")
