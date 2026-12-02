import sys, time, os
sys.path.insert(0, 'sim')
import numpy as np
import scene_v6 as s6
from concurrent.futures import ProcessPoolExecutor
port = np.asarray(s6.PORTS['U_mid'][0], float)
rhos=[10.,12.,14.,16.,18.,20.]
t0=time.perf_counter(); first={}
for rho in rhos:
    for psi in np.arange(40.,140.1,4.):
        pos,nrm,t,n=s6.target_patch(float(psi),float(rho),lam=1.0)
        if s6.separation(pos,float(psi),float(rho))[0].mean()>=0.90:
            first[rho]=float(psi); break
print('expose scan', round(time.perf_counter()-t0,3), first)
def one(args):
    psi,rho=args
    t=time.perf_counter()
    got=s6.search_pose(port,s6.DELTAS[1],float(psi),float(rho),kappa=1.0,require_hard=True,refine=0,polar_max=22.,n_polar=5,n_az=14,n_s=16)
    return psi,rho,got is not None,float(got['V']) if got else None,time.perf_counter()-t
# serial 3 calls
for ps,rh in [(70.,10.),(70.,12.),(70.,16.)]:
    print('serial',one((ps,rh)))
# parallel 18 calls, workers 18
tasks=[(first[r]+off,r) for r in rhos for off in (0.,4.,8.)]
for w in (8,18,30):
    t0=time.perf_counter()
    with ProcessPoolExecutor(max_workers=w) as ex:
        res=list(ex.map(one,tasks,chunksize=1))
    print('workers',w,'tasks',len(tasks),'sec',round(time.perf_counter()-t0,3),'hits',sum(x[2] for x in res))
    print(sorted([(round(x[4],3),x[0],x[1],x[2]) for x in res])[:5])
