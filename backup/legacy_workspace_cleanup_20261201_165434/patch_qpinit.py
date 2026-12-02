import io
p='sim/exp_v5_closed_loop.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''    P0 = s5.mesh(20.0)
    pos0, nrm0, t0, n0 = s5.target_patch(0, 0, P0, lam=KAPPA)''','''    # Start where the case becomes exposed (L=24), not at an arbitrary L=20:
    # below L=24 the ROI is still covered, so no view is informative.
    P0 = s5.mesh(24.0)
    pos0, nrm0, t0, n0 = s5.target_patch(0, 0, P0, lam=KAPPA)''')
s=s.replace('''    x = np.array([beta_init, az_init, float(b0["s"]), float(b0["roll"]), 20.0])''','''    x = np.array([beta_init, az_init, float(b0["s"]), float(b0["roll"]), 24.0])''')
s=s.replace('''    fixed_L = 20.0''','''    fixed_L = 24.0''')
s=s.replace('''L_MIN, L_MAX = 8.0, 44.0''','''L_MIN, L_MAX = 18.0, 44.0''')
io.open(p,'w',encoding='utf-8').write(s)
print('QP starts at L=24 and L_MIN=18')
