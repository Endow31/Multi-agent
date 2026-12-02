from pathlib import Path
p = Path("sim/controller_v62.py")
s = p.read_text(encoding="utf-8")
s = s.replace('''    if e["F_r"] >= force_frac * F_MAX:
        return "force"
    if hard_violation(e) > 1e-9:
        return "hard"''', '''    if e["F_r"] >= force_frac * F_MAX:
        return "force"
    if hard_violation(e) > 1e-9:
        return "hard"
    # Degenerate zero-exposure state: the sheet still covers the ROI, so no
    # geometric term (centring, standoff, roll) carries a gradient.  A 3-D
    # pose search from the current fold can find a view that the local QP
    # cannot, which is precisely the slow-layer job.
    if e["cover"] <= 0.02 and e["V"] <= 1e-9:
        return "zero_gradient"''', 1)
s = s.replace('''            if rows:
                g2 = int(rows[0]["g"])
                xs, es = initial_scope(port, g2)
                if xs is not None:
                    # Seed the new grasp at the slow layer's fold angle, and
                    # never regress the fold we have already paid for.
                    xs[0] = max(float(xs[0]), float(rows[0]["psi"]),
                                float(x[0]))
                    es = evaluate(port, g2, xs)
                    if hard_violation(es) <= hard_violation(en) + 1e-9:
                        gidx, x, en = g2, project(xs), es
                        events.append(dict(step=steps, reason=reason, g=g2,
                                           psi=float(x[0]), V=float(en["V"])))''', '''            if rows:
                g2 = int(rows[0]["g"])
                xs, es = initial_scope(port, g2, psi=float(rows[0]["psi"]))
                if xs is not None:
                    es = evaluate(port, g2, project(xs))
                    if hard_violation(es) <= hard_violation(en) + 1e-9:
                        gidx, x, en = g2, project(xs), es
                        events.append(dict(step=steps, reason=reason, g=g2,
                                           psi=float(x[0]), V=float(en["V"])))''', 1)
p.write_text(s, encoding="utf-8", newline="\n")
print("ok")
