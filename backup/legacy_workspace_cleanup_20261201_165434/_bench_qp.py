import sys, time, numpy as np
sys.path.insert(0, "sim")
import exp_v6_closed_loop as cl
from scipy.optimize import minimize
import qp_admm
p = np.asarray(cl.s6.PORTS["U_mid"][0], float)
x = np.array([20., 180., 175., 0., 64., 11.])
tacc = dict(grad=0., qp=0., verify=0., step=0., n=0, qp_iters=0)
h = np.array([0.25, 0.25, 1.0, 0.5, 0.5, 0.25])
r0 = cl.residual(cl.geometry(x, p, 1.0))
J = cl.jacobian(x, p, 1.0, h, tacc)
W = np.diag([2.0,2.0,1.0,1.2,5.0,1.0,2.0,2.5,20.0])
P = 2.0*(J.T@W@J)+2e-3*np.eye(6); q = 2.0*(J.T@W@r0)
lo = np.array([cl.BETA_MIN-x[0], -25., cl.S_MIN-x[2], -cl.DROLL_MAX, cl.PSI_MIN-x[4], cl.RHO_MIN-x[5]])
hi = np.array([cl.BETA_MAX-x[0], 25., cl.S_MAX-x[2], cl.DROLL_MAX, cl.PSI_MAX-x[4], cl.RHO_MAX-x[5]])
trust = np.array([4.,6.,25.,cl.DROLL_MAX,8.,4.]); lo=np.maximum(lo,-trust); hi=np.minimum(hi,trust)
fun = lambda d: 0.5*d@P@d + q@d
jac = lambda d: P@d + q
times=[]; sols=[]
for _ in range(20):
    t=time.perf_counter(); r=minimize(fun, np.zeros(6), jac=jac, bounds=list(zip(lo,hi)), method="L-BFGS-B", options={"ftol":1e-12,"gtol":1e-10,"maxiter":200}); times.append(time.perf_counter()-t); sols.append(r.x)
print("LBFGS median ms", 1000*np.median(times), "p99", 1000*np.percentile(times,99), "nit", r.nit, "obj", r.fun)
A=np.vstack([np.eye(6),-np.eye(6)]); l=np.r_[lo,-hi]; u=np.r_[hi,-lo]
times=[]
for _ in range(5):
    t=time.perf_counter(); s=qp_admm.ADMMQP(P,q,A,l,u,max_iter=1200,adapt=True,stall=60); d=s.solve(); times.append(time.perf_counter()-t)
print("ADMM median ms", 1000*np.median(times), "iters", s.iters, "obj", 0.5*d@P@d+q@d)
