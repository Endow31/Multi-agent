import json,numpy as np
g=json.load(open('sim/results/e50_v5_grid.json',encoding='utf-8'))
for r in g['rows']:
 if r['port']=='U_mid' and r['delta']==30 and r['kappa']==1.0 and r['L'] in [24,28,32,36,40,44]:
  print(r['L'],'V',None if r['V'] is None else round(r['V'],3),'hard',r['usable_hard'],'exposed',round(r['exposed'],2),'cover',None if r['cover'] is None else round(r['cover'],3),'theta',None if r['theta'] is None else round(r['theta'],1),'roll',None if r['roll'] is None else round(r['roll'],1),'inplane',None if r.get('roll_eff') is None else round(r['roll_eff'],1),'beta',None if r['beta'] is None else round(r['beta'],1),'depth',None if r['depth'] is None else round(r['depth'],0))
