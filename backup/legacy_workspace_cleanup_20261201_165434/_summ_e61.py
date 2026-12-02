import json, numpy as np
p = json.load(open("sim/results/e61_v6_pure_retraction.json", encoding="utf-8"))
print("rows", len(p["rows"]))
for k in (0., 1.):
    print("K", k)
    for rho in (12., 16., 20., 24., 30.):
        s = [r for r in p["rows"] if r["kappa"] == k and r["rho"] == rho]
        first = next((r for r in s if r["exposed"] >= .9), None)
        last = s[-1]
        a = [r for r in s if r["active"] and r["active"]["usable_hard"]]
        f = [r for r in s if r["fixed"] and r["fixed"]["usable_hard"]]
        print(" rho", rho, "firstExp", None if first is None else first["psi"],
              "maxExp", round(max(r["exposed"] for r in s), 3),
              "activeHard", len(a), "fixedHard", len(f),
              "end shift", round(last["target_shift"], 2), "tilt", round(last["normal_tilt"], 1),
              "z", round(last["target"][2], 2), "activeVend", None if last["active"] is None else round(last["active"]["V"], 3))
