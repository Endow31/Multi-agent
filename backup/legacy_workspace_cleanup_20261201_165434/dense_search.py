import sys,numpy as np
sys.path.insert(0,'sim')
import scene_v5 as s5
port=np.array(s5.PORTS['U_left'][0]);u0=s5.access_dir('U_left')
for L in [20,28,36,44]:
 P=s5.mesh(L);pos,nrm,t,n=s5.target_patch(0,0,P,lam=0)
 b=s5.search_pose(P,port,0,pos,nrm,t,u0,s_range=(60,240),polar_max=35,n_polar=10,n_az=36,n_s=40,require_hard=False,down_only=True)
 print('L',L,'none' if b is None else ('V %.3f cov %.2f vis %.2f ctr %.2f beta %.1f th %.1f depth %.0f'%(b['V'],b['cover'],b['vis_frac'],b['ctr'],b['beta'],b['theta'] or -1,b['depth'])))
