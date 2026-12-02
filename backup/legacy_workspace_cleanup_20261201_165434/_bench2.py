# -*- coding: utf-8 -*-
import sys, time
sys.path.insert(0, "sim")
import numpy as np
import scene_v6 as s6
port = np.asarray(s6.PORTS["U_mid"][0], float)
kwargs = dict(kappa=1.0, require_hard=True, refine=0, polar_max=22.0,
              n_polar=5, n_az=14, n_s=16)
for psi, rho in ((80.0, 16.0), (100.0, 16.0), (60.0, 12.0)):
    t0=time.perf_counter(); got=s6.search_pose(port, s6.DELTAS[1], psi, rho, **kwargs); dt=time.perf_counter()-t0
    print("psi",psi,"rho",rho,"sec",round(dt,3),"got",got is not None)
# isolate components
import scene_v5 as s5
pos, nrm, tgt, n = s6.target_patch(80.0, 16.0, lam=1.0)
dirs = s6._search_dirs(s5.unit(tgt-port), 22.0, 5, 14)
print("dirs", len(dirs))
u = dirs[3]
C = port + 150.0*u
r = s5.best_roll(u, 30.0, C, tgt)
t0=time.perf_counter()
for _ in range(20):
    e = s6.evaluate(C, port, 30.0, r, pos, nrm, 80.0, 16.0, kappa=1.0)
print("evaluate ms", round(1000*(time.perf_counter()-t0)/20,2))
t0=time.perf_counter()
for _ in range(20):
    s6.clearance_along_shaft(C, port, 80.0, 16.0)
print("shaftclear ms", round(1000*(time.perf_counter()-t0)/20,3))
t0=time.perf_counter()
for _ in range(20):
    s6.sight_rod_clearance(C, tgt, 80.0, 16.0)
print("sightclear ms", round(1000*(time.perf_counter()-t0)/20,3))
t0=time.perf_counter()
for _ in range(20):
    s5.best_roll(u, 30.0, C, tgt)
print("bestroll ms", round(1000*(time.perf_counter()-t0)/20,3))
