import sys, numpy as np
sys.path.insert(0, 'sim')
import scene_v62 as s62, tissue_3d_v62 as tis, controller_v62 as ctrl, protocol_v62 as P
s62.set_kappa(1.0); s62.DELTA = 30.0
f = tis.model(); P.set_lesion([0,0]); port = P.trial_port('U_mid'); g = f.node_at(72, 0)
x0, e0 = ctrl.initial_scope(port, g)
print('init', x0.tolist(), 'V', e0['V'], 'hard', e0['usable_hard'], 'viol', ctrl.hard_violation(e0))
for name, fn in (('B_fixed', P.run_fixed), ('B_serial', P.run_serial), ('B_cam_only', P.run_cam_only)):
    x, e, row = fn(port, g, x0, e0)
    print(name, 'steps', row['steps'], 'psi', round(row['psi'],1), 'V', round(row['V'],3), 'hard', row['hard'], 'F', round(row['F_peak'],3), 'clear', {k: round(v,2) for k,v in e['clearance'].items()}, 'viol', round(ctrl.hard_violation(e),3))
