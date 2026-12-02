import sys
sys.path.insert(0,'sim')
import numpy as np
import scene_v62 as s62, tissue_3d_v62 as tis, protocol_v62 as P, controller_v62 as ctrl
from pathlib import Path
import json
d=json.loads(Path('sim/results/e62_v62_compare.json').read_text(encoding='utf-8'))
rows=d['methods']['C_pareto']
for r in rows:
    if not r['hard']:
        print(r['scene'],r['port'],'V',round(r['V'],3),'cov',round(r['cover'],3),'th',r['theta'],'F',round(r['F_peak'],3),'clr',round(r['clear_rod'],3),round(r['clear_scope'],3),round(r['clear_sight'],3),'roll',round(r['roll'],1),'psi',round(r['psi'],1),'beta',round(r['beta'],1),'s',round(r['s'],1))
