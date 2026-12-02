from pathlib import Path
p = Path("sim/controller_v62.py")
s = p.read_text(encoding="utf-8")
s = s.replace("""    v += max(0.0, e["F_r"] - F_MAX) * 20.0
    v += max(0.0, e["eps_max"] - EPS_SAFE) * 20.0
    v += max(0.0, e["L_trocar"] - 60.0) * 0.5
    v += max(0.0, e["roll_res"] - 24.0) * 0.2
    return float(v)""", """    v += max(0.0, e["F_r"] - F_MAX) * 20.0
    v += max(0.0, e["eps_max"] - EPS_SAFE) * 20.0
    v += max(0.0, e["L_trocar"] - 60.0) * 0.5
    v += max(0.0, e["roll_res"] - 24.0) * 0.2
    v += 2.0 * s62.clearance_violation(e["clearance"])
    return float(v)""", 1)
s = s.replace('''def _finite(e):
    return (e is not None and np.isfinite(e["V"])
            and np.isfinite(e["depth"]) and np.isfinite(e["cover"]))''', '''def _finite(e):
    return (e is not None and np.isfinite(e["V"])
            and np.isfinite(e["depth"]) and np.isfinite(e["cover"])
            and e.get("clearance_ok", True))''', 1)
p.write_text(s, encoding="utf-8", newline="\n")
print("ok")
