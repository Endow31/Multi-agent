import json,numpy as np
d=json.load(open('sim/results/e52_v5_insertion.json',encoding='utf-8'))
rows=d['rows']
print('rows',len(rows))
for port in d['ports']:
 for de in [0,30,70]:
  xs=[r for r in rows if r['port']==port and r['delta']==de and r['kappa']==1 and r['L']==32]
  if not xs: continue
  print('\n%s d%0.f k1 L32'%(port,de))
  for r in sorted(xs,key=lambda r:r['ds']):
   print(' ds%+4d V=%s th=%s ctr=%s depth=%s plaus=%s'%(r['ds'],None if r['V'] is None else round(r['V'],2),None if r['theta'] is None else round(r['theta'],1),None if r['ctr'] is None else round(r['ctr'],2),None if r['depth'] is None else round(r['depth'],0),r['plausible']))
