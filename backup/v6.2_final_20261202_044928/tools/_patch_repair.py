from pathlib import Path
p = Path("sim/controller_v62.py")
s = p.read_text(encoding="utf-8")
s = s.replace('''    t2 = time.perf_counter()
    v0 = hard_violation(e0)
    best_x, best_e, best_c, best_f = x0, e0, c0, f0
    step = 1.0
    n_eval = 0''', '''    t2 = time.perf_counter()
    v0 = hard_violation(e0)
    best_x, best_e, best_c, best_f = x0, e0, c0, f0
    step = 1.0
    n_eval = 0
    # If the current state is already outside the hard set, do not optimise
    # picture quality: first find a coordinate step that reduces the physical
    # violation.  Without this, a pose that grazes the flap can be "improved"
    # in V while remaining unsafe, and the backtracking test would accept it.
    if v0 > 1e-9:
        cand = []
        for k in range(x0.size):
            if tr[k] <= 1e-6:
                continue
            for sgn in (-1.0, 1.0):
                xt = project(x0.copy())
                xt[k] += sgn * tr[k]
                ct, et = cost_terms(port, gidx, xt)
                n_eval += 1
                if et is None:
                    continue
                cand.append((hard_violation(et), scalar_cost(ct, w), xt, et, ct))
        if cand:
            cand.sort(key=lambda z: (z[0], z[1]))
            v1, f1, xt, et, ct = cand[0]
            if v1 < v0 - 1e-9:
                best_x, best_e, best_c, best_f = xt, et, ct, f1
        tv = time.perf_counter() - t2
        return best_x, best_e, dict(jac=tj, qp=tq, verify=tv,
                                    total=time.perf_counter() - t0,
                                    cost=float(best_f), viol=float(v0),
                                    feasible=False, n_eval=n_eval)''', 1)
p.write_text(s, encoding="utf-8", newline="\n")
print("ok")
