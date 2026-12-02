import numpy as np,sys
sys.path.insert(0,'sim')
import scene_v5 as s5
for name in ['U_left','L_low','U_mid']:
 port=np.array(s5.PORTS[name][0]); u0=s5.access_dir(name)
 for d in [0,30,70]:
  for k in [0,1]:
   for L in [24,32]:
    P=s5.mesh(L); pos,nrm,t,n=s5.target_patch(0,0,P,lam=k)
    b=s5.search_pose(P,port,d,pos,nrm,t,u0,s_range=(60,240),polar_max=30,n_polar=5,n_az=14,n_s=16)
    if b is None: print(name,d,k,L,'NONE'); continue
    print(name,d,k,L,'V %.3f cov %.2f ctr %.2f resC %.2f beta %.1f hard %s depth %.0f cl %.1f'%(b['V'],b['cover'],b['ctr'],b['res_center'],b['beta'],b['usable_hard'],b['depth'],b['clearance']))
