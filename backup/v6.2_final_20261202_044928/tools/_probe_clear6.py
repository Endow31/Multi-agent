import sys, numpy as np
sys.path.insert(0, 'sim')
import scene_v62 as s62, tissue_3d_v62 as tis, controller_v62 as ctrl, protocol_v62 as P
s62.set_kappa(1.0); s62.DELTA = 30.0
f = tis.model()
for pname in ('U_mid','U_left','U_right','L_low'):
    P.set_lesion([0,0]); port=P.trial_port(pname); g=f.node_at(72,0)
    x0,e0=ctrl.initial_scope(port,g)
    print('PORT',pname)
    for psi in (0,10,20,35,55,75,100):
        x=x0.copy(); x[0]=psi; e=ctrl.evaluate(port,g,x)
        c=e['clearance']
        print('  psi %5.1f V %.3f cover %.3f rod %5.2f sight %6.2f scope %6.2f hard %d' % (psi,e['V'],e['cover'],c['rod_tissue'],c['sight_rod'],c['scope_tissue'],e['usable_hard']))
