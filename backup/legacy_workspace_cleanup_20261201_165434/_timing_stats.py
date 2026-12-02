# -*- coding: utf-8 -*-
import json
from pathlib import Path
d = json.loads(Path("sim/results/e64_v6_closed_loop.json").read_text(encoding="utf-8"))
t = json.loads(Path("sim/results/e65_v6_timing.json").read_text(encoding="utf-8"))
print("e65 median grad", sorted(s["grad_ms"] for s in t["states"])[3], "qp", sorted(s["qp_ms"] for s in t["states"])[3], "p50", t["p50_end_to_end_ms"], "p99", t["p99_end_to_end_ms"])
for k in ("kappa1", "kappa0"):
    c = d["results"][k]["C"]
    print(k, "succ", c["succ"], "V", c["meanV"], "grad", 1000*c["timing"]["grad"], "qp", 1000*c["timing"]["qp"], "verify", 1000*c["timing"]["verify"], "online", 1000*c["online_timing"]["step"], "plan", c["plan_sec_once"], "B2o", 1000*d["results"][k]["B2o"]["online_timing"]["step"])
