import sys
import time
import numpy as np

sys.path.insert(0, "sim")
import scene_v6 as s6

for psi in [56.0, 64.0, 80.0, 100.0]:
    for delta in [0.0, 30.0, 70.0]:
        t0 = time.time()
        port = np.asarray(s6.PORTS["U_mid"][0], float)
        got = s6.search_pose(port, delta, psi, 16.0, kappa=1.0,
                             require_hard=True)
        if got is None:
            print("psi", psi, "delta", delta, "NONE", round(time.time() - t0, 2))
        else:
            print("psi", psi, "delta", delta,
                  "V", round(got["V"], 4),
                  "theta", None if got["theta"] is None else round(got["theta"], 2),
                  "beta", round(got["beta"], 2),
                  "alpha", round(got["alpha"], 2),
                  "roll", round(got["roll"], 2),
                  "phi", round(got["inplane_roll"], 2),
                  "depth", round(got["depth"], 2),
                  "ctr", round(got["ctr"], 3),
                  "clear", round(got["clearance"], 2),
                  "rod", round(got["rod_clearance"], 2),
                  "sight", round(got["sight_rod_clearance"], 2),
                  "down", round(got["bevel_down_gap"], 3),
                  "tip", np.round(got["tip"], 1),
                  "sec", round(time.time() - t0, 2))
