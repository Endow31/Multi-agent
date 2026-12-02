import json
d = json.load(open("sim/results/e64_v6_closed_loop.json", encoding="utf-8"))
for k in ("kappa1", "kappa0"):
    print("===", k)
    for m, v in d["results"][k].items():
        t = v["timing"]
        print("%-8s succ %5.1f V %.3f grad %.1f qp %.1f verify %.1f total %.1f ms (iters %d)" % (m, 100*v["succ"], v["meanV"], 1000*t["grad"], 1000*t["qp"], 1000*t["verify"], 1000*t["step"], v["qp_iters"]))
