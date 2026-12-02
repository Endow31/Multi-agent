# -*- coding: utf-8 -*-
import sys, os, time
sys.path.insert(0, "sim")
import numpy as np
import scene_v6 as s6
port = np.asarray(s6.PORTS["U_mid"][0], float)
print("port", port)
# time a baseline coarse search similar to C slow plan
t0=time.perf_counter(); n=0
for rho in (10.0, 12.0, 14.0, 16.0, 18.0, 20.0):
    for psi in np.arange(40.0, 140.1, 4.0):
        got = s6.search_pose(port, s6.DELTAS[1], float(psi), float(rho), kappa=1.0,
                             require_hard=True, refine=0, polar_max=22.0,
                             n_polar=5, n_az=14, n_s=16)
        n+=1
print("calls", n, "sec", round(time.perf_counter()-t0,2), "per_call_ms", round(1000*(time.perf_counter()-t0)/n,1))
