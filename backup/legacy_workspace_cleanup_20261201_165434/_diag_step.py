import sys
import numpy as np

sys.path.insert(0, "sim")
import exp_v6_closed_loop as cl

port = np.asarray(cl.s6.PORTS["U_mid"][0], float)
x = np.array([20.0, 180.0, 163.9, 0.0, 74.8, 20.0])
e = cl.true_eval(x, port, 1.0)
print("old", e["V"], e["exposed"])
x2, rn, J = cl.qp_step(x, port, 1.0, dict(grad=0, qp=0, verify=0, step=0, n=0, qp_iters=0))
print("new x", np.round(x2, 2), "rnorm", rn)
print("J\n", np.round(J, 3))
print("r0", np.round(cl.residual(cl.geometry(x, port, 1.0)), 3))
for sc in [0.1, 0.3, 0.6, 1.0]:
    xx = cl.project(x + sc * (x2 - x))
    ee = cl.true_eval(xx, port, 1.0)
    print("scale", sc, np.round(xx, 2),
          None if ee is None else (round(ee["V"], 3), round(ee["exposed"], 2)))
