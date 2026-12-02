# -*- coding: utf-8 -*-
"""V6 figures 2-7, all numbers read from e60--e67."""
import json, os, sys
from collections import defaultdict
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Arc
import matplotlib.gridspec as gridspec

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import scene_v6 as s6
import figstyle_v4 as F

RES = os.path.join(HERE, "results")
def L(n): return json.load(open(os.path.join(RES, n), encoding="utf-8"))
g60 = L("e60_v6_grid.json"); g61 = L("e61_v6_pure_retraction.json")
g62 = L("e62_v6_active_switch.json"); g63 = L("e63_v6_insertion_roll.json")
g64 = L("e64_v6_closed_loop.json"); g67 = L("e67_v6_summary.json")

PORT = np.asarray(s6.PORTS["U_mid"][0], float)

# ===================================================================== FIG 2
fig = plt.figure(figsize=(15.6, 8.4))
gs = gridspec.GridSpec(2, 4, figure=fig, left=0.055, right=0.985, top=0.90,
                       bottom=0.10, wspace=0.34, hspace=0.38)
axA = fig.add_subplot(gs[0, :2]); axB = fig.add_subplot(gs[0, 2:])
axC = fig.add_subplot(gs[1, :2]); axD = fig.add_subplot(gs[1, 2:])
# (a) kappa1 U_mid theta vs psi
for rho, col in zip((12, 16, 20, 24, 30), ("#2563a6", "#0f766e", "#c96a15", "#7c3aed", "#b23a3a")):
    rows = sorted([r for r in g60["rows"] if r["port"] == "U_mid" and r["delta"] == 30
                   and r["kappa"] == 1 and r["rho"] == rho and r["theta"] is not None], key=lambda r: r["psi"])
    if rows:
        axA.plot([r["psi"] for r in rows], [r["theta"] for r in rows], "o-", ms=3.4, lw=1.8,
                 color=col, label="ρ=%.0f mm" % rho)
axA.axhline(65, color=F.ORANGE, ls="--", lw=1.2)
axA.text(2, 65.8, "θ_max=65°", fontsize=7, fontproperties=F.FONT, color=F.ORANGE)
axA.set_xlabel("翻折角 ψ（°）", fontsize=8, fontproperties=F.FONT)
axA.set_ylabel("入射角 θ（°）", fontsize=8, fontproperties=F.FONT)
axA.set_title("(a) κ=1, U_mid, 30°：θ 随翻折角与折半径变化", fontproperties=F.FONT_B, fontsize=10)
axA.set_xlim(-2, 152); axA.set_ylim(40, 72); axA.tick_params(labelsize=6.8); axA.grid(alpha=0.14)
axA.legend(fontsize=6.2, prop=F.FONT, ncol=2, framealpha=0.94)
# (b) exposure vs psi for both kappa
for kappa, ls, col in ((0.0, "--", F.NAVY), (1.0, "-", F.GREEN)):
    for rho in (12, 16, 20, 24, 30):
        rows = sorted([r for r in g61["rows"] if r["kappa"] == kappa and r["rho"] == rho], key=lambda r: r["psi"])
        yy = [r["exposed"] * 100 for r in rows]
        axB.plot([r["psi"] for r in rows], yy, ls=ls, lw=1.4 if rho in (12, 16, 24) else 1.0,
                 color=col, alpha=0.55 if rho not in (16, 30) else 0.95)
axB.axhline(90, color=F.ORANGE, ls="--", lw=1.1)
axB.text(2, 91, "90% 暴露", fontsize=7, fontproperties=F.FONT, color=F.ORANGE)
axB.set_xlabel("翻折角 ψ（°）", fontsize=8, fontproperties=F.FONT)
axB.set_ylabel("完全暴露的 ROI 比例（%）", fontsize=8, fontproperties=F.FONT)
axB.set_title("(b) 纯牵拉：κ=0（虚线）与 κ=1（实线）的暴露过程", fontproperties=F.FONT_B, fontsize=10)
axB.set_xlim(-2, 152); axB.set_ylim(-3, 103); axB.tick_params(labelsize=6.8); axB.grid(alpha=0.14)
# (c) target shift and tilt at rho=16
rows = sorted([r for r in g61["rows"] if r["kappa"] == 1 and r["rho"] == 16], key=lambda r: r["psi"])
axC.plot([r["psi"] for r in rows], [r["target_shift"] for r in rows], color=F.RED, lw=2.2,
         label="ROI 位移 |ΔO|（mm）")
axC.set_xlabel("翻折角 ψ（°）", fontsize=8, fontproperties=F.FONT)
axC.set_ylabel("目标位移（mm）", fontsize=8, fontproperties=F.FONT, color=F.RED)
axC.tick_params(axis="y", labelcolor=F.RED, labelsize=6.8); axC.tick_params(axis="x", labelsize=6.8)
axC2 = axC.twinx()
axC2.plot([r["psi"] for r in rows], [r["normal_tilt"] for r in rows], color=F.NAVY, lw=2.0, ls="--",
          label="法向倾斜（°）")
axC2.set_ylabel("法向相对 +z 的倾斜（°）", fontsize=8, fontproperties=F.FONT, color=F.NAVY)
axC2.tick_params(axis="y", labelcolor=F.NAVY, labelsize=6.8)
axC.set_title("(c) κ=1, ρ=16：牵拉自然拖拽目标并改变法向", fontproperties=F.FONT_B, fontsize=10)
axC.grid(alpha=0.14)
h1, l1 = axC.get_legend_handles_labels(); h2, l2 = axC2.get_legend_handles_labels()
axC.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=6.6, prop=F.FONT, framealpha=0.94)
# (d) active vs fixed hard counts per rho
rhos = sorted(g67["pure"]["0"].keys(), key=int)
x = np.arange(len(rhos)); w = 0.36
for kappa, off, alpha in ((0.0, -0.18, 0.72), (1.0, 0.18, 0.95)):
    act = [g67["pure"][str(int(kappa))][r]["active_hard"] for r in rhos]
    fix = [g67["pure"][str(int(kappa))][r]["fixed_hard"] for r in rhos]
    axD.bar(x + off - w/2, act, w*0.95, color=F.GREEN if kappa==1 else F.NAVY, alpha=alpha,
            label=("κ=%.0f 主动镜" % kappa))
    axD.bar(x + off + w/2, fix, w*0.95, color="#9ca3af", alpha=alpha, hatch="//",
            label=("κ=%.0f 固定镜" % kappa))
axD.set_xticks(x); axD.set_xticklabels(["ρ=%s" % r for r in rhos], fontsize=7.2, fontproperties=F.FONT)
axD.set_ylabel("31 个 ψ 状态中的硬达标数", fontsize=8, fontproperties=F.FONT)
axD.set_title("(d) 纯牵拉：固定镜与主动镜的硬达标对比", fontproperties=F.FONT_B, fontsize=10)
axD.tick_params(labelsize=6.8); axD.grid(axis="y", alpha=0.14)
axD.legend(fontsize=6.1, prop=F.FONT, ncol=2, framealpha=0.94)
fig.suptitle("图 2  v6 圆弧后翻：暴露过程、目标随动与固定/主动镜对比", fontproperties=F.FONT_B, fontsize=13.0, y=0.965)
F.tag("panel_a_kappa", 1); F.tag("panel_a_port", "U_mid"); F.tag("panel_a_delta", 30)
F.tag("first_exposed", g67["first_exposed"])
F.tag("pure", g67["pure"])
F.tag("source", ["e60_v6_grid.json", "e61_v6_pure_retraction.json", "e67_v6_summary.json"])
F.emit("fig25_v6_retraction_coupling.png", fig)

# ===================================================================== FIG 3
fig = plt.figure(figsize=(14.6, 7.6))
gs = gridspec.GridSpec(2, 4, figure=fig, left=0.065, right=0.98, top=0.89,
                       bottom=0.13, wspace=0.28, hspace=0.40)
ports = list(g60["ports"].keys()); deltas = [0, 30, 70]
for kk, kappa in enumerate((0, 1)):
    ax = fig.add_subplot(gs[kk, :3])
    mat = np.zeros((len(ports), len(deltas)))
    for i, p in enumerate(ports):
        for j, d in enumerate(deltas):
            mat[i, j] = g67["grid_counts"][str(kappa)][p][str(d)]
    im = ax.imshow(mat, cmap="YlGn", vmin=0, vmax=80, aspect="auto")
    for i in range(len(ports)):
        for j in range(len(deltas)):
            v = int(mat[i, j])
            ax.text(j, i, str(v), ha="center", va="center", fontsize=10.5,
                    fontproperties=F.FONT_B, color="white" if v >= 56 else F.INK)
    ax.set_xticks(range(len(deltas))); ax.set_xticklabels(["0°", "30°", "70°"], fontsize=9, fontproperties=F.FONT_B)
    ax.set_yticks(range(len(ports))); ax.set_yticklabels(ports, fontsize=8.4, fontproperties=F.FONT)
    ax.set_xlabel("硬镜视向 δ", fontsize=8, fontproperties=F.FONT)
    ax.set_title("(%s) κ=%d：端口 × 镜型，每格 80 个 (ψ,ρ) 状态" % ("ab"[kk], kappa),
                 fontproperties=F.FONT_B, fontsize=10)
    cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02); cb.ax.tick_params(labelsize=6.4)
    cb.set_label("硬达标数 / 80", fontsize=7, fontproperties=F.FONT)
    axx = fig.add_subplot(gs[kk, 3])
    # first exposure psi at U_mid, computed directly from e60 for each delta.
    found_any = False
    for j, d in enumerate(deltas):
        vals = [g67["grid_first_exposed"][str(kappa)]["U_mid"][str(d)][str(int(rho))] for rho in g60["rho"]]
        vals = [np.nan if v is None else v for v in vals]
        if np.isfinite(vals).any():
            found_any = True
        axx.plot(g60["rho"], vals, "o-", lw=1.5, ms=3.6,
                 color=("#7c3aed", "#0f766e", "#c96a15")[j], label="%d°" % d)
    axx.set_xlabel("折半径 ρ（mm）", fontsize=7.6, fontproperties=F.FONT)
    axx.set_ylabel("首次完全暴露 ψ（°）", fontsize=7.6, fontproperties=F.FONT)
    axx.set_title("(c%d) U_mid：ρ 与首次暴露" % (kk+1), fontproperties=F.FONT_B, fontsize=8.6)
    axx.tick_params(labelsize=6.2); axx.grid(alpha=0.14); axx.legend(fontsize=6.0, prop=F.FONT)
    if not found_any:
        axx.text(0.5, 0.5, "无完全暴露", ha="center", va="center", transform=axx.transAxes,
                fontsize=8, fontproperties=F.FONT, color=F.RED)
fig.suptitle("图 3  v6 主网格：4 端口 × 0°/30°/70° × κ=0/1（颜色越深越好）",
             fontproperties=F.FONT_B, fontsize=12.8, y=0.965)
F.tag("grid_counts", g67["grid_counts"]); F.tag("grid_total", g67["grid_total"])
F.tag("first_exposed", g67["first_exposed"]); F.tag("grid_first_exposed", g67["grid_first_exposed"]); F.tag("source", "e60_v6_grid.json")
F.emit("fig26_v6_grid_port_scope_kappa.png", fig)

# ===================================================================== FIG 4
fig = plt.figure(figsize=(14.6, 8.0))
gs = gridspec.GridSpec(2, 4, figure=fig, left=0.06, right=0.985, top=0.90,
                       bottom=0.11, wspace=0.30, hspace=0.38)
# representatives: success U_right 30 k1 psi 80 rho16; U_mid 30 k1 psi80; failures U_left/L_low
cases = [
    ("U_mid", 30.0, 1.0, 80.0, 16.0, True, "成功 · U_mid · 30° · κ=1"),
    ("U_right", 30.0, 1.0, 80.0, 16.0, None, "成功 · U_right · 30° · κ=1"),
    ("U_left", 30.0, 1.0, 80.0, 16.0, False, "失败 · U_left · 30° · κ=1"),
    ("L_low", 30.0, 1.0, 80.0, 16.0, False, "失败 · L_low · 30° · κ=1"),
]
case_readings = {}
for idx, (pn, de, ka, ps, rh, want, title) in enumerate(cases):
    ax = fig.add_subplot(gs[idx // 2, (idx % 2) * 2:(idx % 2) * 2 + 2])
    port = np.asarray(g60["ports"][pn]["pos"], float)
    row = next((r for r in g60["rows"] if r["port"] == pn and r["delta"] == de
                and r["kappa"] == ka and r["psi"] == ps and r["rho"] == rh), None)
    pos, nrm, T, TN = s6.target_patch(ps, rh, lam=ka)
    cx, cz = s6.curve(ps, rh, 361)[:2]
    ax.fill_between([-10, 62], -3, 0, color="#eadfc4", alpha=0.55, zorder=0)
    ax.plot(cx, cz, color="#c9971e", lw=2.4, zorder=5)
    ax.scatter(pos[:, 0], pos[:, 2], s=13, color=F.GREEN, zorder=8)
    ax.scatter([T[0]], [T[2]], marker="*", s=180, color=F.RED, edgecolors="white", zorder=9)
    if row is not None and row.get("tip") is not None:
        tip = np.asarray(row["tip"], float); u = np.asarray(row["shaft"], float); n = np.asarray(row["axis"], float)
        ax.plot([tip[0], port[0]], [tip[2], port[2]], color=F.NAVY, lw=2.8, zorder=7)
        ax.plot([tip[0], tip[0] + 32 * n[0]], [tip[2], tip[2] + 32 * n[2]], color=F.RED, lw=1.8, zorder=7)
        ax.scatter([tip[0]], [tip[2]], color=F.INK, s=24, zorder=10)
        status = "V=%.2f  |  θ=%.1f°  |  β=%.1f°" % (row["V"], row["theta"], row["beta"])
        case_readings[pn] = dict(V=round(float(row["V"]), 4),
                                 theta=round(float(row["theta"]), 3),
                                 beta=round(float(row["beta"]), 3),
                                 alpha=round(float(row["alpha"]), 3),
                                 hard=bool(row.get("usable_hard")))
    else:
        # diagnostic
        diag = next((r for r in L("e66_v6_nopose_diag.json")["rows"] if r["port"] == pn
                     and r["delta"] == de and r["kappa"] == ka and r["psi"] == ps and r["rho"] == rh), None)
        status = "无可行姿态；首要失败门：%s" % (diag["first_failure"] if diag else "n/a")
        case_readings[pn] = dict(V=None, theta=None, beta=None, alpha=None, hard=False,
                                 first_failure=(diag["first_failure"] if diag else None))
    ax.set_xlim(-8, 128); ax.set_ylim(-6, 76); ax.set_aspect("equal")
    ax.set_xlabel("x (mm)", fontsize=7, fontproperties=F.FONT); ax.set_ylabel("z (mm)", fontsize=7, fontproperties=F.FONT)
    ax.tick_params(labelsize=5.8); ax.grid(alpha=0.12)
    col = F.GREEN if (row is not None and row.get("usable_hard")) else F.RED
    ax.set_title(title, fontproperties=F.FONT_B, fontsize=9.2, color=col, pad=3)
    ax.text(0.98, 0.04, status, transform=ax.transAxes, ha="right", va="bottom",
            fontsize=7.6, fontproperties=F.FONT_B, color=col,
            bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="#d1d5db", lw=0.5, alpha=0.96))
fig.suptitle("图 4  代表成功/失败姿态：同样的翻片，不同端口为什么可行或不可行",
             fontproperties=F.FONT_B, fontsize=12.8, y=0.965)
F.tag("cases", [c[0] for c in cases]); F.tag("psi", 80); F.tag("rho", 16)
F.tag("readings", case_readings)
F.tag("source", ["e60_v6_grid.json", "e66_v6_nopose_diag.json"])
F.emit("fig27_v6_success_failure.png", fig)

# ===================================================================== FIG 5
fig, axes = plt.subplots(1, 3, figsize=(14.4, 4.8), constrained_layout=True)
for ax, d in zip(axes, (0, 30, 70)):
    for ds, col in zip((-20, 0, 20), ("#b23a3a", "#111827", "#2563a6")):
        rows = [r for r in g63["insertion"] if r["delta"] == d and r["ds"] == ds and r["V"] is not None]
        if rows:
            ax.plot([r["psi"] for r in rows], [r["V"] for r in rows], "o-", ms=3.0, lw=1.8,
                    color=col, label="Δs=%+d mm" % ds)
    ax.set_title("δ=%d°" % d, fontproperties=F.FONT_B, fontsize=10)
    ax.set_xlabel("翻折角 ψ（°）", fontsize=8, fontproperties=F.FONT)
    ax.set_ylabel("视野质量 V", fontsize=8, fontproperties=F.FONT)
    ax.set_ylim(-0.02, 1.02); ax.tick_params(labelsize=6.8); ax.grid(alpha=0.14)
    ax.legend(fontsize=6.4, prop=F.FONT, framealpha=0.94)
fig.suptitle("图 5  沿镜杆进退：Δs=−20/0/+20 mm 对 V 的影响（κ=1, U_mid, ρ=16）",
             fontproperties=F.FONT_B, fontsize=12.2)
F.tag("insertion", g67["insertion"]); F.tag("source", "e63_v6_insertion_roll.json")
F.emit("fig28_v6_insertion.png", fig)

# ===================================================================== FIG 6
fig, axes = plt.subplots(1, 3, figsize=(13.8, 4.5), constrained_layout=True)
modes = ("aim_raw", "aim_der", "up_der")
labels = ("瞄准滚转\n不消旋", "瞄准滚转\n+电子消旋", "正置滚转\n+电子消旋")
for ax, d in zip(axes, (0, 30, 70)):
    vals = [g67["roll"][str(d)][m]["V"] for m in modes]
    hards = [g67["roll"][str(d)][m]["hard"] for m in modes]
    bars = ax.bar(np.arange(3), vals, color=("#b23a3a", "#2f7d57", "#9ca3af"), alpha=0.85, width=0.58)
    for i, (v, h) in enumerate(zip(vals, hards)):
        ax.text(i, v + 0.03, "V=%.2f\n%d/5 达标" % (v, h), ha="center", va="bottom",
                fontsize=7.2, fontproperties=F.FONT_B)
    ax.set_xticks(range(3)); ax.set_xticklabels(labels, fontsize=7.0, fontproperties=F.FONT)
    ax.set_ylim(0, 1.18); ax.set_ylabel("平均 V", fontsize=8, fontproperties=F.FONT)
    ax.set_title("δ=%d°" % d, fontproperties=F.FONT_B, fontsize=10)
    ax.tick_params(labelsize=6.8); ax.grid(axis="y", alpha=0.14)
fig.suptitle("图 6  滚转与电子消旋：30° 镜必须消旋，70° 仅消旋仍不足", fontproperties=F.FONT_B, fontsize=12.2)
F.tag("roll", g67["roll"]); F.tag("source", "e63_v6_insertion_roll.json")
F.emit("fig29_v6_roll.png", fig)

# ===================================================================== FIG 7
fig = plt.figure(figsize=(14.4, 11.0))
gs = gridspec.GridSpec(3, 2, figure=fig, left=0.075, right=0.975, top=0.925,
                       bottom=0.065, wspace=0.28, hspace=0.46,
                       height_ratios=[1.0, 1.0, 0.78])
ax = fig.add_subplot(gs[0, 0])
modes = ("B0", "B1", "B2", "B2o", "B3", "C", "C-local")
xx = np.arange(len(modes)); w = 0.36
for j, (k, col) in enumerate((("kappa0", F.NAVY), ("kappa1", F.GREEN))):
    vals = [100 * g64["results"][k][m]["succ"] for m in modes]
    ax.bar(xx + (j - 0.5) * w, vals, w, color=col, alpha=0.86,
           label="κ=%s" % k.replace("kappa", ""))
    for i, v in enumerate(vals):
        ax.text(xx[i] + (j - 0.5) * w, v + 2, "%.0f" % v, ha="center", fontsize=7.4,
                fontproperties=F.FONT_B, color=col)
ax.set_xticks(xx); ax.set_xticklabels(modes, fontsize=8.6, fontproperties=F.FONT_B)
ax.set_ylabel("20 步轨迹的硬达标率（%）", fontsize=9, fontproperties=F.FONT)
ax.set_ylim(0, 115); ax.tick_params(labelsize=7.6); ax.grid(axis="y", alpha=0.14)
ax.legend(fontsize=8, prop=F.FONT, framealpha=0.94, loc="upper left")
ax.set_title("(a) 闭环基线：B0 为离线最优的单一固定镜", fontproperties=F.FONT_B, fontsize=10.5)

axb = fig.add_subplot(gs[0, 1])
styles = {("kappa0", "B0"): (F.NAVY, ":"), ("kappa0", "B3"): (F.NAVY, "--"),
          ("kappa0", "C"): (F.NAVY, "-"), ("kappa1", "B0"): (F.GREEN, ":"),
          ("kappa1", "B3"): (F.GREEN, "--"), ("kappa1", "C"): (F.GREEN, "-")}
for k in ("kappa0", "kappa1"):
    for m in ("B0", "B3", "C"):
        col, ls = styles[(k, m)]
        rows = g64["results"][k][m]["rows"]
        axb.plot([r["k"] for r in rows], [0 if r["V"] is None else r["V"] for r in rows],
                 ls=ls, lw=1.8, color=col, alpha=0.95, label="κ=%s, %s" % (k[-1], m))
axb.set_xlabel("翻折步", fontsize=8.6, fontproperties=F.FONT)
axb.set_ylabel("视野质量 V", fontsize=8.6, fontproperties=F.FONT)
axb.set_ylim(-0.03, 1.03)
axb.set_title("(b) 轨迹 V：固定镜与联合控制的差距出现在中后段", fontproperties=F.FONT_B, fontsize=10.5)
axb.tick_params(labelsize=7.4); axb.grid(alpha=0.12)
axb.legend(fontsize=6.8, prop=F.FONT, ncol=2, framealpha=0.94, loc="lower right")

axc = fig.add_subplot(gs[1, 0])
dxs = [0, -12, -24, -36]
vals = [g67["switch"][str(d)]["hard"] for d in dxs]
exps = [g67["switch"][str(d)]["exposed"] for d in dxs]
xb = np.arange(len(dxs))
axc.bar(xb - 0.18, exps, 0.36, color=F.GREY, alpha=0.55, label="完全暴露数 / 9")
axc.bar(xb + 0.18, vals, 0.36, color=("#2f7d57", "#c96a15", "#9ca3af", "#b23a3a"), alpha=0.9,
        label="硬达标数 / 9")
for i, (e, v) in enumerate(zip(exps, vals)):
    axc.text(i - 0.18, e + 0.14, "%d" % e, ha="center", fontsize=7.4, fontproperties=F.FONT_B)
    axc.text(i + 0.18, v + 0.14, "%d" % v, ha="center", fontsize=7.4, fontproperties=F.FONT_B)
axc.set_xticks(xb); axc.set_xticklabels([str(d) for d in dxs], fontsize=8.2, fontproperties=F.FONT)
axc.set_xlabel("关注点主动迁移 dx（mm）", fontsize=8.8, fontproperties=F.FONT)
axc.set_ylabel("9 个状态中的计数", fontsize=8.8, fontproperties=F.FONT)
axc.set_ylim(0, 7.8)
axc.set_title("(c) 主动切换：目标向 −x 迁移无法靠“多拉”补偿", fontproperties=F.FONT_B, fontsize=10.5)
axc.tick_params(labelsize=7.4); axc.grid(axis="y", alpha=0.14)
axc.legend(fontsize=7.2, prop=F.FONT, framealpha=0.94, loc="upper right")

axd = fig.add_subplot(gs[1, 1])
comp_labels = ("梯度", "QP", "安全校验", "在线总耗时")
for j, (k, col) in enumerate((("kappa0", F.NAVY), ("kappa1", F.GREEN))):
    tr = g64["results"][k]["C"]["timing"]
    vals2 = [1000 * tr[q] for q in ("grad", "qp", "verify")]
    vals2.append(1000 * g64["results"][k]["C"]["online_timing"]["step"])
    axd.bar(np.arange(4) + (j - 0.5) * 0.36, vals2, 0.36, color=col, alpha=0.85,
            label="κ=%s" % k[-1])
    for i, v in enumerate(vals2):
        axd.text(i + (j - 0.5) * 0.36, v + 0.35, "%.1f" % v, ha="center", fontsize=6.9,
                 fontproperties=F.FONT_B, color=col)
axd.set_xticks(range(4)); axd.set_xticklabels(comp_labels, fontsize=7.6, fontproperties=F.FONT)
axd.set_ylabel("每步耗时（ms）", fontsize=8.8, fontproperties=F.FONT)
axd.set_ylim(0, 24)
axd.set_title("(d) C 的在线分项耗时（慢层规划每次仅一次）", fontproperties=F.FONT_B, fontsize=10.5)
axd.tick_params(labelsize=7.2); axd.grid(axis="y", alpha=0.14); axd.legend(fontsize=7.2, prop=F.FONT)
plan0 = g64["results"]["kappa0"]["C"]["plan_sec_once"]
plan1 = g64["results"]["kappa1"]["C"]["plan_sec_once"]
b2o0 = g64["results"]["kappa0"]["B2o"]["online_timing"]["step"]
b2o1 = g64["results"]["kappa1"]["B2o"]["online_timing"]["step"]
note = ("C 慢层：κ=0 %.1f s / κ=1 %.1f s（只算一次）\nB2o 离线逐状态 oracle：≈%.0f / %.0f ms/step"
        % (plan0, plan1, 1000 * b2o0, 1000 * b2o1))
axd.text(0.02, 0.98, note, transform=axd.transAxes, ha="left", va="top",
         fontsize=6.9, fontproperties=F.FONT, color=F.INK,
         bbox=dict(boxstyle="round,pad=0.30", fc="#f8fafc", ec="#d1d5db", lw=0.6))

axe = fig.add_subplot(gs[2, :])
nc = g67["nonconvex"]
arm_names = ("C-local", "C-slow", "B-reset", "B2o")
arm_vals = [nc["arms"][m]["final_V"] for m in arm_names]
arm_ok = [bool(nc["arms"][m]["success"]) for m in arm_names]
arm_col = [("#2f7d57" if ok else "#b23a3a") for ok in arm_ok]
xe = np.arange(len(arm_names))
axe.bar(xe, arm_vals, 0.52, color=arm_col, alpha=0.88)
for i, (m, v, ok) in enumerate(zip(arm_names, arm_vals, arm_ok)):
    axe.text(i, 0.46 * v, "%.3f\n%s" % (v, "成功" if ok else "失败"),
             ha="center", va="center", fontsize=8.2, fontproperties=F.FONT_B,
             color="white", linespacing=1.25)
axe.axhline(0.90, color=F.ORANGE, ls="--", lw=1.1)
axe.text(-0.42, 0.906, "硬达标 V≥0.90", ha="left", fontsize=7.2,
         fontproperties=F.FONT, color=F.ORANGE)
axe.set_xticks(xe)
axe.set_xticklabels(("C-local\n(无慢层)", "C-slow\n(慢层种子)", "B-reset\n(停滞重规划)", "B2o\n(仅镜头 oracle)"),
                    fontsize=8.2, fontproperties=F.FONT_B)
axe.set_ylim(0, 1.12); axe.set_ylabel("最终视野质量 V", fontsize=8.6, fontproperties=F.FONT)
axe.tick_params(labelsize=7.6); axe.grid(axis="y", alpha=0.14)
axe.set_title("(e) κ=1 零梯度陷阱工况（ψ=70°, ρ=16 mm）：慢层把 C-local 从 V=0.771 救到 0.968",
              fontproperties=F.FONT_B, fontsize=10.2)
axe.text(0.01, 0.97, "慢层单次规划 %.2f s；仅此挑战工况证明增益，不推广为普遍结论"
         % nc["slow_plan"]["sec"], transform=axe.transAxes, ha="left", va="top",
         fontsize=7.2, fontproperties=F.FONT, color="#374151",
         bbox=dict(boxstyle="round,pad=0.24", fc="white", ec="#d1d5db", lw=0.6))

fig.suptitle("图 7  v6.1 闭环约束 QP 与强基线：公平协议、分项耗时与零梯度陷阱救援",
             fontproperties=F.FONT_B, fontsize=12.8, y=0.986)
F.tag("closed", {k: {m: dict(succ=v["succ"], meanV=v["meanV"],
                             first_success=v.get("first_success"))
                     for m, v in g64["results"][k].items()}
                 for k in g64["results"]})
F.tag("switch", g67["switch"])
F.tag("timing", {k: dict(timing=g64["results"][k]["C"]["timing"],
                         online=g64["results"][k]["C"]["online_timing"],
                         plan_once=g64["results"][k]["C"]["plan_sec_once"]) for k in g64["results"]})
F.tag("nonconvex", {m: dict(final_V=nc["arms"][m]["final_V"],
                            success=nc["arms"][m]["success"],
                            plan_sec=nc["arms"][m].get("plan_sec", 0.0))
                    for m in arm_names})
F.tag("source", ["e62_v6_active_switch.json", "e64_v6_closed_loop.json",
                 "e67_v6_summary.json", "e68_v6_nonconvex.json"])
F.emit("fig30_v6_closed_loop.png", fig)
print("wrote figs 2-7")
