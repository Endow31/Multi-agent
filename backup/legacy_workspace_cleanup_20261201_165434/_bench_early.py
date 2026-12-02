import sys, time
sys.path.insert(0, 'sim')
import numpy as np
import scene_v6 as s6
port = np.asarray(s6.PORTS['U_mid'][0], float)
for kappa in (1.0, 0.0):
    print('=== kappa', kappa)
    t0=time.perf_counter(); calls=0; hits=[]
    # increasing key psi + 0.5 rho
    seeds=[]
    for rho in (10.,12.,14.,16.,18.,20.):
        for psi in np.arange(40.,140.1,4.):
            seeds.append((psi+0.5*rho,float(psi),float(rho)))
    seeds.sort()
    for key,psi,rho in seeds:
        calls+=1
        got=s6.search_pose(port,s6.DELTAS[1],psi,rho,kappa=kappa,require_hard=True,refine=0,polar_max=22.,n_polar=5,n_az=14,n_s=16)
        if got is not None:
            hits.append((calls,psi,rho,float(got['V']),got['usable_hard']))
            if len(hits)>=5: break
    print('calls',calls,'sec',round(time.perf_counter()-t0,3),'hits',hits)
