import json
from pathlib import Path
d=json.loads(Path('sim/results/e56_v5_summary.json').read_text(encoding='utf-8'))
print('grid keys',list(d['grid'].keys()))
print('dx keys',list(d['dx'].keys()))
print('insertion keys',list(d['insertion'].keys()))
print('roll keys',list(d['roll'].keys()))
print('bottleneck type',type(d['bottleneck']),len(d['bottleneck']) if hasattr(d['bottleneck'],'__len__') else '')
print('closed loop keys',list(d['closed_loop'].keys()))