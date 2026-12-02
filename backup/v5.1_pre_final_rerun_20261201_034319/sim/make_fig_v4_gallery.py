# -*- coding: utf-8 -*-
"""v4 figure 4: six-panel pose gallery on one port, read as x-z sections."""
import os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene_v4 as sv
import rigid_scope as rs
import feasibility_sim as fs
import figstyle_v4 as F

PORT=np.array(sv.PORTS["P_high"],float); DELTA=30.0
FIX_C=np.array([68.06,-24.79,45.36]); FIX_R=-142.8
PANELS=[(0,0.0,"dx=0, L=0"),(0,16.0,"dx=0, L=16"),(0,24.0,"dx=0, L=24"),
        (-8,28.0,"dx=-8, L=28"),(-16,40.0,"dx=-16, L=40"),(-24,44.0,"dx=-24, L=44")]

def pose(dx,L):
    P=sv.mesh(L); pos,nrm,t,n=sv.target_patch(dx,1.0,P); ex,clr=sv.separation_mask(P,pos,4.0)
    # every panel uses the same frozen pose: this is the fixed-scope case
    C,roll=FIX_C,FIX_R
    v=rs.RigidScope(PORT,DELTA,roll,fov_half=sv.FOV_HALF).evaluate(C,pos,nrm,occluder=P[fs.TRIS],point_mask=ex)
    return P,pos,nrm,t,n,ex,clr,C,roll,v,"固定"

fig,axes=plt.subplots(2,3,figsize=(14.2,8.1),constrained_layout=True)
for ax,(dx,L,tag) in zip(axes.ravel(),PANELS):
    P,pos,nrm,t,n,ex,clr,tip,roll,v,mode=pose(dx,L)
    Q=P.reshape(fs.NX,fs.NY,3); j=fs.NY//2
    ax.fill_between([-5,62],-2,0,color="#e8d7b0",alpha=0.5,zorder=0)
    ax.plot([-5,62],[0,0],color="#8d6e63",lw=2.0,zorder=2)
    ax.plot(Q[:,j,0],Q[:,j,2],color="#c9971e",lw=2.4,zorder=6)
    ax.fill_between(Q[:,j,0],0,Q[:,j,2],color="#f0cf7a",alpha=0.20,zorder=1)
    ax.scatter(pos[:,0],pos[:,2],s=8,c=(F.GREEN if ex.mean()>0 else "#9aa1aa"),zorder=10)
    ax.scatter([t[0]],[t[2]],marker="*",s=150,color=F.RED,zorder=14)
    ax.plot([t[0],t[0]+26*n[0]],[t[2],t[2]+26*n[2]],color=F.INK,lw=1.2,ls="-.",zorder=8)
    ax.plot([PORT[0],tip[0]],[PORT[2],tip[2]],color=F.NAVY,lw=3.0,solid_capstyle="round",zorder=7)
    ax.scatter([PORT[0]],[PORT[2]],marker="s",s=48,color=F.TEAL,zorder=15)
    ax.scatter([tip[0]],[tip[2]],color=F.INK,s=20,zorder=15)
    axis=np.asarray(rs.RigidScope(PORT,DELTA,roll).geometry(tip)["axis"],float)
    ax.plot([tip[0],tip[0]+26*axis[0]],[tip[2],tip[2]+26*axis[2]],color=F.RED,lw=1.4,zorder=8)
    ax.plot([tip[0],t[0]],[tip[2],t[2]],color=F.RED,lw=0.9,ls=":",zorder=8)
    gp=np.asarray(P[fs.GRASP],float)
    pv=np.asarray(fs.RET_PIVOT,float)
    ax.plot([pv[0],gp[0]],[pv[2],gp[2]],color=F.ORANGE,lw=1.9,
            solid_capstyle="round",zorder=14,alpha=0.95)
    ax.scatter([pv[0]],[pv[2]],marker="o",s=18,color=F.ORANGE,zorder=16)
    ax.scatter([gp[0]],[gp[2]],marker="o",s=22,facecolor="white",
               edgecolor=F.ORANGE,lw=1.2,zorder=16)
    ax.annotate("",xy=(gp[0],gp[2]+10),xytext=(gp[0],gp[2]+2),
                arrowprops=dict(arrowstyle="-|>",color=F.ORANGE,lw=1.3),zorder=14)
    ok=v["usable"]>=sv.VSTAR; col=F.GREEN if ok else F.RED
    ax.text(0.03,1.105,tag,transform=ax.transAxes,fontsize=8.4,color=col,
            fontproperties=F.FONT_B,va="center",ha="left")
    ax.text(0.50,1.105,"V=%.0f%%   θ=%.1f°   暴露=%.0f%%"%(100*v["usable"],v["theta"],100*ex.mean()),
            transform=ax.transAxes,fontsize=6.8,color="#374151",
            fontproperties=F.FONT_B,va="center",ha="left")
    ax.axhline(1.055,color="#d1d5db",lw=0.7,clip_on=False)
    ax.set_xlim(-6,118); ax.set_ylim(-4,92); ax.set_aspect("equal",adjustable="box")
    ax.set_xlabel("x (mm)",fontsize=7.2,fontproperties=F.FONT)
    ax.set_ylabel("z (mm)",fontsize=7.2,fontproperties=F.FONT)
    ax.tick_params(labelsize=6.0); ax.grid(alpha=0.12)
fig.suptitle("图 4  六格姿态画廊：同一端口、同一固定姿态，只改变目标位置与牵拉量",
             fontproperties=F.FONT_B,fontsize=12.6)
F.tag("figure","fig20_v4_pose_gallery"); F.tag("kappa",1.0)
_cells=[]
for _p in PANELS:
    _P,_pos,_nrm,_t,_n,_ex,_clr,_tip,_roll,_v,_mode=pose(_p[0],_p[1])
    _cells.append(dict(tag=_p[2],dx=_p[0],L=_p[1],theta=round(float(_v["theta"]),3),
                       V=round(float(_v["usable"]),3),exposed=round(float(_ex.mean()),3),
                       gap_max=round(float(_clr.max()),3)))
F.tag("cells",_cells)
F.emit("fig20_v4_pose_gallery.png",fig)
print("wrote fig20_v4_pose_gallery.png")
for p in PANELS:
    P,pos,nrm,t,n,ex,clr,tip,roll,v,mode=pose(p[0],p[1])
    print(p[2],mode,round(v["usable"],2),round(v["theta"],1),round(float(ex.mean()),2))
