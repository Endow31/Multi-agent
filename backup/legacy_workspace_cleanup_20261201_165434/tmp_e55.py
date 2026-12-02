import json
from pathlib import Path
d=json.loads(Path('sim/results/e55_v5_closed_loop.json').read_text(encoding='utf-8'))
print(json.dumps(d['results'],ensure_ascii=False,indent=1)[:12000])