# -*- coding: utf-8 -*-
"""v4 figure 8: per-port/bevel fixed-pose vs re-aimed bars."""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figstyle_v4 as F
HERE=os.path.dirname(os.path.abspath(__file__)); RES=os.path.join(HERE,"results")
g=json.load(open(os.path.join(RES,"e43_fixed_pose.json"),encoding="utf-8"))
keys=list(g["results"].keys())
fixed=[g["results"][k]["best_fixed"]["n_ok"] for k in keys]
reaim=[g["results"][k]["reaim"]["n_ok"] for k in keys]
nom=[0 if g["results"][k]["nominal"] is None else g["results"][k]["nominal"]["n_ok"] for k in keys]
x=np.arange(len(keys)); w=0.26
fig,ax=plt.subplots(figsize=(13.4,4.5),constrained_layout=True)
ax.bar(x-w,nom,w,color="#cbd5e1",label="名义固定姿态")
ax.bar(x,fixed,w,color=F.NAVY,label="离线最优固定姿态")
ax.bar(x+w,reaim,w,color=F.ORANGE,label="逐状态重瞄")
ax.set_xticks(x); ax.set_xticklabels([k.replace("_d","\n")+"°" for k in keys],fontsize=6.6,fontproperties=F.FONT)
ax.set_ylabel("28 个状态中 V≥0.9 的个数",fontproperties=F.FONT)
ax.set_ylim(0,15); ax.grid(axis="y",alpha=0.18)
ax.legend(frameon=False,fontsize=7.6,prop=F.FONT,ncol=3,loc="upper left")
ax.set_title("图 8  端口与镜型的增益：固定姿态最多 10/28，重瞄最多 12/28，换端口上界也是 12/28",
             fontproperties=F.FONT_B,fontsize=11.4)
F.tag("figure","fig24_v4_fixed_vs_reaim")
F.tag("bars",{_k:{"nominal":nom[_i],"fixed":fixed[_i],"reaim":reaim[_i]}
               for _i,_k in enumerate(keys)})
F.emit("fig24_v4_fixed_vs_reaim.png",fig)
print("wrote fig24_v4_fixed_vs_reaim.png")
