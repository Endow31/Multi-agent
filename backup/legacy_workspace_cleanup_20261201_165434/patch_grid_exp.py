import io
p='sim/exp_v5_grid.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''                        best = s5.search_pose(P, port, delta, pos, nrm, t, u0,
                                             s_range=(60, 240), polar_max=30.0,
                                             n_polar=6, n_az=16, n_s=22,
                                             require_hard=True)''','''                        best = s5.search_pose(P, port, delta, pos, nrm, t, u0,
                                             s_range=(60, 240), polar_max=30.0,
                                             n_polar=6, n_az=16, n_s=22,
                                             require_hard=True) if sep.mean() >= 0.90 else None''')
io.open(p,'w',encoding='utf-8').write(s)
print('grid requires exposure>=0.90')
