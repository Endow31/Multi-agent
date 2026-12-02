import importlib.util,numpy as np,json,time
spec=importlib.util.spec_from_file_location('fs','sim/feasibility_sim.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

# State space: (lift, roi offset dx, dy)
LIFTS=[0,4,8,12,16,20,24,28,32]
OFFS=[(dx,dy) for dx in [-10,-5,0,5,10] for dy in [-10,-5,0,5,10]]
ROI0=np.array([38.0,0.0,-0.6])

# Precompute meshes per lift
meshes={L:m.retract(L) for L in LIFTS}
print('meshes done',len(meshes))

def usable(P,rc,el,az,r):
    v=m.usable_at(P,rc,m.roi_patch(rc),el,az,r)
    return v['usable'], v['camera']

# Collect per-state max over camera and per-camera per-state values
cameras=[(el,az,r) for el in m.ELEVS for az in m.AZIMS for r in m.RADII]
print('cameras',len(cameras))
tab={}   # (L,dx,dy) -> dict cam->usable (rcm feasible only)
for L in LIFTS:
    P=meshes[L]
    for (dx,dy) in OFFS:
        rc=ROI0+np.array([dx,dy,0.0])
        row={}
        for c in cameras:
            u,C=usable(P,rc,*c)
            if m.camera_feasible(P,C)['rcm_ok']:
                row[c]=u
        tab[(L,dx,dy)]=row
    print('L',L,'done')
json.dump({str(k):{str(c):v for c,v in row.items()} for k,row in tab.items()},open('sim/results/e4_state_camera.json','w'))

states=list(tab.keys())
joint={s:max(tab[s].values()) for s in states}
print('\njoint: mean %.3f worst %.3f succ %.1f%%'%(np.mean(list(joint.values())),min(joint.values()),100*np.mean([v>=0.9 for v in joint.values()])))
# fixed camera: robust choice = maximize mean usable over states where feasible
best=None
for c in cameras:
    vals=np.array([tab[s].get(c,np.nan) for s in states])
    if np.isnan(vals).mean()>0.5: continue
    mean=np.nanmean(vals); worst=np.nanmin(vals); succ=np.nanmean(vals>=0.9)
    cand=(mean*succ,mean,worst,succ,c)
    if best is None or cand>best: best=cand
print('fixed cam best: mean %.3f worst %.3f succ %.1f%% cam %s'%(best[1],best[2],100*best[3],best[4]))
