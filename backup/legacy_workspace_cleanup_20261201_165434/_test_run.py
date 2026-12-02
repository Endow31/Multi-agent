import sys
import numpy as np

sys.path.insert(0, "sim")
import exp_v6_closed_loop as cl

for mode in ["C", "C-local"]:
    r = cl.run(mode, 1.0, nsteps=20)
    print(mode, "succ", round(100 * r["succ"], 1), "meanV", round(r["meanV"], 3),
          "psi_end", round(r["psi_end"], 1),
          "timing", {k: round(v, 3) for k, v in r["timing"].items()})
    for row in r["rows"][:10]:
        print(" ", row["k"], round(row["psi"], 1), round(row["rho"], 1),
              None if row["V"] is None else round(row["V"], 3),
              None if row["exposed"] is None else round(row["exposed"], 2),
              row["hard"])
