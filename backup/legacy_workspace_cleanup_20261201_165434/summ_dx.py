import json,numpy as np
d=json.load(open('sim/results/e51_v5_dx.json',encoding='utf-8'))
rows=d['rows']
print('rows',len(rows))
# fixed vs reaim hard success per port/delta/kappa across dx,L
for port in ['U_mid','U_left','U_right','L_low']:
 for de in [0,30,70]:
  for k in [0,1]:
   xs=[r for r in rows if r['port']==port and r['delta']==de and r['kappa']==k]
   fh=sum(1 for r in xs if r['fixed']['usable_hard']); rh=sum(1 for r in xs if r['reaim']['usable_hard'])
   print('%s d%2d k%d fixed %2d/%2d reaim %2d/%2d'%(port,de,k,fh,len(xs),rh,len(xs)))
