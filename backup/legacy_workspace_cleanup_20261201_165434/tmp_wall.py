import json
from pathlib import Path
for name in ['e50_v5_grid.json','e51_v5_dx.json','e52_v5_insertion.json','e53_v5_roll.json','e54_v5_bottleneck.json']:
 d=json.loads((Path('sim/results')/name).read_text(encoding='utf-8'))
 print(name,'wall_sec',d.get('wall_sec'),'version',d.get('version'))
for name in ['e55_v5_closed_loop.json','e55_v5_closed_loop_k0.json']:
 d=json.loads((Path('sim/results')/name).read_text(encoding='utf-8'))
 print(name,'wall_sec',d.get('wall_sec'),'nsteps',d.get('nsteps'),'kappa',d.get('kappa'))