# -*- coding: utf-8 -*-
"""V5 figure 2: success/failure cross-sections.

The three panels share ONE fixed 0-deg scope pose (the best pose at L=24,
dx=0).  Panels (b),(c) re-evaluate that same pose at larger pull: the flap is
fully exposed, yet the fixed scope fails on incidence/centering.  Panel (d)
shows the same L=40 state with a 30-deg scope allowed to re-aim.
"""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Arc
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import scene_v5 as s5, metrics_v5 as m
import feasibility_sim as fs
import figstyle_v4 as F
RES=os.path.join(HERE,"results")
g=json.load(open(os.path.join(RES,"e50_v5_grid.json"),encoding="utf-8"))
D=float(os.environ.get("V5_DELTA","30")); K=float(os.environ.get("V5_KAPPA","1.0"))
PORT_NAME=os.environ.get("V5_PORT","U_mid")
PORT=np.array(s5.PORTS[PORT_NAME][0],float)
REF=next(r for r in g["rows"] if r["port"]==PORT_NAME and r["delta"]==0.0
         and r["kappa"]==K and r["L"]==32.0 and r["tip"] is not None)
REF_C=np.array(REF["tip"],float); REF_ROLL=float(REF["roll"])
REF_L=32.0
CASES=[("(a) 固定 0° 镜（在 L=32 选姿）",0.0,32.0,"fixed"),
       ("(b) 同一固定 0° 镜，L=40",0.0,40.0,"fixed"),
       ("(c) 同一固定 0° 镜，L=44",0.0,44.0,"fixed"),
       ("(d) L=40，允许 30° 镜重新摆位",30.0,40.0,"reaim")]

def row(delta,L):
    return next(r for r in g["rows"] if r["port"]==PORT_NAME and r["delta"]==delta and r["kappa"]==K and r["L"]==L)

def flat(ax,c,v1,v2,r,col,lw,label=None,off=5,fsize=7.2,z=9):
    v1=np.asarray(v1,float); v2=np.asarray(v2,float)
    v1=v1/max(np.linalg.norm(v1),1e-9); v2=v2/max(np.linalg.norm(v2),1e-9)
    a0=np.degrees(np.arctan2(v1[1],v1[0])); a1=np.degrees(np.arctan2(v2[1],v2[0]))
    while a1-a0>180: a1-=360
    while a0-a1>180: a0-=360
    lo,hi=sorted([a0,a1]); ax.add_patch(Arc(c,2*r,2*r,theta1=lo,theta2=hi,color=col,lw=lw,zorder=z))
    if label:
        mid=np.deg2rad((lo+hi)/2)
        ax.text(c[0]+(r+off)*np.cos(mid),c[1]+(r+off)*np.sin(mid),label,color=col,
                fontsize=fsize,fontproperties=F.FONT_B,ha="center",va="center")

def draw(ax,tag,delta,L,mode):
    r0=row(delta,L); P=s5.mesh(L); pos,nrm,t,n=s5.target_patch(0,0,P,lam=K)
    if mode=="fixed":
        C=REF_C; roll=REF_ROLL
        e=m.evaluate(P,C,PORT,0.0,roll,pos,nrm,kappa=K)
        r=dict(tip=C.tolist(),roll=roll,V=e["V"],theta=e["theta"],alpha=e["alpha"],
               beta=e["beta"],depth=e["depth"],cover=e["cover"],usable_hard=e["usable_hard"])
    else:
        r=r0
    Q=P.reshape(s5.NX,s5.NY,3); j=s5.NY//2
    GP=np.asarray(P[fs.GRASP],float); PV=np.asarray(fs.RET_PIVOT,float)
    ax.fill_between([-10,60],-2.2,0.0,color="#e8d7b0",alpha=0.55,zorder=0)
    ax.plot([-10,60],[0,0],color="#8d6e63",lw=2.0,zorder=2)
    ax.plot(Q[:,j,0],Q[:,j,2],color="#c9971e",lw=2.4,alpha=0.95,zorder=6)
    ax.fill_between(Q[:,j,0],0,Q[:,j,2],color="#f0cf7a",alpha=0.20,zorder=1)
    ax.scatter(pos[:,0],pos[:,2],s=26,c=(F.GREEN if (r["cover"] or 0)>0 else "#9aa1aa"),
               edgecolors="white",linewidths=0.4,zorder=12)
    ax.scatter([t[0]],[t[2]],marker="*",s=180,color=F.RED,zorder=14)
    ax.plot([t[0],t[0]+26*n[0]],[t[2],t[2]+26*n[2]],color=F.INK,lw=1.3,ls="-.",zorder=8)
    if r["tip"] is None:
        ax.text(0.50,0.55,"无可行姿态",transform=ax.transAxes,ha="center",va="center",
                fontsize=11,color=F.RED,fontproperties=F.FONT_B,
                bbox=dict(boxstyle="round,pad=0.3",fc="white",ec=F.RED,lw=1.0))
        ax.set_title(tag,fontproperties=F.FONT_B,fontsize=8.8)
    else:
        C=np.array(r["tip"],float); roll=float(r["roll"])
        axis=s5.roll_axis(s5.unit(C-PORT),delta,roll)
        ax.plot([PORT[0],C[0]],[PORT[2],C[2]],color=F.NAVY,lw=3.2,solid_capstyle="round",zorder=7)
        ax.scatter([PORT[0]],[PORT[2]],marker="s",s=52,color=F.TEAL,zorder=15)
        ax.scatter([C[0]],[C[2]],color=F.INK,s=22,zorder=15)
        ax.plot([C[0],C[0]+30*axis[0]],[C[2],C[2]+30*axis[2]],color=F.RED,lw=1.7,zorder=8)
        ax.plot([C[0],t[0]],[C[2],t[2]],color=F.RED,lw=1.0,ls=":",zorder=8)
        flat(ax,(t[0],t[2]),np.array([C[0]-t[0],C[2]-t[2]]),n[:2],10,F.RED,1.7,
             "θ=%.0f°（3D）"%r["theta"])
        u=np.array([C[0]-PORT[0],C[2]-PORT[2]],float); w=np.array([t[0]-C[0],t[2]-C[2]],float)
        flat(ax,(C[0],C[2]),u,w,11,F.NAVY,1.2,"α=%.0f°（3D）"%r["alpha"],off=3,fsize=6.8)
        F.txt(ax,0.03,0.94,"V=%.2f  %s"%(r["V"],"可用" if r["usable_hard"] else "未达标"),
              size=8.4,color=(F.GREEN if r["usable_hard"] else F.RED),weight="bold",va="top")
        F.txt(ax,0.03,0.86,"θ=%.1f°  α=%.1f°\nβ=%.1f°  depth=%.0f mm"%(r["theta"],r["alpha"],r["beta"],r["depth"]),
              size=7.0,color="#374151",va="top",linespacing=1.4,
              bbox=dict(boxstyle="round,pad=0.2",fc="white",ec="none",alpha=0.85))
    ax.plot([PV[0],GP[0]],[PV[2],GP[2]],color=F.ORANGE,lw=2.3,solid_capstyle="round",zorder=16)
    ax.scatter([PV[0],GP[0]],[PV[2],GP[2]],color=[F.ORANGE,"white"],
               edgecolors=[F.ORANGE,F.ORANGE],s=[28,28],zorder=17)
    ax.set_xlim(-8,62); ax.set_ylim(-5,70); ax.set_aspect("equal",adjustable="box")
    ax.set_xlabel("x (mm)",fontsize=7.2,fontproperties=F.FONT); ax.set_ylabel("z (mm)",fontsize=7.2,fontproperties=F.FONT)
    ax.tick_params(labelsize=6.0); ax.grid(alpha=0.12)
    ax.set_title(tag,fontproperties=F.FONT_B,fontsize=8.8)
    return r

fig,axes=plt.subplots(1,4,figsize=(18.2,5.8),constrained_layout=True)
cells=[]
for ax,(tag,delta,L,mode) in zip(axes,CASES):
    r=draw(ax,tag,delta,L,mode)
    cells.append(dict(tag=tag,delta=delta,L=L,port=PORT_NAME,kappa=K,
                      V=r["V"],theta=r["theta"],alpha=r["alpha"],hard=bool(r["usable_hard"])))
fig.suptitle("图 2  同一固定 0° 镜：牵拉解除覆盖后，L=40 仍可能因入射角/构图失败；30° 镜重摆位可达",
             fontproperties=F.FONT_B,fontsize=11.2)
fig.text(0.5,0.012,
         "注：剖面只显示 x-z 投影，弧线仅帮助读方向；标为 (3D) 的角度与 V/depth 都由三维模型重算。θ 为镜尖-目标视线与目标法向的夹角，α 为镜杆轴与视线的夹角。",
         ha="center",fontproperties=F.FONT,fontsize=7.0,color="#4b5563")
F.tag("figure","fig18_v5_success_failure"); F.tag("kappa",K); F.tag("port",PORT_NAME)
F.tag("cells",cells)
F.emit("fig18_v5_success_failure.png",fig)
print("wrote fig18_v5_success_failure.png",[(c["L"],c["delta"],c["V"],c["hard"]) for c in cells])
