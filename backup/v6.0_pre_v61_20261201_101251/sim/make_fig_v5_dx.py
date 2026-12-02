# -*- coding: utf-8 -*-
"""V5 figure 4: lateral shift x scope type, fixed reference pose vs per-state re-aim."""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import figstyle_v4 as F
RES=os.path.join(HERE,"results")
d=json.load(open(os.path.join(RES,"e51_v5_dx.json"),encoding="utf-8"))
DXS=d["dx"]; POR="U_mid"
fig,axes=plt.subplots(1,3,figsize=(15.4,4.6),constrained_layout=True)
for k,col,lab in [(0.0,F.NAVY,"κ=0 固定床"),(1.0,F.ORANGE,"κ=1 表面随动")]:
    for de,ls in [(0.0,"-"),(30.0,"--"),(70.0,":")]:
        s=[]
        for dx in DXS:
            q=[r for r in d["rows"] if r["port"]==POR and r["delta"]==de and r["kappa"]==k and r["dx"]==dx]
            s.append(np.mean([r["reaim"]["V"] or 0 for r in q]) if q else 0)
        axes[0].plot(DXS,s,ls,color=col,marker="o",ms=3.2,lw=1.5,label="%s δ=%.0f°"%(lab,de))
axes[0].set_xlabel("目标横向偏移 dx (mm)",fontproperties=F.FONT)
axes[0].set_ylabel("逐状态重瞄的平均 V",fontproperties=F.FONT)
axes[0].set_ylim(-0.02,1.10); axes[0].grid(alpha=0.18)
axes[0].legend(frameon=False,fontsize=5.9,prop=F.FONT,ncol=2,loc="lower left",
               borderaxespad=0.15)
axes[0].set_title("(a) 横向偏移使重瞄后的 30° 镜 V 从 0.98 降到 0.61",
                 fontproperties=F.FONT_B,fontsize=8.6)
# fixed vs reaim bars for dx=-24
ax=axes[1]; x=[]; labels=[]; fv=[]; rv=[]; cols=[]; i=0
for de,col in [(0.0,F.NAVY),(30.0,F.ORANGE),(70.0,F.RED)]:
    q=[r for r in d["rows"] if r["port"]==POR and r["delta"]==de and r["kappa"]==1.0 and r["dx"]==-24]
    fv.append(np.mean([r["fixed"]["V"] or 0 for r in q])); rv.append(np.mean([r["reaim"]["V"] or 0 for r in q]))
    labels.append("?=%.0f?"%de); cols.append(col)
x=np.arange(3); w=0.35
ax.bar(x-w/2,fv,w,color=F.GREY,label="固定参考姿态")
ax.bar(x+w/2,rv,w,color=[c for c in cols],label="逐状态重瞄")
for i,(a,b) in enumerate(zip(fv,rv)):
    ax.text(i-w/2,a+0.02,"%.2f"%a,ha="center",fontsize=7.2,fontproperties=F.FONT_B)
    ax.text(i+w/2,b+0.02,"%.2f"%b,ha="center",fontsize=7.2,fontproperties=F.FONT_B)
ax.set_xticks(x); ax.set_xticklabels(labels,fontproperties=F.FONT)
ax.set_ylim(0,1.16); ax.set_ylabel("平均 V（κ=1，dx=−24 mm）",fontproperties=F.FONT)
ax.grid(axis="y",alpha=0.18); ax.legend(frameon=False,fontsize=7.0,prop=F.FONT,loc="upper left")
ax.set_title("(b) dx=−24：30° 重瞄仍 0.61，0° 仅 0.12",fontproperties=F.FONT_B,fontsize=8.6)
# hard counts heatmap dx x delta at kappa=1
ax=axes[2]
M=np.zeros((4,3))
for j,de in enumerate([0.0,30.0,70.0]):
    for i,dx in enumerate([0,-12,-24,-36]):
        q=[r for r in d["rows"] if r["port"]==POR and r["delta"]==de and r["kappa"]==1.0 and r["dx"]==dx]
        M[i,j]=sum(1 for r in q if r["reaim"]["usable_hard"])/max(len(q),1)
im=ax.imshow(M,origin="lower",cmap="YlGn",vmin=0,vmax=0.85,aspect="auto")
ax.set_xticks(range(3)); ax.set_xticklabels(["δ=0°","δ=30°","δ=70°"],fontproperties=F.FONT)
ax.set_yticks(range(4)); ax.set_yticklabels(["dx=0","dx=-12","dx=-24","dx=-36"],fontproperties=F.FONT)
for i in range(4):
    for j in range(3):
        ax.text(j,i,"%.0f%%"%(100*M[i,j]),ha="center",va="center",fontsize=7.4,
                color=("white" if M[i,j]>0.55 else F.INK),fontproperties=F.FONT_B)
ax.set_title("(c) κ=1 重瞄达标率：30° 在 dx=0 为 7/8",fontproperties=F.FONT_B,fontsize=8.6)
_cb=fig.colorbar(im,ax=ax,shrink=0.8)
_cb.set_label("重瞄硬达标率",fontproperties=F.FONT)
fig.suptitle("图 4  横向偏移 × 镜型 × 耦合：30° 镜在 κ=1、dx=0 为 7/8；dx=−12 mm 降至 4/8",
             fontproperties=F.FONT_B,fontsize=10.4)
F.tag("figure","fig23_v5_dx_reaim"); F.tag("port",POR)
F.tag("reaim_meanV",{("%.0f"%k):{("%.0f"%de):{("%d"%dx):float(np.mean([r["reaim"]["V"] or 0 for r in d["rows"] if r["port"]==POR and r["delta"]==de and r["kappa"]==k and r["dx"]==dx])) for dx in DXS} for de in [0,30,70]} for k in [0.0,1.0]})
F.tag("hard_frac",{"%.0f"%de:{"%d"%dx:float(np.mean([1.0 if r["reaim"]["usable_hard"] else 0.0 for r in d["rows"] if r["port"]==POR and r["delta"]==de and r["kappa"]==1.0 and r["dx"]==dx])) for dx in [0,-12,-24,-36]} for de in [0,30,70]})
F.emit("fig23_v5_dx_reaim.png",fig)
print("wrote fig23_v5_dx_reaim.png")
