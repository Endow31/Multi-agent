import sys, numpy as np
sys.path.insert(0, "sim")
import exp_v6_closed_loop as cl
p = np.asarray(cl.s6.PORTS["U_mid"][0], float)
x = np.array([20., 180., 190., 0., 28., 12.])
tacc = dict(grad=0., qp=0., verify=0., step=0., n=0, qp_iters=0)
h = np.array([.25,.25,1.,.5,.5,.25])
r0 = cl.residual(cl.geometry(x,p,1.0)); J = cl.jacobian(x,p,1.0,h,tacc)
W = np.diag([2.,2.,1.,1.2,5.,1.,2.,2.5,20.]); P=2*(J.T@W@J)+2e-3*np.eye(6); q=2*(J.T@W@r0)
lo = np.array([cl.BETA_MIN-x[0], -25., cl.S_MIN-x[2], -cl.DROLL_MAX, cl.PSI_MIN-x[4], cl.RHO_MIN-x[5]])
hi = np.array([cl.BETA_MAX-x[0], 25., cl.S_MAX-x[2], cl.DROLL_MAX, cl.PSI_MAX-x[4], cl.RHO_MAX-x[5]])
trust=np.array([4.,6.,25.,cl.DROLL_MAX,8.,4.]); lo=np.maximum(lo,-trust); hi=np.minimum(hi,trust)
print("eig", np.round(np.linalg.eigvalsh(P),3))
for i in range(6):
    g=P[i]*0+q[i]
    print(i,"lo",round(lo[i],2),"hi",round(hi[i],2),"grad at 0",round(q[i],3),"P[i,i]",round(P[i,i],3))
from scipy.optimize import minimize
for opt in [{"ftol":1e-14,"gtol":1e-10,"maxiter":200},{"ftol":1e-15,"gtol":1e-12,"maxiter":1000}]:
    res=minimize(lambda d:.5*d@P@d+q@d, np.zeros(6), jac=lambda d:P@d+q, bounds=list(zip(lo,hi)), method="L-BFGS-B", options=opt)
    print("res", np.round(res.x,3), "nit", res.nit, "status", res.status, res.message, "gradmax", np.max(np.abs(P@res.x+q)))
