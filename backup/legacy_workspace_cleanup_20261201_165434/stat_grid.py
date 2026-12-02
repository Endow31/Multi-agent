import json, numpy as np
g=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
for k in [0.0,1.0]:
 print('kappa',k)
 for de in [0,30,70]:
  for p in g['ports']:
   vals=[r for r in g['rows'] if r['kappa']==k and r['delta']==de and r['port']==p]
   hard=[r['L'] for r in vals if r['usable_hard']]
   print(' %-7s d%02d hard %d/%d first %s Vmax %.3f'%(p,de,len(hard),len(vals),min(hard) if hard else None,max([r['V'] for r in vals if r['V'] is not None] or [0])))
