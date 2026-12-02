import json, numpy as np
from pathlib import Path
R=Path('sim/results')
def L(n): return json.loads((R/n).read_text(encoding='utf-8'))
g50=L('e50_v5_grid.json'); g51=L('e51_v5_dx.json'); g52=L('e52_v5_insertion.json'); g53=L('e53_v5_roll.json'); g54=L('e54_v5_bottleneck.json'); g55=L('e55_v5_closed_loop.json'); g55k0=L('e55_v5_closed_loop_k0.json'); g56=L('e56_v5_summary.json')
print('keys50',list(g50.keys()))
print('keys51',list(g51.keys())); print('keys52',list(g52.keys())); print('keys54',list(g54.keys())); print('keys55',list(g55.keys())); print('keys56',list(g56.keys()))
print('grid stats',json.dumps(g50.get('stats'),ensure_ascii=False)[:5000])
print('dx stats sample',json.dumps(g51.get('stats'),ensure_ascii=False)[:5000])
print('ins stats',json.dumps(g52.get('stats'),ensure_ascii=False)[:5000])
print('roll stats',json.dumps(g53.get('stats'),ensure_ascii=False)[:4000])
print('bn type',type(g54),json.dumps(g54 if not isinstance(g54,list) else g54[:2],ensure_ascii=False)[:2000])