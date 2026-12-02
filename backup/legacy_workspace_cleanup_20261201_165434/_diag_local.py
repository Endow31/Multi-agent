import sys
import numpy as np

sys.path.insert(0, "sim")
import exp_v6_closed_loop as cl

port = np.asarray(cl.s6.PORTS["U_mid"][0], float)
x = np.array([22.0, 180.0, 190.0, 0.0, 20.0, 16.0])
print("geom", cl.geometry(x, port, 1.0))
print("res", cl.residual(cl.geometry(x, port, 1.0)))
tacc = dict(grad=0, qp=0, verify=0, step=0, n=0, qp_iters=0)
x2, rn, J = cl.qp_step(x, port, 1.0, tacc)
print("x2", np.round(x2, 2), "rn", rn)
print("J", np.round(J, 3))
for sc in [0.1, 0.3, 0.6, 1.0]:
    xx = cl.project(x + sc * (x2 - x))
    ee = cl.true_eval(xx, port, 1.0)
    print(sc, np.round(xx, 2), None if ee is None else (round(ee["V"], 3), round(ee["exposed"], 2)))
