from pathlib import Path
p=Path('sim/exp_v6_closed_loop.py')
s=p.read_text(encoding='utf-8')
old='''            if mode == "C":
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
new='''            if mode == "C" and k == 0:
                # Slow layer, executed once at the start: a coarse joint
                # plan over the fold and a genuinely admissible 4-DoF scope
                # pose.  It is causal (it uses only the current scene model),
                # and it is deliberately coarse: the fast QP owns tracking.
                # A pull-only seed was insufficient: it parked the system on a
                # low-V exposure plateau where the local QP could not recover.
                best_seed = None
                for rho_seed in (10.0, 12.0, 14.0, 16.0, 18.0, 20.0):
                    for psi_seed in np.arange(40.0, 140.1, 4.0):
                        got = s6.search_pose(port, s6.DELTAS[1], float(psi_seed),
                                             float(rho_seed), kappa=kappa,
                                             require_hard=True, refine=0,
                                             polar_max=22.0, n_polar=5, n_az=14,
                                             n_s=16)
                        if got is None:
                            continue
                        key = (float(psi_seed) + 0.5 * float(rho_seed),
                               -float(got["V"]))
                        if best_seed is None or key < best_seed[0]:
                            uu = np.asarray(got["shaft"], float)
                            x_seed = np.array([
                                float(got["beta"]),
                                float(np.degrees(np.arctan2(uu[1], uu[0]))),
                                float(got["s"]), float(got["roll"]),
                                float(psi_seed), float(rho_seed)])
                            best_seed = (key, x_seed)
                if best_seed is not None:
                    x = project(best_seed[1])
                    print("  C slow plan: psi=%.1f rho=%.1f beta=%.1f s=%.1f V=%.3f" %
                          (x[4], x[5], x[0], x[2],
                           true_eval(x, port, kappa)["V"]), flush=True)
'''
assert old in s
p.write_text(s.replace(old,new),encoding='utf-8')
print('patched')
