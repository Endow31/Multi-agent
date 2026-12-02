import json,numpy as np
from pathlib import Path
g=json.loads(Path('sim/results/e50_v5_grid.json').read_text(encoding='utf-8'))
for p in ['U_mid','U_left','U_right','L_low']:
 for de in [0.0,30.0,70.0]:
  for k in [0.0,1.0]:
   s=[r for r in g['rows'] if r['port']==p and r['delta']==de and r['kappa']==k and r['V'] is not None]
   if s:
    beta=[r['beta'] for r in s]
    if min(beta)<19.999 or max(beta)>35.001:
     print(p,de,k,'beta',min(beta),max(beta))