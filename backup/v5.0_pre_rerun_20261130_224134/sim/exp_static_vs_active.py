import importlib.util,numpy as np,json,time
spec=importlib.util.spec_from_file_location('fs','sim/feasibility_sim.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
LIFTS=[0,8,16,24,32]
OFFS=[(dx,dy) for dx in [-10,0,10] for dy in [-8,0,8]]
ROI0=np.array([38.0,0.0,-0.6])
cameras=[(el,az,r) for el in m.ELEVS for az in m.AZIMS for r in m.RADII]
meshes={L:m.retract(L) for L in LIFTS}
t=time.time()
# active camera table
act={}
for L in LIFTS:
    P=meshes[L]
    for o in OFFS:
        rc=ROI0+np.array([o[0],o[1],0])
        vals=[]
        for c in cameras:
            v=m.usable_at(P,rc,m.roi_patch(rc),*c)
            if m.camera_feasible(P,v['camera'])['rcm_ok']: vals.append(v['usable'])
        act[(L,o)]=max(vals) if vals else 0.0
    print('active L',L,'done',round(time.time()-t,1))
# static camera: choose pose+aim from state (12,0,0), evaluate on all states
Pcal=meshes[16]
best=None
for c in cameras:
    v=m.usable_at(Pcal,ROI0,m.roi_patch(ROI0),*c)
    if not m.camera_feasible(Pcal,v['camera'])['rcm_ok']: continue
    if v['usable']<0.9: continue
    C=v['camera']; aim=(ROI0-C)/np.linalg.norm(ROI0-C)
    vals=[]
    for L in LIFTS:
        P=meshes[L]
        for o in OFFS:
            rc=ROI0+np.array([o[0],o[1],0])
            u=m.usable_at(P,rc,m.roi_patch(rc),*c,aim=aim)['usable']
            vals.append(u)
    sc=np.mean([v>=0.9 for v in vals])
    if best is None or sc>best[0]: best=(sc,np.mean(vals),c)
print('\nSTATIC cam best: success %.1f%% mean %.3f cam %s'%(100*best[0],best[1],best[2]))
av=np.array([act[k] for k in act])
print('ACTIVE cam:     success %.1f%% mean %.3f'%(100*np.mean(av>=0.9),av.mean()))
