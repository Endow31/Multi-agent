import sys
import numpy as np

sys.path.insert(0, "sim")
import exp_v6_closed_loop as cl

port = np.asarray(cl.s6.PORTS["U_mid"][0], float)
for xx in [[20., 180., 172.59, 0., 28., 12.],
           [21.4, 180., 184.78, 0., 22.4, 14.8],
           [20., 180., 190., 0., 20., 16.]]:
    x = np.array(xx)
    print("x", np.round(x, 2))
    g = cl.geometry(x, port, 1.0)
    print("  g none", g is None)
    if g is not None:
        print("  C", np.round(g["C"], 2), "clr", g["shaft_clear"],
              "sight", cl.s6.sight_rod_clearance(g["C"], g["t"], g["psi"], g["rho"]))
    e = cl.true_eval(x, port, 1.0)
    print("  e", None if e is None else (e["V"], e["exposed"]))
