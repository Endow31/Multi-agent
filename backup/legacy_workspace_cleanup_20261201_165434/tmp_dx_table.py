import json, numpy as np
g=json.load(open('sim/results/e51_v5_dx.json',encoding='utf-8'))
for p in ['U_mid','U_left']:
  print('\nPORT',p)
  for k in [0.0,1.0]:
    for d in [0.0,30.0,70.0]:
      print(' k%d d%02d'%(k,d))
      for dx in [0,-12,-24,-36]:
        s=[r for r in g['rows'] if r['port']==p and r['delta']==d and r['kappa']==k and r['dx']==dx and r['L']>=16]
        f=sum(1 for r in s if r['fixed']['usable_hard']); a=sum(1 for r in s if r['reaim']['usable_hard'])
        print('  dx%3d fixed %d/%d reaim %d/%d'%(dx,f,len(s),a,len(s)))