import sys, time
sys.path.insert(0, 'sim')
import numpy as np
import scene_v6 as s6
port=np.asarray(s6.PORTS['U_mid'][0],float)
for psi in (70.,80.,90.,100.,110.,120.,130.,140.):
  for rho in (10.,12.,14.,16.):
    t=time.perf_counter()
    got=s6.search_pose(port,s6.DELTAS[1],psi,rho,kappa=1.0,require_hard=False,refine=0,polar_max=22.,n_polar=5,n_az=14,n_s=16)
    if got: print('psi',psi,'rho',rho,'V',round(float(got['V']),3),'hard',got['usable_hard'],'sec',round(time.perf_counter()-t,3)); break
  else: print('psi',psi,'none')
