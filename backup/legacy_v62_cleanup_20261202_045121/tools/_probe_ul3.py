import sys, numpy as np
sys.path.insert(0, 'sim')
import scene_v62 as s62, tissue_3d_v62 as tis, controller_v62 as ctrl, protocol_v62 as P
s62.set_kappa(1.0); s62.DELTA=30.0
P.set_lesion([1.9908004919880442,-0.9899142177060067]); port=P.trial_port('U_left'); f=tis.model(); g=f.node_at(72,0)
x0,e0=ctrl.initial_scope(port,g)
x=ctrl.project(x0)
for i in range(8):
    e=ctrl.evaluate(port,g,x)
    print(i,'psi',round(x[0],1),'V',round(e['V'],3),'cover',round(e['cover'],3),'viol',round(ctrl.hard_violation(e),3),'clear',{k:round(v,2) for k,v in e['clearance'].items()})
    xn,en,tm=ctrl.qp_step(port,g,x)
    if np.allclose(xn,x):
        print(' stuck'); break
    x=xn
