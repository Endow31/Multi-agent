import json
from pathlib import Path
g=json.loads(Path('sim/results/e50_v5_grid.json').read_text(encoding='utf-8'))
for k in [0.0,1.0]:
 print('\nK',k)
 for de in [0.0,30.0,70.0]:
  for p in g['ports']:
   s=[r for r in g['rows'] if r['kappa']==k and r['delta']==de and r['port']==p and r['V'] is not None]
   if s:
    print(de,p,'Vmin',round(min(r['V'] for r in s),3),'Vmax',round(max(r['V'] for r in s),3),'theta',round(min(r['theta'] for r in s),1),round(max(r['theta'] for r in s),1),'depth',round(min(r['depth'] for r in s),1),round(max(r['depth'] for r in s),1),'beta',round(min(r['beta'] for r in s),1),round(max(r['beta'] for r in s),1))