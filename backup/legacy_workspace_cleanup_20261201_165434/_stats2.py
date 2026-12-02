# -*- coding: utf-8 -*-
import json
from pathlib import Path
P = Path("sim/results")
d = json.loads((P/"e64_v6_closed_loop.json").read_text(encoding="utf-8"))
t = json.loads((P/"e65_v6_timing.json").read_text(encoding="utf-8"))
print("p50", t["p50_end_to_end_ms"], "p99", t["p99_end_to_end_ms"])
for k in ("kappa1", "kappa0"):
    c = d["results"][k]["C"]
    print(k, "slow", c["plan_sec_once"], "online", 1000*c["online_timing"]["step"], "grad", 1000*c["timing"]["grad"], "qp", 1000*c["timing"]["qp"], "verify", 1000*c["timing"]["verify"])
