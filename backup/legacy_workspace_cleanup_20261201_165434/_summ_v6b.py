import json, numpy as np
g = json.load(open("sim/results/e60_v6_grid.json", encoding="utf-8"))
R = g["rows"]
for k in (0., 1.):
    print("KAPPA", k)
    for pn in ("U_mid", "U_left", "U_right", "L_low"):
        for de in (0., 30., 70.):
            s = [r for r in R if r["port"] == pn and r["kappa"] == k and r["delta"] == de and r["V"] is not None]
            if not s:
                print(" ", pn, de, "no evaluation")
                continue
            b = max(s, key=lambda r: r["V"])
            hs = [r for r in s if r["usable_hard"]]
            print(" ", pn, de, "bestV %.3f at psi %.0f rho %.0f" % (b["V"], b["psi"], b["rho"]), "hardN", len(hs), "first/last", (min([r["psi"] for r in hs]), max([r["psi"] for r in hs])) if hs else None, "rollmed", round(float(np.median([abs(r["roll"]) for r in s])), 1))
print("kappa=1 exposed by rho")
for rho in (12., 16., 20., 24., 30.):
    s = [r for r in R if r["kappa"] == 1 and r["rho"] == rho and r["port"] == "U_mid"]
    print(rho, "max exposed", round(max(r["exposed"] for r in s), 3), "hard", sum(r["usable_hard"] for r in s))
