import numpy as np,sys
sys.path.insert(0,'sim')
import scene_v5 as s5
for name in ['U_mid','U_left','U_right','L_low']:
 port=np.array(s5.PORTS[name][0]); u0=s5.access_dir(name)
 print('\n',name,'port',np.round(port,1),'u0',np.round(u0,3))
 for d in [0,30,70]:
  for k in [0,1]:
   for L in [24,32]:
    P=s5.mesh(L); pos,nrm,t,n=s5.target_patch(0,0,P,lam=k)
    b=s5.search_pose(P,port,d,pos,nrm,t,u0,s_range=(60,240),polar_max=30,n_polar=5,n_az=14,n_s=16)
    if b is None: print(' d',d,'k',k,'L',L,'NONE'); continue
    print(' d',d,'k',k,'L',L,'V %.3f cov %.2f vis %.2f ctr %.2f beta %.1f hard %s depth %.0f roll %.0f'%(b['V'],b['cover'],b['vis_frac'],b['ctr'],b['beta'],b['usable_hard'],b['depth'],b['roll']))
