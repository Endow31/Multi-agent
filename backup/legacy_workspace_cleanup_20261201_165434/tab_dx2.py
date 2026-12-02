import json,numpy as np
d=json.load(open('sim/results/e51_v5_dx.json',encoding='utf-8'))
for k in [0.0,1.0]:
 print('\nKAPPA',k)
 for de in [0,30,70]:
  print(' delta',de)
  for p in ['U_mid','U_left','U_right','L_low']:
   for dx in [0,-12,-24,-36]:
    s=[r for r in d['rows'] if r['kappa']==k and r['delta']==de and r['port']==p and r['dx']==dx]
    if not s: continue
    fh=sum(1 for r in s if r['fixed']['usable_hard']); rh=sum(1 for r in s if r['reaim']['usable_hard'])
    print('  %-7s dx%3d fixed %d/%d reaim %d/%d meanV f%.2f r%.2f'%(p,dx,fh,len(s),rh,len(s),np.mean([r['fixed']['V'] or 0 for r in s]),np.mean([r['reaim']['V'] or 0 for r in s])))
