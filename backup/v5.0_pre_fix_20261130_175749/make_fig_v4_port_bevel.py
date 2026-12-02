# -*- coding: utf-8 -*-
"""v4 figure 5: first-L phase map (port x bevel) and fixed-pose baseline."""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figstyle_v4 as F
HERE=os.path.dirname(os.path.abspath(__file__)); RES=os.path.join(HERE,"results")
g=json.load(open(os.path.join(RES,"e40_grid.json"),encoding="utf-8"))
g43=json.load(open(os.path.join(RES,"e43_fixed_pose.json"),encoding="utf-8"))
ports=list(g["ports"].keys()); Ls=g["L"]; DXs=g["dx"]

fig,axes=plt.subplots(1,3,figsize=(14.6,4.5),constrained_layout=True)
cmap=ListedColormap(["#e5e7eb","#c7b299","#d9a441","#9dbf9e","#2f7d57"])
norm=BoundaryNorm([-0.5,0.5,1.5,2.5,3.5,4.5],cmap.N)
for ax,delta in zip(axes[:2],(30.0,70.0)):
    M=np.full((len(ports),len(DXs)),np.nan)
    for i,p in enumerate(ports):
        key="%s_d%02d"%(p,int(delta))
        for j,dx in enumerate(DXs):
            ok=[L for L in Ls if next(r["usable"] for r in g["results"][key]["rows"] if r["L"]==L and r["dx"]==dx)>=g["Vstar"]]
            if ok: M[i,j]=Ls.index(ok[0])
    im=ax.imshow(M,origin="lower",cmap=cmap,norm=norm,aspect="auto",
                 extent=[min(DXs)-4,max(DXs)+4,-0.5,len(ports)-0.5])
    ax.set_yticks(range(len(ports))); ax.set_yticklabels(ports,fontsize=7.2,fontproperties=F.FONT)
    ax.set_xticks(DXs); ax.set_xlabel("目标偏移 dx (mm)",fontproperties=F.FONT)
    ax.set_title("δ = %.0f°：首次达标所需 L" % delta,fontproperties=F.FONT_B,fontsize=9.2)
    for i in range(len(ports)):
        for j in range(len(DXs)):
            if np.isnan(M[i,j]): txt="×"
            else: txt="%d"%Ls[int(M[i,j])]
            ax.text(DXs[j],i,txt,ha="center",va="center",fontsize=7.2,fontproperties=F.FONT,
                    color=("white" if (not np.isnan(M[i,j]) and M[i,j]>=3) else F.INK))
cb=fig.colorbar(im,ax=axes[:2],shrink=0.86,ticks=range(5))
cb.ax.set_yticklabels(["×","0–8","12–20","24–32","36–44"],fontproperties=F.FONT)
cb.set_label("首次 V≥0.9 的 L 区间 (mm)",fontproperties=F.FONT)
ax=axes[2]
keys=list(g43["results"].keys())
fixed=[g43["results"][k]["best_fixed"]["n_ok"] for k in keys]
reaim=[g43["results"][k]["reaim"]["n_ok"] for k in keys]
y=np.arange(len(keys)); h=0.36
ax.barh(y+h/2,fixed,h,color=F.NAVY,label="离线最优固定姿态")
ax.barh(y-h/2,reaim,h,color=F.ORANGE,label="逐状态重瞄")
for i,(a,b) in enumerate(zip(fixed,reaim)):
    ax.text(max(a,b)+0.25,i+h/2,"%d"%a,va="center",fontsize=5.8,color=F.NAVY,
            fontproperties=F.FONT,fontweight="bold")
    ax.text(max(a,b)+0.25,i-h/2,"%d"%b,va="center",fontsize=5.8,color=F.ORANGE,
            fontproperties=F.FONT,fontweight="bold")
ax.set_yticks(y); ax.set_yticklabels([k.replace("_d"," / ")+"°" for k in keys],fontsize=6.4,fontproperties=F.FONT)
ax.set_xlabel("28 个状态中 V≥0.9 的个数",fontproperties=F.FONT)
ax.set_xlim(0,17); ax.grid(axis="x",alpha=0.2)
ax.legend(frameon=False,fontsize=6.8,prop=F.FONT,loc="lower right")
ax.set_title("(c) 固定姿态 vs 逐状态重瞄",fontproperties=F.FONT_B,fontsize=9.2)
fig.suptitle("图 5  端口 × 镜型：差异主要体现在“要拉多深才达标”，而不是“能不能拉到”",
             fontproperties=F.FONT_B,fontsize=12.2)
F.tag("figure","fig21_v4_port_bevel")
_firstL={}
for _k in g["results"]:
    _firstL[_k]={}
    for _dx in DXs:
        _hit=None
        for _L in Ls:
            _vv=next(x["usable"] for x in g["results"][_k]["rows"]
                     if x["L"]==_L and x["dx"]==_dx)
            if _vv>=g["Vstar"]:
                _hit=_L; break
        _firstL[_k][str(_dx)]=_hit
F.tag("firstL",_firstL)
F.tag("fixed_pose",{_k:{"fixed":g43["results"][_k]["best_fixed"]["n_ok"],
                        "reaim":g43["results"][_k]["reaim"]["n_ok"]} for _k in keys})
F.emit("fig21_v4_port_bevel.png",fig)
print("wrote fig21_v4_port_bevel.png")
