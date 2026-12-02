import json
from pathlib import Path
d=json.loads(Path('sim/results/e56_v5_summary.json').read_text(encoding='utf-8'))
print(json.dumps(d['grid'],ensure_ascii=False,indent=1)[:10000])
print('\nDXKEYS',list(d['dx'].keys())[:50])
print(json.dumps(d['dx'],ensure_ascii=False,indent=1)[:8000])