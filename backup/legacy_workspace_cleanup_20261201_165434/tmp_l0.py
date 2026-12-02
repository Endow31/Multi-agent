import json
from pathlib import Path
g=json.loads(Path('sim/results/e50_v5_grid.json').read_text(encoding='utf-8'))
for p in g['ports']:
 s=[r for r in g['rows'] if r['port']==p]
 print(p, 'L0 exp', [round(r['exposed'],2) for r in s if r['L']==0])