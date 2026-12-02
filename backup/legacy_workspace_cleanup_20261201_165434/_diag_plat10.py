import sys, numpy as np
sys.path.insert(0, "sim")
import exp_v6_closed_loop as cl
p = np.asarray(cl.s6.PORTS["U_mid"][0], float)
x = np.array([20., 182.43, 154.71, -14.64, 64.22, 10.55])
print("res0", np.round(cl.residual(cl.geometry(x, p, 1.0)), 3))
tacc = dict(grad=0., qp=0., verify=0., step=0., n=0, qp_iters=0)
xt, rn, J = cl.qp_step(x, p, 1.0, tacc)
print("d", np.round(xt - x, 3))
print("J psi", np.round(J[:, 4], 3))
print("J rho", np.round(J[:, 5], 3))
for s in (1.0, 0.6, 0.3, 0.1):
    xx = cl.project(x + s * (xt - x)); e = cl.true_eval(xx, p, 1.0)
    print(s, np.round(xx, 2), None if e is None else (round(e["V"], 3), round(e["geom_exposed"], 2)))
