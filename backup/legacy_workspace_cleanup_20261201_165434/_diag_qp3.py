import sys, numpy as np
sys.path.insert(0, "sim")
import exp_v6_closed_loop as cl
p = np.asarray(cl.s6.PORTS["U_mid"][0], float)
x = np.array([20., 180., 190., 0., 28., 12.])
tacc = dict(grad=0., qp=0., verify=0., step=0., n=0, qp_iters=0)
for k in range(8):
    x, rn, J = cl.qp_step(x, p, 1.0, tacc)
    g = cl.geometry(x, p, 1.0); e = cl.true_eval(x, p, 1.0)
    print(k, np.round(x, 2), "prog", round(g["progress"], 3), "exp", round(g["exposed"], 2), "V", None if e is None else round(e["V"], 3), "kktmax", round(tacc.get("qp_kkt", 0), 2))
