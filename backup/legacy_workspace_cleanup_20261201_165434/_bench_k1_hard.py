import sys, time
sys.path.insert(0,'sim')
import numpy as np, scene_v6 as s6
port=np.asarray(s6.PORTS['U_mid'][0],float)
for psi in (64.,66.,68.,70.,72.):
 for rho in (10.,12.,14.,16.,18.,20.,24.):
  got=s6.search_pose(port,s6.DELTAS[1],psi,rho,kappa=1.0,require_hard=True,refine=0,polar_max=30.,n_polar=7,n_az=21,n_s=22)
  print('psi',psi,'rho',rho,'got',None if got is None else (round(got['V'],3),round(got['beta'],1),round(got['theta'],1)))
