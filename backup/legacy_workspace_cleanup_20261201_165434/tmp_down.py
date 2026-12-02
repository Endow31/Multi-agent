import json,numpy as np
from pathlib import Path
g=json.loads(Path('sim/results/e50_v5_grid.json').read_text(encoding='utf-8'))
for p in g['ports']:
 for de in [0.0,30.0,70.0]:
  s=[r for r in g['rows'] if r['port']==p and r['delta']==de and r['kappa']==0.0 and r['V'] is not None]
  if s:
   axes=[np.rad2deg(np.arccos(np.clip(np.dot(r['axis'],np.array([0,0,-1.])),-1,1))) for r in s]
   print(p,de,'optical axis vs down',round(min(axes),1),round(max(axes),1))