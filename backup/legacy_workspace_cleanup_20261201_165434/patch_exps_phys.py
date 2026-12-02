from pathlib import Path
import re
# grid
p=Path('sim/exp_v5_grid.py'); s=p.read_text(encoding='utf-8')
s=s.replace('''                        best = s5.search_pose(P, port, delta, pos, nrm, t, u0,
                                             s_range=(60, 240), polar_max=30.0,
                                             n_polar=6, n_az=16, n_s=22,
                                             require_hard=True) if sep.mean() >= 0.90 else None''','''                        exposed_ok = (sep.mean() >= 0.90) if kappa < 0.5 else True
                        best = s5.search_pose(P, port, delta, pos, nrm, t, u0,
                                             s_range=(60, 240), polar_max=30.0,
                                             n_polar=6, n_az=16, n_s=22,
                                             require_hard=True, kappa=kappa) if exposed_ok else None''')
s=s.replace('''                    row = dict(port=port_name, delta=delta, kappa=kappa, L=L,
                               beta_nom=s5.PORTS[port_name][1],''','''                    row = dict(port=port_name, delta=delta, kappa=kappa, L=L,
                               beta_nom=s5.PORTS[port_name][1],''')
s=s.replace('''                               exposed=float(sep.mean()), gap_min=float(clr.min()))''','''                               exposed=(1.0 if kappa >= 0.5 else float(sep.mean())),
                               sep_frac=float(sep.mean()), gap_min=float(clr.min()))''')
p.write_text(s,encoding='utf-8')
# dx
p=Path('sim/exp_v5_dx.py'); s=p.read_text(encoding='utf-8')
s=s.replace('''def best_at(P, port, delta, pos, nrm, t, u0, derotate=True, exposed=None):
    if exposed is not None and float(np.mean(exposed)) < 0.90:
        return None
    return s5.search_pose(P, port, delta, pos, nrm, t, u0, s_range=(60, 240),
                          polar_max=30.0, n_polar=5, n_az=14, n_s=18,
                          require_hard=True, derotate=derotate)''','''def best_at(P, port, delta, pos, nrm, t, u0, kappa=0.0, derotate=True, exposed=None):
    if kappa < 0.5 and exposed is not None and float(np.mean(exposed)) < 0.90:
        return None
    return s5.search_pose(P, port, delta, pos, nrm, t, u0, s_range=(60, 240),
                          polar_max=30.0, n_polar=5, n_az=14, n_s=18,
                          require_hard=True, derotate=derotate, kappa=kappa)''')
s=s.replace('''def eval_fixed(P, port, delta, C, roll, pos, nrm, derotate=True):''','''def eval_fixed(P, port, delta, C, roll, pos, nrm, kappa=0.0, derotate=True):''')
s=s.replace('''    e = m.evaluate(P, C, port, delta, roll, pos, nrm, derotate=derotate)''','''    e = m.evaluate(P, C, port, delta, roll, pos, nrm, kappa=kappa, derotate=derotate)''')
s=s.replace('''                    bref = best_at(P32, port, delta, pos32, nrm32, t32, u0)''','''                    bref = best_at(P32, port, delta, pos32, nrm32, t32, u0, kappa=kappa)''')
s=s.replace('''                        b = best_at(P, port, delta, pos, nrm, t, u0, exposed=sep)''','''                        b = best_at(P, port, delta, pos, nrm, t, u0, kappa=kappa, exposed=sep)''')
s=s.replace('''                             eval_fixed(P, port, delta, C, roll, pos, nrm))''','''                             eval_fixed(P, port, delta, C, roll, pos, nrm, kappa=kappa))''')
s=s.replace('''                        row = dict(port=port_name, delta=delta, kappa=kappa, dx=dx, L=L,
                                   exposed=float(sep.mean()), gap_min=float(clr.min()),''','''                        row = dict(port=port_name, delta=delta, kappa=kappa, dx=dx, L=L,
                                   exposed=(1.0 if kappa >= 0.5 else float(sep.mean())),
                                   sep_frac=float(sep.mean()), gap_min=float(clr.min()),''')
s=s.replace('''                                              usable_hard=False if b is None else bool(b["usable_hard"]),''','''                                              usable_hard=False if b is None else bool(b["usable_hard"]),''')
p.write_text(s,encoding='utf-8')
# insertion
p=Path('sim/exp_v5_insertion.py'); s=p.read_text(encoding='utf-8')
s=s.replace('''    b = s5.search_pose(P, port, delta, pos, nrm, t, u0, s_range=(60, 240),
                       polar_max=24.0, n_polar=4, n_az=12, n_s=16,
                       require_hard=True)''','''    b = s5.search_pose(P, port, delta, pos, nrm, t, u0, s_range=(60, 240),
                       polar_max=24.0, n_polar=4, n_az=12, n_s=16,
                       require_hard=True, kappa=kappa)''')
s=s.replace('''def ref_tip(P, port_name, delta, pos, nrm, t):''','''def ref_tip(P, port_name, delta, pos, nrm, t, kappa=0.0):''')
s=s.replace('''                    b = ref_tip(P, pn, delta, pos, nrm, t)''','''                    b = ref_tip(P, pn, delta, pos, nrm, t, kappa=k)''')
s=s.replace('''                        e = m.evaluate(P, C, port, delta, r, pos, nrm)''','''                        e = m.evaluate(P, C, port, delta, r, pos, nrm, kappa=k)''')
p.write_text(s,encoding='utf-8')
# roll
p=Path('sim/exp_v5_roll.py'); s=p.read_text(encoding='utf-8')
s=s.replace('''def evaluate_roll(P, port, delta, C, roll, pos, nrm, derotate):''','''def evaluate_roll(P, port, delta, C, roll, pos, nrm, kappa, derotate):''')
s=s.replace('''    e = m.evaluate(P, C, port, delta, roll, pos, nrm, derotate=derotate)''','''    e = m.evaluate(P, C, port, delta, roll, pos, nrm, kappa=kappa, derotate=derotate)''')
s=s.replace('''                e = evaluate_roll(P, port, r["delta"], C, roll, pos, nrm, der)''','''                e = evaluate_roll(P, port, r["delta"], C, roll, pos, nrm,
                                  r["kappa"], der)''')
p.write_text(s,encoding='utf-8')
# closed loop
p=Path('sim/exp_v5_closed_loop.py'); s=p.read_text(encoding='utf-8')
s=s.replace('''    e = m.evaluate(P, C, port, DELTA, roll, pos, nrm)''','''    e = m.evaluate(P, C, port, DELTA, roll, pos, nrm, kappa=KAPPA)''')
s=s.replace('''                        s_range=(60, 240), polar_max=30.0, n_polar=6,
                        n_az=16, n_s=22, require_hard=True)''','''                        s_range=(60, 240), polar_max=30.0, n_polar=6,
                        n_az=16, n_s=22, require_hard=True, kappa=KAPPA)''')
p.write_text(s,encoding='utf-8')
# scene fig
p=Path('sim/make_fig_v5_scene.py'); s=p.read_text(encoding='utf-8')
s=s.replace('''e = m.evaluate(P, TIP, PORT, DELTA, ROLL, pos, nrm)''','''e = m.evaluate(P, TIP, PORT, DELTA, ROLL, pos, nrm, kappa=KAPPA)''')
p.write_text(s,encoding='utf-8')
print('patched experiments')
