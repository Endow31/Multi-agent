import sys,time
sys.path.insert(0,'sim')
import numpy as np, scene_v6 as s6
port=np.asarray(s6.PORTS['U_mid'][0],float)
for kw in [dict(polar_max=32.,n_polar=8,n_az=24,n_s=25),dict(polar_max=28.,n_polar=7,n_az=20,n_s=20),dict(polar_max=22.,n_polar=5,n_az=14,n_s=16)]:
 t=time.perf_counter(); got=s6.search_pose(port,s6.DELTAS[1],80.,16.,kappa=1.0,require_hard=True,refine=0,**kw)
 print(kw,'sec',round(time.perf_counter()-t,3),'got',None if got is None else (round(got['V'],3),got['usable_hard'],round(got['beta'],1),round(got['theta'],1)))
