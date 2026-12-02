import sys
import numpy as np

sys.path.insert(0, "sim")
import scene_v6 as s6

print("P_R", s6.P_R)
worst = (1e9, None)
for name in s6.PORTS:
    port = np.array(s6.PORTS[name][0], float)
    for delta in s6.DELTAS:
        for psi in np.arange(0, 151, 5):
            for rho in [12.0, 16.0, 20.0, 24.0, 30.0]:
                pos, nrm, t, n = s6.target_patch(psi, rho, lam=1.0)
                rod_c = s6.rod_clearance(psi, rho)
                if rod_c < worst[0]:
                    worst = (rod_c, (name, delta, psi, rho))
print("worst rod clearance", worst)

for name in s6.PORTS:
    port = np.array(s6.PORTS[name][0], float)
    C = np.array([180.0, 0.0, 80.0])
    for psi in [60, 100, 140]:
        pos, nrm, t, n = s6.target_patch(psi, 16.0, lam=1.0)
        v = s6.sight_rod_clearance(C, t, psi, 16.0)
        print(name, psi, "sight-rod", round(float(v), 2), "target", np.round(t, 1))
