import json
d=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
for r in d['rows'][:12]: print(r['port'],r['delta'],r['kappa'],r['L'],r['roll'],r['roll_eff'])
