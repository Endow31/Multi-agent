import sys, numpy as np
sys.path.insert(0, "sim")
import exp_v6_closed_loop as cl
r = cl.run("C-local", 1.0, nsteps=8)
for row in r["rows"]:
    print(row["k"], "x", np.round(row["x"], 2), "V", row["V"], "geom", row["geom_exposed"], "hard", row["hard"])
