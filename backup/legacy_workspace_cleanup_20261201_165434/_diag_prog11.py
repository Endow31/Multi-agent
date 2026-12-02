import sys, numpy as np
sys.path.insert(0, "sim")
import exp_v6_closed_loop as cl
p = np.asarray(cl.s6.PORTS["U_mid"][0], float)
x = np.array([20., 180., 190., 0., 59.0, 11.8])
g = cl.geometry(x, p, 1.0)
print("g", g["progress"], g["exposed"])
for psi in (59, 60, 61, 62, 63, 64, 66, 68, 70):
    xx = x.copy(); xx[4] = psi
    gg = cl.geometry(xx, p, 1.0)
    print(psi, "q", round(gg["progress"], 3), "exp", round(gg["exposed"], 2))
