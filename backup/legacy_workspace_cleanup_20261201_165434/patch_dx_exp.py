import io
p='sim/exp_v5_dx.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''def best_at(P, port, delta, pos, nrm, t, u0, derotate=True):
    return s5.search_pose(P, port, delta, pos, nrm, t, u0, s_range=(60, 240),
                          polar_max=30.0, n_polar=5, n_az=14, n_s=18,
                          require_hard=True, derotate=derotate)''','''def best_at(P, port, delta, pos, nrm, t, u0, derotate=True, exposed=None):
    if exposed is not None and float(np.mean(exposed)) < 0.90:
        return None
    return s5.search_pose(P, port, delta, pos, nrm, t, u0, s_range=(60, 240),
                          polar_max=30.0, n_polar=5, n_az=14, n_s=18,
                          require_hard=True, derotate=derotate)''')
s=s.replace('''                        b = best_at(P, port, delta, pos, nrm, t, u0)''','''                        b = best_at(P, port, delta, pos, nrm, t, u0, exposed=sep)''')
io.open(p,'w',encoding='utf-8').write(s)
print('dx requires exposure')
