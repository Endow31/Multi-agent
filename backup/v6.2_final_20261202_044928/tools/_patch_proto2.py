from pathlib import Path
p = Path("sim/protocol_v62.py")
s = p.read_text(encoding="utf-8")
# B_fixed: continue raising psi while hard_violation stays non-increasing.
s = s.replace('''        ct, en = ctrl.cost_terms(port, gidx, xn)
        if en is None:
            break
        x, e = xn, en
        Fpeak = max(Fpeak, e["F_r"])
        steps += 1
        if e["usable_hard"] or e["F_r"] >= ctrl.F_MAX * 0.98:
            break''', '''        ct, en = ctrl.cost_terms(port, gidx, xn)
        if en is None:
            break
        # Aggressive retraction does not knowingly violate safety: it stops
        # before the first pose that is worse than the current one.  This is
        # the fair "push until the safety limit" baseline, not a suicidal one.
        if ctrl.hard_violation(en) > ctrl.hard_violation(e) + 1e-9:
            break
        x, e = xn, en
        Fpeak = max(Fpeak, e["F_r"])
        steps += 1
        if e["usable_hard"] or e["F_r"] >= ctrl.F_MAX * 0.98:
            break''', 1)
# B_serial: same rule while it retracts; then camera-only chase.
s = s.replace('''    while x[0] < psi_target - 1e-9 and steps < budget:
        x[0] = min(psi_target, x[0] + PSI_STEP)
        e = ctrl.evaluate(port, gidx, x)
        steps += 1
        if ctrl.hard_violation(e) > 0.0:
            break
    Fpeak = e["F_r"]''', '''    prev = e
    while x[0] < psi_target - 1e-9 and steps < budget:
        xn = x.copy()
        xn[0] = min(psi_target, x[0] + PSI_STEP)
        en = ctrl.evaluate(port, gidx, xn)
        if ctrl.hard_violation(en) > ctrl.hard_violation(prev) + 1e-9:
            break
        x, e, prev = xn, en, en
        steps += 1
    Fpeak = e["F_r"]''', 1)
p.write_text(s, encoding="utf-8", newline="\n")
print("ok")
