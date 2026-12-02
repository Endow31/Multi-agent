import sys, numpy as np
sys.path.insert(0, 'sim')
import scene_v6 as s6
p = np.asarray(s6.PORTS['U_mid'][0], float)
for psi in (56, 64, 68, 72):
    pos, nrm, t, n = s6.target_patch(psi, 10, lam=1.0)
    b = s6.search_pose(p, 30, psi, 10, kappa=1.0, require_hard=False, refine=1)
    print(psi, 't', np.round(t, 1), 'pin', None if b is None else (round(b['V'], 3), round(b['beta'], 1), round(b['depth'], 1), b['usable_hard'], np.round(b['tip'], 1)))
