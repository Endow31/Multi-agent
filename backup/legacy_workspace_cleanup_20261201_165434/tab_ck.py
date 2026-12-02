import json, numpy as np
g=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
for k in [0.0,1.0]:
 print('K',k)
 for L in [20,24,28,32,36,40,44]:
  for p in g['ports']:
   rs=[r for r in g['rows'] if r['kappa']==k and r['L']==L and r['port']==p]
   hard=[r['delta'] for r in rs if r['usable_hard']]
   print(' L%2d %-7s hard %s'%(L,p,hard))
