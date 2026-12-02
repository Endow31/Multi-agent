import sys,numpy as np,time
sys.path.insert(0,'sim')
import scene_v5 as s5
port=np.array(s5.PORTS['U_left'][0]);u0=s5.access_dir('U_left')
t=time.time()
for L in [20,24]:
 P=s5.mesh(L);pos,nrm,tgt,n=s5.target_patch(0,0,P,lam=0)
 b=s5.search_pose(P,port,0,pos,nrm,tgt,u0,s_range=(60,240),polar_max=30,n_polar=6,n_az=16,n_s=22,require_hard=True)
 print('L',L,'none' if b is None else ('V %.3f beta %.1f th %.1f'%(b['V'],b['beta'],b['theta'])))
print('dt',time.time()-t)
