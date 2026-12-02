import sys
import numpy as np

sys.path.insert(0, "sim")
import scene_v6 as s6

for psi, rho in [(0, 16), (60, 16), (100, 16), (140, 16), (140, 12)]:
    x, z = s6._curve_cached(psi, rho, 241)
    pr, gp = s6.rod(psi, rho)
    print("psi,rho", psi, rho)
    print("  grasp", np.round(gp, 3), "P_R", np.round(pr, 3))
    print("  curve x range", round(float(x.min()), 2), round(float(x.max()), 2),
          "z range", round(float(z.min()), 2), round(float(z.max()), 2))
    print("  rod len", round(float(np.linalg.norm(gp - pr)), 2))
    print("  first/last pts", np.round(np.c_[x[:3], z[:3]], 2),
          np.round(np.c_[x[-3:], z[-3:]], 2))
