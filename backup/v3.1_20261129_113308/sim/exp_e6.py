import importlib.util,numpy as np,json
spec=importlib.util.spec_from_file_location('fs','sim/feasibility_sim.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
ROI0=np.array([38.,0.,-0.6]); rp=m.roi_patch(ROI0)
out=[]
for L in range(0,44,2):
    P=m.retract(L); mm=m.metrics_mech(P)
    # best usable over camera
    best=0;bc=None
    for el in m.ELEVS:
        for az in m.AZIMS:
            for r in m.RADII:
                v=m.usable_at(P,ROI0,rp,el,az,r)
                if v['usable']>best and m.camera_feasible(P,v['camera'])['rcm_ok']: best=v['usable'];bc=(el,az,r)
    out.append(dict(lift=L,strain=mm['max_strain'],p95=mm['p95_strain'],force=mm['force_n'],area=mm['area_ratio'],exposure=mm['exposed_area'],best_usable=best,cam=bc))
    print(f'L{L:02d} st{mm["max_strain"]*100:6.2f}% p95{mm["p95_strain"]*100:5.2f}% F{mm["force_n"]:6.2f}N A{mm["area_ratio"]:.2f} expo{mm["exposed_area"]:.2f} bestU{best:.2f} {bc}')
json.dump(out,open('sim/results/e6_curve.json','w'))
