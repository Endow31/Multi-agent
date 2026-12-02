import json
from pathlib import Path
R=Path('sim/results')
for n in ['e50_v5_grid.json','e51_v5_dx.json','e52_v5_insertion.json','e53_v5_roll.json','e54_v5_bottleneck.json']:
 d=json.loads((R/n).read_text(encoding='utf-8'))
 print('\n===',n,'===')
 rows=d['rows']; print('rows',len(rows),'keys',list(rows[0].keys()))
 print(json.dumps(rows[0],ensure_ascii=False)[:2500])