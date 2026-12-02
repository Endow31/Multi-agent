import sys, json
sys.path.insert(0, 'sim')
import numpy as np
import scene_v62 as s62, tissue_3d_v62 as tis, protocol_v62 as P, controller_v62 as ctrl
for seed_scene, lesion in [(9,[1.9908004919880442,-0.9899142177060067]),(0,[0.0,0.0]),(4,[-3.7444744899943694,0.027208992878001936])]:
  for portname in ['U_left','L_low','U_mid']:
    s62.set_kappa(1.0); s62.DELTA=30.0; P.set_lesion(lesion)
    port=P.trial_port(portname); g=tis.model().node_at(72.0,0.0)
    x0,e0=ctrl.initial_scope(port,g)
    if x0 is None: print('skip',portname); continue
    xa,ea,ra=P.run_joint(port,g,x0,e0)
    xb,eb,rb=ctrl.run_joint_events(port,g,x0,budget=14)
    print(portname, 'plain', round(ra['V'],3), ra['hard'], round(ra['psi'],1), '| events', round(rb['V'],3), rb['hard'], round(rb['psi'],1), 'repl',rb['replans'], 'events',[(e['reason'],e['psi']) for e in rb['events']])
