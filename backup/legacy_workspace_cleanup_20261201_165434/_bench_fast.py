import sys,time
sys.path.insert(0,'sim')
import numpy as np
import scene_v6 as s6
import fast_search_v6 as fs
port=np.asarray(s6.PORTS['U_mid'][0],float)
cases=[(66.,10.),(68.,16.),(72.,16.),(80.,16.),(80.,20.),(100.,20.),(120.,16.),(140.,24.)]
for kappa in (1.0,0.0):
  print('=== kappa',kappa)
  for psi,rho in cases:
    t=time.perf_counter(); a=s6.search_pose(port,s6.DELTAS[1],psi,rho,kappa=kappa,require_hard=True,refine=0,polar_max=32.,n_polar=6,n_az=16,n_s=22); ta=time.perf_counter()-t
    t=time.perf_counter(); b,st=fs.fast_search_pose(port,s6.DELTAS[1],psi,rho,kappa=kappa,require_hard=True,polar_max=32.,n_polar=6,n_az=16,n_s=22,return_stats=True); tb=time.perf_counter()-t
    av=None if a is None else (round(a['V'],4),a['usable_hard'],round(a['beta'],2),round(a['theta'],2))
    bv=None if b is None else (round(b['V'],4),b['usable_hard'],round(b['beta'],2),round(b['theta'],2))
    print(psi,rho,'orig',av,round(ta,3),'fast',bv,round(tb,3),'stats',{k:round(v,4) if isinstance(v,float) else v for k,v in st.items()})
