import json, numpy as np
from pathlib import Path
g=json.loads(Path('sim/results/e50_v5_grid.json').read_text(encoding='utf-8'))
for k in [0.0,1.0]:
 for de in [0.0,30.0,70.0]:
  s=[r for r in g['rows'] if r['kappa']==k and r['delta']==de and r['V'] is not None]
  cl=[r['clearance'] for r in s]
  print(k,de,'n',len(s),'clearance finite',sum(np.isfinite(cl)),'min',min([x for x in cl if np.isfinite(x)],default=None),'inf',sum(not np.isfinite(x) for x in cl))