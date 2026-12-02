# -*- coding: utf-8 -*-
"""v4 figure 1: scene definition on the FROZEN pose shared by figs 2-4."""
import os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene_v4 as sv
import rigid_scope as rs
import feasibility_sim as fs
import figstyle_v4 as F

L=24.0; DX=0
PORT=np.array(sv.PORTS["P_high"],float); DELTA=30.0
TIP=np.array([68.06,-24.79,45.36]); ROLL=-142.8
P=sv.mesh(L)
pos,nrm,t,n=sv.target_patch(DX,1.0,P)
ex,clr=sv.separation_mask(P,pos,4.0)
v=rs.RigidScope(PORT,DELTA,ROLL,fov_half=sv.FOV_HALF).evaluate(
    TIP,pos,nrm,occluder=P[fs.TRIS],point_mask=ex)
axis=np.asarray(rs.RigidScope(PORT,DELTA,ROLL).geometry(TIP)["axis"],float)
u=rs.unit(TIP-PORT)
gp=np.asarray(P[fs.GRASP],float); pv=np.asarray(fs.RET_PIVOT,float)
beta=float(np.degrees(np.arcsin(abs(u[2]))))

fig=plt.figure(figsize=(15.6,9.4))
gs=gridspec.GridSpec(2,4,figure=fig,height_ratios=[1.32,1.0],
                     left=0.018,right=0.988,top=0.925,bottom=0.075,
                     hspace=0.16,wspace=0.22)
ax=fig.add_subplot(gs[0,0:3],projection="3d")
axc=fig.add_subplot(gs[0,3]); axc.axis("off")
ax2=fig.add_subplot(gs[1,0]); ax3=fig.add_subplot(gs[1,1])
axd1=fig.add_subplot(gs[1,2]); axd2=fig.add_subplot(gs[1,3])

# ---------------- (a) 3D ----------------
Q=P.reshape(fs.NX,fs.NY,3)
ax.plot_surface(Q[:,:,0],Q[:,:,1],Q[:,:,2],color="#e3b955",alpha=0.26,
                linewidth=0.07,edgecolor="#b48a2c",rstride=1,cstride=1,shade=True)
ax.plot([0,58,58,0,0],[-26,-26,26,26,-26],[0]*5,color="#9a8c78",lw=1.2,alpha=0.9)
F.cyl(ax,pv,gp,0.95,F.ORANGE,0.85)
ax.scatter([pv[0]],[pv[1]],[pv[2]],marker="o",s=24,color=F.ORANGE,depthshade=False,zorder=30)
F.txt3(ax,pv[0]-24,pv[1],pv[2]+5,"支点 P_r",size=6.4,color=F.ORANGE)
ax.scatter([gp[0]],[gp[1]],[gp[2]],marker="o",s=28,facecolor="white",
           edgecolor=F.ORANGE,lw=1.2,depthshade=False,zorder=32)
F.txt3(ax,gp[0]-6,gp[1]-14,gp[2]-5,"抓持点 G",size=6.4,color=F.ORANGE)
F.cyl(ax,PORT,TIP,1.6,F.NAVY,0.97)
ax.scatter([PORT[0]],[PORT[1]],[PORT[2]],marker="s",s=60,color=F.TEAL,
           depthshade=False,zorder=30)
F.txt3(ax,PORT[0]+1,PORT[1]-5,PORT[2]+6,"端口 P",size=7.2,color=F.TEAL,weight="bold")
ax.scatter([TIP[0]],[TIP[1]],[TIP[2]],color=F.INK,s=20,depthshade=False,zorder=30)
F.txt3(ax,TIP[0]-20,TIP[1]+1,TIP[2]-3,"镜尖 C",size=6.6,color=F.INK)
ax.plot([TIP[0],TIP[0]+40*axis[0]],[TIP[1],TIP[1]+40*axis[1]],
        [TIP[2],TIP[2]+40*axis[2]],color=F.RED,lw=1.9,zorder=20)
F.txt3(ax,TIP[0]+40*axis[0]+2,TIP[1]+40*axis[1],TIP[2]+40*axis[2]+3,
       "光轴 n",size=6.2,color=F.RED)
F.cone(ax,TIP,axis,24,sv.FOV_HALF,color=F.NAVY,alpha=0.06)
ax.plot([TIP[0],t[0]],[TIP[1],t[1]],[TIP[2],t[2]],color=F.RED,lw=1.0,ls=":",zorder=20)
ax.scatter([t[0]],[t[1]],[t[2]],marker="*",s=260,color=F.RED,
           edgecolors="white",linewidths=1.1,depthshade=False,zorder=40)
ax.plot([t[0],t[0]+20*n[0]],[t[1],t[1]+20*n[1]],[t[2],t[2]+20*n[2]],
        color=F.INK,lw=1.6,ls="-.",zorder=25)
ax.plot([t[0],t[0]+20*n[0]],[t[1],t[1]+20*n[1]],[t[2],t[2]+20*n[2]],
        color="white",lw=3.2,ls="-.",zorder=24,alpha=0.75)
F.txt3(ax,t[0]+20*n[0]+2,t[1]+20*n[1],t[2]+20*n[2]+2,"法向 n_O",size=6.4,
       color=F.INK,weight="bold")
ax.scatter(pos[:,0],pos[:,1],pos[:,2],c=F.GREEN,s=8,depthshade=False,zorder=35)
h=np.array([u[0],u[1],0.0]); h=rs.unit(h)
pm_b=F.arc3(ax,PORT,h,u,17,F.GREY,lw=1.4)
if pm_b is not None:
    d=pm_b-PORT
    lx=PORT[0]+1.55*d[0]-16; ly=PORT[1]+1.55*d[1]+6; lz=PORT[2]+1.55*d[2]+3
    ax.plot([pm_b[0],lx],[pm_b[1],ly],[pm_b[2],lz],color=F.GREY,lw=0.7,
            ls=(0,(2,2)),zorder=18)
    F.txt3(ax,lx,ly,lz,"β=%.0f°"%beta,size=7.0,color=F.GREY,weight="bold")
pm_d=F.arc3(ax,TIP,u,axis,11,F.ORANGE,lw=1.5)
if pm_d is not None:
    d=pm_d-TIP
    ax.plot([pm_d[0],TIP[0]+34],[pm_d[1],TIP[1]+4],[pm_d[2],TIP[2]+15],
            color=F.ORANGE,lw=0.7,ls=(0,(2,2)),zorder=18)
    F.txt3(ax,TIP[0]+34,TIP[1]+4,TIP[2]+17,
           "δ=%.0f°"%DELTA,size=7.0,color=F.ORANGE,weight="bold")
F.style3d(ax,(-2,118),(-62,76),(-4,104),(1.0,0.85,0.92),elev=22,azim=-58)
ax.set_box_aspect((1.0,0.85,0.92),zoom=1.42)
F.panel_tag(ax,"(a) 3D 全貌：镜杆 P→C、光轴 n、视线 C→O、牵拉杆 P_r→G",size=8.2)

# ---------------- card ----------------
axc.set_xlim(0,1); axc.set_ylim(0,1)
F.txt(axc,0.02,0.985,"四个角与两根杆",size=10.6,weight="bold")
rows=[
 ("θ  入射角",F.RED,"视线 C→O 与法向 n_O 的夹角\n判据 θ≤65°。本图 %.1f°。"%v["theta"]),
 ("α  杆-视线角",F.NAVY,"镜杆 P→C 与视线的夹角\n硬镜下不可自由选。本图 %.1f°。"%v["alpha"]),
 ("δ  斜视角",F.ORANGE,"镜杆轴与光轴的固定夹角\n镜型 0/30/70°。本图 %.0f°。"%DELTA),
 ("β  镜杆仰角",F.GREY,"镜杆轴相对水平面的仰角\n仅诊断，不是 θ。本图 %.1f°。"%beta),
 ("L  牵拉量",F.GREEN,"抓持点提拉行程\n本图 %.0f mm，净空 %.1f mm。"%(L,clr.max())),
]
y=0.882
for name,col,desc in rows:
    axc.plot([0.03,0.075],[y,y],color=col,lw=4,solid_capstyle="round")
    F.txt(axc,0.095,y+0.014,name,size=7.9,color=col,weight="bold",va="center")
    F.txt(axc,0.095,y-0.028,desc,size=6.1,color="#374151",va="top",linespacing=1.24)
    y-=0.166
axc.plot([0.03,0.95],[0.068,0.068],color="#d1d5db",lw=0.7)
F.txt(axc,0.03,0.046,"θ 不是 β：杆可以很陡，视线仍可能斜。",size=6.2,color=F.INK,
      weight="bold",va="top")

# ---------------- (b) x-z ----------------
ax2.plot([-6,62],[0,0],color="#8d6e63",lw=2.2,zorder=1)
ax2.fill_between([-6,62],[0,0],[-1.8,-1.8],color="#d7ccc8",alpha=0.6)
Q2=Q[:,fs.NY//2,:]
ax2.fill_between(Q2[:,0],0,Q2[:,2],color="#f0cf7a",alpha=0.30,zorder=1)
ax2.plot(Q2[:,0],Q2[:,2],color="#c9971e",lw=2.0,zorder=6)
ax2.scatter(pos[:,0],pos[:,2],s=7,c=F.GREEN,zorder=10)
ax2.scatter([t[0]],[t[2]],marker="*",s=140,color=F.RED,zorder=9)
ax2.plot([t[0],t[0]+28*n[0]],[t[2],t[2]+28*n[2]],color=F.INK,lw=1.2,ls="-.",zorder=4)
ax2.plot([PORT[0],TIP[0]],[PORT[2],TIP[2]],color=F.NAVY,lw=3.0,solid_capstyle="round",zorder=5)
ax2.scatter([PORT[0]],[PORT[2]],marker="s",s=46,color=F.TEAL,zorder=10)
ax2.scatter([TIP[0]],[TIP[2]],color=F.INK,s=20,zorder=10)
ax2.plot([TIP[0],TIP[0]+30*axis[0]],[TIP[2],TIP[2]+30*axis[2]],color=F.RED,lw=1.5,zorder=6)
ax2.plot([TIP[0],t[0]],[TIP[2],t[2]],color=F.RED,lw=1.0,ls=":",zorder=6)
rod=pv+1.10*(gp-pv)
ax2.plot([pv[0],rod[0]],[pv[2],rod[2]],color=F.ORANGE,lw=1.9,alpha=0.5,
         solid_capstyle="round",zorder=5)
ax2.scatter([gp[0]],[gp[2]],marker="o",s=24,facecolor="white",edgecolor=F.ORANGE,lw=1.2,zorder=10)
ax2.text(0.06,0.19,"牵拉杆",transform=ax2.transAxes,fontsize=6.2,color=F.ORANGE,
         fontproperties=F.FONT)
ax2.text(0.06,0.12,"镜杆",transform=ax2.transAxes,fontsize=6.4,color=F.NAVY,
         fontproperties=F.FONT_B)
ax2.text(0.58,0.33,"视线",transform=ax2.transAxes,fontsize=6.4,color=F.RED,
         fontproperties=F.FONT_B)
ax2.text(0.02,0.955,"(b) x–z 剖面",transform=ax2.transAxes,fontsize=8.2,
         fontproperties=F.FONT_B,va="top")
ax2.set_xlim(-8,108); ax2.set_ylim(-6,100); ax2.set_aspect("equal",adjustable="box")
ax2.set_xlabel("x (mm)",fontsize=6.8,fontproperties=F.FONT)
ax2.set_ylabel("z (mm)",fontsize=6.8,fontproperties=F.FONT)
ax2.tick_params(labelsize=5.8); ax2.grid(alpha=0.12)

# ---------------- (c) x-y ----------------
outline=np.vstack([Q[0,:,:2],Q[-1,::-1,:2]])
ax3.fill(outline[:,0],outline[:,1],color="#f0cf7a",alpha=0.30,zorder=1)
ax3.plot(outline[:,0],outline[:,1],color="#c9971e",lw=1.0,alpha=0.8,zorder=2)
ax3.plot([0,58,58,0,0],[-26,-26,26,26,-26],color="#b9a894",lw=1.0,ls="--",zorder=1)
ax3.plot([pv[0],gp[0]],[pv[1],gp[1]],color=F.ORANGE,lw=2.8,solid_capstyle="round",zorder=6)
ax3.plot([PORT[0],TIP[0]],[PORT[1],TIP[1]],color=F.NAVY,lw=3.0,solid_capstyle="round",zorder=7)
ax3.plot([TIP[0],t[0]],[TIP[1],t[1]],color=F.RED,lw=1.0,ls=":",zorder=6)
ax3.scatter([PORT[0]],[PORT[1]],marker="s",s=48,color=F.TEAL,zorder=10)
ax3.scatter([TIP[0]],[TIP[1]],color=F.INK,s=20,zorder=10)
ax3.scatter([pv[0]],[pv[1]],marker="o",s=24,color=F.ORANGE,zorder=10)
ax3.scatter([gp[0]],[gp[1]],marker="o",s=24,facecolor="white",edgecolor=F.ORANGE,lw=1.2,zorder=10)
ax3.scatter([t[0]],[t[1]],marker="*",s=140,color=F.RED,zorder=10)
ax3.text(0.02,0.955,"(c) x–y 俯视：两杆异侧",transform=ax3.transAxes,fontsize=8.2,
         va="top",weight="bold",fontproperties=F.FONT_B)
ax3.annotate("镜杆 y≈-20",xy=(PORT[0]-4,PORT[1]-4),xytext=(58,-58),fontsize=5.9,
             color=F.NAVY,fontproperties=F.FONT_B,
             arrowprops=dict(arrowstyle="-|>",color=F.NAVY,lw=0.9))
ax3.annotate("牵拉杆 y≈+62",xy=(pv[0]-6,pv[1]-4),xytext=(40,64),fontsize=5.9,
             color=F.ORANGE,fontproperties=F.FONT_B,
             arrowprops=dict(arrowstyle="-|>",color=F.ORANGE,lw=0.9))
ang=np.degrees(np.arccos(np.clip(rs.unit(gp-pv)[:2]@rs.unit(TIP-PORT)[:2],-1,1)))
ax3.text(0.40,0.62,"俯视夹角≈%.0f°\n并非同轴/平行"%ang,transform=ax3.transAxes,
         fontsize=5.9,color=F.GREY,fontproperties=F.FONT)
ax3.set_xlim(-4,118); ax3.set_ylim(-70,78); ax3.set_aspect("equal",adjustable="box")
ax3.set_xlabel("x (mm)",fontsize=6.8,fontproperties=F.FONT)
ax3.set_ylabel("y (mm)",fontsize=6.8,fontproperties=F.FONT)
ax3.tick_params(labelsize=5.8); ax3.grid(alpha=0.12)

# ---------------- exact dials ----------------
def dial(ax,u3,v3,col_u,col_v,lab,title):
    u3=rs.unit(u3); v3=rs.unit(v3)
    c=float(np.clip(u3@v3,-1,1)); ang=float(np.arccos(c))
    e1=u3; w=v3-c*u3
    e2=rs.unit(w) if np.linalg.norm(w)>1e-9 else np.array([0.0,1.0,0.0])
    ts=np.linspace(0,ang,40)
    pts=np.cos(ts)[:,None]*e1+np.sin(ts)[:,None]*e2
    ax.plot(pts[:,0],pts[:,1],color=F.INK,lw=1.1,alpha=0.85)
    ax.plot([0,1.15*e2[0]],[0,1.15*e2[1]],color=col_v,lw=2.2,solid_capstyle="round")
    ax.plot([0,1.15*e1[0]],[0,1.15*e1[1]],color=col_u,lw=2.2,solid_capstyle="round")
    mid=0.5*ang
    d=np.array([np.cos(mid)*e1[0]+np.sin(mid)*e2[0],
                np.cos(mid)*e1[1]+np.sin(mid)*e2[1]])
    ax.text(1.08*d[0],1.08*d[1],lab,fontsize=8.0,color=F.INK,ha="center",va="center",
            fontproperties=F.FONT_B)
    ax.text(0.62,0.90,"%.1f°"%np.degrees(ang),fontsize=9.2,color=F.INK,ha="center",
            fontproperties=F.FONT_B)
    ax.set_xlim(-1.30,1.30); ax.set_ylim(-1.30,1.30)
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(title,fontsize=8.4,fontproperties=F.FONT_B,color=F.INK,pad=1)

dial(axd1,TIP-PORT,t-TIP,F.NAVY,F.RED,"α","杆-视线角 α")
dial(axd2,t-TIP,n,F.RED,F.INK,"θ","入射角 θ")
axd1.plot([0.10,0.23],[-1.25,-1.25],color=F.NAVY,lw=2.2,clip_on=False)
axd1.text(0.26,-1.28,"镜杆",fontsize=6.0,color=F.NAVY,fontproperties=F.FONT)
axd1.plot([0.54,0.67],[-1.25,-1.25],color=F.RED,lw=2.2,clip_on=False)
axd1.text(0.70,-1.28,"视线",fontsize=6.0,color=F.RED,fontproperties=F.FONT)
axd2.plot([0.10,0.23],[-1.25,-1.25],color=F.RED,lw=2.2,clip_on=False)
axd2.text(0.26,-1.28,"视线",fontsize=6.0,color=F.RED,fontproperties=F.FONT)
axd2.plot([0.54,0.67],[-1.25,-1.25],color=F.INK,lw=2.2,clip_on=False)
axd2.text(0.70,-1.28,"法向",fontsize=6.0,color=F.INK,fontproperties=F.FONT)

fig.suptitle("图 1  v4 场景定义：端口、两根杆、镜尖、光轴、FOV、目标法向与四个角",
             fontproperties=F.FONT_B,fontsize=13.2,y=0.975)
fig.text(0.018,0.028,
         "固定姿态：P=(85,-20,90) mm，C=(68.1,-24.8,45.4) mm，roll=-142.8°，δ=30°，β=%.1f°；牵拉杆 P_r=(104,62,34) mm → G=(%.1f,0,%.1f) mm。"
         %(beta,gp[0],gp[2]),fontproperties=F.FONT,fontsize=6.9,color="#4b5563")
F.tag("figure","fig17_v4_scene_definition")
F.tag("kappa",1.0); F.tag("L",L); F.tag("dx",DX)
F.tag("theta",round(float(v["theta"]),3)); F.tag("alpha",round(float(v["alpha"]),3))
F.tag("beta",round(beta,3)); F.tag("V",round(float(v["usable"]),3))
F.tag("gap_max",round(float(clr.max()),3)); F.tag("roll",ROLL); F.tag("delta",DELTA)
F.tag("port",PORT.tolist()); F.tag("tip",TIP.tolist())
F.tag("grasp",gp.tolist()); F.tag("pivot",pv.tolist())
F.emit("fig17_v4_scene_definition.png",fig)
print("wrote fig17_v4_scene_definition.png theta=%.1f alpha=%.1f beta=%.1f V=%.2f gap=%.1f"
      %(v["theta"],v["alpha"],beta,v["usable"],clr.max()))
