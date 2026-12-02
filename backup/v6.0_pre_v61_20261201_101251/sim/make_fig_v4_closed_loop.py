# -*- coding: utf-8 -*-
"""v4 figure 7: closed-loop comparison."""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figstyle_v4 as F
HERE=os.path.dirname(os.path.abspath(__file__)); RES=os.path.join(HERE,"results")
g=json.load(open(os.path.join(RES,"e48_closed_loop.json"),encoding="utf-8"))
R=g["results"]
modes=["B1","B2","C","C-o","C-r"]
names={"B1":"固定 L=16","B2":"开路拉到 44","C":"V 闭环","C-o":"只追遮挡","C-r":"V 闭环 + 重瞄"}
cols={"B1":"#9ca3af","B2":F.ORANGE,"C":F.NAVY,"C-o":F.RED,"C-r":F.GREEN}
fig,axes=plt.subplots(1,2,figsize=(13.2,4.6),constrained_layout=True)
ax=axes[0]
succ=[100*R[m]["succ"] for m in modes]
ax.bar(np.arange(len(modes)),succ,color=[cols[m] for m in modes],width=0.58)
for i,v in enumerate(succ):
    F.txt(ax,i-0.04,v+2,"%.0f%%"%v,size=8.2,color=F.INK,weight="bold")
ax.set_xticks(np.arange(len(modes))); ax.set_xticklabels([names[m] for m in modes],fontsize=7.6,fontproperties=F.FONT)
ax.set_ylabel("25 步中 V≥0.9 的比例",fontproperties=F.FONT)
ax.set_ylim(0,112); ax.grid(axis="y",alpha=0.18)
ax.set_title("(a) 成功率",fontproperties=F.FONT_B,fontsize=9.6)
ax=axes[1]
for m in modes:
    rows=R[m]["rows"]
    ax.plot([r["dx"] for r in rows],[r["V"] for r in rows],"-",color=cols[m],lw=2.0,label=names[m])
ax.axhline(g["Vstar"],color=F.INK,ls="--",lw=1.0)
ax.set_xlabel("目标偏移 dx (mm)",fontproperties=F.FONT); ax.set_ylabel("可用率 V",fontproperties=F.FONT)
ax.set_ylim(-0.03,1.05); ax.grid(alpha=0.18)
ax.legend(frameon=False,fontsize=7.0,prop=F.FONT,loc="lower left")
ax.set_title("(b) V 随目标滑移的变化",fontproperties=F.FONT_B,fontsize=9.6)
F.txt(ax,0.03,0.95,"只追遮挡：遮挡清零，V 仅 0.40",size=7.4,color=F.RED,transform=ax.transAxes)
fig.suptitle("图 7  闭环对照：目标函数必须包含入射角，否则“消遮挡”会勤奋地失败",
             fontproperties=F.FONT_B,fontsize=12.0)
F.tag("figure","fig23_v4_closed_loop"); F.tag("Vstar",g["Vstar"])
F.tag("modes",{_m:{"succ":round(float(R[_m]["succ"]),4),
                   "meanV":round(float(R[_m]["meanV"]),4)} for _m in modes})
F.emit("fig23_v4_closed_loop.png",fig)
print("wrote fig23_v4_closed_loop.png")
