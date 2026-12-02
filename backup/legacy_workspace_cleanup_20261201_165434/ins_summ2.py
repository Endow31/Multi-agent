import json
d=json.load(open('sim/results/e52_v5_insertion.json',encoding='utf-8'))
rows=d['rows']
for k in [0,1]:
 print('\nkappa',k)
 for port in d['ports']:
  for de in [0,30,70]:
   xs=[r for r in rows if r['port']==port and r['delta']==de and r['kappa']==k and r['L']==32 and r['V'] is not None]
   if not xs: print(port,de,'none'); continue
   b=max(xs,key=lambda r:r['V'])
   th0=[r for r in xs if r['ds']==0][0]['theta']
   print('%s d%2.0f bestds=%+d V=%.2f theta@0=%.1f theta@best=%.1f dtheta=%+.1f'%(port,de,b['ds'],b['V'],th0,b['theta'],b['theta']-th0))
