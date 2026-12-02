import json, numpy as np
h = json.load(open("sim/results/e60_v6_grid.json", encoding="utf-8"))
for rho in h["rho"]:
    s = [r for r in h["rows"] if r["port"] == "U_mid" and r["kappa"] == 1 and r["delta"] == 30 and r["rho"] == rho]
    first = next((r["psi"] for r in s if r["exposed"] >= .9), None)
    hs = [r["psi"] for r in s if r["usable_hard"]]
    print("rho", rho, "firstExp", first, "maxExp", round(max(r["exposed"] for r in s), 3), "hard", len(hs), hs)
