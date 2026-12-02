import json
d=json.load(open('sim/results/e51_v5_dx.json',encoding='utf-8'))
for de in [0.0,30.0,70.0]:
 print('d',de)
 for dx in [0,-12,-24,-36]:
  s=[r for r in d['rows'] if r['port']=='U_mid' and r['delta']==de and r['kappa']==1.0 and r['dx']==dx]
  print(dx,[(r['L'],r['fixed']['usable_hard'],None if r['fixed']['V'] is None else round(r['fixed']['V'],2),r['reaim']['usable_hard'],None if r['reaim']['V'] is None else round(r['reaim']['V'],2)) for r in s])