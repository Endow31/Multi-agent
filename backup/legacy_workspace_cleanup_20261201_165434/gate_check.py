import importlib.util,numpy as np
spec=importlib.util.spec_from_file_location('e','sim/exp_v5_closed_loop.py');e=importlib.util.module_from_spec(spec);spec.loader.exec_module(e)
port=np.array(e.s5.PORTS['U_mid'][0]);P0=e.s5.mesh(20);pos,nrm,t,n=e.s5.target_patch(0,0,P0,lam=1)
b=e.s5.search_pose(P0,port,30,pos,nrm,t,e.s5.access_dir('U_mid'),s_range=(60,240),polar_max=30,n_polar=6,n_az=16,n_s=22,require_hard=True)
print('b',None if b is None else (np.round(b['tip'],1),round(b['roll'],1),round(b['V'],3),b['usable_hard'],round(b['theta'],1),round(b['depth'],1)))
