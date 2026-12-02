import io
p='sim/scene_v5.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''def search_pose(P, port, delta, pos, nrm, target, nominal_u, s_range=(50, 170),
                polar_max=32.0, n_polar=8, n_az=20, n_s=25, down_only=True):''','''def search_pose(P, port, delta, pos, nrm, target, nominal_u, s_range=(50, 170),
                polar_max=32.0, n_polar=8, n_az=20, n_s=25, down_only=True,
                beta_range=(20.0, 35.0), derotate=True):''')
s=s.replace('''            C = port + s * u
            if not (0.0 <= C[2] <= 85.0):
                continue
            r = best_roll(u, delta, C, target)
            ax = roll_axis(u, delta, r)
            if down_only and ax[2] >= -1e-6:
                continue''','''            C = port + s * u
            if not (0.0 <= C[2] <= 85.0):
                continue
            beta = float(np.degrees(np.arcsin(abs(u[2]))))
            if beta_range is not None and not (beta_range[0] - 1e-9 <= beta <= beta_range[1] + 1e-9):
                continue
            r = best_roll(u, delta, C, target)
            ax = roll_axis(u, delta, r)
            if down_only and ax[2] >= -1e-6:
                continue''')
s=s.replace('''            e = m.evaluate(P, C, port, delta, r, pos, nrm)''','''            e = m.evaluate(P, C, port, delta, r, pos, nrm, derotate=derotate)''')
s=s.replace('''            key = (e["usable"], e["ctr"], e["V"], -abs(e["beta"] - 28.0))''','''            # Rank by the coverage-aware V first, then centering and the
            # clinically preferred shallow approach.  beta is already a hard
            # 20-35 deg constraint; this only breaks ties.
            key = (e["V"], e["usable"], e["ctr"], -abs(e["beta"] - 28.0))''')
io.open(p,'w',encoding='utf-8').write(s)
print('patched search beta')
