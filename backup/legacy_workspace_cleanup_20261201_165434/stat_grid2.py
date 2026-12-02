import json
g=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
bad=[r for r in g['rows'] if r['usable_hard'] and (r['V'] is None or r['V']<0.9-1e-12)]
print('rows',len(g['rows']),'bad hard',len(bad),'wall',round(g['wall_sec'],1))
for k in [0.0,1.0]:
 print('kappa',k)
 for de in [0,30,70]:
  for p in g['ports']:
   s=[r for r in g['rows'] if r['kappa']==k and r['delta']==de and r['port']==p]
   h=[r['L'] for r in s if r['usable_hard']]
   print(' %-7s d%02d hard %d/%d first %s Vmax %.3f'%(p,de,len(h),len(s),min(h) if h else None,max([r['V'] for r in s if r['V'] is not None] or [0])))
