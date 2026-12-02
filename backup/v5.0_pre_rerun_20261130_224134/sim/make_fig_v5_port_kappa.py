# -*- coding: utf-8 -*-
"""V5 figure 3: pull-window map per port/bevel and coupling boundary."""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import figstyle_v4 as F
RES=os.path.join(HERE,"results")
g=json.load(open(os.path.join(RES,"e50_v5_grid.json"),encoding="utf-8"))
ports=list(g["ports"].keys()); Ls=g["L"]; K=g["kappas"]
def firstL(L,k,de,p):
    s=[r for r in g["rows"] if r["L"]==L and r["kappa"]==k and r["delta"]==de and r["port"]==p]
    return s[0]["usable_hard"] if s else False
fig,axes=plt.subplots(1,3,figsize=(15.4,4.8),constrained_layout=True,
                      gridspec_kw={"width_ratios":[1.05,1.05,0.95]})
cmap=ListedColormap(["#e5e7eb","#f0cf7a","#c9971e","#6b9e6b","#2f7d57"])
norm=BoundaryNorm([-0.5,0.5,1.5,2.5,3.5,4.5],cmap.N)
for ax,k,name in zip(axes[:2],[0.0,1.0],["κ=0：深层固定床","κ=1：表面附着（随动）"]):
    M=np.full((len(ports),3),np.nan)
    for i,p in enumerate(ports):
        for j,de in enumerate([0.0,30.0,70.0]):
            hit=[L for L in Ls if firstL(L,k,de,p)]
            if hit: M[i,j]=Ls.index(hit[0])
    im=ax.imshow(M,origin="lower",cmap=cmap,norm=norm,aspect="auto",
                 extent=[-0.5,2.5,-0.5,len(ports)-0.5])
    ax.set_yticks(range(len(ports))); ax.set_yticklabels(ports,fontsize=7.6,fontproperties=F.FONT)
    ax.set_xticks([0,1,2]); ax.set_xticklabels(["δ=0°","δ=30°","δ=70°"],fontproperties=F.FONT)
    for i in range(len(ports)):
        for j in range(3):
            txt="×" if np.isnan(M[i,j]) else "%d"%Ls[int(M[i,j])]
            ax.text(j,i,txt,ha="center",va="center",fontsize=8.0,fontproperties=F.FONT_B,
                    color=("white" if (not np.isnan(M[i,j]) and M[i,j]>=3) else F.INK))
    ax.set_title(name+"\n格子=首次硬达标的最小 L (mm)",fontproperties=F.FONT_B,fontsize=9.0)
cb=fig.colorbar(im,ax=axes[:2],shrink=0.82,ticks=range(5))
cb.ax.set_yticklabels(["×","16–20","24–28","32–36","40–44"],fontproperties=F.FONT)
cb.set_label("首次 V≥0.9 的 L 区间 (mm)",fontproperties=F.FONT)
ax=axes[2]
n_ok={0.0:[sum(1 for r in g["rows"] if r["kappa"]==0.0 and r["delta"]==de and r["usable_hard"]) for de in [0,30,70]],
      1.0:[sum(1 for r in g["rows"] if r["kappa"]==1.0 and r["delta"]==de and r["usable_hard"]) for de in [0,30,70]]}
x=np.arange(3); w=0.36
ax.bar(x-w/2,n_ok[0.0],w,color=F.NAVY,label="κ=0")
ax.bar(x+w/2,n_ok[1.0],w,color=F.ORANGE,label="κ=1")
for i in range(3):
    ax.text(i-w/2,n_ok[0.0][i]+0.6,"%d"%n_ok[0.0][i],ha="center",fontsize=7.2,fontproperties=F.FONT_B,color=F.NAVY)
    ax.text(i+w/2,n_ok[1.0][i]+0.6,"%d"%n_ok[1.0][i],ha="center",fontsize=7.2,fontproperties=F.FONT_B,color=F.ORANGE)
ax.set_xticks(x); ax.set_xticklabels(["δ=0°","δ=30°","δ=70°"],fontproperties=F.FONT)
ax.set_ylabel("40 个状态中硬达标数",fontproperties=F.FONT)
ax.set_ylim(0,28); ax.grid(axis="y",alpha=0.18); ax.legend(frameon=False,fontsize=8,prop=F.FONT)
ax.set_title("(c) 镜型收益取决于目标是否随动",fontproperties=F.FONT_B,fontsize=9.0)
fig.suptitle("图 3  端口 × 镜型 × 随动边界：κ=0 时 30° 镜不占优（0°=30°）；κ=1 时 30° 镜领先，0° 明显落后",
             fontproperties=F.FONT_B,fontsize=11.0)
F.tag("figure","fig19_v5_port_bevel_kappa"); F.tag("Vstar",g["Vstar"])
_fl={}
for _k in K:
    _fl["%.0f"%_k]={}
    for _p in ports:
        _fl["%.0f"%_k][_p]={}
        for _de in [0,30,70]:
            _hit=[r["L"] for r in g["rows"] if r["kappa"]==_k and r["delta"]==_de
                  and r["port"]==_p and r["usable_hard"]]
            _fl["%.0f"%_k][_p]["%.0f"%_de]=(min(_hit) if _hit else None)
F.tag("firstL",_fl)
F.tag("n_ok",{("%.0f"%k):{("%.0f"%de):n_ok[k][i] for i,de in enumerate([0,30,70])} for k in K})
F.emit("fig19_v5_port_bevel_kappa.png",fig)
print("wrote fig19_v5_port_bevel_kappa.png")
