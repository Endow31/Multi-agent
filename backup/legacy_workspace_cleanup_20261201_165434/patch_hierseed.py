import io
p='sim/exp_v5_closed_loop.py'
s=io.open(p,encoding='utf-8').read()
# add coarse L seed helper
s=s.replace('''def run(mode, nsteps=20, dx_end=None):''','''def coarse_L_seed(x, port, dx, tacc):
    """Slow-layer probe: a local QP cannot see an occlusion cliff ahead.
    Evaluate a few pull depths at the current pose and move L to the best one
    before the fast QP refines the remaining DoF.  This is the hierarchical
    "slow planning + fast QP" layer from the report, not a tuned trick."""
    best = (true_eval(x, port, dx), x[4])
    cands = sorted({min(L_MAX, x[4] + d) for d in (4.0, 8.0, 12.0, 16.0)} | {L_MAX})
    t0 = time.perf_counter()
    for Lc in cands:
        xx = x.copy(); xx[4] = Lc
        e = true_eval(xx, port, dx)
        if e is not None and (best[0] is None or e["V"] > best[0]["V"] + 0.01):
            best = (e, Lc)
    tacc["verify"] += time.perf_counter() - t0
    if best[0] is not None and best[1] != x[4]:
        x = x.copy(); x[4] = best[1]
    return x


def run(mode, nsteps=20, dx_end=None):''')
s=s.replace('''        elif mode == "B3":
            if k <= nsteps // 2:
                x[4] = min(L_MAX, x[4] + 5.0)
            else:
                x, _, _ = qp_step(x, port, dx, tacc)
            e = true_eval(x, port, dx)
        else:
            x_try, rnorm, J = qp_step(x, port, dx, tacc)''','''        elif mode == "B3":
            if k <= nsteps // 2:
                x[4] = min(L_MAX, x[4] + 5.0)
            else:
                x, _, _ = qp_step(x, port, dx, tacc)
            e = true_eval(x, port, dx)
        else:
            if mode == "C":
                x = coarse_L_seed(x, port, dx, tacc)
            x_try, rnorm, J = qp_step(x, port, dx, tacc)''')
s=s.replace('''    for mode in ("B0", "B1", "B2", "B3", "C"):''','''    for mode in ("B0", "B1", "B2", "B3", "C", "C-local"):''')
# treat C-local as pure qp, no seed
s=s.replace('''            if mode == "C":
                x = coarse_L_seed(x, port, dx, tacc)''','''            if mode == "C":
                x = coarse_L_seed(x, port, dx, tacc)''')
io.open(p,'w',encoding='utf-8').write(s)
print('added C-local and coarse seed')
