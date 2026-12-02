import importlib.util,numpy as np,json
spec=importlib.util.spec_from_file_location('fs','sim/feasibility_sim.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
ROI0=np.array([38.,0.,-0.6]); rp=m.roi_patch(ROI0)
out=[]
for L in [0,4,8,12,16,20,24,28,32,36,40]:
    P=m.retract(L)
    row={}
    for az in range(0,360,15):
        best=0
        for el in m.ELEVS:
            for r in m.RADII:
                v=m.usable_at(P,ROI0,rp,el,az,r)
                if m.camera_feasible(P,v['camera'])['rcm_ok']: best=max(best,v['usable'])
        row[az]=best
    out.append(dict(lift=L,**{str(k):v for k,v in row.items()}))
json.dump(out,open('sim/results/e7_azimuth_window.json','w'))
# summarize half-width of window >=0.9
for r in out:
    good=[int(k) for k,v in r.items() if k!='lift' and v>=0.9]
    print(r['lift'], sorted(good))
