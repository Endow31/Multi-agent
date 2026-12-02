import importlib.util,numpy as np,json
spec=importlib.util.spec_from_file_location('fs','sim/feasibility_sim.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
LIFTS=[0,8,16,24,32]; OFFS=[(dx,dy) for dx in [-10,0,10] for dy in [-8,0,8]]
ROI0=np.array([38.0,0.0,-0.6])
cameras=[(el,az,r) for el in m.ELEVS for az in m.AZIMS for r in m.RADII]
meshes={L:m.retract(L) for L in LIFTS}
# static cam computed at a mid state
Pcal=meshes[16]; best=None
cands=[]
for c in cameras:
    v=m.usable_at(Pcal,ROI0,m.roi_patch(ROI0),*c)
    if not m.camera_feasible(Pcal,v['camera'])['rcm_ok']: continue
    if v['usable']>=0.9: cands.append((c,v['camera']))
print('calibration candidates',len(cands))
for c,C in cands:
    aim=(ROI0-C)/np.linalg.norm(ROI0-C)
    vals=[]
    for L in LIFTS:
        for o in OFFS:
            rc=ROI0+np.array([o[0],o[1],0])
            vals.append(m.usable_at(meshes[L],rc,m.roi_patch(rc),*c,aim=aim)['usable'])
    best=max(best or (0,None),(np.mean([v>=0.9 for v in vals]),c,np.mean(vals)))
print('best static',best)
c_static=best[1]; Cst=m.usable_at(Pcal,ROI0,m.roi_patch(ROI0),*c_static)['camera']; aim=(ROI0-Cst)/np.linalg.norm(ROI0-Cst)
print('\nper-state: static vs active')
rows=[]
for L in LIFTS:
    for o in OFFS:
        rc=ROI0+np.array([o[0],o[1],0]); rp=m.roi_patch(rc)
        s=m.usable_at(meshes[L],rc,rp,*c_static,aim=aim)['usable']
        a=0
        for c in cameras:
            v=m.usable_at(meshes[L],rc,rp,*c)
            if m.camera_feasible(meshes[L],v['camera'])['rcm_ok']: a=max(a,v['usable'])
        rows.append((L,o,s,a))
        print(f'  L{L:02d} o{o} static{s:.2f} active{a:.2f}')
json.dump(rows,open('sim/results/e5_static_vs_active.json','w'))
