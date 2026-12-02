import importlib.util, numpy as np, json
spec=importlib.util.spec_from_file_location('fs','sim/feasibility_sim.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
rc=m.ROI_C.copy(); rp=m.roi_patch(rc)
CAMS=[(el,az,r) for el in m.ELEVS for az in range(0,360,30) for r in [40,55,70,85,100,120,140]]
def best_usable(P):
    b=0
    for c in CAMS:
        v=m.usable_at(P,rc,rp,*c)
        if v['usable']>b and m.camera_feasible(P,v['camera'])['rcm_ok']: b=v['usable']
    return b
print('=== A. Trocars close together (retractor moved toward camera) ===')
m.RET_PIVOT = np.array([88.0, 10.0, 4.0])
for L in [0,8,16,24,32]:
    P=m.retract(L); mm=m.metrics_mech(P)
    rej=sum(1 for c in CAMS if not m.camera_feasible(P,m.usable_at(P,rc,rp,*c)['camera'])['ret_clear'])
    print(f'  L{L:02d} bestUsable{best_usable(P):.2f} retractor-collision rejections {rej}/{len(CAMS)}')

print('\n=== B. Stiffness (K_EDGE) sensitivity at L=16, theta=85 ===')
import importlib
for k in [0.05,0.25,1.0,4.0]:
    src=open('sim/feasibility_sim.py',encoding='utf-8').read().replace('K_EDGE, ALPHA, K_BEND, K_GRASP = 0.25','K_EDGE, ALPHA, K_BEND, K_GRASP = '+str(k))
    ns={}
    exec(compile(src.split('if __name__')[0],'x','exec'), ns)
    u=np.array([-np.cos(np.deg2rad(85)),0,np.sin(np.deg2rad(85))])
    P=ns['solve_retraction'](ns['G0']+16*u); mm=ns['metrics_mech'](P)
    print(f'  K_EDGE={k:5.2f} strain {mm["max_strain"]*100:6.2f}%  force {mm["force_n"]:7.2f} N  exposure {mm["exposed_area"]:.2f}')
