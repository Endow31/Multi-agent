from pathlib import Path
p = Path("sim/exp_v6_closed_loop.py")
s = p.read_text(encoding="utf-8")
s = s.replace('''    g = P @ d + q
    act_lo = d <= lo + 1e-9
    act_hi = d >= hi - 1e-9
    kkt = np.max(np.abs(np.where(act_lo, np.maximum(g, 0.0),
                                 np.where(act_hi, np.maximum(-g, 0.0), g))))
    tacc["qp_kkt"] = max(tacc.get("qp_kkt", 0.0), float(kkt))''', '''    g = P @ d + q
    act_lo = d <= lo + 1e-9
    act_hi = d >= hi - 1e-9
    kkt = np.max(np.where(act_lo, np.minimum(g, 0.0),
                          np.where(act_hi, np.maximum(g, 0.0), g)))
    tacc["qp_kkt"] = max(tacc.get("qp_kkt", 0.0), float(np.max(np.abs(kkt))))''')
p.write_text(s, encoding="utf-8", newline="\n")

p = Path("sim/exp_v6_closed_loop.py")
s = p.read_text(encoding="utf-8")
s = s.replace('''    roll = 0.0
    psi = 0.0
    rho = 0.0''', '''    roll = 0.0
    psi = 0.0
    rho = 0.0''')
# add roll trust/weight change
s = s.replace("DROLL_MAX = 25.0", "DROLL_MAX = 25.0\nDROLL_TRUST = 8.0")
s = s.replace("trust = np.array([4.0, 6.0, 25.0, DROLL_MAX, 8.0, 4.0])", "trust = np.array([4.0, 6.0, 25.0, DROLL_TRUST, 8.0, 4.0])")
s = s.replace("lo = np.array([BETA_MIN - x[0], -25.0, S_MIN - x[2], -DROLL_MAX,\n                   PSI_MIN - x[4], RHO_MIN - x[5]])", "lo = np.array([BETA_MIN - x[0], -25.0, S_MIN - x[2], -DROLL_TRUST,\n                   PSI_MIN - x[4], RHO_MIN - x[5]])")
s = s.replace("hi = np.array([BETA_MAX - x[0], 25.0, S_MAX - x[2], DROLL_MAX,\n                   PSI_MAX - x[4], RHO_MAX - x[5]])", "hi = np.array([BETA_MAX - x[0], 25.0, S_MAX - x[2], DROLL_TRUST,\n                   PSI_MAX - x[4], RHO_MAX - x[5]])")
p.write_text(s, encoding="utf-8", newline="\n")
print("patched")
