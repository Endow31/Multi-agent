import sys, numpy as np
sys.path.insert(0, 'sim')
import scene_v62 as s62, tissue_3d_v62 as tis, controller_v62 as ctrl, protocol_v62 as P
s62.set_kappa(1.0); s62.DELTA = 30.0
f = tis.model()
for pname in ('U_mid','U_left','U_right','L_low'):
    P.set_lesion([0,0]); port=P.trial_port(pname); g=f.node_at(72,0)
    x0,e0=ctrl.initial_scope(port,g)
    x,e,r=ctrl.run_joint_events(port,g,x0)
    print(pname, 'steps', r['steps'], 'replans', r['replans'], 'V', round(r['V'],3), 'hard', r['hard'], 'events', r['events'])
