import sys, numpy as np
sys.path.insert(0, "sim")
import exp_v6_closed_loop as cl
p = np.asarray(cl.s6.PORTS["U_mid"][0], float)
x = np.array([20., 180., 190., 0., 59.0, 11.8])
for h in [0.25, 0.5, 1.0]:
    tacc = dict(grad=0., qp=0., verify=0., step=0., n=0, qp_iters=0)
    J = cl.jacobian(x, p, 1.0, np.array([.25, .25, 1., .5, h, 0.25]), tacc)
    d = (cl.residual(cl.geometry(np.array([x[0],x[1],x[2],x[3],x[4]+h,x[5]]), p, 1.0)) - cl.residual(cl.geometry(np.array([x[0],x[1],x[2],x[3],x[4]-h,x[5]]), p, 1.0))) / (2*h)
    print("h", h, "Jpsi", np.round(J[:,4],4), "fd", np.round(d,4))
