import json
from pathlib import Path
g=json.loads(Path('sim/results/e50_v5_grid.json').read_text(encoding='utf-8'))
for p in ['U_mid','U_left','U_right','L_low']:
 for de in [0.0,30.0,70.0]:
  for k in [0.0,1.0]:
   s=sorted([r for r in g['rows'] if r['port']==p and r['delta']==de and r['kappa']==k],key=lambda r:r['L'])
   n0=sum(r['V'] is None for r in s if r['L']<=8); 
   if n0: print(p,de,k,'L0/8 none',n0,'exposed0',round(s[0]['exposed'],2),round(s[1]['exposed'],2),'L20 none',s[3]['V'] is None)