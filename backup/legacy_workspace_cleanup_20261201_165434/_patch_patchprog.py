from pathlib import Path
p = Path('sim/exp_v6_closed_loop.py')
s = p.read_text(encoding='utf-8')
s = s.replace('''    pos, nrm, t, n = s6.target_patch(psi, rho, lam=kappa)
    axis = s5.roll_axis(u, s6.DELTAS[1], roll)''', '''    pos, nrm, t, n = s6.target_patch(psi, rho, lam=kappa)
    axis = s5.roll_axis(u, s6.DELTAS[1], roll)''')
s = s.replace('''    exposed = float(s6.separation(t, psi, rho)[0].mean())
    progress, _, _ = s6.exposure_progress(t, psi, rho)''', '''    # Use the full ROI patch for both the exposure value and its smooth proxy.
    # A centre-only proxy reaches 1.0 while the trailing edge is still under
    # the sheet, which made the local QP stop at 43% geometric exposure.
    exposed = float(s6.separation(pos, psi, rho)[0].mean())
    progress, _, _ = s6.exposure_progress(pos, psi, rho)''')
p.write_text(s, encoding='utf-8', newline='\n')
print('patched')
