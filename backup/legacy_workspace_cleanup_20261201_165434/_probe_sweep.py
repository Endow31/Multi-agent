import sys
import time
import numpy as np

sys.path.insert(0, "sim")
import scene_v6 as s6
import scene_v5 as s5

port = np.asarray(s6.PORTS["U_mid"][0], float)
for delta in [0.0, 30.0, 70.0]:
    print("=== delta", delta)
    for psi in [0, 8, 16, 24, 32, 40, 48, 52, 56, 60, 64, 72, 80, 100, 120, 150]:
        t0 = time.time()
        got = s6.search_pose(port, delta, psi, 16.0, kappa=1.0,
                             require_hard=False, refine=1)
        if got is None:
            print("psi", psi, "NONE", round(time.time() - t0, 2))
        else:
            print("psi", psi, "V", round(got["V"], 3), "hard", got["usable_hard"],
                  "theta", None if got["theta"] is None else round(got["theta"], 1),
                  "beta", round(got["beta"], 1),
                  "depth", round(got["depth"], 1),
                  "sec", round(time.time() - t0, 2))
