import json
from pathlib import Path
g=json.loads(Path('sim/results/e50_v5_grid.json').read_text(encoding='utf-8'))
for name in ['U_mid','U_left','U_right','L_low']:
 print('\nPORT',name)
 for L in [16,20,24,28,32,36,40,44]:
  r=[q for q in g['rows'] if q['port']==name and q['delta']==0.0 and q['kappa']==0.0 and q['L']==L][0]
  print(L,'V',r['V'],'theta',r['theta'],'tip',None if r['tip'] is None else [round(x,1) for x in r['tip']],'roll',r['roll'],'exposed',round(r['exposed'],2))