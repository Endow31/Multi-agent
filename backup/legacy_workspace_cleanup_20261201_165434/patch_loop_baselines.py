from pathlib import Path
p=Path('sim/exp_v5_closed_loop.py'); s=p.read_text(encoding='utf-8')
s=s.replace('''Baselines
  B0 offline-best single fixed pose over the whole trajectory
  B1 fixed offline pose, never re-aimed
  B2 occlusion-only (ramp L, keep pose)
  B3 serial "pull first, then aim"
  C  joint constrained QP (scope + pull together)
"""''','''Baselines
  B0 offline-best single fixed pose over the whole trajectory
  B1 fixed nominal pose (searched once at L=24, dx=0), never re-aimed
  B2 occlusion-only fixed scope (ramp L, keep the nominal pose)
  B2o occlusion-only with a free scope: re-solve the best admissible pose
      for every state after each pull (an oracle, not a causal controller)
  B3 serial "pull first, then aim"
  C  joint constrained QP with slow-layer pull seed (scope + pull together)
  C-local same QP without the slow-layer seed
"""''')
s=s.replace('''        t0 = time.perf_counter()
        if mode in ("B0", "B1"):
            e = true_eval(fixed, port, dx)
        elif mode == "B2":
            fixed[4] = min(L_MAX, fixed[4] + 1.5)
            e = true_eval(fixed, port, dx)''','''        t0 = time.perf_counter()
        if mode in ("B0", "B1"):
            e = true_eval(fixed, port, dx)
        elif mode == "B2":
            fixed[4] = min(L_MAX, fixed[4] + 1.5)
            e = true_eval(fixed, port, dx)
        elif mode == "B2o":
            fixed[4] = min(L_MAX, fixed[4] + 1.5)
            P = s5.mesh(fixed[4])
            pos, nrm, tt, _ = s5.target_patch(dx, 0, P, lam=KAPPA)
            bb = s5.search_pose(P, port, DELTA, pos, nrm, tt, u0,
                                s_range=(60, 240), polar_max=30.0, n_polar=6,
                                n_az=16, n_s=22, require_hard=False, kappa=KAPPA)
            if bb is not None:
                uu = s5.unit(np.asarray(bb["tip"], float) - port)
                oracle[:] = [float(np.degrees(np.arcsin(abs(uu[2])))),
                             float(np.degrees(np.arctan2(uu[1], uu[0]))),
                             float(bb["s"]), float(bb["roll"]), fixed[4]]
            e = true_eval(oracle, port, dx)''')
s=s.replace('''    rows = []
    for k in range(nsteps):
        dx = dx_end * k / (nsteps - 1)''','''    rows = []
    oracle = fixed.copy()
    for k in range(nsteps):
        dx = dx_end * k / (nsteps - 1)''')
s=s.replace('''        x_used = fixed if mode in ("B0", "B1", "B2") else x''','''        x_used = fixed if mode in ("B0", "B1", "B2") else (oracle if mode == "B2o" else x)''')
s=s.replace('''    for mode in ("B0", "B1", "B2", "B3", "C", "C-local"):''','''    for mode in ("B0", "B1", "B2", "B2o", "B3", "C", "C-local"):''')
# timing: avoid double-counting true_eval in verify (it is the verification)
s=s.replace('''    timing={k: float(v) for k, v in tacc.items() if k != "qp_iters"},''','''    timing={k: float(v) for k, v in tacc.items() if k != "qp_iters"},''')
p.write_text(s,encoding='utf-8')
print('patched closed loop baselines')
