import io
p = r"sim\make_fig_v6_panels.py"
s = io.open(p, encoding="utf-8").read()
start = s.index("# ===================================================================== FIG 7")
end = s.index('print("wrote figs 2-7")')
new = r'''# ===================================================================== FIG 7
fig = plt.figure(figsize=(14.2, 8.6))
gs = gridspec.GridSpec(2, 2, figure=fig, left=0.075, right=0.975, top=0.90,
                       bottom=0.10, wspace=0.30, hspace=0.44)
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
b2o0 = g64["results"]["kappa0"]["B2o"].get("plan_sec_once", 0.0) / max(1, g64["results"]["kappa0"]["B2o"].get("nsteps", 20))
b2o1 = g64["results"]["kappa1"]["B2o"].get("plan_sec_once", 0.0) / max(1, g64["results"]["kappa1"]["B2o"].get("nsteps", 20))
note = ("C 慢层：κ=0 %.1f s / κ=1 %.1f s（只算一次）\nB2o 离线逐状态 oracle：≈%.0f / %.0f ms/step"
        % (plan0, plan1, 1000 * b2o0, 1000 * b2o1))
axd.text(0.02, 0.98, note, transform=axd.transAxes, ha="left", va="top",
         fontsize=6.9, fontproperties=F.FONT, color=F.INK,
         bbox=dict(boxstyle="round,pad=0.30", fc="#f8fafc", ec="#d1d5db", lw=0.6))
fig.suptitle("图 7  v6 闭环约束 QP 与强基线：联合控制的价值与适用边界",
             fontproperties=F.FONT_B, fontsize=13.0, y=0.965)
F.tag("closed", {k: {m: dict(succ=v["succ"], meanV=v["meanV"]) for m, v in g64["results"][k].items()}
                 for k in g64["results"]})
F.tag("switch", g67["switch"])
F.tag("timing", {k: dict(timing=g64["results"][k]["C"]["timing"],
                         online=g64["results"][k]["C"]["online_timing"],
                         plan_once=g64["results"][k]["C"]["plan_sec_once"]) for k in g64["results"]})
F.tag("source", ["e62_v6_active_switch.json", "e64_v6_closed_loop.json", "e67_v6_summary.json"])
F.emit("fig30_v6_closed_loop.png", fig)
'''
s = s[:start] + new + s[end:]
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("rewrote fig30 block")
