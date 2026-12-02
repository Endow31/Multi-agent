import importlib.util,numpy as np,sys
spec=importlib.util.spec_from_file_location('e','sim/exp_v5_closed_loop.py');e=importlib.util.module_from_spec(spec);spec.loader.exec_module(e)
# brute search starting pose at L=24 dx=0 for U_mid, print best
port=np.array(e.s5.PORTS['U_mid'][0]);P=e.s5.mesh(24);pos,nrm,t,n=e.s5.target_patch(0,0,P,lam=1)
b=e.s5.search_pose(P,port,30,pos,nrm,t,e.s5.access_dir('U_mid'),s_range=(60,240),polar_max=30,n_polar=6,n_az=16,n_s=22,require_hard=True)
print('best',None if b is None else (np.round(b['tip'],1),round(b['roll'],1),round(b['V'],3),round(b['theta'],1),round(b['depth'],1),b['usable_hard']))
if b:
 print('u',np.round(b['u'],3),'s',round(b['s'],1),'beta',round(b['beta'],1))
