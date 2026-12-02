import json
g = json.load(open("sim/results/e60_v6_grid.json", encoding="utf-8"))
for r in g["rows"]:
    if r["kappa"] == 1 and r["delta"] == 30 and r["port"] == "U_mid" and r["usable_hard"]:
        print("psi", r["psi"], "rho", r["rho"], "V", round(r["V"], 3), "exp", r["exposed"], "th", round(r["theta"], 1), "beta", round(r["beta"], 1), "roll", round(r["roll"], 1), "depth", round(r["depth"], 1), "ctr", round(r["ctr"], 3))
