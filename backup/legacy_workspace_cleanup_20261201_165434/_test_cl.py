import sys
import numpy as np

sys.path.insert(0, "sim")
import exp_v6_closed_loop as cl

port = np.asarray(cl.s6.PORTS["U_mid"][0], float)
x = np.array([22.0, 180.0, 190.0, 0.0, 20.0, 16.0])
tacc = dict(grad=0.0, qp=0.0, verify=0.0, step=0.0, n=0, qp_iters=0)
print("initial exposed", cl.geometry(x, port, 1.0)["exposed"])
for k in range(12):
    x, rn, J = cl.qp_step(x, port, 1.0, tacc)
    e = cl.true_eval(x, port, 1.0)
    print(k, "psi", round(x[4], 1), "rho", round(x[5], 1),
          "beta", round(x[0], 1), "s", round(x[2], 1),
          "V", None if e is None else round(e["V"], 3),
          "hard", None if e is None else e["usable_hard"],
          "exposed", None if e is None else round(e["exposed"], 2),
          "theta", None if e is None else round(e["theta"], 1))
