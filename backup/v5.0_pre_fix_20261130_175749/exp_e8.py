import importlib.util,numpy as np,json
spec=importlib.util.spec_from_file_location('fs','sim/feasibility_sim.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
# use lateral+vertical direction so strain grows with L, and allow a "grazing" camera
TH,PH=55.0,180.0
def retract_dir(L):
    u=np.array([np.cos(np.deg2rad(TH))*np.cos(np.deg2rad(PH)),np.cos(np.deg2rad(TH))*np.sin(np.deg2rad(PH)),np.sin(np.deg2rad(TH))])
    return m.solve_retraction(m.G0+L*u)
ROI0=np.array([38.,0.,-0.6]); rp=m.roi_patch(ROI0)
# add low-elevation cameras that are RCM-feasible because pivot is higher (elev>= -10 is questionable). Instead: use radius sweep incl. long scope
CAMS=[(el,az,r) for el in [0,5,10,15,20,25,30,35,40,50,60,70] for az in range(0,360,30) for r in [45,60,75,90,105,120,140]]
print('L | strain | force | usable@bestCamera | elev | azimuth | r')
rows=[]
for L in [0,4,8,12,16,20,24,28,32,36,40]:
    P=retract_dir(L); mm=m.metrics_mech(P); best=(0,None)
    for c in CAMS:
        v=m.usable_at(P,ROI0,rp,*c)
        if v['usable']>best[0] and m.camera_feasible(P,v['camera'])['rcm_ok']: best=(v['usable'],c)
    rows.append(dict(lift=L,strain=mm['max_strain'],force=mm['force_n'],usable=best[0],cam=best[1]))
    print(f'{L:02d} | {mm["max_strain"]*100:5.1f}% | {mm["force_n"]:6.2f}N | {best[0]:.2f} | {best[1]}')
json.dump(rows,open('sim/results/e8_safety_margin.json','w'))
