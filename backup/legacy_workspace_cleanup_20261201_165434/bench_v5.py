import sys, time, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5, metrics_v5 as m
P=s5.mesh(32); pos,nrm,t,n=s5.target_patch(0,0,P,lam=0)
port=np.array(s5.PORTS['U_mid'][0]); u=s5.access_dir('U_mid'); C=port+110*u
for d,r in ((0,0),(30,0),(30,45)):
    t0=time.perf_counter()
    for _ in range(50): e=m.evaluate(P,C,port,d,r,pos,nrm)
    print(d,r,'ms',(time.perf_counter()-t0)/50*1e3,'V',round(e['V'],3),'fov',round(e['fov'],2),'theta',e['theta'],'depth',round(e['depth'],1))
print('access',u,'beta',np.degrees(np.arcsin(-u[2])))
