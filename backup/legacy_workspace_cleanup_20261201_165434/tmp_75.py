import json,numpy as np
d=json.load(open('sim/results/e51_v5_dx.json',encoding='utf-8'))
for k in [0.0,1.0]:
  for de in [0.0,30.0,70.0]:
    print('U_mid k%d d%d'%(k,de))
    for dx in [0,-12,-24,-36]:
      s=[r for r in d['rows'] if r['port']=='U_mid' and r['delta']==de and r['kappa']==k and r['dx']==dx]
      f=[r for r in s if r['fixed']['usable_hard']]; rr=[r for r in s if r['reaim']['usable_hard']]
      fl=min([r['L'] for r in f]) if f else None; rl=min([r['L'] for r in rr]) if rr else None
      v44=[r['fixed']['V'] for r in s if r['L']==44][0]
      print(dx,'fixed firstL',fl,'reaim firstL',rl,'Vfix44',round(v44,3) if v44 is not None else None)