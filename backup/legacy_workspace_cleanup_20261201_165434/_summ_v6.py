import json, numpy as np, itertools
g = json.load(open("sim/results/e60_v6_grid.json", encoding="utf-8"))
R = g["rows"]
print("rows", len(R))
for k in (0., 1.):
    print("KAPPA", k)
    for pn in ("U_mid", "U_left", "U_right", "L_low"):
        s = [r for r in R if r["port"] == pn and r["kappa"] == k]
        print(" ", pn, "n", len(s), "exposed", sum(r["exposed"] >= .9 for r in s), "hard", {de: sum(r["usable_hard"] for r in s if r["delta"] == de) for de in (0., 30., 70.)})
print("best V by port/delta/kappa")
for (pn, de, k), grp in sorted(itertools.groupby(sorted(R, key=lambda r: (r["port"], r["delta"], r["kappa"])), key=lambda r: (r["port"], r["delta"], r["kappa"]))):
    rows = list(grp); hs = [r for r in rows if r["usable_hard"]]
    best = max(rows, key=lambda r: -1 if r["V"] is None else r["V"])
    print(pn, de, k, "bestV", None if best["V"] is None else round(best["V"], 3), "at", best["psi"], best["rho"], "hardN", len(hs), "hard range", (min(r["psi"] for r in hs), max(r["psi"] for r in hs)) if hs else None)
