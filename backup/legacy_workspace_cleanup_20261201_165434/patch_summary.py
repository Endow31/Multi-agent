from pathlib import Path
p=Path('sim/exp_v5_summary.py'); s=p.read_text(encoding='utf-8')
s=s.replace('''out = dict(version="v5.0", generated="2026-11-30", Vstar=VSTAR, theta_max=g50["theta_max"], fov_half=g50["fov_half"],''','''out = dict(version="v5.0", generated="2026-11-30", Vstar=VSTAR, theta_max=g50["theta_max"], fov_half=g50["fov_half"],
           model=dict(kappa="0=fixed deep bed; 1=surface-attached; no interpolation",
                      roll="horizon tilt after derotation choice",
                      insertion="along-shaft only; not a free lever"),''')
s=s.replace('''           grid=dict(rows=[dict(port=r["port"], delta=r["delta"], kappa=r["kappa"], L=r["L"],
                                V=r["V"], beta=r["beta"], theta=r["theta"], alpha=r["alpha"],
                                cover=r["cover"], ctr=r["ctr"], depth=r["depth"],
                                roll=r["roll"], clearance=r["clearance"], exposed=r["exposed"],
                                usable_hard=r["usable_hard"])''','''           grid=dict(rows=[dict(port=r["port"], delta=r["delta"], kappa=r["kappa"], L=r["L"],
                                V=r["V"], beta=r["beta"], theta=r["theta"], alpha=r["alpha"],
                                cover=r["cover"], ctr=r["ctr"], depth=r["depth"],
                                roll=r["roll"], roll_eff=r.get("roll_eff"),
                                clearance=r["clearance"], exposed=r["exposed"],
                                sep_frac=r.get("sep_frac"), usable_hard=r["usable_hard"])''')
p.write_text(s,encoding='utf-8')
print('patched summary')
