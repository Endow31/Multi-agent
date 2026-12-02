"""Figures 1-2: 3D instrument pose / incidence angle, and the failure boundary.

Everything numerical is computed from sim/feasibility_sim.py; the drawn curves
are dumped to sim/results/_fig15_data.json so they can be audited.

Geometry as actually implemented in feasibility_sim.usable_at():
  camera TIP  C = roi_c + r * (cos el cos az, cos el sin az, sin el)
  camera SHAFT runs from the fixed port CAM_PIVOT to C  (direction is derived)
So el/az/r are the tip position on a sphere around the ROI, NOT a pan/tilt of
the shaft about the port. The report used to call this "spherical placement
about the port", which is wrong and is fixed in the text.
"""
import importlib.util, json, os, shutil
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Wedge, Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TMPD = os.path.join(HERE, "_tmpfig"); os.makedirs(TMPD, exist_ok=True)
FIGD = os.path.join(ROOT, "figures")

for _f in [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"]:
    if os.path.exists(_f):
        font_manager.fontManager.addfont(_f)
plt.rcParams["font.family"] = "Microsoft YaHei"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["savefig.dpi"] = 200

spec = importlib.util.spec_from_file_location("fs", os.path.join(HERE, "feasibility_sim.py"))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
_z = np.load(os.path.join(HERE, "results/_mesh_L_cache.npz")); CL, CP = _z["L"], _z["P"]
def mesh(L): return CP[int(np.argmin(np.abs(CL - float(L))))]

ROI0 = np.array([38.0, 0.0, -0.6])
DX = -16.0
RB = ROI0 + np.array([DX, 0.0, 0.0])
P16, P32 = mesh(16), mesh(32)
C_NOM = m.usable_at(P16, ROI0, m.roi_patch(ROI0, 6.5, 7), 30, 0, 45)["camera"]
AIM_NOM = (ROI0 - C_NOM) / np.linalg.norm(ROI0 - C_NOM)
C_RE = RB + 45.0 * np.array([np.cos(np.deg2rad(40)), 0.0, np.sin(np.deg2rad(40))])
AIM_RE = (RB - C_RE) / np.linalg.norm(RB - C_RE)

NAVY, ORANGE, RED, GREEN, GREY, INK = "#28618f", "#d97706", "#a83232", "#2e7d5b", "#6b7280", "#111827"

def evaluate(P, rc, C, aim, n=7):
    roi = m.roi_patch(rc, half=6.5, n=n)
    d = roi - C; dist = np.linalg.norm(d, axis=1); dirs = d / dist[:, None]
    fov = (dirs @ aim) > np.cos(np.deg2rad(m.FOV_HALF))
    occ = m._ray_hit(C, dirs, P[m.TRIS], t_max=dist) | m._capsule_occ(C, dirs, m.RET_PIVOT, P[m.GRASP], 2.5)
    inc = np.clip(-dirs[:, 2], 0.0, 1.0)
    inc_ok = inc > m.INC_MIN_COS
    th = float(np.degrees(np.arccos(np.clip(-(rc - C)[2] / np.linalg.norm(rc - C), 0, 1))))
    return dict(roi=roi.reshape(n, n, 3), ok=(fov & ~occ & inc_ok).reshape(n, n),
                fov=float(fov.mean()), O=float((~occ).mean()),
                I=float(inc_ok.mean()), V=float((fov & ~occ & inc_ok).mean()), theta=th)

def cyl(ax, p0, p1, r, color, n=22, alpha=1.0):
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float)
    v = p1 - p0; L = float(np.linalg.norm(v))
    if L < 1e-9: return
    z = v / L
    a = np.array([1.0, 0, 0]) if abs(z[0]) < 0.9 else np.array([0, 1.0, 0])
    x = np.cross(z, a); x /= np.linalg.norm(x); y = np.cross(z, x)
    t = np.linspace(0, 2 * np.pi, n); u = np.linspace(0, 1, 2)
    T, U = np.meshgrid(t, u)
    X = p0[0] + v[0] * U + r * (np.cos(T) * x[0] + np.sin(T) * y[0])
    Y = p0[1] + v[1] * U + r * (np.cos(T) * x[1] + np.sin(T) * y[1])
    Z = p0[2] + v[2] * U + r * (np.cos(T) * x[2] + np.sin(T) * y[2])
    ax.plot_surface(X, Y, Z, color=color, alpha=alpha, linewidth=0,
                    shade=True, antialiased=True, rcount=2, ccount=n)

def fov_pyramid(ax, C, aim, dist, half_deg=m.FOV_HALF, color=NAVY):
    a = np.cross(aim, [0, 1.0, 0])
    if np.linalg.norm(a) < 1e-6: a = np.cross(aim, [1.0, 0, 0])
    a /= np.linalg.norm(a); b = np.cross(aim, a)
    corners = []
    for sa, sb in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
        d = aim * np.cos(np.deg2rad(half_deg)) + (sa * a + sb * b) * np.sin(np.deg2rad(half_deg))
        corners.append(C + dist * d / np.linalg.norm(d))
    for p in corners:
        ax.plot([C[0], p[0]], [C[1], p[1]], [C[2], p[2]], color=color, lw=0.85, ls="--", alpha=0.55)
    for i in range(4):
        p, q = corners[i], corners[(i + 1) % 4]
        ax.plot([p[0], q[0]], [p[1], q[1]], [p[2], q[2]], color=color, lw=0.85, ls="--", alpha=0.55)

def accept_cone(ax, rc, length=32.0, half=65.0, color="#8f9aa8"):
    t = np.linspace(0, 2 * np.pi, 72); S, T = np.meshgrid(np.linspace(0, 1, 2), t)
    R = length * S * np.tan(np.deg2rad(half))
    ax.plot_surface(rc[0] + R * np.cos(T), rc[1] + R * np.sin(T), rc[2] + length * S,
                    color=color, alpha=0.09, linewidth=0, shade=False, rcount=2, ccount=72)
    rr = length * np.tan(np.deg2rad(half))
    ax.plot(rc[0] + rr * np.cos(t), rc[1] + rr * np.sin(t), np.full_like(t, rc[2] + length),
            color=color, lw=0.8, ls=(0, (4, 3)))
    ax.plot(rc[0] + rr * np.cos(t), rc[1] + rr * np.sin(t), np.full_like(t, rc[2]),
            color=color, lw=0.6, ls=(0, (4, 3)), alpha=0.7)

def incidence_arc(ax, rc, C, rad=11.0, color=RED, lw=1.9):
    n = np.array([0, 0, 1.0]); u = C - rc; u = u / np.linalg.norm(u)
    ang = float(np.arccos(np.clip(u @ n, -1, 1)))
    w = u - (u @ n) * n; w = w / np.linalg.norm(w) if np.linalg.norm(w) > 1e-9 else np.array([1.0, 0, 0])
    tt = np.linspace(0, ang, 48)
    P = rc + rad * (np.cos(tt)[:, None] * n + np.sin(tt)[:, None] * w)
    ax.plot(P[:, 0], P[:, 1], P[:, 2], color=color, lw=lw, zorder=12)
    mid = np.deg2rad(np.degrees(ang) / 2)
    lab = rc + (rad + 5.5) * (np.cos(mid) * n + np.sin(mid) * w)
    return lab, ang

# ---------------------------------------------------------------- figure 1
def draw_3d(ax, P, rc, C, aim, tag, ok, L_show, az_lim):
    Q = P.reshape(m.NX, m.NY, 3)
    ax.plot_surface(Q[:, :, 0], Q[:, :, 1], Q[:, :, 2], color="#dfb64a", alpha=0.46,
                    linewidth=0.10, edgecolor="#8a6d1a", shade=True, rstride=2, cstride=2)
    ax.plot([0, 56, 56, 0, 0], [-28, -28, 28, 28, -28], [-1.4] * 5, color="#9c8f7d", lw=1.0, alpha=0.9)

    R = evaluate(P, rc, C, aim)
    xx, yy = np.meshgrid(np.linspace(-6.5, 6.5, 7), np.linspace(-6.5, 6.5, 7))
    ax.scatter(R["roi"][:, :, 0].ravel(), R["roi"][:, :, 1].ravel(), R["roi"][:, :, 2].ravel() + 0.7,
               c=[("#2e7d5b" if o else "#b9bec6") for o in R["ok"].ravel()], s=[34 if o else 20 for o in R["ok"].ravel()],
               marker="s", depthshade=False, zorder=14)
    ax.scatter(*rc, color=RED, s=170, marker="*", depthshade=False, zorder=16)

    accept_cone(ax, rc)
    lab, ang = incidence_arc(ax, rc, C, rad=10.5)
    ax.text(lab[0], lab[1], lab[2], "θ = %.1f°" % R["theta"], fontsize=9.0, fontweight="bold",
            color=(RED if not ok else GREEN), ha="center",
            bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.9), zorder=20)

    gp = P[m.GRASP]
    cyl(ax, m.RET_PIVOT, gp, 2.3, ORANGE)
    ax.plot([m.RET_PIVOT[0], gp[0]], [m.RET_PIVOT[1], gp[1]], [m.RET_PIVOT[2], gp[2]],
            color=ORANGE, lw=0.7, alpha=0.45)
    ax.scatter(*m.RET_PIVOT, color=ORANGE, s=55, marker="^", depthshade=False, zorder=15)
    ax.scatter(*gp, color=ORANGE, s=60, depthshade=False, zorder=15)

    cyl(ax, m.CAM_PIVOT, C, 3.1, NAVY)
    ax.plot([m.CAM_PIVOT[0], C[0]], [m.CAM_PIVOT[1], C[1]], [m.CAM_PIVOT[2], C[2]],
            color=NAVY, lw=0.7, alpha=0.45)
    ax.scatter(*m.CAM_PIVOT, color=NAVY, s=55, marker="s", depthshade=False, zorder=15)
    cyl(ax, C - 8.0 * aim, C, 4.5, NAVY)
    ax.scatter(*C, color="#0b1220", s=38, depthshade=False, zorder=16)
    fov_pyramid(ax, C, aim, 28.0)

    d = (rc - C) / np.linalg.norm(rc - C)
    ax.plot([C[0], rc[0]], [C[1], rc[1]], [C[2], rc[2]], color=RED, lw=1.35, ls=":", zorder=13)

    ax.text2D(0.015, 0.975, tag, transform=ax.transAxes, fontsize=9.6, fontweight="bold",
              va="top", ha="left", color=(GREEN if ok else RED),
              bbox=dict(boxstyle="round,pad=0.24", fc="white", ec="none", alpha=0.92))
    ax.text2D(0.015, 0.845, "L = %s mm   V = %.0f%%" % (L_show, 100 * R["V"]), transform=ax.transAxes,
              fontsize=8.2, va="top", ha="left", color="#374151",
              bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="none", alpha=0.9))

    ax.set_xlim(6, 108); ax.set_ylim(-52, 66); ax.set_zlim(-4, 40)
    ax.set_box_aspect((102, 118, 44))
    ax.view_init(elev=az_lim[0], azim=az_lim[1])
    ax.set_xlabel("x (mm)", fontsize=7.4, labelpad=-6)
    ax.set_ylabel("y (mm)", fontsize=7.4, labelpad=-6)
    ax.set_zlabel("z (mm)", fontsize=7.4, labelpad=-7)
    ax.tick_params(labelsize=6.2, pad=-3)
    ax.grid(alpha=0.08)

def draw_section(ax, P, rc, C, aim, ok, M):
    Q = P.reshape(m.NX, m.NY, 3); prof = Q[:, m.NY // 2, :]
    x0, x1 = rc[0] - 32, rc[0] + 50
    ax.set_facecolor("#fdfcfa")
    ax.fill_between(prof[:, 0], prof[:, 2], -8.0, color="#f3ecdb", zorder=0)
    ax.plot(prof[:, 0], prof[:, 2], color="#a98b2f", lw=2.0, zorder=2)
    ax.plot([x0, x1], [-0.6, -0.6], color="#8d6e63", lw=2.2, zorder=1)

    R_CONE = 30.0
    ax.add_patch(Wedge((rc[0], rc[2]), R_CONE, 90 - 65, 90 + 65, facecolor="#9ca3af",
                       alpha=0.15, lw=0, zorder=0))
    for ss in (+1, -1):
        aa = np.radians(90 + ss * 65)
        ax.plot([rc[0], rc[0] + R_CONE * np.cos(aa)], [rc[2], rc[2] + R_CONE * np.sin(aa)],
                color="#5b6673", lw=1.0, ls=(0, (4, 3)), zorder=1)
    ax.text(rc[0] - 1.0, rc[2] + R_CONE * np.sin(np.radians(25)) + 1.0, "±65°",
            fontsize=7.2, color="#5b6673", ha="right", va="center")

    ax.plot([rc[0], rc[0]], [rc[2], rc[2] + 28], color=INK, lw=1.3, ls="-.", zorder=3)
    ax.text(rc[0] + 0.6, rc[2] + 25.0, "n", fontsize=8.0, color=INK)

    ax.plot([rc[0], C[0]], [rc[2], C[2]], color=RED, lw=1.5, ls=":", zorder=4)
    u = (C - rc) / np.linalg.norm(C - rc)
    # polar angle of the line of sight in the (x,z) plane, measured from +x
    an = float(np.degrees(np.arctan2(u[2], u[0])))
    lo, hi = min(90.0, an), max(90.0, an)
    assert abs((hi - lo) - M["theta"]) < 0.5, (hi - lo, M["theta"])
    ax.add_patch(Wedge((rc[0], rc[2]), 21.0, lo, hi,
                       facecolor=("#fde2e2" if not ok else "#d8f2e2"), alpha=0.92,
                       ec=(RED if not ok else GREEN), lw=1.2, zorder=3))
    lab = np.radians(0.5 * (lo + hi))
    ax.annotate("θ = %.1f°" % M["theta"],
                xy=(rc[0] + 26.5 * np.cos(lab), rc[2] + 26.5 * np.sin(lab)),
                xytext=(rc[0] + 30.0, rc[2] + 6.0), fontsize=10.2, fontweight="bold",
                color=(RED if not ok else GREEN), ha="center", va="center", zorder=9,
                arrowprops=dict(arrowstyle="-", color=(RED if not ok else GREEN), lw=0.8),
                bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="none", alpha=0.92))

    gp = P[m.GRASP]
    ax.plot([m.RET_PIVOT[0], gp[0]], [m.RET_PIVOT[2], gp[2]], color=ORANGE, lw=1.9,
            ls=(0, (7, 3)), alpha=0.8, zorder=2, clip_on=True)
    ax.scatter(gp[0], gp[2], color=ORANGE, s=32, zorder=6)

    ax.plot([m.CAM_PIVOT[0], C[0]], [m.CAM_PIVOT[2], C[2]], color=NAVY, lw=1.9,
            ls=(0, (7, 3)), alpha=0.8, zorder=2, clip_on=True)
    ax.scatter(C[0], C[2], color="#0b1220", s=40, zorder=7)


    ax.scatter(rc[0], rc[2], color=RED, s=115, marker="*", zorder=9)
    ax.text(rc[0] - 2.4, rc[2] - 5.0, "ROI", fontsize=7.4, color=RED, ha="right")

    ax.set_xlim(rc[0] - 30, rc[0] + 44); ax.set_ylim(-6, 40)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("x (mm)", fontsize=7.6); ax.set_ylabel("z (mm)", fontsize=7.6)
    ax.tick_params(labelsize=6.8)
    ax.grid(alpha=0.12)
    ax.set_title("V = %.0f%%   O = %.0f%%   I = %.0f%%" %
                 (100 * M["V"], 100 * M["O"], 100 * M["I"]), fontsize=8.6, pad=4,
                 color=(GREEN if ok else RED))

MA = evaluate(P16, ROI0, C_NOM, AIM_NOM)
MB = evaluate(P32, RB, C_NOM, AIM_NOM)
MC = evaluate(P32, RB, C_RE, AIM_RE)
print("A theta %.2f V %.3f | B theta %.2f V %.3f | C theta %.2f V %.3f" %
      (MA["theta"], MA["V"], MB["theta"], MB["V"], MC["theta"], MC["V"]))

CASES = [
    (P16, ROI0, C_NOM, AIM_NOM, MA, "(a) 标称：看得见，也看得清", True, "16", (17, -62)),
    (P32, RB, C_NOM, AIM_NOM, MB, "(b) 只牵拉、镜头不动：露出但仍看不正", False, "32", (21, -78)),
    (P32, RB, C_RE, AIM_RE, MC, "(c) 同一目标，镜头抬高 10°：恢复可用", True, "32", (17, -62)),
]

fig = plt.figure(figsize=(15.6, 8.8))
gs = fig.add_gridspec(2, 3, height_ratios=[1.26, 1.00], hspace=0.09, wspace=0.06,
                      left=0.004, right=0.996, top=0.880, bottom=0.070)
for k, (P, rc, C, aim, M, tag, ok, Ls, azv) in enumerate(CASES):
    ax = fig.add_subplot(gs[0, k], projection="3d")
    draw_3d(ax, P, rc, C, aim, tag, ok, Ls, azv)
for k, (P, rc, C, aim, M, tag, ok, Ls, azv) in enumerate(CASES):
    ax = fig.add_subplot(gs[1, k])
    draw_section(ax, P, rc, C, aim, ok, M)

fig.text(0.5, 0.960, "器械位姿与入射角：同一个镜头端口、同一块组织，三种状态",
         ha="center", fontsize=12.2, fontweight="bold")
fig.text(0.5, 0.925,
         "上排：三维场景　橙 = 牵拉杆（套管→抓持点）　蓝 = 镜杆（套管→镜尖）　点线 = 视线　灰锥 = 法向 ±65° 接受锥　"
         "绿点 = 可用采样点",
         ha="center", fontsize=8.3, color="#374151")
fig.text(0.5, 0.040,
         "下排：过 ROI 的 x–z 剖面按真实比例放大，红色扇形就是入射角 θ（视线与组织法向的夹角）；"
         "三幅均为 az = 0°，故剖面内的角即真实三维夹角。",
         ha="center", fontsize=8.0, color=GREY)
fig.text(0.5, 0.014,
         "(b) 是最关键的一帧：牵拉已把组织完全抬离（O = 100%），但固定镜头只能斜看，θ = 67.7° > 65°，"
         "可用率仍为 0——这就是“再拉也没用”的姿态。",
         ha="center", fontsize=8.4, color=RED)
fig.savefig(os.path.join(TMPD, "fig01_pose_3d.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)

# ---------------------------------------------------------------- data dump
theta = []
for dx in range(0, -26, -1):
    rc = ROI0 + np.array([dx, 0.0, 0.0])
    theta.append([dx, float(np.degrees(np.arccos(np.clip(-(rc - C_NOM)[2] / np.linalg.norm(rc - C_NOM), 0, 1))))])
curves = {}
for dx in (0, -8, -16, -24):
    rc = ROI0 + np.array([dx, 0.0, 0.0]); roi = m.roi_patch(rc, 6.5, 7)
    Ls, Vs, Os = [], [], []
    for L in CL:
        P = mesh(L)
        d = roi - C_NOM; dist = np.linalg.norm(d, axis=1); dirs = d / dist[:, None]
        fov = (dirs @ AIM_NOM) > np.cos(np.deg2rad(m.FOV_HALF))
        occ = m._ray_hit(C_NOM, dirs, P[m.TRIS], t_max=dist) | m._capsule_occ(C_NOM, dirs, m.RET_PIVOT, P[m.GRASP], 2.5)
        inc_ok = np.clip(-dirs[:, 2], 0, 1) > m.INC_MIN_COS
        Ls.append(float(L)); Vs.append(float((fov & ~occ & inc_ok).mean())); Os.append(float((~occ).mean()))
    curves[str(dx)] = dict(L=Ls, V=Vs, O=Os, theta=dict((a, b) for a, b in theta)[dx])
json.dump(dict(theta=theta, curves=curves, camera=list(C_NOM)),
          open(os.path.join(HERE, "results/_fig15_data.json"), "w"), indent=1)

# Table 1 in the report is computed on a 1-degree elevation grid.
P32w = mesh(32)
win = {}
for dx in (0, -4, -8, -12, -16, -20, -24):
    rc = ROI0 + np.array([float(dx), 0.0, 0.0]); roi = m.roi_patch(rc, 6.5, 7)
    good = []
    for el in range(20, 86):
        for r in (45, 60, 75, 90, 105):
            v = m.usable_at(P32w, rc, roi, el, 0, r)
            if m.camera_feasible(P32w, v["camera"])["rcm_ok"] and v["usable"] >= 0.9:
                good.append(el); break
    win[dx] = dict(lo=min(good), hi=max(good), width=len(good),
                   theta=float(np.degrees(np.arccos(np.clip(
                       -(rc - C_NOM)[2] / np.linalg.norm(rc - C_NOM), 0, 1)))))
json.dump(win, open(os.path.join(HERE, "results/_elev_windows.json"), "w"), indent=1)
print("elev windows", {k: (v["lo"], v["hi"]) for k, v in win.items()})

# ---------------------------------------------------------------- figure 2
fig = plt.figure(figsize=(14.4, 4.75))
gs = fig.add_gridspec(1, 3, wspace=0.34, left=0.052, right=0.984, top=0.795, bottom=0.275)

axa = fig.add_subplot(gs[0, 0])
dxs = np.array([t[0] for t in theta]); ths = np.array([t[1] for t in theta])
axa.plot(dxs, ths, color=NAVY, lw=2.2, zorder=3)
axa.axhline(65, color=RED, ls="--", lw=1.2)
axa.fill_between(dxs, 65, ths, where=ths > 65, color=RED, alpha=0.12)
axa.text(-24.6, 65.7, "65° 上限", color=RED, fontsize=8.0, va="bottom")
axa.plot([DX], [MB["theta"]], "o", color=RED, ms=7, zorder=5)
axa.annotate("θ = 67.7°", (DX, MB["theta"]), xytext=(-14.2, 70.4), fontsize=8.4, color=RED,
             arrowprops=dict(arrowstyle="-", color=RED, lw=0.8))
axa.axvline(-9.28, color=GREY, ls=":", lw=1.0)
axa.annotate("越过 65°\nΔx ≈ −9.4 mm", (-9.4, 65.0), xytext=(-21.5, 62.2), fontsize=7.4, color=GREY,
             ha="left", arrowprops=dict(arrowstyle="->", color=GREY, lw=0.8,
                                        connectionstyle="arc3,rad=0.18"))
axa.set_xlabel("目标相对光轴的横移 Δx (mm)", fontsize=8.4)
axa.set_ylabel("固定镜头的实际 θ (°)", fontsize=8.4)
axa.set_title("(a) 镜头不动：θ 随目标横移单调恶化", fontsize=9.2, pad=6)
axa.set_xlim(-25, 1); axa.set_ylim(58.5, 72.0)
axa.tick_params(labelsize=7.4); axa.grid(alpha=0.2)

axb = fig.add_subplot(gs[0, 1])
cols = {"0": "#2e7d5b", "-8": "#b45309", "-16": "#a83232", "-24": "#6b21a8"}
for k in ("0", "-8", "-16", "-24"):
    c = curves[k]
    axb.plot(c["L"], c["V"], color=cols[k], lw=2.0,
             label="Δx = %s mm，θ = %.1f°" % (k, c["theta"]))
axb.axhline(0.9, color="#374151", ls="--", lw=1.0)
axb.text(1.0, 0.925, "可用阈值 0.9", fontsize=7.4, color="#374151")
axb.annotate("拉满 44 mm 仍为 0", (43.0, 0.004), xytext=(15.0, 0.235), fontsize=7.6, color=RED,
             ha="center", arrowprops=dict(arrowstyle="->", color=RED, lw=1.0,
                                          connectionstyle="arc3,rad=0.22"))
axb.annotate("32 mm 后饱和于 0.571", (36, 0.576), xytext=(6.0, 0.74), fontsize=7.9, color="#b45309",
             arrowprops=dict(arrowstyle="->", color="#b45309", lw=0.9,
                             connectionstyle="arc3,rad=-0.15"))
axb.set_xlabel("牵拉量 L (mm)", fontsize=8.4)
axb.set_ylabel("可用可见率 V", fontsize=8.4)
axb.set_title("(b) 同一固定镜头：V 随牵拉量饱和或恒为 0", fontsize=9.2, pad=6)
axb.set_xlim(-1, 46); axb.set_ylim(-0.03, 1.09)
handles = [plt.Line2D([], [], color=cols[k], lw=2.0,
                      label="Δx = %s mm，θ = %.1f°" % (k, curves[k]["theta"]))
           for k in ("0", "-8", "-16", "-24")]
fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, fontsize=7.6,
           bbox_to_anchor=(0.5, 0.085), handlelength=2.2, columnspacing=2.2)
axb.tick_params(labelsize=7.4); axb.grid(alpha=0.2)

axc = fig.add_subplot(gs[0, 2])
DXS = list(range(0, -25, -4)); ELS = list(range(15, 86, 5))
G = np.zeros((len(ELS), len(DXS)))
for i, el in enumerate(ELS):
    for j, dx in enumerate(DXS):
        rc = ROI0 + np.array([dx, 0.0, 0.0]); roi = m.roi_patch(rc, 6.5, 7)
        best = 0.0
        for r in (45, 60, 75, 90, 105):
            v = m.usable_at(P32, rc, roi, el, 0, r)
            if m.camera_feasible(P32, v["camera"])["rcm_ok"]:
                best = max(best, v["usable"])
        G[i, j] = best
im = axc.imshow(G, origin="lower", aspect="auto", cmap="YlGnBu", vmin=0, vmax=1,
                extent=[DXS[-1] - 2, DXS[0] + 2, ELS[0] - 2.5, ELS[-1] + 2.5])
axc.contour(np.array(DXS), np.array(ELS), G, levels=[0.9], colors=["#a83232"], linewidths=1.6)
axc.axvline(DX, color=INK, ls=":", lw=1.0)
axc.annotate("图 1(b) 工况", (DX, 52.0), xytext=(-6.0, 78.0), fontsize=7.2, color=INK, ha="left",
             arrowprops=dict(arrowstyle="->", color=INK, lw=0.8))
axc.set_xlabel("目标横移 Δx (mm)", fontsize=8.4)
axc.set_ylabel("镜头仰角 el (°)", fontsize=8.4)
axc.set_title("(c) 允许重瞄时的可行仰角窗口（L = 32 mm）", fontsize=9.2, pad=6)
axc.tick_params(labelsize=7.4)
cb = fig.colorbar(im, ax=axc, pad=0.025); cb.set_label("可达的 V", fontsize=7.6); cb.ax.tick_params(labelsize=6.8)

fig.text(0.5, 0.945, "图 2  什么姿态下“多拉也没用”：θ 越过 65° 后，牵拉只能买遮挡",
         ha="center", fontsize=11.6, fontweight="bold")
fig.text(0.5, 0.028,
         "曲线由 sim/feasibility_sim.py 逐点算出（sim/results/_fig15_data.json）。"
         "这里的 θ 是固定镜头对新目标的实际视线夹角，不是 90° − el。",
         ha="center", fontsize=7.9, color="#374151")
fig.savefig(os.path.join(TMPD, "fig02_pose_schematic.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)

# ------------------------------------------------- rotating GIF of case (b)
try:
    from matplotlib.animation import FuncAnimation, PillowWriter
    fig = plt.figure(figsize=(7.0, 5.4))
    ax = fig.add_subplot(111, projection="3d")
    def frame(k):
        ax.clear()
        draw_3d(ax, P32, RB, C_NOM, AIM_NOM,
                "(b) 只牵拉、镜头不动", False, "32", (18, -120 + 360.0 * k / 40))
        return []
    anim = FuncAnimation(fig, frame, frames=40, interval=140, blit=False)
    anim.save(os.path.join(TMPD, "fig01b_pose_rotate.gif"), writer=PillowWriter(fps=8))
    plt.close(fig)
    print("gif ok")
except Exception as exc:
    print("gif skipped:", exc)

for _n in ("fig01_pose_3d.png", "fig02_pose_schematic.png"):
    _src = os.path.join(TMPD, _n); _dst = os.path.join(FIGD, _n)
    try:
        os.replace(_src, _dst)
    except OSError:
        _alt = _dst.replace(".png", "_v2.png")
        shutil.copyfile(_src, _alt)
        print("locked, wrote", _alt)
print("done")
