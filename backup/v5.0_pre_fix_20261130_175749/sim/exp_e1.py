import importlib.util,numpy as np,json
spec=importlib.util.spec_from_file_location('fs','sim/feasibility_sim.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
ROI0=np.array([38.0,0.0,-0.6]); rp=m.roi_patch(ROI0)
# E1: usable vs (lift,elev) at azim=0, r=60; plus strain/force
out=[]
for L in [0,4,8,12,16,20,24,28,32,36,40]:
    P=m.retract(L); mm=m.metrics_mech(P)
    for el in m.ELEVS:
        v=m.usable_at(P,ROI0,rp,el,0,60)
        ok=m.camera_feasible(P,v['camera'])['rcm_ok']
        out.append(dict(lift=L,elev=el,usable=v['usable'] if ok else None,visible=v['visible'],
                        strain=mm['max_strain'],force=mm['force_n'],exposure=mm['exposed_area'],rcm=ok))
json.dump(out,open('sim/results/e1_lift_elev.json','w'))
print('e1 rows',len(out))
for L in [0,8,16,20,24,28,32,36,40]:
    rr=[r for r in out if r['lift']==L and r['usable'] is not None]
    st=[r for r in rr if r['usable']>=0.9]
    els=sorted(set(r['elev'] for r in st))
    print(f'L{L:02d} strain{[r["strain"] for r in out if r["lift"]==L][0]*100:5.1f}% force{[r["force"] for r in out if r["lift"]==L][0]:5.2f}N | elev w/ usable>=0.9: {els}')
