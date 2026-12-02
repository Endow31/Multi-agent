import sys, numpy as np
sys.path.insert(0, 'sim')
import scene_v62 as s62, tissue_3d_v62 as tis, controller_v62 as ctrl, protocol_v62 as P
s62.set_kappa(1.0); s62.DELTA=30.0
P.set_lesion([1.9908004919880442,-0.9899142177060067]); port=P.trial_port('U_left'); f=tis.model(); g=f.node_at(72,0)
rows, sec = ctrl.slow_grasp(port, topk=3)
print('slow sec', round(sec,3))
for r in rows:
    print(r['g'], r['local'], 'psi', r['psi'], 'F', round(r['F'],3), 'cover', round(r['exposed'],3), 'drag', round(r['drag'],2))
    xs, es = ctrl.initial_scope(port, int(r['g']), psi=float(r['psi']))
    print('  init', None if xs is None else np.round(xs,1), None if es is None else (round(es['V'],3), round(es['cover'],3), {k:round(v,2) for k,v in es['clearance'].items()}))
