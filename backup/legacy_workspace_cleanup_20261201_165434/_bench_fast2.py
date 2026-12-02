import sys,time
sys.path.insert(0,'sim')
import numpy as np
import scene_v6 as s6, fast_search_v6 as fs
port=np.asarray(s6.PORTS['U_mid'][0],float)
# warm imports
s6.search_pose(port,30.,66.,10.,kappa=1.,require_hard=False,refine=0,polar_max=32.,n_polar=6,n_az=16,n_s=22)
fs.fast_search_pose(port,30.,66.,10.,kappa=1.,require_hard=False,polar_max=32.,n_polar=6,n_az=16,n_s=22)
for kw in [dict(polar_max=32.,n_polar=8,n_az=24,n_s=25),dict(polar_max=32.,n_polar=6,n_az=16,n_s=22),dict(polar_max=30.,n_polar=5,n_az=12,n_s=14)]:
 print('---',kw)
 for kappa in (1.,0.):
  for psi,rho in [(72.,16.),(80.,16.),(80.,20.)]:
   a=s6.search_pose(port,30.,psi,rho,kappa=kappa,require_hard=True,refine=1,**kw)
   t=time.perf_counter(); b,st=fs.fast_search_pose(port,30.,psi,rho,kappa=kappa,require_hard=True,return_stats=True,**kw); dt=time.perf_counter()-t
   print('k',kappa,psi,rho,'orig',None if a is None else (round(a['V'],3),round(a['beta'],1)),'fast',None if b is None else (round(b['V'],3),round(b['beta'],1)),'sec',round(dt,3),'gate',round(st['t_gate'],3),'exact',st['n_exact'],'ref',round(st['t_refine'],3))
