import sys,numpy as np,time
sys.path.insert(0,'sim')
import scene_v5 as s5
port=np.array(s5.PORTS['U_left'][0]);u0=s5.access_dir('U_left')
for L,k,d in [(20,0,0),(20,0,70),(20,1,0),(24,0,0)]:
 P=s5.mesh(L);pos,nrm,tgt,n=s5.target_patch(0,0,P,lam=k)
 t=time.time();b=s5.search_pose(P,port,d,pos,nrm,tgt,u0,s_range=(60,240),polar_max=30,n_polar=6,n_az=16,n_s=22,require_hard=True)
 print(L,k,d,'none' if b is None else ('V %.3f beta %.1f th %.1f'%(b['V'],b['beta'],b['theta'])),'%.1fs'%(time.time()-t))
