import json,numpy as np
d=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
print('rows',len(d['rows']),'wall',round(d['wall_sec'],1))
for port in d['ports']:
 for k in [0,1]:
  print('\n%s k=%s'%(port,k))
  for de in [0,30,70]:
   xs=[r for r in d['rows'] if r['port']==port and r['kappa']==k and r['delta']==de]
   vs=[r['V'] if r['V'] is not None else 0 for r in xs]
   ok=[r['L'] for r in xs if r['usable_hard']]
   bs=[r['beta'] for r in xs if r['beta'] is not None]
   print('  d%2d n=%d first=%s Vmax=%.3f beta=%s'%(de,sum(1 for r in xs if r['usable_hard']),ok[0] if ok else None,max(vs),None if not bs else (round(min(bs),1),round(max(bs),1))))
print('\nbeta violations',[(r['port'],r['delta'],r['kappa'],r['L'],round(r['beta'],2)) for r in d['rows'] if r['beta'] is not None and not 20-1e-6<=r['beta']<=35+1e-6][:10])
