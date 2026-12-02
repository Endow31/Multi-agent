import numpy as np, time
from scipy.optimize import minimize
rng=np.random.default_rng(0)
worst=0; worst_obj=0; tms=[]
for trial in range(200):
    n=6
    M=rng.normal(size=(n,n)); P=M@M.T+1e-3*np.eye(n); q=rng.normal(size=n)*2
    lo=-rng.uniform(.1,8,size=n); hi=rng.uniform(.1,8,size=n)
    fun=lambda d: .5*d@P@d+q@d; jac=lambda d: P@d+q
    t=time.perf_counter(); r=minimize(fun,np.zeros(n),jac=jac,bounds=list(zip(lo,hi)),method="L-BFGS-B",options={"ftol":1e-15,"gtol":1e-12,"maxiter":500}); tms.append(time.perf_counter()-t)
    d=r.x; g=P@d+q
    v=0
    for i in range(n):
        if d[i] <= lo[i]+1e-7: v=max(v,-g[i])
        elif d[i] >= hi[i]-1e-7: v=max(v,g[i])
        else: v=max(v,abs(g[i]))
    worst=max(worst,v)
print("worst KKT",worst,"median ms",1000*np.median(tms),"p99",1000*np.percentile(tms,99))
