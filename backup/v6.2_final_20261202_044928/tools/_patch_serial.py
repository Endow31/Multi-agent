from pathlib import Path
p = Path("sim/protocol_v62.py")
s = p.read_text(encoding="utf-8")
s = s.replace('''    while x[0] < psi_target - 1e-9 and steps < budget:
        x[0] = min(psi_target, x[0] + PSI_STEP)
        e = ctrl.evaluate(port, gidx, x)
        steps += 1
    Fpeak = e["F_r"]''', '''    while x[0] < psi_target - 1e-9 and steps < budget:
        x[0] = min(psi_target, x[0] + PSI_STEP)
        e = ctrl.evaluate(port, gidx, x)
        steps += 1
        if ctrl.hard_violation(e) > 0.0:
            break
    Fpeak = e["F_r"]''', 1)
p.write_text(s, encoding="utf-8", newline="\n")
print("ok")
