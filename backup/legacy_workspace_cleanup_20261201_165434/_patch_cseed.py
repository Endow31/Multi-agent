import re
from pathlib import Path
p=Path('sim/exp_v6_closed_loop.py')
s=p.read_text(encoding='utf-8')
old='''            if mode == "C":
                # Slow layer: follow the clinical pull plan with a 20 deg lead,
                # rather than jumping the fold to 75 deg at the first sample.
                lead = min(100.0, psi_k + 20.0)
                x[4] = max(float(x[4]), lead)
                x = project(x)
'''
new='''            if mode == "C":
                # Slow layer: choose the smallest arc-fold that makes the full
                # ROI patch geometrically clear, over a small radius set.  This
                # is a causal coarse search on the current state (no future
                # target knowledge); the fast QP then jointly re-aims scope and
                # retraction.  It is the layered counterpart of C-local, which
                # starts from the same state without the coarse pull seed.
                if float(x[4]) < 65.0:
                    best_seed = None
                    for rho_seed in (10.0, 12.0, 14.0, 16.0, 18.0, 20.0, 24.0):
                        for psi_seed in np.arange(max(float(x[4]), 40.0), 150.1, 2.0):
                            pos_s, nrm_s, t_s, n_s = s6.target_patch(
                                float(psi_seed), float(rho_seed), lam=kappa)
                            if s6.separation(pos_s, float(psi_seed), float(rho_seed))[0].mean() >= 0.90:
                                score = (float(psi_seed) + 0.8 * float(rho_seed),
                                         float(rho_seed))
                                if best_seed is None or score < best_seed[0]:
                                    best_seed = (score, float(psi_seed), float(rho_seed))
                                break
                    if best_seed is not None:
                        x[4] = best_seed[1]
                        x[5] = best_seed[2]
                        x = project(x)
'''
assert old in s
s=s.replace(old,new)
p.write_text(s,encoding='utf-8')
print('patched C seed')
