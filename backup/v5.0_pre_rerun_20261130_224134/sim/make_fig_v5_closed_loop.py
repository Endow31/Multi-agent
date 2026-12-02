# -*- coding: utf-8 -*-
"""V5 figure 6: closed-loop success, pull trajectory and measured timing."""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import figstyle_v4 as F
RES=os.path.join(HERE,"results")
k1=json.load(open(os.path.join(RES,"e55_v5_closed_loop.json"),encoding="utf-8"))
k0=json.load(open(os.path.join(RES,"e55_v5_closed_loop_k0.json"),encoding="utf-8"))
MODES=["B0","B1","B2","B2o","B3","C","C-local"]
LAB={"B0":"B0 离线最优\n固定镜","B1":"B1 名义\n固定镜","B2":"B2 只追遮挡\n固定镜",
     "B2o":"B2o 只追遮挡\n+自由调镜","B3":"B3 先拉\n后追","C":"C 联合\nQP","C-local":"C-local\n局部QP"}
fig,axes=plt.subplots(1,3,figsize=(17.0,4.9),constrained_layout=True,
                      gridspec_kw={"width_ratios":[1.15,1.05,1.0]})
# success/meanV
ax=axes[0]; x=np.arange(len(MODES)); w=0.36
for i,d,col in [(0,k0,F.NAVY),(1,k1,F.ORANGE)]:
    succ=[d["results"][m]["succ"] for m in MODES]
    ax.bar(x+(i-0.5)*w,succ,w,color=col,label="κ=%d"%i)
    for xx,s in zip(x+(i-0.5)*w,succ):
        ax.text(xx,s+0.02,"%.0f%%"%(100*s),ha="center",fontsize=5.8,color=col,
                fontproperties=F.FONT_B)
ax.set_xticks(x); ax.set_xticklabels([LAB[m] for m in MODES],fontsize=6.0,fontproperties=F.FONT)
ax.set_ylim(0,1.15); ax.set_ylabel("20 步中硬达标比例",fontproperties=F.FONT)
ax.grid(axis="y",alpha=0.18); ax.legend(frameon=False,fontsize=7.5,prop=F.FONT,loc="upper right")
ax.set_title("(a) 闭环成功率：强基线 B2o 也是满分",fontproperties=F.FONT_B,fontsize=9.2)
# trajectory
ax=axes[1]
for m,col,ls in [("B0",F.GREY,"--"),("B2o","#6d28d9","-"),("B3",F.ORANGE,"-"),("C",F.NAVY,"-")]:
    rows=k1["results"][m]["rows"]
    ax.plot([r["dx"] for r in rows],[r["L"] for r in rows],ls,color=col,lw=1.8,
            marker="o",ms=2.5,label=LAB[m].split("\n")[0])
ax.set_xlabel("目标横向偏移 dx (mm)",fontproperties=F.FONT)
ax.set_ylabel("牵拉量 L (mm)",fontproperties=F.FONT)
ax.set_title("(b) κ=1：各策略的 L(dx)",fontproperties=F.FONT_B,fontsize=9.2)
ax.grid(alpha=0.18); ax.legend(frameon=False,fontsize=7.2,prop=F.FONT)
# timing
ax=axes[2]
ms=[]
for m in ["B3","C","C-local"]:
    t=k1["results"][m]["timing"]; n=max(t["n"],1)
    ms.append([1000*t["grad"]/n,1000*t["qp"]/n,1000*t["verify"]/n])
bottom=np.zeros(3)
for j,(lab,col) in enumerate([("梯度/Jacobian",F.NAVY),("QP 求解",F.RED),("真值校验+回溯",F.ORANGE)]):
    vals=np.array([ms[i][j] for i in range(3)])
    ax.bar(["B3","C","C-local"],vals,bottom=bottom,color=col,label=lab,width=0.55)
    for i,v in enumerate(vals):
        if v>2: ax.text(i,bottom[i]+v/2,"%.0f"%v,ha="center",va="center",fontsize=7.0,color="white",
                        fontproperties=F.FONT_B)
    bottom+=vals
for i,tot in enumerate(bottom):
    ax.text(i,tot+1.0,"%.0f ms/步"%tot,ha="center",fontsize=7.2,fontproperties=F.FONT_B)
ax.set_ylabel("每步耗时 (ms)",fontproperties=F.FONT)
ax.set_ylim(0,max(bottom)*1.22)
ax.set_title("(c) κ=1 实测分项耗时（单核 Python）",fontproperties=F.FONT_B,fontsize=9.2)
ax.legend(frameon=False,fontsize=6.8,prop=F.FONT,loc="upper left")
ax.grid(axis="y",alpha=0.18)
fig.suptitle("图 7  真实硬镜 + 耦合场景上的闭环 QP：C 达标但并非唯一；B2o 证明“只追遮挡 + 自由调镜”已很强",
             fontproperties=F.FONT_B,fontsize=10.8)
F.tag("figure","fig22_v5_closed_loop")
F.tag("kappa1",{m:dict(succ=k1["results"][m]["succ"],meanV=k1["results"][m]["meanV"],
                        Lend=k1["results"][m]["Lend"],churn=k1["results"][m]["churn"],
                        qp_iters=k1["results"][m]["qp_iters"],timing=k1["results"][m]["timing"])
                 for m in MODES})
F.tag("kappa0",{m:dict(succ=k0["results"][m]["succ"],meanV=k0["results"][m]["meanV"],
                        Lend=k0["results"][m]["Lend"],churn=k0["results"][m]["churn"],
                        qp_iters=k0["results"][m]["qp_iters"],timing=k0["results"][m]["timing"])
                 for m in MODES})
F.tag("timing_ms",{m:{k:1000*k1["results"][m]["timing"][k]/max(k1["results"][m]["timing"]["n"],1)
                      for k in ["grad","qp","verify"]} for m in ["B3","C","C-local"]})
F.emit("fig22_v5_closed_loop.png",fig)
print("wrote fig22_v5_closed_loop.png")
