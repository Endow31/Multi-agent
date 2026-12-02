from pathlib import Path
p = Path("sim/controller_v62.py")
s = p.read_text(encoding="utf-8")
s = s.replace('''    if prev_e is not None and e["cover"] < 0.995:
        if e["cover"] <= prev_e["cover"] + 1e-4 and stagnated_steps >= 2:
            return "stall"
    if prev_e is not None and e["V"] <= prev_e["V"] + 1e-4 and e["V"] < s62.VSTAR:
        return "local_min"''', '''    # Only re-plan once the sheet has actually opened: a still-covering flap
    # produces a zero-gradient plateau at V=0, and calling that a "local
    # minimum" would fire on every episode before the first fold.
    if prev_e is not None and e["cover"] >= 0.50 and e["cover"] < 0.995:
        if e["cover"] <= prev_e["cover"] + 1e-4 and stagnated_steps >= 2:
            return "stall"
    if (prev_e is not None and e["cover"] >= 0.50
            and e["V"] <= prev_e["V"] + 1e-4 and e["V"] < s62.VSTAR):
        return "local_min"''', 1)
s = s.replace('''            if rows:
                g2 = int(rows[0]["g"])
                xs, es = initial_scope(port, g2)
                if xs is not None and hard_violation(es) <= hard_violation(en):
                    gidx, x, en = g2, project(xs), es
                    events.append(dict(step=steps, reason=reason, g=g2,
                                       psi=float(x[0]), V=float(en["V"])))''', '''            if rows:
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
                                           psi=float(x[0]), V=float(en["V"])))''', 1)
p.write_text(s, encoding="utf-8", newline="\n")
print("ok")
