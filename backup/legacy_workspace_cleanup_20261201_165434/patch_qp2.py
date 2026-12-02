import io
p='sim/exp_v5_closed_loop.py'
s=io.open(p,encoding='utf-8').read()
# replace qp_step entirely
start=s.index('def qp_step(')
end=s.index('def run(')
new='''def qp_step(x, port, dx, tacc):
    """One constrained QP step on the 5-DoF joint model.

    The linear model is built on *incremental* variables d = x_next - x.  A
    purely quadratic trust-region objective with a first-order visibility
    term is used; roll and azimuth are handled as periodic through the trust
    region (no spurious +-180 deg box).
    """
    g, f0 = grad_fd(x, port, dx, tacc=tacc)
    # scale: beta/az deg, insertion mm, roll deg, L mm
    W = np.diag([1.0, 1.0, 0.05, 0.2, 0.5])
    P = W
    q = -0.25 * g
    # d box: trust region + hard physical limits on the absolute state
    lo = np.array([BETA_MIN - x[0], -20.0, S_MIN - x[2], -DROLL_MAX, L_MIN - x[4]])
    hi = np.array([BETA_MAX - x[0],  20.0, S_MAX - x[2],  DROLL_MAX, L_MAX - x[4]])
    A = np.eye(NX); u = hi.copy()
    A2 = -np.eye(NX); u2 = -lo.copy()
    A = np.vstack([A, A2]); u = np.concatenate([u, u2])
    t0 = time.perf_counter()
    solver = qp_admm.ADMMQP(P, q, A, np.full(len(u), -1e12), u,
                            max_iter=1200, eps_abs=1e-6, eps_rel=1e-6,
                            adapt=True, stall=50)
    d = solver.solve(z0=np.zeros(NX))
    tacc["qp"] += time.perf_counter() - t0
    tacc["qp_iters"] += solver.iters
    x_new = x + d
    x_new = project_safe(x_new)
    return x_new, f0, g


'''
s=s[:start]+new+s[end:]
io.open(p,'w',encoding='utf-8').write(s)
print('rewrote qp_step incremental')
