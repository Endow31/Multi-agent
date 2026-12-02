import json,numpy as np
g=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
rows=g['rows']
# compute for each port,kappa best Vmax across deltas, and whether any delta works
for port in g['ports']:
 for k in [0,1]:
  print(port,k)
  for de in [0,30,70]:
   xs=[r for r in rows if r['port']==port and r['kappa']==k and r['delta']==de]
   vmax=max([r['V'] for r in xs if r['V'] is not None] or [0])
   hard=sum(1 for r in xs if r['usable_hard'])
   th=[r['theta'] for r in xs if r['theta'] is not None]
   print('  d%02d hard=%d vmax=%.3f theta=[%s]'%(de,hard,vmax,'-' if not th else '%.0f-%.0f'%(min(th),max(th))))
