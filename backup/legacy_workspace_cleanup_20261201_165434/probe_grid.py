import json, numpy as np
g=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
for k in [0.0,1.0]:
 print('\nKAPPA',k)
 for L in [16,20,24,32,40,44]:
  s=[r for r in g['rows'] if r['kappa']==k and r['L']==L]
  print('L',L, [(r['port'],r['delta'],None if r['V'] is None else round(r['V'],2),r['usable_hard'],None if r['cover'] is None else round(r['cover'],2),None if r['exposed'] is None else round(r['exposed'],2)) for r in s])
