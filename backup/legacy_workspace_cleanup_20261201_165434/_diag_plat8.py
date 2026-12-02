import sys, numpy as np
sys.path.insert(0, "sim")
import exp_v6_closed_loop as cl
p = np.asarray(cl.s6.PORTS["U_mid"][0], float)
x = np.array([20., 180., 190., 0., 64.2, 10.6])
e = cl.true_eval(x, p, 1.0)
print({k: round(v, 3) if isinstance(v, float) else v for k, v in e.items() if k in ("V", "geom_exposed", "cover", "visible", "ctr", "depth", "theta", "usable_hard", "standoff")})
tacc = dict(grad=0., qp=0., verify=0., step=0., n=0, qp_iters=0)
xt, rn, J = cl.qp_step(x, p, 1.0, tacc)
print("d", np.round(xt - x, 3))
print("res", np.round(cl.residual(cl.geometry(x, p, 1.0)), 3))
for s in (1.0, 0.6, 0.3):
    xx = cl.project(x + s * (xt - x)); ee = cl.true_eval(xx, p, 1.0)
    print(s, np.round(xx, 2), None if ee is None else (round(ee["V"], 3), round(ee["geom_exposed"], 2)))
