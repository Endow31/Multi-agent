import sys
import time
import numpy as np

sys.path.insert(0, "sim")
import scene_v6 as s6

for portname in ["U_mid", "U_left", "U_right", "L_low"]:
    port = np.asarray(s6.PORTS[portname][0], float)
    for psi in [48.0, 52.0, 56.0, 60.0, 64.0, 72.0, 80.0, 100.0, 120.0, 150.0]:
        for delta in [0.0, 30.0, 70.0]:
            t0 = time.time()
            got = s6.search_pose(port, delta, psi, 16.0, kappa=1.0,
                                 require_hard=False, refine=1)
            if got is None:
                print(portname, psi, delta, "NONE", round(time.time() - t0, 2))
            else:
                print(portname, psi, delta,
                      "V", round(got["V"], 3),
                      "hard", got["usable_hard"],
                      "vis", round(got["visible"], 2),
                      "inc", round(got["inc_ok_frac"], 2),
                      "theta", None if got["theta"] is None else round(got["theta"], 1),
                      "ctr", round(got["ctr"], 2),
                      "depth", round(got["depth"], 1),
                      "beta", round(got["beta"], 1),
                      "phi", round(got["inplane_roll"], 1),
                      "sec", round(time.time() - t0, 2))
