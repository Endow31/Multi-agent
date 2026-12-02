import sys, json
sys.path.insert(0,'sim')
import numpy as np
import scene_v62 as s62, tissue_3d_v62 as tis, protocol_v62 as P, controller_v62 as ctrl
from pathlib import Path
d=json.loads(Path('sim/results/e62_v62_compare.json').read_text(encoding='utf-8'))
r=[r for r in d['methods']['C_pareto'] if r['scene']==4 and r['port']=='L_low'][0]
x=r.get('x_final'); print('x_final',x)
if x:
 s62.set_kappa(1.0); s62.DELTA=30.0; P.set_lesion(r['lesion']); port=P.trial_port(r['port']); g=int(r.get('g_slow') or r.get('g_final') or 172)
 e=ctrl.evaluate(port,g,ctrl.project(np.array(x)))
 print('reeval V',e['V'],'hard',e['usable_hard'],'theta',e['theta'],'clear',e['clearance'])
