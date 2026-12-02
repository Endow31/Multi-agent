import sys,json,time
sys.path.insert(0,'sim')
import numpy as np
import scene_v62 as s62, tissue_3d_v62 as tis, protocol_v62 as P, controller_v62 as ctrl
d=json.load(open('sim/results/e62_v62_compare.json',encoding='utf-8'))
for si in [0,9]:
  for p in ['U_left','L_low']:
    lesion=d['scenes'][si]
    s62.set_kappa(1.0); s62.DELTA=30.0; P.set_lesion(lesion)
    port=P.trial_port(p); g=tis.model().node_at(72.0,0.0)
    x0,e0=ctrl.initial_scope(port,g)
    rows,sec=ctrl.slow_grasp(port,topk=1); gs=int(rows[0]['g']) if rows else g
    xs,es=ctrl.initial_scope(port,gs,psi=float(rows[0]['psi']) if rows else 0.0)
    x,e,r=ctrl.run_joint_events(port,gs,xs)
    print(si,p,'slowg',gs,'slowpsi',round(rows[0]['psi'],1) if rows else None,'score',round(rows[0]['score'],3) if rows else None,'V',round(r['V'],3),'hard',r['hard'],'psi',round(r['psi'],1),'repl',r['replans'])
