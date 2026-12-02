import io
p='sim/exp_v5_closed_loop.py'
s=io.open(p,encoding='utf-8').read()
start=s.index('def grad_fd(')
end=s.index('def project_safe(')
new='''def grad_fd(x, port, dx, h=None, tacc=None):
    """Finite-difference gradient of a smooth surrogate for V.

    V itself is piecewise flat when the ROI leaves the FOV; differentiating
    that gives zero almost everywhere.  We therefore differentiate a smooth
    score:
        J = exposure * standoff * mean(ctr over visible) * penalised incidence
    and use the hard gates only in the verify layer.  This is the standard
    "smooth surrogate + hard projection" split.
    """
    h = np.array([0.5, 0.5, 2.0, 1.0, 1.0]) if h is None else np.asarray(h, float)
    f0 = surrogate(evaluate_x(x, port, dx))
    g = np.zeros(NX)
    t0 = time.perf_counter()
    for i in range(NX):
        xp = x.copy(); xm = x.copy()
        xp[i] += h[i]; xm[i] -= h[i]
        g[i] = (surrogate(evaluate_x(xp, port, dx)) -
                surrogate(evaluate_x(xm, port, dx))) / (2.0 * h[i])
    if tacc is not None:
        tacc["grad"] += time.perf_counter() - t0
    return g, f0


def surrogate(e):
    """Smooth, differentiable proxy of exposure quality (not a success test)."""
    if e is None:
        return 0.0
    th = 0.0 if e["theta"] is None else float(e["theta"])
    inc = float(np.exp(-max(0.0, th - 55.0) / 12.0))
    ctr = 0.0 if e["ctr"] is None else float(e["ctr"])
    cov = 0.0 if e["cover"] is None else float(e["cover"])
    so = 0.0 if e["standoff"] is None else float(e["standoff"])
    return cov * ctr * so * inc


'''
s=s[:start]+new+s[end:]
# objective() is still used for baselines; keep it but base it on surrogate for consistency
s=s.replace('''def objective(e):
    if e is None:
        return -1.0
    return float(e["V"]) if e["usable_hard"] else float(e["V"]) * 0.5''','''def objective(e):
    """Baseline score: actual V (hard success is reported separately)."""
    if e is None:
        return 0.0
    return float(e["V"])''')
io.open(p,'w',encoding='utf-8').write(s)
print('smooth surrogate gradient')
