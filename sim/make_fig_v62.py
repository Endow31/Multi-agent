# -*- coding: utf-8 -*-
"""v6.2 evidence figures. Numbers drawn are tagged into PNG metadata and
mirrored to figures/<name>.figdata.json for qa_report_v62."""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, Circle, Wedge, Rectangle

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "sim"))
ROOT = os.path.dirname(HERE)
RES = os.path.join(ROOT, "sim", "results")
import figstyle_v4 as F
import scene_v62 as s62
import tissue_3d_v62 as tis
import controller_v62 as ctrl
import protocol_v62 as P

FIG = os.path.join(ROOT, "figures")


def load(n):
    with open(os.path.join(RES, n), encoding="utf-8") as fh:
        return json.load(fh)


def emit(name, fig=None, bbox="tight"):
    payload = json.dumps(F._META, sort_keys=True, ensure_ascii=False)
    path = os.path.join(FIG, name)
    if fig is not None:
        fig.savefig(path, metadata={"figdata": payload}, bbox_inches=bbox,
                    facecolor="white", dpi=210)
    import PIL.Image as _Im
    got = _Im.open(path).info.get("figdata")
    if got != payload:
        raise RuntimeError("figdata metadata missing in %s" % name)
    with open(path + ".figdata.json", "w", encoding="utf-8") as fh:
        fh.write(payload)
    print("wrote", name)
    return path


def reset_meta():
    """Each figure must carry only the numbers it actually drew."""
    F._META.clear()


def _ang(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    c = np.clip(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)), -1, 1)
    return float(np.degrees(np.arccos(c)))


# ============================================================ fig31 geometry
def fig_geometry():
    reset_meta()
    s62.set_kappa(1.0); s62.DELTA = 30.0; P.set_lesion([0.0, 0.0])
    port = P.trial_port("U_mid")
    g = tis.model().node_at(72.0, 0.0)
    x0, e0 = ctrl.initial_scope(port, g)
    x = ctrl.project(x0); x[0] = 72.0
    e = ctrl.evaluate(port, g, x)
    st = e["strain"]
    P3 = st.P.reshape(tis.model().nx, tis.model().ny, 3)
    T = np.asarray(e["target"], float); nO = np.asarray(e["normal"], float)
    C = np.asarray(e["tip"], float); u = np.asarray(e["shaft"], float)
    n = np.asarray(e["axis"], float)
    beta = float(e["beta"]); theta = float(e["theta"])
    delta = _ang(u, n)
    depth = float(e["depth"]); V = float(e["V"]); alpha = _ang(n, T - C)
    F.tag("fig", "fig31_v62_geometry"); F.tag("beta", round(beta, 2))
    F.tag("delta", round(delta, 2)); F.tag("theta", round(theta, 2))
    F.tag("alpha", round(alpha, 2)); F.tag("depth", round(depth, 2))
    F.tag("V", round(V, 4)); F.tag("psi", 72.0); F.tag("rho", 16.0)

    fig = plt.figure(figsize=(15.2, 8.4))
    ax = fig.add_subplot(1, 2, 1, projection="3d")
    X, Y, Z = P3[:, :, 0], P3[:, :, 1], P3[:, :, 2]
    ax.plot_surface(X, Y, Z, color=F.GOLD, alpha=0.42, edgecolor="#8a6520",
                    linewidth=0.25, rstride=2, cstride=2, shade=True)
    ax.plot(P3[0, :, 0], P3[0, :, 1], P3[0, :, 2], color="#5b3b00", lw=3.0)
    ax.plot(P3[-1, :, 0], P3[-1, :, 1], P3[-1, :, 2], color="#7a4a12", lw=1.6)
    ax.scatter(T[0], T[1], T[2], marker="*", s=260, color=F.RED,
               edgecolors="white", linewidths=0.8, depthshade=False)
    ax.quiver(T[0], T[1], T[2], 22 * nO[0], 22 * nO[1], 22 * nO[2],
              color=F.INK, lw=1.8, arrow_length_ratio=0.25)
    F.txt3(ax, T[0] + 24 * nO[0], T[1] + 24 * nO[1], T[2] + 24 * nO[2],
           "n_O", size=9, weight="bold")
    ax.plot([port[0], C[0]], [port[1], C[1]], [port[2], C[2]],
            color=F.NAVY, lw=3.4, solid_capstyle="round")
    ax.quiver(C[0], C[1], C[2], 40 * n[0], 40 * n[1], 40 * n[2],
              color=F.RED, lw=2.2, arrow_length_ratio=0.22)
    F.cone(ax, C, n, 62, s62.FOV_HALF, color=F.NAVY, alpha=0.09)
    ax.scatter(*port, marker="s", s=52, color=F.TEAL, depthshade=False)
    ax.scatter(*C, marker="o", s=34, color=F.INK, depthshade=False)
    F.txt3(ax, port[0] - 6, port[1] + 4, port[2] + 6, "P (RCM)", size=8,
           color=F.TEAL, weight="bold")
    F.txt3(ax, C[0] - 4, C[1] + 3, C[2] - 6, "C", size=8, weight="bold")
    G = np.asarray(st.P[int(g)], float); PR = np.asarray(s62.P_R, float)
    ax.plot([PR[0], G[0]], [PR[1], G[1]], [PR[2], G[2]], color=F.ORANGE, lw=2.6)
    ax.scatter(*G, marker="o", s=30, facecolor="white", edgecolor=F.ORANGE,
               linewidths=1.4, depthshade=False)
    F.txt3(ax, G[0] + 2, G[1] + 2, G[2] + 4, "G", size=8, color=F.ORANGE, weight="bold")
    F.style3d(ax, (-12, 238), (-70, 78), (-18, 118), (2.1, 1.1, 0.95),
              elev=26, azim=-70)
    ax.set_title("(a) 平进硬镜 + 30° 向下斜视的真实 3D 位姿",
                 fontproperties=F.FONT_B, fontsize=11, pad=6)

    ax2 = fig.add_subplot(1, 2, 2)
    ax2.annotate("", xy=(C[0], C[1]), xytext=(port[0], port[1]),
                 arrowprops=dict(arrowstyle="-|>", color=F.NAVY, lw=3.0))
    ax2.annotate("", xy=(C[0] + 55 * n[0], C[1] + 55 * n[1]), xytext=(C[0], C[1]),
                 arrowprops=dict(arrowstyle="-|>", color=F.RED, lw=2.2))
    ax2.annotate("", xy=(T[0], T[1]), xytext=(C[0], C[1]),
                 arrowprops=dict(arrowstyle="-", color="#9ca3af", lw=1.0, ls=":"))
    ax2.scatter([C[0]], [C[1]], s=60, color=F.INK, zorder=5)
    ax2.scatter([T[0]], [T[1]], marker="*", s=260, color=F.RED,
                edgecolors="white", zorder=6)
    F.txt(ax2, C[0] + 9, C[1] + 9, "C (镜尖)", size=8.6, weight="bold", ha="left", va="bottom")
    F.txt(ax2, T[0] - 9, T[1] - 11, "O (目标)", size=8.6, color=F.RED, weight="bold", ha="right", va="top")
    # The TRUE shaft-to-axis angle is a 3-D angle (delta=30 deg by
    # construction).  Its plan-view projection is smaller, so drawing an arc
    # from the projected directions would mislabel it.  Show the true value and
    # annotate the shaft/axis pair instead of an arc that cannot represent it.
    F.txt(ax2, 16, 8,
          "delta=%.1f deg\n(镜杆→光轴真实三维夹角)" % delta,
          size=8.2, color=F.RED, weight="bold", ha="left", va="center",
          bbox=dict(boxstyle="round,pad=0.20", fc="white", ec=F.RED, lw=0.6,
                    alpha=0.95))
    ax2.annotate("", xy=(C[0], C[1]), xytext=(T[0], T[1]),
                 arrowprops=dict(arrowstyle="-|>", color=F.GREEN, lw=1.6, ls="--"))
    a_tgt = np.degrees(np.arctan2(T[1] - C[1], T[0] - C[0]))
    a2 = np.degrees(np.arctan2(n[1], n[0]))
    lo2, hi2 = sorted([a2, a_tgt])
    ax2.add_patch(Arc((C[0], C[1]), 118, 118, theta1=lo2, theta2=hi2,
                      color=F.GREEN, lw=1.6))
    F.txt(ax2, 16, 52,
          "alpha=%.1f deg" % alpha, size=8.4, color=F.GREEN, weight="bold",
          ha="left", va="center",
          bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.9))
    ax2.set_aspect("equal"); ax2.grid(alpha=0.15)
    ax2.set_xlabel("x (mm)", fontproperties=F.FONT)
    ax2.set_ylabel("y (mm)", fontproperties=F.FONT)
    ax2.set_title("(b) 俯视：beta=%.1f deg 镜杆仰角，delta=%.1f deg 真实下俯"
                  % (beta, delta), fontproperties=F.FONT_B, fontsize=11, pad=8)
    ax2.set_xlim(14, 250)
    ax2.set_ylim(-70, 40)
    fig.suptitle("Fig 31  v6.2 rigid-scope geometry: beta = shaft elevation, "
                 "delta = true down-bevel, theta = axis-to-normal angle",
                 fontproperties=F.FONT_B, fontsize=12.2, y=0.975)
    fig.text(0.5, 0.928,
             "psi=72, rho=16, U_mid, 30-deg scope; V=%.3f, standoff %.1f mm, "
             "theta=%.1f deg -- all angles are true vector angles, never supplements"
             % (V, depth, theta), ha="center", fontsize=9, color="#374151",
             fontproperties=F.FONT)
    fig.subplots_adjust(left=0.03, right=0.985, top=0.885, bottom=0.07, wspace=0.16)
    emit("fig31_v62_geometry.png", fig)
    plt.close(fig)


# ========================================================= fig32 coupling
def fig_coupling():
    reset_meta()
    port = P.trial_port("U_mid"); g = tis.model().node_at(72.0, 0.0)
    rows = []
    for kappa in (0.0, 1.0):
        P.set_lesion([0.0, 0.0]); s62.set_kappa(kappa)
        x0, e0 = ctrl.initial_scope(port, g)
        for psi in np.arange(0.0, 151.0, 5.0):
            x = ctrl.project(x0); x[0] = float(psi)
            e = ctrl.evaluate(port, g, x)
            rows.append(dict(kappa=kappa, psi=float(psi), drag=float(e["disp"]),
                             tilt=float(e["tilt"]), nz=float(e["normal"][2]),
                             V=float(e["V"]), F=float(e["F_r"])))
    F.tag("fig", "fig32_v62_coupling")
    fig, axs = plt.subplots(1, 3, figsize=(15.4, 4.6))
    for kappa, col, lab in ((0.0, F.GREY, "kappa=0 fixed deep bed"),
                            (1.0, F.ORANGE, "kappa=1 elastic fascia")):
        r = [q for q in rows if q["kappa"] == kappa]; ps = [q["psi"] for q in r]
        axs[0].plot(ps, [q["drag"] for q in r], color=col, lw=2.0, label=lab)
        axs[1].plot(ps, [q["tilt"] for q in r], color=col, lw=2.0, label=lab)
        axs[2].plot(ps, [q["V"] for q in r], color=col, lw=2.0, label=lab)
    k1 = [q for q in rows if q["kappa"] == 1.0]
    drag_max = max(q["drag"] for q in k1); tilt_max = max(q["tilt"] for q in k1)
    nz_min = min(q["nz"] for q in k1)
    psi_at_max = [q["psi"] for q in k1 if q["drag"] == drag_max][0]
    F.tag("drag_max", round(drag_max, 2)); F.tag("tilt_max", round(tilt_max, 2))
    F.tag("nz_min", round(nz_min, 4)); F.tag("psi_at_max", psi_at_max)
    F.tag("drag_at_75", round(next(q["drag"] for q in k1 if q["psi"] == 75.0), 2))
    F.tag("V_at_20", round(next(q["V"] for q in k1 if q["psi"] == 20.0), 4))
    axs[0].set_ylabel("target drag |dO| (mm)")
    axs[1].set_ylabel("target normal tilt (deg)")
    axs[2].set_ylabel("total observability V")
    for ax, t in zip(axs, ("(a) self-induced drag grows with psi",
                           "(b) normal tilt stays upward-facing",
                           "(c) over-retraction reduces V")):
        ax.set_xlabel("fold angle psi (deg)"); ax.grid(alpha=0.2)
        ax.set_title(t, fontproperties=F.FONT_B, fontsize=10)
        ax.legend(prop=F.FONT, fontsize=8)
    axs[0].annotate("kappa=1 peaks at psi=%.0f deg, %.1f mm" % (psi_at_max, drag_max),
                    xy=(psi_at_max, drag_max),
                    xytext=(psi_at_max - 78, drag_max - 7),
                    fontsize=8, color=F.ORANGE, fontproperties=F.FONT_B,
                    arrowprops=dict(arrowstyle="->", color=F.ORANGE, lw=1.0))
    axs[2].axhline(0.90, color=F.RED, ls="--", lw=1.0)
    F.txt(axs[2], 2, 0.915, "V* = 0.90", size=8, color=F.RED)
    fig.suptitle("Fig 32  v6.2 fascia coupling: kappa=0 / kappa=1 is a clean "
                 "matched pair (same geometry, only stiffness ratio changes)",
                 fontproperties=F.FONT_B, fontsize=11.0, y=0.985)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    emit("fig32_v62_coupling.png", fig)
    plt.close(fig)


# ========================================================= fig33 methods
def fig_methods():
    reset_meta()
    d = load("e62_v62_compare.json"); ms = d["methods"]
    order = ["B_fixed", "B_fixed_off", "B_cam_only", "B_serial", "C_no_roll",
             "C_pareto"]
    col = [F.GREY, "#9ca3af", F.NAVY, F.RED, "#7c9cbf", F.GREEN]
    succ = [100.0 * np.mean([r["hard"] for r in ms[m]]) for m in order]
    Fv = [np.mean([r["F_peak"] for r in ms[m]]) for m in order]
    Lv = [np.mean([r["L_trocar"] for r in ms[m]]) for m in order]
    for m, s, f, l in zip(order, succ, Fv, Lv):
        F.tag("succ_" + m, round(s, 2)); F.tag("F_" + m, round(f, 4))
        F.tag("L_" + m, round(l, 4))
    F.tag("fig", "fig33_v62_methods"); F.tag("n", len(ms["C_pareto"]))
    fig, axs = plt.subplots(1, 3, figsize=(15.4, 4.6)); xs = np.arange(len(order))
    axs[0].bar(xs, succ, color=col, width=0.68)
    for x, v in zip(xs, succ):
        axs[0].text(x, v + 2.0, "%.0f%%" % v, ha="center", fontsize=8.5,
                    fontproperties=F.FONT_B)
    axs[0].set_ylim(0, 115); axs[0].set_ylabel("task success (%)")
    axs[1].bar(xs, Fv, color=col, width=0.68)
    for x, v in zip(xs, Fv):
        axs[1].text(x, v + 0.012, "%.3f" % v, ha="center", fontsize=8.5,
                    fontproperties=F.FONT_B)
    axs[1].set_ylabel("peak grasp force F_r (N)")
    axs[2].bar(xs, Lv, color=col, width=0.68)
    for x, v in zip(xs, Lv):
        axs[2].text(x, v + 0.2, "%.1f" % v, ha="center", fontsize=8.5,
                    fontproperties=F.FONT_B)
    axs[2].set_ylabel("trocar load L_trocar")
    for ax, t in zip(axs, ("(a) 10 lesions x 4 ports", "(b) peak tissue force",
                           "(c) trocar load")):
        ax.set_xticks(xs); ax.set_xticklabels(order, rotation=32, ha="right",
                                              fontproperties=F.FONT, fontsize=7.2)
        ax.grid(axis="y", alpha=0.2)
        ax.set_title(t, fontproperties=F.FONT_B, fontsize=10)
    fig.suptitle("Fig 33  v6.2 baselines (kappa=1, 30-deg scope, 40 trials/method)",
                 fontproperties=F.FONT_B, fontsize=11.2, y=0.985)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    emit("fig33_v62_methods.png", fig)
    plt.close(fig)


# ========================================================= fig34 tradeoff
def fig_tradeoff():
    reset_meta()
    d = load("e62_v62_tradeoff.json"); s0 = d["scenes"]["s0"]
    sweep = [r for r in s0["psi_sweep"] if r.get("valid")]
    F.tag("fig", "fig34_v62_tradeoff")
    best = min(sweep, key=lambda r: r["cost"])
    F.tag("u_min_psi", best["psi"]); F.tag("u_min_cost", round(best["cost"], 3))
    front = s0["frontier"]
    F.tag("frontier_n", sum(1 for p in front if p["feasible"] and not p["dominated"]))
    fig, axs = plt.subplots(1, 2, figsize=(12.6, 4.7))
    ps = [r["psi"] for r in sweep]
    axs[0].plot(ps, [r["cost"] for r in sweep], color=F.NAVY, lw=2.2, marker="o", ms=3)
    axs[0].scatter([best["psi"]], [best["cost"]], s=110, color=F.RED, zorder=5,
                   edgecolors="white")
    axs[0].annotate("U-min psi=%.0f, cost %.2f" % (best["psi"], best["cost"]),
                    xy=(best["psi"], best["cost"]),
                    xytext=(best["psi"] + 22, best["cost"] + 4.5),
                    fontsize=8.5, color=F.RED, fontproperties=F.FONT_B,
                    arrowprops=dict(arrowstyle="->", color=F.RED, lw=1.0))
    axs[0].set_xlabel("fold angle psi (deg)"); axs[0].set_ylabel("scalar total cost")
    axs[0].set_title("(a) too little leaves occlusion; too much drags", 
                     fontproperties=F.FONT_B, fontsize=10)
    axs[0].grid(alpha=0.2)
    feas = [p for p in front if p["feasible"]]
    for p in feas:
        axs[1].scatter(p["F"], p["L_trocar"], s=70,
                       color=(F.RED if p["dominated"] else F.GREEN),
                       edgecolors="white", zorder=4)
    ser = s0["baselines"]["serial"]
    axs[1].scatter([ser["F_peak"]], [ser["L_trocar"]], marker="X", s=150,
                   color="#7f1d1d", zorder=5)
    axs[1].annotate("B_serial\n(%.2f N, L=%.1f)" % (ser["F_peak"], ser["L_trocar"]),
                    xy=(ser["F_peak"], ser["L_trocar"]), xycoords="data",
                    xytext=(0.97, 0.72), textcoords="axes fraction",
                    ha="right", va="center", fontsize=8.0, color="#7f1d1d",
                    fontproperties=F.FONT_B,
                    arrowprops=dict(arrowstyle="-", color="#7f1d1d", lw=0.9,
                                    shrinkA=2, shrinkB=4), zorder=7)
    axs[1].set_xlabel("peak grasp force F_r (N)")
    axs[1].set_ylabel("trocar load L_trocar")
    axs[1].set_title("(b) weight-sweep (F, L) front (green = non-dominated)",
                     fontproperties=F.FONT_B, fontsize=9.4)
    axs[1].grid(alpha=0.2)
    fig.suptitle("Fig 34  U-shaped trade-off and dual-arm Pareto front "
                 "(U_mid, kappa=1, 30-deg, lesion 0,0)",
                 fontproperties=F.FONT_B, fontsize=11.0, y=0.985)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    emit("fig34_v62_tradeoff.png", fig)
    plt.close(fig)


# ========================================================= fig35 grasp
def fig_grasp():
    reset_meta()
    d = load("e62_v62_grasp.json")
    tags = ["near", "mid", "far", "slow", "near_2d"]
    lab = ["near (x=72)", "mid (x=58)", "far (x=40)", "slow-layer", "2D-locked"]
    col = [F.RED, F.ORANGE, F.NAVY, F.GREEN, F.GREY]
    Fv = [np.mean([s["rows"][t]["F_fold"] for s in d["scenes"].values()]) for t in tags]
    Ev = [np.mean([s["rows"][t]["eps_fold"] for s in d["scenes"].values()]) for t in tags]
    Fsd = [np.std([s["rows"][t]["F_fold"] for s in d["scenes"].values()]) for t in tags]
    for t, f, e in zip(tags, Fv, Ev):
        F.tag("F_" + t, round(f, 4)); F.tag("eps_" + t, round(e, 4))
    F.tag("fig", "fig35_v62_grasp"); F.tag("n", len(d["scenes"]))
    fig, axs = plt.subplots(1, 2, figsize=(14.0, 6.125)); xs = np.arange(len(tags))
    axs[0].bar(xs, Fv, yerr=Fsd, color=col, width=0.66, capsize=4)
    for x, v in zip(xs, Fv):
        axs[0].text(x, v + 0.025, "%.3f N" % v, ha="center", fontsize=9,
                    fontproperties=F.FONT_B)
    axs[0].set_xticks(xs); axs[0].set_xticklabels(lab, fontproperties=F.FONT, fontsize=8.5)
    axs[0].set_ylim(0, max(Fv) * 1.34)
    axs[0].set_ylabel("grasp force at psi=75 (N)"); axs[0].grid(axis="y", alpha=0.2)
    axs[0].set_title("(a) lever: near 0.58 N vs far 0.26 N; slow layer 0.30 N",
                     fontproperties=F.FONT_B, fontsize=9.4)
    axs[1].bar(xs, Ev, color=col, width=0.66)
    for x, v in zip(xs, Ev):
        axs[1].text(x, v + 0.004, "%.3f" % v, ha="center", fontsize=9,
                    fontproperties=F.FONT_B)
    axs[1].set_xticks(xs); axs[1].set_xticklabels(lab, fontproperties=F.FONT, fontsize=8.5)
    axs[1].set_ylim(0, max(max(Ev) * 1.38, 0.008))
    axs[1].set_ylabel("max principal strain eps"); axs[1].grid(axis="y", alpha=0.2)
    axs[1].set_title("(b) 3D side-window raises strain without lowering force",
                     fontproperties=F.FONT_B, fontsize=9.4)
    fig.suptitle("Fig 35  grasp-point and 3D pull-direction ablation "
                 "(kappa=1, 30-deg, U_mid, 5 lesions)",
                 fontproperties=F.FONT_B, fontsize=11.0, y=0.985)
    fig.subplots_adjust(left=0.065, right=0.985, top=0.84, bottom=0.19, wspace=0.22)
    emit("fig35_v62_grasp.png", fig, bbox=None)
    plt.close(fig)


# ========================================================= fig36 timing
def fig_timing():
    reset_meta()
    d = load("e62_v62_timing.json"); fast = d["fast"]; slow = d["slow_summary"]
    F.tag("fig", "fig36_v62_timing")
    for k in ("preprocess", "jacobian", "qp", "verify", "other", "total"):
        F.tag("fast_" + k, round(1000.0 * fast[k]["mean"], 3))
    F.tag("slow_mean", round(slow["mean"], 3)); F.tag("slow_met", bool(slow["met"]))
    fig, axs = plt.subplots(1, 2, figsize=(12.8, 4.5),
                            gridspec_kw=dict(width_ratios=[1.25, 1.0]))
    keys = ["preprocess", "jacobian", "qp", "verify", "other"]
    labs = ["preprocess", "Jacobian\n(16 evals)", "QP solve", "true-model\ncheck", "other"]
    vals = [1000 * fast[k]["mean"] for k in keys]
    cols = ["#9ca3af", F.NAVY, F.GREEN, F.ORANGE, "#d1d5db"]
    axs[0].barh(labs, vals, color=cols)
    for i, v in enumerate(vals):
        axs[0].text(v + 0.6, i, "%.2f ms" % v, va="center", fontsize=8.5,
                    fontproperties=F.FONT_B)
    axs[0].set_xlabel("time per step (ms)"); axs[0].invert_yaxis()
    axs[0].set_title("(a) total %.1f ms/step (exclusive, closure %.1e)"
                     % (1000 * fast["total"]["mean"], fast["closure_error"]),
                     fontproperties=F.FONT_B, fontsize=9.2)
    axs[0].grid(axis="x", alpha=0.2)
    axs[1].bar(["slow grasp plan"], [1000 * slow["mean"]], color=F.GREEN, width=0.5)
    axs[1].axhline(1000.0, color=F.RED, ls="--", lw=1.2)
    F.txt(axs[1], -0.22, 1035.0, "1 s design target", size=8.4, color=F.RED)
    axs[1].set_xlim(-0.72, 0.72)
    axs[1].text(0.0, 1000 * slow["mean"] + 55, "%.0f ms" % (1000 * slow["mean"]),
                ha="center", va="bottom", fontsize=10.5,
                fontproperties=F.FONT_B, color=F.GREEN)
    axs[1].set_ylim(0, 1300); axs[1].set_ylabel("time per plan (ms)")
    axs[1].set_title("(b) slow layer: screen + top-8 exact re-score",
                     fontproperties=F.FONT_B, fontsize=9.4)
    axs[1].grid(axis="y", alpha=0.2)
    fig.suptitle("Fig 36  v6.2 exclusive timing (single-process Python %s, %d cores)"
                 % (d["python"], d["cpu_count"]),
                 fontproperties=F.FONT_B, fontsize=11.0, y=0.985)
    fig.subplots_adjust(left=0.075, right=0.975, top=0.84, bottom=0.15, wspace=0.28)
    emit("fig36_v62_timing.png", fig, bbox=None)
    plt.close(fig)

# ========================================================= fig37 scope + insertion
def fig_scope():
    reset_meta()
    d = load("e62_v62_scope.json")
    deltas = d["deltas"]; ports = d["ports"]
    vals = {}
    for p in ports:
        for dl in deltas:
            rows = [s["ports"][p]["d%.0f" % dl] for s in d["scenes"]]
            vals[(p, dl)] = (100.0 * np.mean([bool(r.get("hard")) for r in rows]),
                             np.mean([r.get("V", 0.0) for r in rows]),
                             np.mean([(r.get("theta") or 0.0) for r in rows]))
            F.tag("succ_%s_%d" % (p, dl), round(vals[(p, dl)][0], 2))
    ins = d["scenes"][0]["ports"]["U_mid"]["insertion_30"]
    F.tag("fig", "fig37_v62_scope")
    F.tag("ins_theta_lo", round(ins[0]["theta"], 2))
    F.tag("ins_theta_hi", round(ins[-1]["theta"], 2))
    F.tag("ins_depth_lo", round(ins[-1]["depth"], 2))
    fig, axs = plt.subplots(1, 2, figsize=(13.2, 4.7), gridspec_kw=dict(width_ratios=[1.35, 1.0]))
    width = 0.26
    xs = np.arange(len(ports))
    cols = [F.GREY, F.NAVY, F.ORANGE]
    for j, dl in enumerate(deltas):
        sv = [vals[(p, dl)][0] for p in ports]
        axs[0].bar(xs + (j - 1) * width, sv, width=width,
                   color=cols[j], label="%d deg scope" % dl)
        for x, v in zip(xs + (j - 1) * width, sv):
            axs[0].text(x, v + 2.0, "%.0f" % v, ha="center", fontsize=7.6,
                        fontproperties=F.FONT_B)
    axs[0].set_xticks(xs); axs[0].set_xticklabels(ports, fontproperties=F.FONT)
    axs[0].set_ylim(0, 118); axs[0].set_ylabel("success (%)")
    axs[0].legend(prop=F.FONT, fontsize=8, ncol=3, loc="lower right")
    axs[0].set_title("(a) scope type by port (3 lesions, psi=24 deg)",
                     fontproperties=F.FONT_B, fontsize=9.8)
    axs[0].grid(axis="y", alpha=0.2)
    ds = [r["ds"] for r in ins]
    axs[1].plot(ds, [r["theta"] for r in ins], color=F.RED, marker="o", ms=3, lw=1.8)
    ax2 = axs[1].twinx()
    ax2.plot(ds, [r["depth"] for r in ins], color=F.NAVY, marker="s", ms=3, lw=1.6)
    axs[1].set_xlabel("insertion offset along shaft ds (mm)")
    axs[1].set_ylabel("incidence theta (deg)", color=F.RED)
    ax2.set_ylabel("standoff (mm)", color=F.NAVY)
    axs[1].set_title("(b) 30 deg U_mid: ds trades both incidence and standoff",
                     fontproperties=F.FONT_B, fontsize=9.8)
    axs[1].grid(alpha=0.18)
    fig.suptitle("Fig 37  v6.2 scope-type and shaft-insertion study (kappa=1, 0/30/70 deg)",
                 fontproperties=F.FONT_B, fontsize=11.0, y=0.985)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    emit("fig37_v62_scope.png", fig)
    plt.close(fig)

# ========================================================= fig38 events
def fig_events():
    reset_meta()
    d = load("e62_v62_events.json")
    cases = [c for c in d["cases"] if not c.get("skipped")]
    F.tag("fig", "fig38_v62_events")
    names = [c["name"] for c in cases]
    loc = [c["local"]["V"] for c in cases]
    ev = [c["events"]["V"] for c in cases]
    rep = [c["events"].get("replans", 0) for c in cases]
    for c in cases:
        F.tag("local_" + c["name"], round(c["local"]["V"], 4))
        F.tag("events_" + c["name"], round(c["events"]["V"], 4))
    fig, ax = plt.subplots(figsize=(10.4, 4.8))
    xs = np.arange(len(cases)); w = 0.34
    ax.bar(xs - w / 2, loc, w, color=F.GREY, label="C-local (no re-plan)")
    ax.bar(xs + w / 2, ev, w, color=F.GREEN, label="C (event re-plan)")
    for i, (a, b, r) in enumerate(zip(loc, ev, rep)):
        ax.text(i - w / 2, a + 0.02, "%.3f" % a, ha="center", fontsize=8,
                fontproperties=F.FONT_B)
        ax.text(i + w / 2, b + 0.02, "%.3f" % b, ha="center", fontsize=8,
                fontproperties=F.FONT_B)
        ax.text(i, max(a, b) + 0.09, "replan x%d" % r, ha="center",
                fontsize=8, color=F.INK, fontproperties=F.FONT)
    ax.axhline(0.90, color=F.RED, ls="--", lw=1.0)
    F.txt(ax, len(cases) - 0.55, 0.915, "V* = 0.90", size=8, color=F.RED)
    ax.set_xticks(xs); ax.set_xticklabels(names, fontproperties=F.FONT, fontsize=8.5)
    ax.set_ylim(0, 1.15); ax.set_ylabel("terminal observability V")
    ax.legend(prop=F.FONT, fontsize=8.5, loc="lower left")
    ax.grid(axis="y", alpha=0.2)
    ax.set_title("Fig 38  slow-layer event rescue: only the zero-gradient trap gains",
                 fontproperties=F.FONT_B, fontsize=10.4)
    fig.tight_layout()
    emit("fig38_v62_events.png", fig)
    plt.close(fig)


def main():
    fig_geometry(); fig_coupling(); fig_methods(); fig_tradeoff()
    fig_grasp(); fig_timing(); fig_scope(); fig_events()


if __name__ == "__main__":
    main()
