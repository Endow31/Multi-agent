import sys
import numpy as np
sys.path.insert(0, "sim")
import exp_v6_closed_loop as cl
p = np.asarray(cl.s6.PORTS["U_mid"][0], float)
x = np.array([22.0, 180.0, 190.0, 0.0, 49.5, 10.0])
tacc = dict(grad=0.0, qp=0.0, verify=0.0, step=0.0, n=0, qp_iters=0)
g = cl.geometry(x, p, 1.0)
print("geom", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in g.items() if k in ("progress", "exposed", "theta", "depth", "shaft_clear", "sight_clear", "rod_clear", "bevel_ok", "xr", "xu", "z")})
print("res", np.round(cl.residual(g), 3))
e0 = cl.true_eval(x, p, 1.0)
print("eval", [(k, round(v, 3)) for k, v in e0.items() if k in ("V", "geom_exposed", "exposed", "cover", "visible", "theta", "depth", "usable_hard")])
xt, rn, J = cl.qp_step(x, p, 1.0, tacc)
print("qp d", np.round(xt - x, 3), "rnorm", rn)
g2 = cl.geometry(xt, p, 1.0)
print("g2", None if g2 is None else {k: (round(v, 3) if isinstance(v, float) else v) for k, v in g2.items() if k in ("progress", "exposed", "theta", "depth", "shaft_clear", "sight_clear", "rod_clear", "bevel_ok")})
print("true", cl.true_eval(xt, p, 1.0))
for scale in (1.0, 0.6, 0.3, 0.1):
    xx = cl.project(x + scale * (xt - x)); e = cl.true_eval(xx, p, 1.0)
    print(" scale", scale, np.round(xx[4:], 2), None if e is None else (round(e["V"], 3), round(e["geom_exposed"], 2), e["usable_hard"]))
print("J"); print(np.round(J, 4))
