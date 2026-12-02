import json
from pathlib import Path
g=json.loads(Path('sim/results/e50_v5_grid.json').read_text(encoding='utf-8'))
for p in g['ports']:
 for de in [0.0,30.0,70.0]:
  s=[r for r in g['rows'] if r['port']==p and r['delta']==de and r['kappa']==0.0 and r['V'] is not None]
  print(p,de,'n',len(s),'beta', [round(r['beta'],1) for r in s[:3]],'theta', [round(r['theta'],1) for r in s[:3]],'V',[round(r['V'],3) for r in s[:3]],'depth',[round(r['depth'],1) for r in s[:3]])