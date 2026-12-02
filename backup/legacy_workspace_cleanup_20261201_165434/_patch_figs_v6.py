import io
p = r"sim\make_fig_v6_panels.py"
s = io.open(p, encoding="utf-8").read()
repls = []
# Figure 3 heatmap denominator and color scale
repls.append(('im = ax.imshow(mat, cmap="YlGn", vmin=0, vmax=25, aspect="auto")',
              'im = ax.imshow(mat, cmap="YlGn", vmin=0, vmax=80, aspect="auto")'))
repls.append(('color="white" if v >= 18 else F.INK)',
              'color="white" if v >= 56 else F.INK)'))
repls.append(('ax.set_title("(%s) κ=%d：端口 × 镜型，每格 25 个 (ψ,ρ) 状态" % ("ab"[kk], kappa),',
              'ax.set_title("(%s) κ=%d：端口 × 镜型，每格 80 个 (ψ,ρ) 状态" % ("ab"[kk], kappa),'))
repls.append(('cb.set_label("硬达标数 / 25", fontsize=7, fontproperties=F.FONT)',
              'cb.set_label("硬达标数 / 80", fontsize=7, fontproperties=F.FONT)'))
old = '''    # first exposure psi\n    for j, d in enumerate(deltas):\n        vals = []\n        for rho in g61["rho"]:\n            v = g67["first_exposed"][str(kappa)][str(int(rho))]\n            vals.append(np.nan if v is None else v)\n        axx.plot([rho for rho in g61["rho"]], vals, "o-", lw=1.6, ms=4,\n                 color=("#7c3aed", "#0f766e", "#c96a15")[j], label="%d°" % d)\n    axx.set_xlabel("折半径 ρ（mm）", fontsize=7.6, fontproperties=F.FONT)\n    axx.set_ylabel("首次完全暴露 ψ（°）", fontsize=7.6, fontproperties=F.FONT)\n    axx.set_title("(c%d) ρ 与首次暴露" % (kk+1), fontproperties=F.FONT_B, fontsize=8.6)\n    axx.tick_params(labelsize=6.2); axx.grid(alpha=0.14); axx.legend(fontsize=6.0, prop=F.FONT)\n'''
new = '''    # first exposure psi at U_mid, computed directly from e60 for each delta.\n    found_any = False\n    for j, d in enumerate(deltas):\n        vals = [g67["grid_first_exposed"][str(kappa)]["U_mid"][str(d)][str(int(rho))] for rho in g60["rho"]]\n        vals = [np.nan if v is None else v for v in vals]\n        if np.isfinite(vals).any():\n            found_any = True\n        axx.plot(g60["rho"], vals, "o-", lw=1.5, ms=3.6,\n                 color=("#7c3aed", "#0f766e", "#c96a15")[j], label="%d°" % d)\n    axx.set_xlabel("折半径 ρ（mm）", fontsize=7.6, fontproperties=F.FONT)\n    axx.set_ylabel("首次完全暴露 ψ（°）", fontsize=7.6, fontproperties=F.FONT)\n    axx.set_title("(c%d) U_mid：ρ 与首次暴露" % (kk+1), fontproperties=F.FONT_B, fontsize=8.6)\n    axx.tick_params(labelsize=6.2); axx.grid(alpha=0.14); axx.legend(fontsize=6.0, prop=F.FONT)\n    if not found_any:\n        axx.text(0.5, 0.5, "无完全暴露", ha="center", va="center", transform=axx.transAxes,\n                fontsize=8, fontproperties=F.FONT, color=F.RED)\n'''
assert old in s
repls.append((old, new))
repls.append(('F.tag("first_exposed", g67["first_exposed"]); F.tag("source", "e60_v6_grid.json")',
              'F.tag("first_exposed", g67["first_exposed"]); F.tag("grid_first_exposed", g67["grid_first_exposed"]); F.tag("source", "e60_v6_grid.json")'))
# Rename output figs
repls.append(('F.emit("fig28_v6_insertion_roll.png", fig)', 'F.emit("fig28_v6_insertion.png", fig)'))
repls.append(('F.emit("fig29_v6_active_switch.png", fig)', 'F.emit("fig29_v6_roll.png", fig)'))
# closed-loop field fixes
repls.append(('vals2.append(1000 * g64["results"][k]["C"]["online"].get("step", 0))',
              'vals2.append(1000 * g64["results"][k]["C"]["online_timing"].get("step", 0))'))
repls.append(('(1000 * v["online"].get("step", 0), v["plan_once"]),',
              '(1000 * v["online_timing"].get("step", 0), v["plan_sec_once"]),'))
repls.append(('online=g64["results"][k]["C"]["online"],\n                         plan_once=g64["results"][k]["C"]["plan_once"]) for k in g64["results"]})',
              'online=g64["results"][k]["C"]["online_timing"],\n                         plan_once=g64["results"][k]["C"]["plan_sec_once"]) for k in g64["results"]})'))
for a,b in repls:
    if a not in s:
        print("MISSING:", a[:100])
    s = s.replace(a,b)
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("patched", p)
