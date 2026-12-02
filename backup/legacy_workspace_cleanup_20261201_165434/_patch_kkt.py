from pathlib import Path
p = Path("sim/exp_v6_closed_loop.py")
s = p.read_text(encoding="utf-8")
s = s.replace('''    tacc["qp_iters"] += int(res.nit)
    tacc["qp_kkt"] = max(tacc.get("qp_kkt", 0.0),
                         float(np.max(np.abs(P @ d + q))))
    return x_new, float(np.linalg.norm(d)), J''', '''    tacc["qp_iters"] += int(res.nit)
    # Projected-gradient KKT residual: a coordinate at an active bound is
    # optimal if its gradient points INTO the feasible box, not if g=0.
    g = P @ d + q
    act_lo = d <= lo + 1e-9
    act_hi = d >= hi - 1e-9
    kkt = np.max(np.abs(np.where(act_lo, np.maximum(g, 0.0),
                                 np.where(act_hi, np.maximum(-g, 0.0), g))))
    tacc["qp_kkt"] = max(tacc.get("qp_kkt", 0.0), float(kkt))
    return x_new, float(np.linalg.norm(d)), J''')
p.write_text(s, encoding="utf-8", newline="\n")
print("patched kkt")
