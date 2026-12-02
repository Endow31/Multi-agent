import sys
import numpy as np

sys.path.insert(0, "sim")
import scene_v6 as s6

for psi in [50, 52, 54, 56, 58, 60]:
    pos, nrm, t, n = s6.target_patch(psi, 16.0, lam=1.0)
    ok, gaps = s6.separation(t, psi, 16.0)
    ok2, gaps2 = s6.separation(pos, psi, 16.0)
    print(psi, "center", np.round(t, 3), "center_ok", ok.mean(),
          "patch_ok", ok2.mean(), "gapc", round(float(gaps[0]), 2))
    if 0 < ok2.mean() < 1:
        bad = pos[~ok2]
        print("   uncovered pts x range", np.round(bad[:, 0].min(), 2),
              np.round(bad[:, 0].max(), 2), "z range", np.round(bad[:, 2].min(), 2),
              np.round(bad[:, 2].max(), 2), "n", len(bad))
    x, z = s6._curve_cached(psi, 16.0, 481)
    print("   curve free edge", round(float(x[-1]), 2), round(float(z[-1]), 2),
          "x range", round(float(x.min()), 2), round(float(x.max()), 2))
