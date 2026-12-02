import sys, json
sys.path.insert(0,'sim')
import numpy as np
import scene_v62 as s62, tissue_3d_v62 as tis, protocol_v62 as P, controller_v62 as ctrl
from pathlib import Path
d=json.loads(Path('sim/results/e62_v62_compare.json').read_text(encoding='utf-8'))
for method in ['C_pareto','C_no_roll']:
  bad=[r for r in d['methods'][method] if not r['hard']]
  print('\n',method,'fails',len(bad))
  for r in bad:
    s62.set_kappa(1.0); s62.DELTA=30.0; P.set_lesion(r['lesion'])
    port=P.trial_port(r['port']); g=int(r.get('g_slow') or tis.model().node_at(72.0,0.0))
    e=ctrl.evaluate(port,g,ctrl.project(np.array([r['psi'],16.0,0.0,0.0,r['beta'],0.0,r['s'],0.0])))
    print(r['scene'],r['port'],'row_theta',r['theta'],'reeval_theta',e['theta'],'hard',e['usable_hard'],'V',round(e['V'],3),'cover',round(e['cover'],3),'clear',{k:round(v,2) for k,v in e['clearance'].items()},'rollres',round(e['roll_res'],1),'down',e['down_ok'])
