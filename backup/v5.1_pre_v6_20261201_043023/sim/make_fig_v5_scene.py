# -*- coding: utf-8 -*-
"""V5 figure 1: scene definition with a real drawn shaft, bevel and angles.

This is the figure the reader asked for: which angle is the incidence angle,
where the trocar and tip are, how the shaft and optical axis relate, and what
the 20-35 deg flat entry looks like.
"""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene_v5 as s5
import metrics_v5 as m
import feasibility_sim as fs
import figstyle_v4 as F

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
g = json.load(open(os.path.join(RES, "e50_v5_grid.json"), encoding="utf-8"))
DELTA = 30.0; KAPPA = 1.0; PORT_NAME = "U_mid"; L = 32.0
row = next(r for r in g["rows"] if r["port"] == PORT_NAME and r["delta"] == DELTA
           and r["kappa"] == KAPPA and r["L"] == L and r["usable_hard"])
PORT = np.array(s5.PORTS[PORT_NAME][0], float)
TIP = np.array(row["tip"], float); ROLL = float(row["roll"])
P = s5.mesh(L); pos, nrm, t, n = s5.target_patch(0, 0, P, lam=KAPPA)
sep, clr = s5.separation_mask(P, pos, 4.0)
sc = s5.RigidScope(PORT, DELTA)
u = sc.shaft(TIP); axis = sc.axis(TIP, ROLL)
beta = float(np.degrees(np.arcsin(abs(u[2]))))
theta = float(row["theta"]); alpha = float(row["alpha"])
e = m.evaluate(P, TIP, PORT, DELTA, ROLL, pos, nrm, kappa=KAPPA)
Q = P.reshape(s5.NX, s5.NY, 3)
GP = np.asarray(P[fs.GRASP], float)
PV = np.asarray(fs.RET_PIVOT, float)

fig = plt.figure(figsize=(16.0, 10.8))
gs = gridspec.GridSpec(3, 4, figure=fig, height_ratios=[1.55, 1.0, 1.05],
                       left=0.022, right=0.988, top=0.935, bottom=0.075,
                       hspace=0.40, wspace=0.32)
ax = fig.add_subplot(gs[0, 0:3], projection="3d")
ax.set_box_aspect((1.0, 0.85, 0.80))
axc = fig.add_subplot(gs[0, 3]); axc.axis("off")
ax_xy = fig.add_subplot(gs[1, 0])
ax_xz = fig.add_subplot(gs[1, 1])
ax_d1 = fig.add_subplot(gs[1, 2]); ax_d2 = fig.add_subplot(gs[1, 3])
ax_img = fig.add_subplot(gs[2, 0:2])
ax_tab = fig.add_subplot(gs[2, 2:4]); ax_tab.axis("off")

# ---------------- (a) 3D ----------------
ax.plot_surface(Q[:, :, 0], Q[:, :, 1], Q[:, :, 2], color="#e3b955", alpha=0.30,
                linewidth=0.06, edgecolor="#b48a2c", rstride=1, cstride=1, shade=True)
ax.scatter(pos[:, 0], pos[:, 1], pos[:, 2], color=F.GREEN, s=9, depthshade=False, zorder=40)
F.cyl(ax, PORT, TIP, 1.9, F.NAVY, 0.95)
ax.scatter([PORT[0]], [PORT[1]], [PORT[2]], marker="s", s=90, color=F.TEAL,
           depthshade=False, zorder=50)
F.txt3(ax, PORT[0] + 2, PORT[1] - 8, PORT[2] + 8, "端口（RCM）", size=8.0, color=F.TEAL, weight="bold")
ax.scatter([TIP[0]], [TIP[1]], [TIP[2]], color=F.INK, s=32, depthshade=False, zorder=50)
F.txt3(ax, TIP[0] - 12, TIP[1] + 3, TIP[2] - 8, "镜尖 C", size=7.6, color=F.INK)
Lax = 46.0
ax.plot([TIP[0], TIP[0] + Lax * axis[0]], [TIP[1], TIP[1] + Lax * axis[1]],
        [TIP[2], TIP[2] + Lax * axis[2]], color=F.RED, lw=2.6, zorder=30)
F.txt3(ax, TIP[0] + Lax * axis[0], TIP[1] + Lax * axis[1], TIP[2] + Lax * axis[2],
       "光轴 n（δ 斜视）", size=7.6, color=F.RED, weight="bold")
F.cone(ax, TIP, axis, 58, s5.FOV_HALF, color=F.NAVY, alpha=0.075)
ax.plot([TIP[0], t[0]], [TIP[1], t[1]], [TIP[2], t[2]], color=F.RED, lw=1.2, ls=":", zorder=30)
ax.scatter([t[0]], [t[1]], [t[2]], marker="*", s=330, color=F.RED,
           edgecolors="white", linewidths=1.2, depthshade=False, zorder=60)
ax.plot([t[0], t[0] + 22 * n[0]], [t[1], t[1] + 22 * n[1]], [t[2], t[2] + 22 * n[2]],
        color=F.INK, lw=2.0, ls="-.", zorder=45)
F.txt3(ax, t[0] + 22 * n[0], t[1] + 22 * n[1], t[2] + 22 * n[2] + 3,
       "目标法向 n_O", size=7.4, color=F.INK, weight="bold")

# retraction rod (instrument pose, not just the scope)
F.cyl(ax, PV, GP, 1.2, F.ORANGE, 0.92)
ax.scatter([PV[0]], [PV[1]], [PV[2]], marker="o", s=55, color=F.ORANGE,
           depthshade=False, zorder=50)
ax.scatter([GP[0]], [GP[1]], [GP[2]], marker="o", s=45, facecolor="white",
           edgecolor=F.ORANGE, linewidths=1.5, depthshade=False, zorder=50)
F.txt3(ax, PV[0] + 2, PV[1] + 2, PV[2] + 7, "牵拉器支点 P_r", size=7.4,
       color=F.ORANGE, weight="bold")
F.txt3(ax, GP[0] + 2, GP[1] - 6, GP[2] + 3, "抓持点 G", size=7.0,
       color=F.ORANGE)

# beta arc in a vertical plane containing u
h = np.array([u[0], u[1], 0.0]); h = h / max(np.linalg.norm(h), 1e-9)
pm = F.arc3(ax, PORT, h, u, 24.0, F.GREY, lw=2.0)
if pm is not None:
    # A 3-D world-space callout keeps landing on the shaft or the FOV cone
    # because the camera rotates; put the legend in the empty lower-left of
    # the panel instead, where nothing else is drawn.
    ax.text2D(0.02, 0.06, "β = 杆轴仰角 = %.1f°\n（灰色弧：杆轴与水平面的夹角）" % beta,
              transform=ax.transAxes, fontsize=7.8, color=F.GREY,
              fontproperties=F.FONT_B, va="bottom")
# delta arc at the tip (shaft -> optical axis), radius small because they meet
pmd = F.arc3(ax, TIP, u, axis, 14.0, F.ORANGE, lw=2.2)
if pmd is not None:
    F.txt3(ax, pmd[0] + 2, pmd[1] - 2, pmd[2] + 10, "δ=%.0f°" % DELTA, size=8.2,
           color=F.ORANGE, weight="bold")
F.style3d(ax, (0, 260), (-90, 90), (-10, 120), (1.0, 0.9, 1.0), elev=22, azim=-58)
F.panel_tag(ax, "(a) 平进镜几何：端口→镜尖为杆轴，镜尖→目标为视线；δ 为二者在镜尖的固定夹角", size=8.6)

# ---------------- (b) side elevations ----------------
ax_xz.plot(Q[:, 7, 0], Q[:, 7, 2], color="#b48a2c", lw=1.6)
ax_xz.plot([PORT[0], TIP[0]], [PORT[2], TIP[2]], color=F.NAVY, lw=3.0)
ax_xz.plot([TIP[0], TIP[0] + 60 * axis[0]], [TIP[2], TIP[2] + 60 * axis[2]],
           color=F.RED, lw=2.0)
ax_xz.plot([TIP[0], t[0]], [TIP[2], t[2]], color=F.RED, lw=1.0, ls=":")
ax_xz.scatter([PORT[0], TIP[0], t[0]], [PORT[2], TIP[2], t[2]],
              color=[F.TEAL, F.INK, F.RED], s=[45, 22, 90], zorder=6)
ax_xz.plot([PV[0], GP[0]], [PV[2], GP[2]], color=F.ORANGE, lw=2.6,
           solid_capstyle="round", zorder=7)
ax_xz.scatter([PV[0], GP[0]], [PV[2], GP[2]], color=[F.ORANGE, "white"],
              edgecolors=[F.ORANGE, F.ORANGE], s=[36, 36], zorder=8)
ax_xz.annotate("牵拉器", xy=(0.62 * (PV[0] + GP[0]), 0.62 * (PV[2] + GP[2])),
               xytext=(PV[0] + 6, GP[2] + 26), fontsize=6.8, color=F.ORANGE,
               fontproperties=F.FONT_B,
               arrowprops=dict(arrowstyle="-", color=F.ORANGE, lw=0.8))
ax_xz.axhline(0, color="#9ca3af", lw=1.0, ls="--")
ax_xz.set_xlabel("x (mm)", fontproperties=F.FONT)
ax_xz.set_ylabel("z (mm)", fontproperties=F.FONT)
ax_xz.set_title("(b) 侧视：杆轴仰角 β、视线 C→O、杆轴 P→C", fontproperties=F.FONT_B, fontsize=9.0)
ax_xz.grid(alpha=0.15)
ax_xz.annotate("镜杆轴\nP→C", xy=(0.62 * (PORT[0] + TIP[0]), 0.62 * (PORT[2] + TIP[2])),
               xytext=(PORT[0] + 8, PORT[2] + 18), fontsize=6.5, color=F.NAVY,
               fontproperties=F.FONT_B, arrowprops=dict(arrowstyle="-", color=F.NAVY, lw=0.7))
ax_xz.annotate("视线 C→O", xy=(0.5 * (TIP[0] + t[0]), 0.5 * (TIP[2] + t[2])),
               xytext=(TIP[0] - 3, TIP[2] + 26), fontsize=6.5, color=F.RED,
               fontproperties=F.FONT_B, arrowprops=dict(arrowstyle="-", color=F.RED, lw=0.7))
ax_xy.plot(Q[0, :, 0], Q[0, :, 1], color="#b48a2c", lw=1.2)
ax_xy.plot(Q[-1, :, 0], Q[-1, :, 1], color="#b48a2c", lw=1.2)
ax_xy.plot([PORT[0], TIP[0]], [PORT[1], TIP[1]], color=F.NAVY, lw=3.0)
ax_xy.plot([TIP[0], t[0]], [TIP[1], t[1]], color=F.RED, lw=1.0, ls=":")
ax_xy.scatter([PORT[0], TIP[0], t[0]], [PORT[1], TIP[1], t[1]],
              color=[F.TEAL, F.INK, F.RED], s=[45, 22, 90], zorder=6)
ax_xy.set_xlabel("x (mm)", fontproperties=F.FONT)
ax_xy.set_ylabel("y (mm)", fontproperties=F.FONT)
ax_xy.set_title("(c) 俯视：端口 y 偏移与杆的摆位", fontproperties=F.FONT_B, fontsize=9.0)
ax_xy.set_aspect("equal", adjustable="datalim")
ax_xy.grid(alpha=0.15)

# ---------------- (d,e) angle dials ----------------
def dial(ax, v1, v2, title, lab):
    # Draw the two rays in their own 2-D symmetry plane.  The first ray is the
    # navy ray; the second is obtained by rotating it towards v2 by the true 3-D
    # angle.  Using the projected pair here would under-state delta.
    v1 = s5.unit(v1); v2 = s5.unit(v2)
    c = float(np.clip(v1 @ v2, -1, 1)); ang = float(np.arccos(c))
    e1 = v1; w = v2 - c * v1
    e2 = s5.unit(w) if np.linalg.norm(w) > 1e-9 else np.array([0.0, 1.0, 0.0])
    ts = np.linspace(0, ang, 60)
    pts = np.cos(ts)[:, None] * e1 + np.sin(ts)[:, None] * e2
    ax.plot(pts[:, 0], pts[:, 1], color=F.INK, lw=1.2)
    ax.plot([0, 1.2 * e1[0]], [0, 1.2 * e1[1]], color=F.NAVY, lw=2.6)
    ax.plot([0, 1.2 * e2[0]], [0, 1.2 * e2[1]], color=F.RED, lw=2.6)
    mid = 0.5 * ang
    d = np.array([np.cos(mid) * e1[0] + np.sin(mid) * e2[0],
                  np.cos(mid) * e1[1] + np.sin(mid) * e2[1]])
    ax.text(0.96 * d[0], 0.96 * d[1], lab, fontsize=9.0, color=F.INK,
            ha="center", va="center", fontproperties=F.FONT_B,
            bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.9))
    # Numeric read-out on the angle bisector.  A fixed corner placement
    # collided with the red ray and made alpha look like its supplement.
    ax.text(0.56 * d[0] - 0.04, 0.56 * d[1] + 0.04,
            "%.1f?" % np.degrees(ang), fontsize=9.4, color=F.INK,
            ha="center", va="bottom", fontproperties=F.FONT_B,
            bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.88))
    ax.set_xlim(-1.24, 1.24); ax.set_ylim(-1.24, 1.24)
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(title, fontsize=7.8, fontproperties=F.FONT_B, pad=1, y=1.0)


dial(ax_d1, TIP - t, n, "入射角 θ（目标→镜尖视线 vs 法向）", "θ")
dial(ax_d2, s5.unit(TIP - PORT), s5.unit(t - TIP), "杆-视线角 α", "α")
axc.set_xlim(0, 1); axc.set_ylim(0, 1)
F.txt(axc, 0.02, 0.98, "器械位姿（这一帧）", size=10.0, weight="bold", va="top")
cards = [
    ("端口 P（RCM）", F.TEAL, "(%.0f, %.0f, %.0f) mm\nβ=%.1f°" % (PORT[0], PORT[1], PORT[2], beta)),
    ("镜尖 C", F.INK, "(%.0f, %.0f, %.0f) mm\n杆长 %.0f mm" % (TIP[0], TIP[1], TIP[2], np.linalg.norm(TIP - PORT))),
    ("光轴 n", F.RED, "(%.2f, %.2f, %.2f)\nroll=%.1f°，δ=%.0f°" % (axis[0], axis[1], axis[2], ROLL, DELTA)),
    ("目标 O / 法向", F.GREEN, "O=(%.1f, %.1f, %.1f) mm\nn_O=(%.2f, %.2f, %.2f)\nκ=%.0f，L=%.0f mm" % (t[0], t[1], t[2], n[0], n[1], n[2], KAPPA, L)),
    ("牵拉器", F.ORANGE, "支点 P_r=(%.0f, %.0f, %.0f)\n抓持 G=(%.1f, %.1f, %.1f)" % (PV[0], PV[1], PV[2], GP[0], GP[1], GP[2])),
]
y = 0.945
for name, col, body in cards:
    F.txt(axc, 0.03, y, name, size=8.1, color=col, weight="bold", va="top")
    F.txt(axc, 0.03, y - 0.047, body, size=6.7, color=F.INK, va="top", linespacing=1.24)
    y -= (0.188 if name != "目标 O / 法向" else 0.212)

# ---------------- (f) image plane with safe margin ----------------
right, up = m.look_at_frame(axis)
d = pos - TIP
z = d @ axis
xr = (d @ right) / z / np.tan(np.deg2rad(s5.FOV_HALF))
xu = (d @ up) / z / np.tan(np.deg2rad(s5.FOV_HALF))
ax_img.add_patch(plt.Rectangle((-1, -1), 2, 2, fill=False, ec=F.INK, lw=1.4))
ax_img.add_patch(plt.Rectangle((-m.MARGIN, -m.MARGIN), 2 * m.MARGIN, 2 * m.MARGIN,
                               fill=False, ec=F.ORANGE, lw=1.2, ls="--"))
ax_img.scatter(xr, xu, c=F.GREEN, s=26, zorder=5)
ax_img.scatter([0], [0], marker="+", s=90, color=F.INK, zorder=6)
th = np.linspace(0, 2 * np.pi, 300)
ax_img.plot(np.cos(th), np.sin(th), color="#cbd5e1", lw=1.0)
ax_img.set_xlim(-1.25, 1.25); ax_img.set_ylim(-1.25, 1.25); ax_img.set_aspect("equal")
ax_img.set_xlabel("归一化像面 x / tan(FOV/2)", fontproperties=F.FONT, fontsize=8)
ax_img.set_ylabel("归一化像面 y / tan(FOV/2)", fontproperties=F.FONT, fontsize=8)
ax_img.set_title("(f) 像面：绿点为 ROI，橙框为居中安全裕度（越靠边扣分越多）",
                 fontproperties=F.FONT_B, fontsize=9.0)
ax_img.grid(alpha=0.12)

# ---------------- (g) numbers ----------------
ax_tab.axis("off")
vals = [
    ("θ", "%.1f°" % theta, "视线与目标法向，≤65° 才可用"),
    ("α", "%.1f°" % alpha, "镜杆与视线，硬镜不能自由选"),
    ("δ", "%.0f°" % DELTA, "镜型固定斜视角"),
    ("β", "%.1f°" % beta, "杆轴相对水平面的仰角"),
    ("V", "%.3f" % e["V"], "覆盖×居中×视距×滚转代价"),
    ("roll", "%.1f°" % ROLL, "机械自转；此处已电子消旋"),
]
F.txt(ax_tab, 0.02, 0.97, "(g) 本帧读数（全部由模型重算）", size=9.4, weight="bold", va="top")
yy = 0.85
for k, v, note in vals:
    F.txt(ax_tab, 0.03, yy, k, size=8.4, color=F.RED, weight="bold", va="top")
    F.txt(ax_tab, 0.13, yy, v, size=8.4, color=F.INK, weight="bold", va="top")
    F.txt(ax_tab, 0.30, yy, note, size=7.4, color=F.GREY, va="top")
    yy -= 0.135

fig.suptitle("图 1  v5 场景定义：斜向平进镜、真实镜杆、30° 镜向下俯视与四个角",
             fontproperties=F.FONT_B, fontsize=13.0, y=0.975)
fig.text(0.025, 0.012,
         "注：%s 端口 = (%.1f, %.1f, %.1f) mm，标称杆轴仰角 %.1f°；本帧实际 β=%.1f°，"
         "δ=%.0f°，roll=%.1f°。镜尖 C 绕 RCM 端口转动；光轴 n 相对杆轴向下偏转 δ；"
         "θ 为视线 C→O 与目标法向 n_O 的夹角；κ=%.1f，L=%.0f mm。"
         % (PORT_NAME, PORT[0], PORT[1], PORT[2], s5.PORTS[PORT_NAME][1], beta,
            DELTA, ROLL, KAPPA, L),
         fontproperties=F.FONT, fontsize=6.4, color="#4b5563")
F.tag("figure", "fig17_v5_scene_definition")
F.tag("port", PORT_NAME); F.tag("port_xyz", np.round(PORT, 3).tolist())
F.tag("tip", np.round(TIP, 3).tolist()); F.tag("axis", np.round(axis, 4).tolist())
F.tag("roll", round(ROLL, 3)); F.tag("delta", DELTA); F.tag("kappa", KAPPA)
F.tag("L", L); F.tag("beta", round(beta, 3)); F.tag("theta", round(theta, 3))
F.tag("alpha", round(alpha, 3)); F.tag("V", round(float(e["V"]), 4))
F.tag("target", np.round(t, 3).tolist()); F.tag("normal", np.round(n, 4).tolist())
F.tag("grasp", np.round(GP, 3).tolist()); F.tag("pivot", np.round(PV, 3).tolist())
F.tag("inplane_roll", round(float(e.get("inplane_roll", 0.0)), 3))
F.emit("fig17_v5_scene_definition.png", fig)
print("wrote fig17_v5_scene_definition.png beta=%.1f theta=%.1f V=%.3f" % (beta, theta, e["V"]))
