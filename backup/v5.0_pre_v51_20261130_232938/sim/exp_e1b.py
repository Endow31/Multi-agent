import importlib.util, numpy as np, json
spec=importlib.util.spec_from_file_location('fs','sim/feasibility_sim.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
rc=m.ROI_C.copy(); rp=m.roi_patch(rc)
LIFTS=[0,4,8,12,16,20,24,28,32,36,40,44]
out=[]
for L in LIFTS:
    P=m.retract(L); mm=m.metrics_mech(P)
    for el in m.ELEVS:
        best=0; anyok=False
        for az in range(0,360,30):
            for r in [40,55,70,85,100,120]:
                v=m.usable_at(P,rc,rp,el,az,r)
                if m.camera_feasible(P,v['camera'])['rcm_ok']:
                    anyok=True; best=max(best,v['usable'])
        out.append(dict(lift=L,elev=el,usable=best if anyok else None,
                        strain=mm['max_strain'],force=mm['force_n'],exposure=mm['exposed_area']))
json.dump(out,open('sim/results/e1b_heatmap.json','w'))
print('rows',len(out))
for L in LIFTS:
    rr=[r for r in out if r['lift']==L and r['usable'] is not None]
    els=[r['elev'] for r in rr if r['usable']>=0.9]
    print(f'L{L:02d} best {max((r["usable"] for r in rr), default=0):.2f} | elev>=0.9: {els}')
