import sys, json
sys.path.insert(0,'sim')
import numpy as np
import scene_v62 as s62, tissue_3d_v62 as tis, protocol_v62 as P, controller_v62 as ctrl
from pathlib import Path
d=json.loads(Path('sim/results/e62_v62_compare.json').read_text(encoding='utf-8'))
r=[r for r in d['methods']['C_pareto'] if r['scene']==4 and r['port']=='L_low'][0]
print(json.dumps(r,ensure_ascii=False,indent=1)[:2000])
