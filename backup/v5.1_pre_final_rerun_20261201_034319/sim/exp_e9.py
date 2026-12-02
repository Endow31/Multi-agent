import importlib.util,numpy as np,json
spec=importlib.util.spec_from_file_location('fs','sim/feasibility_sim.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
ROI0=np.array([38.,0.,-0.6]); rp=m.roi_patch(ROI0)
CAMS=[(el,az,r) for el in m.ELEVS for az in range(0,360,30) for r in [45,60,75,90,105]]
meshes={L:m.retract(L) for L in [8,12,16,20,24,32]}
# Port perturbation: shift camera pivot laterally/vertically (trocar placement error)
print('port offset | static success | active success | static mean | active mean')
res=[]
for off in [(-20,0),(0,0),(20,0),(0,15),(0,-10),(15,12),(-15,-12)]:
    m.CAM_PIVOT = np.array([92.0, -58.0, -2.0]) + np.array([off[0], off[1], 0.0])
    # recalibrate static camera on L=16
    best=None
    for c in CAMS:
        v=m.usable_at(meshes[16],ROI0,rp,*c)
        if not m.camera_feasible(meshes[16],v['camera'])['rcm_ok']: continue
        if v['usable']<0.9: continue
        C=v['camera']; aim=(ROI0-C)/np.linalg.norm(ROI0-C)
        st=[];ac=[]
        for L in meshes:
            for dx in [-10,0,10]:
                rc=ROI0+np.array([dx,0,0]); rr=m.roi_patch(rc)
                st.append(m.usable_at(meshes[L],rc,rr,*c,aim=aim)['usable'])
                a=0
                for cc in CAMS:
                    vv=m.usable_at(meshes[L],rc,rr,*cc)
                    if m.camera_feasible(meshes[L],vv['camera'])['rcm_ok']: a=max(a,vv['usable'])
                ac.append(a)
        st=np.array(st);ac=np.array(ac)
        cand=(np.mean(st>=0.9),np.mean(ac>=0.9))
        if best is None or cand[0]>best[0]: best=(cand[0],cand[1],c,st.mean(),ac.mean())
    if best:
        print(f'{str(off):>10} | {100*best[0]:5.1f}% | {100*best[1]:5.1f}% | {best[3]:.3f} | {best[4]:.3f}')
        res.append(dict(off=off,static_succ=best[0],active_succ=best[1],static_mean=best[3],active_mean=best[4]))
    else:
        print(f'{str(off):>10} | no feasible static camera')
json.dump(res,open('sim/results/e9_port_uncertainty.json','w'))
