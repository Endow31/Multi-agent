# -*- coding: utf-8 -*-
"""v4 Fig 1: rigid-scope pose, success vs failure, and theta."""
import importlib.util, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
FIGD = os.path.join(ROOT, "figures")
plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["savefig.dpi"] = 210

def load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

rs = load("rs", os.path.join(HERE, "rigid_scope.py"))
fs = load("fs", os.path.join(HERE, "feasibility_sim.py"))
e33 = load("e33", os.path.join(HERE, "exp_rigid_feasibility.py"))
mesh = e33.mesh
PORT = np.array([85.0, -20.0, 90.0])
NAVY, ORANGE, RED, GREEN, GREY, INK = "#28618f", "#d97706", "#a83232", "#2e7d5b", "#6b7280", "#111827"
TEAL = "#0f766e"

def cyl(ax, p0, p1, r, color, alpha=1.0, n=16):
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float)
    v = p1 - p0; L = float(np.linalg.norm(v))
    if L < 1e-9: return
    z = v / L
    a = np.array([1.0, 0, 0]) if abs(z[0]) < 0.9 else np.array([0, 1.0, 0])
    x = np.cross(z, a); x /= np.linalg.norm(x); y = np.cross(z, x)
    t = np.linspace(0, 2*np.pi, n); u = np.linspace(0, 1, 2)
    T, U = np.meshgrid(t, u)
    X = p0[0] + v[0]*U + r*(np.cos(T)*x[0] + np.sin(T)*y[0])
    Y = p0[1] + v[1]*U + r*(np.cos(T)*x[1] + np.sin(T)*y[1])
    Z = p0[2] + v[2]*U + r*(np.cos(T)*x[2] + np.sin(T)*y[2])
    ax.plot_surface(X, Y, Z, color=color, alpha=alpha, linewidth=0, shade=True,
                    antialiased=True, rcount=2, ccount=n)

def cone(ax, C, axis, dist, half, color=NAVY, alpha=0.08):
    a = np.array([0, 1.0, 0]) if abs(axis[1]) < 0.9 else np.array([1.0, 0, 0])
    a = np.cross(axis, a); a /= np.linalg.norm(a); b = np.cross(axis, a)
    t = np.linspace(0, 2*np.pi, 40); S, T = np.meshgrid(np.linspace(0, 1, 2), t)
    R = dist*S*np.tan(np.deg2rad(half))
    X = C[0] + (dist*S)*axis[0] + R*(np.cos(T)*a[0] + np.sin(T)*b[0])
    Y = C[1] + (dist*S)*axis[1] + R*(np.cos(T)*a[1] + np.sin(T)*b[1])
    Z = C[2] + (dist*S)*axis[2] + R*(np.cos(T)*a[2] + np.sin(T)*b[2])
    ax.plot_surface(X, Y, Z, color=color, alpha=alpha, linewidth=0, shade=False, rcount=2, ccount=40)
def draw(ax, P, R, delta, tag, ok, L, dx):
    pos, nrm, t, n = R["pos"], R["nrm"], R["t"], R["n"]
    tip, roll, v = R["tip"], R["roll"], R["v"]
    Q = P.reshape(fs.NX, fs.NY, 3)
    ax.plot_surface(Q[:, :, 0], Q[:, :, 1], Q[:, :, 2], color="#dfb64a", alpha=0.38,
                    linewidth=0.12, edgecolor="#b08a2e", rstride=1, cstride=1, shade=True)
    ax.plot([0, 56, 56, 0, 0], [-28, -28, 28, 28, -28], [-1.4]*5,
            color="#9c8f7d", lw=1.0, alpha=0.9)
    ax.plot([0, 56], [-28, 28], [34, 34], color="#8d8375", lw=1.0, ls=(0, (5, 3)), alpha=0.8)
    ax.scatter([PORT[0]], [PORT[1]], [PORT[2]], marker="s", s=44, color=TEAL, zorder=25)
    cyl(ax, PORT, tip, 1.5, NAVY, 0.95)
    ax.scatter([tip[0]], [tip[1]], [tip[2]], color=INK, s=28, zorder=25)
    axis = rs.RigidScope(PORT, delta, roll).geometry(tip)["axis"]
    ax.plot([tip[0], tip[0]+42*axis[0]], [tip[1], tip[1]+42*axis[1]],
            [tip[2], tip[2]+42*axis[2]], color=RED, lw=1.7, zorder=18)
    cone(ax, tip, axis, 40, 37.5)
    ax.scatter(pos[:, 0], pos[:, 1], pos[:, 2], c=("#2e7d5b" if ok else "#9aa1aa"),
               s=9, depthshade=False, zorder=20)
    ax.plot([t[0], t[0]+20*n[0]], [t[1], t[1]+20*n[1]], [t[2], t[2]+20*n[2]],
            color=INK, lw=1.4, ls="-.", zorder=18)
    ax.plot([tip[0], t[0]], [tip[1], t[1]], [tip[2], t[2]], color=RED, lw=1.2, ls=":", zorder=18)
    ax.scatter([t[0]], [t[1]], [t[2]], marker="*", s=130, color=RED, depthshade=False, zorder=24)
    gp = P[fs.GRASP]
    cyl(ax, fs.RET_PIVOT, gp, 1.2, ORANGE, 0.9)
    ax.scatter([gp[0]], [gp[1]], [gp[2]], color=ORANGE, s=24, depthshade=False, zorder=22)
    ax.text2D(0.012, 0.975, tag, transform=ax.transAxes, fontsize=8.2, fontweight="bold",
              va="top", ha="left", color=(GREEN if ok else RED),
              bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.9))
    ax.text2D(0.012, 0.845, "L=%d  dx=%d  delta=%.0f\nV=%.0f%%  theta=%.0f deg"
              % (L, dx, delta, 100*v["usable"], v["theta"]), transform=ax.transAxes,
              fontsize=7.0, va="top", ha="left", color="#374151",
              bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.85))
    ax.set_xlim(0, 85); ax.set_ylim(-45, 55); ax.set_zlim(-2, 72)
    ax.set_box_aspect((85, 100, 74)); ax.view_init(elev=22, azim=-62)
    ax.set_xlabel("x (mm)", fontsize=6.0, labelpad=-8)
    ax.set_ylabel("y (mm)", fontsize=6.0, labelpad=-8)
    ax.set_zlabel("z (mm)", fontsize=6.0, labelpad=-9)
    ax.tick_params(labelsize=5.0, pad=-3); ax.grid(alpha=0.06)

def pick(P, dx, delta, kappa=1.0):
    pos, nrm, t, n = e33.state_geometry(P, dx, kappa)
    vhat = rs.unit(t - PORT)
    best = None
    for d in e33.dirs_within(vhat, half_deg=max(delta, 1.0)):
        C = e33.tip_for_dir(PORT, t, d, delta)
        if not e33.valid_tip(PORT, C, P[fs.TRIS]):
            continue
        roll = e33.roll_for_axis(rs.unit(C - PORT), delta, rs.unit(t - C))
        sc = rs.RigidScope(PORT, delta, roll)
        v = sc.evaluate(C, pos, nrm, occluder=P[fs.TRIS])
        key = (v["usable"], v["fov"], -abs(v["theta"] - 45))
        if best is None or key > best[0]:
            best = (key, C, roll, v, pos, nrm, t, n)
    if best is None:
        return None
    _, C, roll, v, pos, nrm, t, n = best
    return dict(tip=C, roll=roll, v=v, pos=pos, nrm=nrm, t=t, n=n)
def main():
    P24, P40 = mesh(24), mesh(40)
    A = pick(P24, 0, 30.0, 1.0)
    B = pick(P40, -16, 30.0, 1.0)
    fig = plt.figure(figsize=(12.8, 9.2))
    gs = fig.add_gridspec(2, 2, hspace=0.12, wspace=0.06,
                          left=0.02, right=0.98, top=0.885, bottom=0.05)
    for k, (tag, P, dx, R, L) in enumerate([
            ("(a) L=24, dx=0: 30-deg rigid scope reaches the ROI", P24, 0, A, 24),
            ("(b) L=40, dx=-16: same port, same scope, V=0", P40, -16, B, 40)]):
        ax = fig.add_subplot(gs[0, k], projection="3d")
        if R is None:
            pos, nrm, t, n = e33.state_geometry(P, dx, 1.0)
            R = dict(tip=t + 40*n, roll=0.0, pos=pos, nrm=nrm, t=t, n=n,
                     v=dict(usable=0.0, theta=120.0))
        draw(ax, P, R, 30.0, tag, R["v"]["usable"] >= 0.9, L, dx)
    ax = fig.add_subplot(gs[1, 0], projection="3d")
    pos, nrm, t, n = e33.state_geometry(P40, -16, 1.0)
    R = dict(tip=t + 40*n, roll=0.0, pos=pos, nrm=nrm, t=t, n=n, v=dict(usable=0.0, theta=120.0))
    draw(ax, P40, R, 30.0, "(c) same tip/shaft: delta sets the optical axis", 0.0, 40, -16)
    u = rs.unit(R["tip"] - PORT)
    for delta, col in ((0.0, GREY), (30.0, NAVY), (70.0, "#b45309")):
        roll = e33.roll_for_axis(u, delta, n)
        axis = rs.RigidScope(PORT, delta, roll).geometry(R["tip"])["axis"]
        ax.plot([R["tip"][0], R["tip"][0]+36*axis[0]], [R["tip"][1], R["tip"][1]+36*axis[1]],
                [R["tip"][2], R["tip"][2]+36*axis[2]], color=col, lw=2.2,
                label="delta=%.0f" % delta)
    ax.legend(loc="upper right", fontsize=6.2, frameon=False)
    axs = fig.add_subplot(gs[1, 1])
    Q = P24.reshape(fs.NX, fs.NY, 3); prof = Q[:, fs.NY//2, :]
    axs.fill_between(prof[:, 0], prof[:, 2], -8, color="#f3ecdb", zorder=0)
    axs.plot(prof[:, 0], prof[:, 2], color="#a98b2f", lw=2.0, zorder=2)
    axs.plot([0, 60], [-0.6, -0.6], color="#8d6e63", lw=2.0, zorder=1)
    axs.plot([38, 38], [-0.6, 30], color=INK, lw=1.2, ls="-.", zorder=3)
    if A is not None:
        tA = A["t"]
        axs.plot([PORT[0], tA[0]], [PORT[2], tA[2]], color=TEAL, lw=1.5, ls="--", zorder=4)
        axs.text(28, 66, "port-to-target line", fontsize=6.8, color=TEAL)
    axs.scatter([t[0]], [t[2]], marker="*", s=140, color=RED, zorder=8)
    axs.annotate("theta = line of sight vs. normal\n(not shaft elevation)",
                 (t[0], t[2]), xytext=(2, 6), fontsize=7.0, color=RED,
                 arrowprops=dict(arrowstyle="->", color=RED, lw=0.9))
    axs.set_xlim(-2, 70); axs.set_ylim(-6, 74)
    axs.set_aspect("equal", adjustable="box")
    axs.set_xlabel("x (mm)", fontsize=7.2); axs.set_ylabel("z (mm)", fontsize=7.2)
    axs.tick_params(labelsize=6.2); axs.grid(alpha=0.12)
    axs.set_title("(d) x-z section: port on the abdominal wall at z=90", fontsize=8.6, pad=4)
    fig.text(0.5, 0.945, "Figure 1  Rigid scope: port -> shaft -> fixed bevel -> optical cone -> ROI",
             ha="center", fontsize=11.6, fontweight="bold")
    fig.text(0.5, 0.912, "Blue shaft = rigid scope; red = optical axis; blue cone = 37.5 deg half FOV; "
             "black dash-dot = ROI normal; orange = retraction arm.", ha="center", fontsize=7.4, color="#374151")
    fig.savefig(os.path.join(FIGD, "fig17_rigid_pose.png"), bbox_inches="tight", facecolor="white")
    print("wrote figures/fig17_rigid_pose.png")

if __name__ == "__main__":
    main()
