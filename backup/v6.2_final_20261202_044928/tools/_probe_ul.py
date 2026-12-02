import sys, numpy as np
sys.path.insert(0, 'sim')
import scene_v62 as s62, tissue_3d_v62 as tis, controller_v62 as ctrl, protocol_v62 as P
s62.set_kappa(1.0); s62.DELTA=30.0
# reproduce scene 9 lesion and U_left C_pareto
rng = np.random.default_rng(20261201)
scenes=[P.lesion_shift(rng) for _ in range(10)]
les=scenes[9]; print('lesion',les)
P.set_lesion(les); port=P.trial_port('U_left'); f=tis.model(); g0=f.node_at(72,0)
x0,e0=ctrl.initial_scope(port,g0)
print('init V',e0['V'],'clear',e0['clearance'])
x,e,row=ctrl.run_joint_events(port,g0,x0)
print('events row',{k:(round(v,3) if isinstance(v,float) else v) for k,v in row.items() if k!='events'})
for k,rr in enumerate([row]):
 print(rr['steps'],rr['V'])
# manual trace
x=ctrl.project(x0); e=ctrl.evaluate(port,g0,x)
for i in range(14):
    xn,en,tm=ctrl.qp_step(port,g0,x)
    print(i,'x',np.round(x,1),'->',np.round(xn,1),'V',round(e['V'],3),'->',round(en['V'],3) if en else None,'hard',e['usable_hard'],en['usable_hard'] if en else None,'clear',{k:round(v,2) for k,v in en['clearance'].items()} if en else None)
    if np.allclose(xn,x): break
    x,e=xn,en
