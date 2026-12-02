# -*- coding: utf-8 -*-
"""V5 figure 5: along-shaft insertion vs incidence and working distance."""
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
fig,axes=plt.subplots(1,3,figsize=(15.4,4.6),constrained_layout=True)
for de,col,lab in [(0.0,F.NAVY,"δ=0°"),(30.0,F.ORANGE,"δ=30°"),(70.0,F.RED,"δ=70°")]:
    s=[r for r in d["rows"] if r["port"]==PO and r["delta"]==de and r["kappa"]==K and r["plausible"]]
    s=sorted(s,key=lambda r:r["ds"])
    if not s: continue
    ds=[r["ds"] for r in s]
    axes[0].plot(ds,[r["theta"] for r in s],"-o",ms=3.5,lw=1.6,color=col,label=lab)
    axes[1].plot(ds,[r["depth"] for r in s],"-o",ms=3.5,lw=1.6,color=col,label=lab)
    axes[2].plot(ds,[r["V"] for r in s],"-o",ms=3.5,lw=1.6,color=col,label=lab)
for ax,y,title in [(axes[0],65,"(a) 入射角 θ 随沿杆进退变化"),
                   (axes[1],85,"(b) 工作距离同时变化"),
                   (axes[2],0.9,"(c) 可用率 V")]:
    ax.set_xlabel("沿杆轴进退 ds (mm；正=进镜)",fontproperties=F.FONT)
    ax.grid(alpha=0.18); ax.set_title(title,fontproperties=F.FONT_B,fontsize=9.0)
axes[0].axhline(65,color=F.INK,ls="--",lw=1.0); axes[0].set_ylabel("θ (°)",fontproperties=F.FONT)
axes[0].text(-58,66,"θ_max=65°",fontsize=6.8,color=F.INK,fontproperties=F.FONT)
axes[0].set_ylim(38,90)
axes[1].axhspan(55,130,color="#dbeafe",alpha=0.45)
axes[1].set_ylabel("视距 depth (mm)",fontproperties=F.FONT)
axes[1].text(-58,122,"优选视距带 55–130 mm",fontsize=6.8,color=F.NAVY,fontproperties=F.FONT)
axes[1].set_ylim(45,140)
axes[2].axhline(0.9,color=F.INK,ls="--",lw=1.0); axes[2].set_ylabel("V",fontproperties=F.FONT)
axes[2].set_ylim(-0.02,1.05)
axes[2].legend(frameon=False,fontsize=7.5,prop=F.FONT,loc="lower right")
axes[1].legend(frameon=False,fontsize=6.8,prop=F.FONT,loc="lower left")
fig.suptitle("图 5  沿杆进退：κ=0 时 θ 几乎不变；κ=1 的 30°/70° 可出现较大变化，但常以视距或可用率下降为代价",
             fontproperties=F.FONT_B,fontsize=9.4)
F.tag("figure","fig21_v5_insertion"); F.tag("port",PO); F.tag("kappa",K)
F.tag("rows",{("%.0f"%de):[dict(ds=r["ds"],V=round(r["V"],4),theta=round(r["theta"],3),
                                 alpha=round(r["alpha"],3),depth=round(r["depth"],2))
                            for r in sorted([q for q in d["rows"] if q["port"]==PO and q["delta"]==de
                                             and q["kappa"]==K and q["plausible"]],key=lambda q:q["ds"])]
               for de in [0.0,30.0,70.0]})
F.emit("fig21_v5_insertion.png",fig)
print("wrote fig21_v5_insertion.png")
