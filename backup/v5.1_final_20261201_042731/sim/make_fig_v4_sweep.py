# -*- coding: utf-8 -*-
"""v4 figure 3: fixed pose, L sweep, four target shifts + boundary panel."""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figstyle_v4 as F
HERE=os.path.dirname(os.path.abspath(__file__)); RES=os.path.join(HERE,"results")
g=json.load(open(os.path.join(RES,"e46_fixed_sweep.json"),encoding="utf-8"))
cols={"0":F.GREEN,"-8":F.ORANGE,"-16":F.RED,"-24":"#6d28d9"}
fig,axes=plt.subplots(1,3,figsize=(17.2,4.6),constrained_layout=True,
                      gridspec_kw={"width_ratios":[1.15,1.0,0.95]})
ax=axes[0]
for k in ["0","-8","-16","-24"]:
    rows=g["results"][k]["rows"]; L=[r["L"] for r in rows]; V=[r["V"] for r in rows]
    ax.plot(L,V,"-o",color=cols[k],lw=2.0,ms=4,label="dx=%s mm"%k)
ax.axhline(g["Vstar"],color=F.INK,ls="--",lw=1.0)
F.txt(ax,1.5,g["Vstar"]+0.025,"V* = 0.90",size=7.2,color=F.INK)
ax.set_xlabel("牵拉量 L (mm)",fontproperties=F.FONT); ax.set_ylabel("可用率 V",fontproperties=F.FONT)
ax.set_ylim(-0.03,1.05); ax.set_xlim(-1,45); ax.grid(alpha=0.18)
ax.legend(frameon=False,fontsize=8,prop=F.FONT,loc="lower right")
F.txt(ax,0.03,0.95,"(a) 同一固定姿态下的 V(L)",size=9.2,weight="bold",transform=ax.transAxes)

ax2=axes[1]
rows=g["results"]["-24"]["rows"]
ax2.plot([r["L"] for r in rows],[r["exposed"] for r in rows],"-s",color=F.NAVY,lw=2.0,ms=4,label="暴露率 O")
ax2.plot([r["L"] for r in rows],[r["V"] for r in rows],"-o",color=F.RED,lw=2.0,ms=4,label="可用率 V")
ax2.axhline(g["Vstar"],color=F.INK,ls="--",lw=1.0)
ax2.set_ylim(-0.03,1.05); ax2.set_xlim(-1,45); ax2.grid(alpha=0.18)
ax2.set_xlabel("牵拉量 L (mm)",fontproperties=F.FONT); ax2.set_ylabel("比例",fontproperties=F.FONT)
ax2.legend(frameon=False,fontsize=8,prop=F.FONT,loc="center right")
F.txt(ax2,0.03,0.95,"(b) dx=-24 mm：遮挡解除，V 仍为 0",size=9.2,weight="bold",transform=ax2.transAxes)
F.txt(ax2,12,0.55,"O→1.00\nθ≈69–74° > 65°",size=7.6,color=F.RED,weight="bold",linespacing=1.4)

ax3=axes[2]
dxs=[0,-8,-16,-24]; rows44=[next(r for r in g["results"][str(d)]["rows"] if r["L"]==44) for d in dxs]
V=[r["V"] for r in rows44]; th=[r["theta"] for r in rows44]; ex=[r["exposed"] for r in rows44]
x=np.arange(len(dxs))
bars=ax3.bar(x,V,color=[F.GREEN if v>=g["Vstar"] else (F.ORANGE if v>0.3 else F.RED) for v in V],
              width=0.60,zorder=2)
for i,(v,t,e) in enumerate(zip(V,th,ex)):
    ax3.text(i,v+0.030,"V=%.2f"%v,ha="center",va="bottom",fontsize=7.0,
             color=F.INK,fontproperties=F.FONT_B,zorder=6)
    ax3.text(i,0.030,"暴露 %.0f%%"%(100*e),ha="center",va="bottom",fontsize=6.0,
             color="white" if v>=0.9 else "#4b5563",fontproperties=F.FONT,zorder=6)
    ax3.text(i,1.105,"θ=%.1f°"%t,ha="center",va="center",fontsize=6.8,
             color=(F.RED if t>65 else F.GREEN),fontproperties=F.FONT_B,zorder=6)
ax3.axhline(1.055,color="#d1d5db",lw=0.8,zorder=1)
ax3.set_xticks(x); ax3.set_xticklabels(["dx=%d mm"%d for d in dxs],fontproperties=F.FONT)
ax3.set_ylim(0,1.24); ax3.set_yticks([0,0.25,0.5,0.75,1.0])
ax3.set_ylabel("可用率 V (L=44 mm)",fontproperties=F.FONT)
ax3.grid(axis="y",alpha=0.18)
F.txt(ax3,0.02,0.995,"(c) L=44 mm：目标越偏，θ 越先越线",size=8.8,weight="bold",
      transform=ax3.transAxes,va="top")
ax3.text(1.5,1.175,"θ 标在柱顶；红=θ>65°。四格暴露率均 100%",ha="center",va="center",
         fontsize=5.9,color="#6b7280",fontproperties=F.FONT)
fig.suptitle("图 3  固定姿态 + 只加牵拉：能解除覆盖，但不能修正入射角",fontproperties=F.FONT_B,fontsize=12.6)
F.tag("figure","fig19_v4_fixed_sweep"); F.tag("kappa",1.0)
F.tag("Vstar",g["Vstar"]); F.tag("pose",g["pose"])
F.tag("curves",{k:[{"L":r["L"],"V":round(r["V"],4),"theta":r["theta"],
                    "exposed":round(r["exposed"],4)} for r in g["results"][k]["rows"]]
                for k in ["0","-8","-16","-24"]})
F.tag("L44",{k:{"V":round(next(r for r in g["results"][k]["rows"] if r["L"]==44)["V"],4),
                "theta":round(next(r for r in g["results"][k]["rows"] if r["L"]==44)["theta"],3),
                "exposed":round(next(r for r in g["results"][k]["rows"] if r["L"]==44)["exposed"],4)}
               for k in ["0","-8","-16","-24"]})
F.emit("fig19_v4_fixed_sweep.png",fig)
print("wrote fig19_v4_fixed_sweep.png")
