import json, numpy as np
d=json.load(open('sim/results/e51_v5_dx.json',encoding='utf-8'))
for k in [0.0,1.0]:
 print('\nKAPPA',k)
 for p in ['U_mid','U_left','U_right','L_low']:
  for de in [0,30,70]:
   s=[r for r in d['rows'] if r['kappa']==k and r['port']==p and r['delta']==de]
   if not s: continue
   print(p,de,[(r['dx'],r['L'],round(r['exposed'],2),None if r['fixed']['V'] is None else round(r['fixed']['V'],2),r['fixed']['usable_hard'],None if r['reaim']['V'] is None else round(r['reaim']['V'],2),r['reaim']['usable_hard']) for r in s])
