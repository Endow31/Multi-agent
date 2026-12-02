# -*- coding: utf-8 -*-
# v4 figure 2: success vs fixed-pose failure, x-z sections.
# All three panels use one frozen pose. Both rods are drawn. Angles are
# drawn as rays leaving their vertex, so alpha is the true shaft/sight angle.
import os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Arc
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene_v4 as sv
import rigid_scope as rs
import feasibility_sim as fs
import figstyle_v4 as F

PORT=np.array(sv.PORTS["P_high"],float); DELTA=30.0
FIXED_C=np.array([68.06,-24.79,45.36]); FIXED_R=-142.8
CASES=[("(a) dx=0, L=24：成功",0,24.0,(FIXED_C,FIXED_R)),
       ("(b) dx=-16, L=44：固定姿态",-16,44.0,(FIXED_C,FIXED_R)),
       ("(c) dx=-24, L=44：固定姿态",-24,44.0,(FIXED_C,FIXED_R))]

def get(dx,L,fixed):
    P=sv.mesh(L); pos,nrm,t,n=sv.target_patch(dx,1.0,P); ex,clr=sv.separation_mask(P,pos,4.0)
    C,roll=fixed
    v=rs.RigidScope(PORT,DELTA,roll,fov_half=sv.FOV_HALF).evaluate(C,pos,nrm,occluder=P[fs.TRIS],point_mask=ex)
    return P,pos,nrm,t,n,ex,clr,C,roll,v

def flat(ax,c,v1,v2,r,col,lw,label=None,off=4,fsize=7.4,z=9):
    v1=np.asarray(v1,float); v2=np.asarray(v2,float)
    v1=v1/np.linalg.norm(v1); v2=v2/np.linalg.norm(v2)
    a0=np.degrees(np.arctan2(v1[1],v1[0])); a1=np.degrees(np.arctan2(v2[1],v2[0]))
    while a1-a0>180: a1-=360
    while a0-a1>180: a0-=360
    lo,hi=sorted([a0,a1]); ax.add_patch(Arc(c,2*r,2*r,theta1=lo,theta2=hi,color=col,lw=lw,zorder=z))
    if label:
        mid=np.deg2rad((lo+hi)/2)
        ax.text(c[0]+(r+off)*np.cos(mid),c[1]+(r+off)*np.sin(mid),label,color=col,
                fontsize=fsize,fontproperties=F.FONT_B,ha="center",va="center")

def panel(ax,tag,dx,L,fixed):
    P,pos,nrm,t,n,ex,clr,tip,roll,v=get(dx,L,fixed)
    vv=v
    ax.fill_between([-16,64],-2.2,0.0,color="#e8d7b0",alpha=0.55,zorder=0)
    ax.plot([-16,64],[0,0],color="#8d6e63",lw=2.2,zorder=2)
    Q=P.reshape(fs.NX,fs.NY,3)
    j=fs.NY//2
    ax.plot(Q[:,j,0],Q[:,j,2],color="#c9971e",lw=2.6,alpha=0.95,zorder=6,label="flap")
    ax.fill_between(Q[:,j,0],0,Q[:,j,2],color="#f0cf7a",alpha=0.22,zorder=1)
    ax.scatter(pos[:,0],pos[:,2],s=9,c=(F.GREEN if ex.mean()>0 else "#9aa1aa"),zorder=10)
    ax.scatter([t[0]],[t[2]],marker="*",s=170,color=F.RED,zorder=14)
    ax.plot([t[0],t[0]+30*n[0]],[t[2],t[2]+30*n[2]],color=F.INK,lw=1.3,ls="-.",zorder=8)
    ax.plot([PORT[0],tip[0]],[PORT[2],tip[2]],color=F.NAVY,lw=3.4,solid_capstyle="round",zorder=7)
    ax.scatter([PORT[0]],[PORT[2]],marker="s",s=56,color=F.TEAL,zorder=15)
    ax.scatter([tip[0]],[tip[2]],color=F.INK,s=22,zorder=15)
    axis=np.asarray(rs.RigidScope(PORT,DELTA,roll).geometry(tip)["axis"],float)
    ax.plot([tip[0],tip[0]+30*axis[0]],[tip[2],tip[2]+30*axis[2]],color=F.RED,lw=1.6,zorder=8)
    ax.plot([tip[0],t[0]],[tip[2],t[2]],color=F.RED,lw=1.0,ls=":",zorder=8)
    gp=np.asarray(P[fs.GRASP],float)
    pv=np.asarray(fs.RET_PIVOT,float)
    ax.plot([pv[0],gp[0]],[pv[2],gp[2]],color=F.ORANGE,lw=2.2,
            solid_capstyle="round",zorder=16,alpha=0.95)
    ax.scatter([pv[0]],[pv[2]],marker="o",s=30,color=F.ORANGE,zorder=17)
    ax.scatter([gp[0]],[gp[2]],marker="o",s=30,facecolor="white",
               edgecolor=F.ORANGE,lw=1.5,zorder=17)
    ax.annotate("",xy=(gp[0],gp[2]+13),xytext=(gp[0],gp[2]+2.5),
                arrowprops=dict(arrowstyle="-|>",color=F.ORANGE,lw=1.5),zorder=16)
    ax.text(pv[0]+2,pv[2]+3,"支点 P_r",color=F.ORANGE,fontsize=6.0,
            fontproperties=F.FONT,ha="left",va="center")
    ax.text(gp[0]+2,gp[2]-5,"抓持点 G",color=F.ORANGE,fontsize=6.0,
            fontproperties=F.FONT,ha="left",va="top")
    flat(ax,(t[0],t[2]),np.array([tip[0]-t[0],tip[2]-t[2]]),n[:2],
         11,F.RED,1.8,"θ=%.0f°"%vv["theta"],off=5)
    u=np.array([PORT[0]-tip[0],PORT[2]-tip[2]],float)
    w=np.array([t[0]-tip[0],t[2]-tip[2]],float)
    u=u/np.linalg.norm(u); w=w/np.linalg.norm(w)
    ang=np.degrees(np.arccos(np.clip(u@w,-1,1)))
    flat(ax,(tip[0],tip[2]),u,w,9,F.NAVY,1.5,"α=%.0f°"%ang,off=3,fsize=7.0,z=8)
    ok=vv["usable"]>=sv.VSTAR; col=F.GREEN if ok else F.RED
    F.txt(ax,0.03,0.965,tag,size=8.4,color=col,weight="bold",va="top")
    F.txt(ax,0.03,0.885,"V=%.0f%%   暴露=%.0f%%\n翻片净空=%.1f mm"%(100*vv["usable"],100*ex.mean(),clr.max()),
          size=7.0,color="#374151",va="top",linespacing=1.45,
          bbox=dict(boxstyle="round,pad=0.18",fc="white",ec="none",alpha=0.85))
    ax.set_xlim(-18,104); ax.set_ylim(-5,100); ax.set_aspect("equal",adjustable="box")
    ax.set_xlabel("x (mm)",fontsize=7.4,fontproperties=F.FONT); ax.set_ylabel("z (mm)",fontsize=7.4,fontproperties=F.FONT)
    ax.tick_params(labelsize=6.2); ax.grid(alpha=0.12)
    return vv,ex,clr

fig,axes=plt.subplots(1,3,figsize=(15.0,5.4),constrained_layout=True)
for ax,c in zip(axes,CASES):
    panel(ax,*c)
fig.suptitle("图 2  同一端口与镜型：把牵拉量加到底，固定姿态仍可能在入射角上失败",fontproperties=F.FONT_B,fontsize=12.6)
F.tag("figure","fig18_v4_success_failure"); F.tag("kappa",1.0)
_ft=[]
for _c in CASES:
    _P,_pos,_nrm,_t,_n,_ex,_clr,_tip,_roll,_v=get(_c[1],_c[2],_c[3])
    _ft.append(dict(tag=_c[0],dx=_c[1],L=_c[2],
                    theta=round(float(_v["theta"]),3),alpha=round(float(_v["alpha"]),3),
                    V=round(float(_v["usable"]),3),exposed=round(float(_ex.mean()),3),
                    gap_max=round(float(_clr.max()),3)))
F.tag("cells",_ft)
F.tag("pose_C",FIXED_C.tolist()); F.tag("pose_roll",FIXED_R)
F.emit("fig18_v4_success_failure.png",fig)
print("wrote fig18_v4_success_failure.png")
for c in CASES:
    P,pos,nrm,t,n,ex,clr,tip,roll,v=get(c[1],c[2],c[3])
    print(c[0],"V %.2f theta %.1f alpha %.1f exp %.2f clear %.1f"%(v["usable"],v["theta"],v["alpha"],ex.mean(),clr.max()))
