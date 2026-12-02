import sys,time,numpy as np
sys.path.insert(0,'sim')
import scene_v5 as s5, metrics_v5 as m
for port in ['U_mid','U_left']:
 for d in [0,30,70]:
  for k in [0,1]:
   for L in [16,24,32]:
    P=s5.mesh(L); pos,nrm,t,n=s5.target_patch(0,0,P,lam=k)
    b=s5.search_pose(P,np.array(s5.PORTS[port][0]),d,pos,nrm,t,s5.access_dir(port),s_range=(60,240),polar_max=30,n_polar=4,n_az=12,n_s=14)
    if b is None: print(port,d,k,L,'None'); continue
    print(port,d,k,L,'V %.3f ctr %.3f beta %.1f th %.1f alpha %.1f cov %.2f depth %.0f roll %.0f'%(b['V'],b['ctr'],b['beta'],b['theta'] or -1,b['alpha'],b['cover'],b['depth'],b['roll']))
