import io, os
p = r"sim\exp_v6_summary.py"
s = io.open(p, encoding="utf-8").read()
old = '''first_exp = exposed_first(g61["rows"], "psi")\n'''
new = '''first_exp = exposed_first(g61["rows"], "psi")\n\n# Delta-specific first fully exposed psi, aggregated directly from the grid.\ngrid_first_exposed = {}\nfor k in kappas:\n    grid_first_exposed[str(k)] = {}\n    for p in ports:\n        grid_first_exposed[str(k)][p] = {}\n        for d in deltas:\n            grid_first_exposed[str(k)][p][str(d)] = {}\n            for rho in g60["rho"]:\n                grp = sorted([r for r in g60["rows"] if r["port"] == p\n                              and int(r["delta"]) == d and int(r["kappa"]) == k\n                              and float(r["rho"]) == float(rho)],\n                             key=lambda r: r["psi"])\n                first = next((r for r in grp if r["exposed"] >= 0.90), None)\n                grid_first_exposed[str(k)][p][str(d)][str(int(rho))] = (\n                    None if first is None else float(first["psi"]))\n'''
assert old in s
s = s.replace(old, new)
old2 = '''out = dict(version="v6.0", grid_counts=grid_counts, grid_total=grid_total,\n           first_exposed=first_exp, pure=pure, switch=switch,'''
new2 = '''out = dict(version="v6.0", grid_counts=grid_counts, grid_total=grid_total,\n           first_exposed=first_exp, grid_first_exposed=grid_first_exposed,\n           pure=pure, switch=switch,'''
assert old2 in s
s = s.replace(old2, new2)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("patched", p)
