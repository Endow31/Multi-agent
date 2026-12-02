import io
p='sim/metrics_v5.py'
s=io.open(p,encoding='utf-8').read()
s=s.replace('''    ctr = centering(g["res"])
    # aggregate: mean centering over visible points; usable weighted by centering
    mean_res = float(np.mean(g["res"][vis])) if vis.any() else float("nan")''','''    ctr = centering(g["res"])
    visible_any = vis.any()
    inc_frac = float(np.mean(g["inc_ok"][vis])) if visible_any else 0.0
    # aggregate: mean centering over visible points; usable weighted by centering
    mean_res = float(np.mean(g["res"][vis])) if visible_any else float("nan")''')
s=s.replace('''        fov=float(g["fov"].mean()), theta=float(np.mean(g["theta"][vis])) if vis.any() else None,
        theta_max=float(np.max(g["theta"][vis])) if vis.any() else None,''','''        fov=float(g["fov"].mean()), theta=float(np.mean(g["theta"][vis])) if visible_any else None,
        theta_max=float(np.max(g["theta"][vis])) if visible_any else None,
        inc_ok_frac=inc_frac,''')
io.open(p,'w',encoding='utf-8').write(s)
print('added inc_ok_frac')
