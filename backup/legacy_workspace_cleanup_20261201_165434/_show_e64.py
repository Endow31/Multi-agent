import json, numpy as np
d = json.load(open("sim/results/e64_v6_closed_loop.json", encoding="utf-8"))
for k in ("kappa1", "kappa0"):
    print("===", k)
    for mode in ("C", "C-local", "B3"):
        rows = d["results"][k][mode]["rows"]
        print(mode, [(r["k"], round(r["psi"],1), None if r["V"] is None else round(r["V"],3), r["hard"]) for r in rows[:8]])
