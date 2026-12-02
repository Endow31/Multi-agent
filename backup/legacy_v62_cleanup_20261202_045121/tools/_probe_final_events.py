import sys, json
sys.path.insert(0, 'sim')
import numpy as np
import scene_v62 as s62, tissue_3d_v62 as tis, protocol_v62 as P, controller_v62 as ctrl
s62.set_kappa(1.0); s62.DELTA=30.0
P.set_lesion([1.9908004919880442, -0.9899142177060067])
port=P.trial_port('U_left'); g=tis.model().node_at(72.0,0.0)
x0,e0=ctrl.initial_scope(port,g)
print('init', e0['V'], e0['cover'], e0['clearance'], e0['usable_hard'])
x,e,r=P.run_joint(port,g,x0,e0)
print('plain', r['V'], r['hard'], r['psi'], r['clear_rod'])
x,e,r=ctrl.run_joint_events(port,g,x0,budget=14)
print('events', json.dumps({k:r[k] for k in ['V','hard','psi','steps','replans','slow_sec','g_final','events']},ensure_ascii=False))
