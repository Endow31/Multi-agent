import json, numpy as np
d = json.load(open("sim/results/e64_v6_closed_loop.json", encoding="utf-8"))
for k in ("kappa1", "kappa0"):
    print("===", k)
    for mode, v in d["results"][k].items():
        t = v["timing"]
        print("%-8s succ %5.1f meanV %.3f psi_end %.1f per-step grad %.1f qp %.1f verify %.1f total %.1f ms" % (mode, 100*v["succ"], v["meanV"], v["psi_end"], 1000*t["grad"], 1000*t["qp"], 1000*t["verify"], 1000*t["step"]))
