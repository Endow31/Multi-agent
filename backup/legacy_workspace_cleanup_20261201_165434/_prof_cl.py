import sys, time, numpy as np, cProfile, pstats, io
sys.path.insert(0, "sim")
import exp_v6_closed_loop as cl
p = np.asarray(cl.s6.PORTS["U_mid"][0], float)
x = np.array([20., 180., 175., 0., 64., 11.])
tacc = dict(grad=0., qp=0., verify=0., step=0., n=0, qp_iters=0)
pr = cProfile.Profile(); pr.enable()
for _ in range(5):
    cl.qp_step(x, p, 1.0, tacc)
pr.disable()
s = io.StringIO(); pstats.Stats(pr, stream=s).sort_stats("cumtime").print_stats(18)
print(s.getvalue())
print("timing", {k: round(1000*v/5, 2) for k, v in tacc.items() if k not in ("n", "qp_iters")})
