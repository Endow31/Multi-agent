# -*- coding: utf-8 -*-
import json
from pathlib import Path
d = json.loads(Path("sim/results/e64_v6_closed_loop.json").read_text(encoding="utf-8"))
for k in ("kappa0", "kappa1"):
    c = d["results"][k]["C"]
    print(k, "slow", c["plan_sec_once"], "online", c["online_timing"]["step"], "timing", c["timing"])
    print(k, "B2o", d["results"][k]["B2o"]["online_timing"]["step"])
